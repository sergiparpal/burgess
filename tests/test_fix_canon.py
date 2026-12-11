"""Regression tests for canon.py fixes (F2, F15, F16, F28).

F2  — write_nodes: a git COMMIT failure must not roll back successfully-written canon.
F15 — LeaseLock.release: read-then-unlink TOCTOU must not delete a successor's reclaimed lock.
F16 — LeaseLock.heartbeat: 'refresh, never acquire' — a missing/foreign record stays untouched.
F28 — _check_slug_collision: an unreadable existing note is byte-backed-up before the overwrite.

M6  — _merge_into_existing: preserving a verdict must also carry its evidence (span/provenance/notes),
      not let a bare hypothesized re-proposal of an already-grounded edge erase the support.
M6b — reap_transient_files: bounded retention of `.*.bak` (newest N per note) + TTL-gated `.tmp-*` /
      sidelined lock reaping, so a long-lived vault doesn't grow transient dotfiles unbounded.
M6c — _reclaim_stale: a transient failure restoring a sidelined-but-LIVE record must not leave the
      canonical lock path empty (the live owner silently losing its lease). Since 0.38.8 the put-back
      retries the rename and never writes the record back (tests/test_fix_lease_reclaim_race.py).
"""
from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from pathlib import Path

import pytest

import kg_engine.canon as canon_mod
from kg_engine.canon import (
    BACKUP_RETENTION_PER_NOTE,
    Canon,
    LeaseLock,
    LOCK_NAME,
    TRANSIENT_REAP_TTL,
    _replace_lockfile,
)
from kg_engine.model import Edge, EpistemicState, Node, Provenance


@pytest.fixture
def rejecting_commit_vault(tmp_path: Path) -> Path:
    """A git repo whose `git commit` exits non-zero (a rejecting pre-commit hook). Real-world F2
    trigger (a rejecting hook / unset identity / index.lock): the commit fails after the atomic writes
    have already landed. `git add` still succeeds, so this isolates the COMMIT-step failure."""
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.name", "t"], check=True)
    hook = tmp_path / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    return tmp_path


# --------------------------------------------------------------------------- F2

def test_commit_failure_does_not_rollback_written_canon(rejecting_commit_vault: Path):
    """The atomic writes durably land BEFORE the commit; a real non-zero git exit (a rejecting hook /
    unset identity / index.lock) must NOT revert the already-fsynced files nor report a rollback (F2)."""
    canon = Canon(rejecting_commit_vault)
    # sanity: this vault genuinely cannot commit
    rc = subprocess.run(["git", "-C", str(rejecting_commit_vault), "commit", "--allow-empty", "-m", "x"],
                        capture_output=True, text=True).returncode
    assert rc != 0

    info = canon.write_nodes([Node(id="alpha", label="Alpha", body="kept")], message="batch alpha")

    # the commit failed, but the canon SURVIVES and we did NOT report a rollback
    assert info.rolled_back is False
    assert canon.exists("alpha")
    assert canon.read_node("alpha").body == "kept"
    assert canon.node_path("alpha").read_text(encoding="utf-8")  # real bytes on disk


def test_commit_failure_only_in_inner_try_no_longer_rolls_back(canon: Canon, monkeypatch):
    """Pin the exact bug: when the commit step itself fails, write_nodes must not route through
    _rollback. Monkeypatch the commit to raise and assert the snapshot restore never runs (F2)."""
    real_git = canon_mod._git
    rolled = {"called": False}
    real_rollback = Canon._rollback

    def fail_on_commit(repo, *args, check=True):
        if args[:1] == ("commit",):
            raise RuntimeError("rejecting pre-commit hook")
        return real_git(repo, *args, check=check)

    def spy_rollback(self, *a, **k):
        rolled["called"] = True
        return real_rollback(self, *a, **k)

    monkeypatch.setattr(canon_mod, "_git", fail_on_commit)
    monkeypatch.setattr(Canon, "_rollback", spy_rollback)

    # the commit raise now escapes (it is outside the rollback try) rather than triggering a rollback —
    # but the file is already on disk, and _rollback was NEVER invoked.
    with pytest.raises(RuntimeError):
        canon.write_nodes([Node(id="beta", label="Beta", body="kept")], message="batch beta")
    assert rolled["called"] is False
    assert canon.node_path("beta").exists()  # the durable write was not reverted


def test_write_failure_still_rolls_back(canon: Canon, monkeypatch):
    """The success-path commit moving outside the rollback try must NOT weaken the data-rollback: an
    actual _atomic_write failure still restores the pre-batch snapshot (F2 must not regress chaos)."""
    canon.write_nodes([Node(id="a", label="A")], message="seed a")
    real_write = canon_mod._atomic_write

    # **kw: _write_batch passes fsync_dir=False (the batch fsyncs the canon dir once at the end).
    # A double with a fixed (path, text) signature raises TypeError instead of the OSError under test,
    # which still "rolls back" — so the test would pass for the wrong reason (review-r11).
    def boom(path, text, **kw):
        if path.name == "c.md":
            raise OSError("simulated crash mid-write")
        return real_write(path, text, **kw)

    monkeypatch.setattr(canon_mod, "_atomic_write", boom)
    info = canon.write_nodes([Node(id="b", label="B"), Node(id="c", label="C")], message="batch b,c")
    assert info.rolled_back is True
    assert canon.exists("a") and not canon.exists("b") and not canon.exists("c")


# --------------------------------------------------------------------------- F15

def test_release_does_not_delete_a_successors_reclaimed_lock(tmp_path, monkeypatch):
    """Our lease lapsed and a successor reclaimed the path between our ownership check and the unlink.
    release() must move-aside + re-validate, find the moved record foreign, restore it, and leave the
    successor's lock intact (F15) — never blind-unlink the path."""
    p = tmp_path / ".kg-session-lock"
    me = LeaseLock(p, ttl=1)

    # On disk: a SUCCESSOR's record (different pid) that reclaimed the path after our lease lapsed.
    successor = {"pid": me.pid + 1, "host": me.host,
                 "acquired_at": time.time(), "ttl": 120, "heartbeat_at": time.time()}
    p.write_text(json.dumps(successor), encoding="utf-8")

    # Force the ownership gate to pass once (the TOCTOU: we believed we still held it) — the real file
    # underneath belongs to the successor.
    monkeypatch.setattr(LeaseLock, "_read", lambda self: dict(successor, pid=self.pid))

    me.release()

    # the successor's lock must STILL be on disk, byte-identical — release didn't steal it
    assert p.exists()
    assert json.loads(p.read_text(encoding="utf-8"))["pid"] == me.pid + 1


def test_release_removes_our_own_lock(tmp_path):
    """The normal case still works: release() removes a lock we genuinely hold."""
    p = tmp_path / ".kg-session-lock"
    lock = LeaseLock(p, ttl=120)
    assert lock.acquire()
    assert p.exists()
    lock.release()
    assert not p.exists()
    # no stray sidelined artifacts left behind
    assert not list(tmp_path.glob(".kg-session-lock.release-*"))


# ----------------------------------------------------- Windows sharing-violation on the release rename
# On Windows os.replace() of the lock file fails with ERROR_SHARING_VIOLATION (a PermissionError) while a
# concurrent waiter momentarily has it open for read — which the spinning writers in a parallel /kg-build
# wave do constantly. release() used to treat that transient OSError as "already gone" and return WITHOUT
# removing the lock. The orphaned record names a foreign host (never pid-probed stale, only TTL-stale), so
# it would block every other waiter for the full TTL — far past the acquire budget — making a whole wave's
# writers spuriously fail with "canon vault is locked by another live session". release() must instead
# RETRY the rename (the reader closes within ms) and actually drop the lock.


def test_release_retries_transient_sharing_violation_then_removes_lock(tmp_path, monkeypatch):
    """release() must not abandon the lock on a transient Windows sharing violation: it retries the
    rename-aside (the reader closes within ms) and the lock is genuinely removed, not orphaned."""
    p = tmp_path / LOCK_NAME
    lock = LeaseLock(p, ttl=120)
    assert lock.acquire()
    assert p.exists()

    real_replace = canon_mod.os.replace
    failures = {"n": 0}

    def flaky_replace(src, dst, *a, **k):
        # Simulate ERROR_SHARING_VIOLATION on the FIRST two release rename-aside attempts only.
        if ".release-" in Path(dst).name and failures["n"] < 2:
            failures["n"] += 1
            raise PermissionError("[WinError 32] sharing violation")
        return real_replace(src, dst, *a, **k)

    monkeypatch.setattr(canon_mod.os, "replace", flaky_replace)

    lock.release()  # must retry past the two violations and succeed, never raise

    assert failures["n"] == 2  # it really did hit (and survive) the transient violations
    assert not p.exists()  # the lock is gone — not orphaned to block successors until the TTL
    assert not list(tmp_path.glob(f"{LOCK_NAME}.release-*"))  # sideline cleaned up


def test_replace_lockfile_propagates_filenotfound_immediately(tmp_path, monkeypatch):
    """A genuinely-gone source is NOT a transient violation: FileNotFoundError propagates at once
    (no retry/backoff) so release()/reclaim treat it as 'already reclaimed', not 'try again'."""
    calls = {"n": 0}

    def gone(src, dst, *a, **k):
        calls["n"] += 1
        raise FileNotFoundError(src)

    monkeypatch.setattr(canon_mod.os, "replace", gone)

    with pytest.raises(FileNotFoundError):
        _replace_lockfile(tmp_path / "a", tmp_path / "b")
    assert calls["n"] == 1  # propagated on the first attempt, did not enter the retry loop


def test_replace_lockfile_reraises_persistent_oserror_after_budget(tmp_path, monkeypatch):
    """A sharing violation that NEVER clears is re-raised after the bounded budget (so the caller's own
    except clause degrades gracefully and the TTL becomes the backstop) — it does not spin forever."""
    monkeypatch.setattr(canon_mod, "LOCK_REPLACE_RETRY_TIMEOUT", 0.1)

    def always_locked(src, dst, *a, **k):
        raise PermissionError("[WinError 32] sharing violation")

    monkeypatch.setattr(canon_mod.os, "replace", always_locked)

    start = time.monotonic()
    with pytest.raises(OSError):
        _replace_lockfile(tmp_path / "a", tmp_path / "b")
    elapsed = time.monotonic() - start
    assert elapsed < 5.0  # bounded by the (shortened) budget, not the 5s default — definitely not forever


# --------------------------------------------------------------------------- F16

def test_heartbeat_is_noop_when_record_missing(tmp_path):
    """heartbeat() must refresh, never ACQUIRE: with no lock on disk it must NOT create one (the old
    blind-write would have minted a fresh self-owned record without acquire()'s CAS) (F16)."""
    p = tmp_path / ".kg-session-lock"
    lock = LeaseLock(p, ttl=120)
    assert not p.exists()
    lock.heartbeat()
    assert not p.exists()  # still nothing — heartbeat did not acquire


def test_heartbeat_does_not_overwrite_a_foreign_lock(tmp_path):
    """A foreign lock on disk is left untouched by our heartbeat."""
    p = tmp_path / ".kg-session-lock"
    foreign = {"pid": 999999, "host": "other-host",
               "acquired_at": 1.0, "ttl": 120, "heartbeat_at": 1.0}
    p.write_text(json.dumps(foreign), encoding="utf-8")
    LeaseLock(p, ttl=120).heartbeat()
    assert json.loads(p.read_text(encoding="utf-8")) == foreign


def test_heartbeat_refreshes_our_own_lock(tmp_path):
    """The legitimate use survives: heartbeat extends a lock we hold."""
    p = tmp_path / ".kg-session-lock"
    lock = LeaseLock(p, ttl=2)
    lock.acquire(now=1000.0)
    assert not lock.is_stale(now=1001.0)
    lock.heartbeat(now=1001.5)
    assert not lock.is_stale(now=1003.0)  # deadline pushed forward by the heartbeat


# --------------------------------------------------------------------------- F28

def test_unreadable_existing_note_is_backed_up_before_overwrite(canon: Canon):
    """An unreadable note at the target path is byte-backed-up before the self-heal overwrite, so a
    foreign/corrupt note is recoverable rather than silently destroyed (F28)."""
    p = canon.node_path("gamma")
    # not valid node markdown -> node_from_markdown raises -> the unreadable branch
    p.write_bytes(b"\x00\x01 not parseable frontmatter \x02\x03")
    original = p.read_bytes()

    canon.write_one(Node(id="gamma", label="Gamma", body="healed"))

    # the overwrite (self-heal) happened
    assert canon.read_node("gamma").body == "healed"
    # and a byte-identical backup of the unreadable original was preserved as a hidden sibling
    backups = list(canon.notes_dir.glob(".gamma.md.unreadable-*.bak"))
    assert backups, "expected a byte-backup of the unreadable note"
    assert backups[0].read_bytes() == original
    # the backup is a dotfile -> never surfaced as a phantom node
    assert "gamma" in {n.id for n in canon.all_nodes()}
    assert all(not pth.name.startswith(".") for pth in canon.note_paths())


# --------------------------------------------------------------------------- M6

def test_merge_preserves_promoted_verdict_evidence_not_just_state(canon: Canon):
    """A re-proposal that re-emits an already-grounded (and promotion-upgraded) edge as a bare
    `hypothesized`/`unverified` object must NOT erase the verdict's evidence on the merge: the stored
    edge keeps prev's span, provenance, and notes — not just its epistemic_state (M6)."""
    grounded = Edge(
        source="alpha", target="beta", relation="supports",
        provenance=Provenance.SPAN_PRESENT, epistemic_state=EpistemicState.GROUNDED,
        span="the verbatim support span", verdict_by="agent", verdict_at="2026-01-01T00:00:00+00:00",
        notes="citation: §3 corroborates this",
    )
    canon.write_nodes([Node(id="alpha", label="Alpha", edges=[grounded])], message="ground it")

    # a bare hypothesized re-proposal of the SAME edge id (kg_propose lane skips the verdict_ids check)
    reproposed = Edge(
        source="alpha", target="beta", relation="supports",
        provenance=Provenance.HYPOTHESIZED, epistemic_state=EpistemicState.UNVERIFIED,
        span="", notes="",
    )
    canon.write_nodes([Node(id="alpha", label="Alpha", edges=[reproposed])], message="re-propose")

    stored = next(e for e in canon.read_node("alpha").edges if e.id == grounded.id)
    # the verdict state survives (the pre-existing defense-in-depth) ...
    assert stored.epistemic_state == EpistemicState.GROUNDED
    assert stored.verdict_by == "agent"
    # ... AND so does the evidence it rests on (the M6 fix): provenance not reverted to hypothesized,
    # support span not blanked, citation note not dropped.
    assert stored.provenance == Provenance.SPAN_PRESENT
    assert stored.span == "the verbatim support span"
    assert stored.notes == "citation: §3 corroborates this"


def test_merge_keeps_failed_edge_falsification_notes(canon: Canon):
    """Defense-in-depth: even a `failed` edge's falsification rationale (§1.7 negative information)
    survives a merge that re-emits it bare — the notes are carried from prev, not lost (M6)."""
    failed = Edge(
        source="x", target="y", relation="contradicts",
        provenance=Provenance.INFERRED, epistemic_state=EpistemicState.FAILED,
        verdict_by="agent", notes="counter: refuted by §3, see attacked_by e_z",
    )
    canon.write_nodes([Node(id="x", label="X", edges=[failed])], message="fail it")
    bare = Edge(source="x", target="y", relation="contradicts",
                provenance=Provenance.HYPOTHESIZED, epistemic_state=EpistemicState.UNVERIFIED)
    canon.write_nodes([Node(id="x", label="X", edges=[bare])], message="re-emit")

    stored = next(e for e in canon.read_node("x").edges if e.id == failed.id)
    assert stored.epistemic_state == EpistemicState.FAILED
    assert stored.notes == "counter: refuted by §3, see attacked_by e_z"


# --------------------------------------------------------------------------- M6b (reaper)

def test_reaper_keeps_newest_n_backups_per_note(canon: Canon):
    """reap_transient_files keeps the newest BACKUP_RETENTION_PER_NOTE `.*.bak` per note (honoring the
    F28 recoverability intent) and prunes the older ones (M6b)."""
    base = ".gamma.md.unreadable-"
    # millisecond stamps sort lexicographically here, newest = largest stamp
    stamps = [1000, 2000, 3000, 4000, 5000]
    for ms in stamps:
        (canon.notes_dir / f"{base}{ms}.bak").write_bytes(b"x")

    removed = canon.reap_transient_files()

    survivors = sorted(p.name for p in canon.notes_dir.glob(".gamma.md.unreadable-*.bak"))
    assert len(survivors) == BACKUP_RETENTION_PER_NOTE
    # the newest N survive; the oldest are gone
    kept_stamps = [int(n[len(base):-len(".bak")]) for n in survivors]
    assert kept_stamps == sorted(stamps)[-BACKUP_RETENTION_PER_NOTE:]
    assert removed == len(stamps) - BACKUP_RETENTION_PER_NOTE


def test_reaper_ttl_gates_tmp_and_lock_sidelines(canon: Canon):
    """Crash-leftover `.tmp-*` and sidelined locks are reaped ONLY once older than the reap TTL — a
    fresh one (a live atomic-write/reclaim in flight) is never raced (M6b)."""
    import os
    old_tmp = canon.notes_dir / ".tmp-abcd.md"
    new_tmp = canon.notes_dir / ".tmp-efgh.md"
    old_stale = canon.root / f"{LOCK_NAME}.stale-1-1"
    old_release = canon.root / f"{LOCK_NAME}.release-1-1"
    for p in (old_tmp, new_tmp, old_stale, old_release):
        p.write_bytes(b"x")

    now = time.time()
    old = now - TRANSIENT_REAP_TTL - 10
    for p in (old_tmp, old_stale, old_release):
        os.utime(p, (old, old))

    canon.reap_transient_files(now=now)

    assert not old_tmp.exists()      # crash leftover, aged out -> reaped
    assert not old_stale.exists()    # sidelined lock, aged out -> reaped
    assert not old_release.exists()
    assert new_tmp.exists()          # fresh temp -> never raced


def test_reaper_does_not_touch_real_notes(canon: Canon):
    """The reaper only sweeps transient dotfiles — real notes (and a live lock) are untouched (M6b)."""
    canon.write_one(Node(id="real", label="Real", body="kept"))
    assert canon.lock.acquire()  # a live lock record sits at root/LOCK_NAME

    canon.reap_transient_files()

    assert canon.exists("real")
    assert (canon.root / LOCK_NAME).exists()
    canon.lock.release()


# --------------------------------------------------------------------------- M6c

def test_reclaim_does_not_orphan_live_record_on_restore_failure(tmp_path, monkeypatch):
    """If we sideline a record that turns out LIVE and the reverse rename fails transiently, the
    canonical path must not be left empty: the put-back retries the rename and the live record is back
    at p (M6c). Through 0.38.7 a failed reverse rename fell back to writing the record's content, which
    could bring back a record whose owner had released meanwhile; since 0.38.8 the file itself is moved
    back, and a put-back that never lands leaves it aside for its owner's release
    (tests/test_fix_lease_reclaim_race.py)."""
    p = tmp_path / LOCK_NAME
    me = LeaseLock(p, ttl=120)
    now = 1000.0
    # A LIVE record on disk (fresh heartbeat, same host, a pid that probes alive = our own pid), moved
    # aside by a reclaim that had judged an OLDER stale record (the residual reclaim TOCTOU).
    live = {"pid": me.pid, "host": me.host, "acquired_at": now, "ttl": 120, "heartbeat_at": now}
    judged = {"pid": me.pid + 1, "host": "dead-host", "acquired_at": 0, "ttl": 120, "heartbeat_at": 0}
    p.write_text(json.dumps(live), encoding="utf-8")

    failures = {"n": 0}

    def flaky(real):
        def op(src, dst, *a, **k):
            # fail ONLY the reverse put-back rename (sidelined `.stale-*` -> canonical path), twice
            if ".stale-" in Path(src).name and failures["n"] < 2:
                failures["n"] += 1
                raise OSError("transient EIO on reverse rename")
            return real(src, dst, *a, **k)
        return op

    monkeypatch.setattr(canon_mod.os, "replace", flaky(canon_mod.os.replace))
    monkeypatch.setattr(canon_mod.os, "rename", flaky(canon_mod.os.rename))

    # the moved record is not the one judged, so reclaim must FAIL (return False) and not steal it ...
    assert me._reclaim_stale(now, judged) is False
    assert failures["n"] == 2  # it really did hit (and outlast) the transient failures
    # ... and crucially the canonical path is NOT left empty — the live record is back at p
    assert p.exists()
    assert json.loads(p.read_text(encoding="utf-8")) == live
    # no sidelined leftover (the record went back by rename)
    assert not list(tmp_path.glob(f"{LOCK_NAME}.stale-*"))


# --------------------------------------------------------------------------- parallel-wave lock contention
# The /kg-build orchestrator launches one kg-extractor per section in BOUNDED PARALLEL WAVES; a full wave
# finishing near-simultaneously means several writers contend for the single-writer lease at once. The
# bounded retry-with-backoff in Canon._acquire_lock makes those brief writes SERIALIZE cleanly instead of
# all-but-one failing with RuntimeError. Each writer here is a SEPARATE Canon with a distinct lock host,
# faithfully simulating distinct processes (same pid, different host -> not _owned_by_self, and a foreign
# host probes as a live holder), so the lease is genuinely contended rather than re-acquired idempotently.


def _lease_diagnosis(vault: Path, stuck: "list[threading.Thread]") -> str:
    """What a stuck wave leaves to read (0.14.3): the lock record and its age, the queue's tickets, and
    where each stuck writer is waiting. Through 0.14.2 the failure said only "a writer deadlocked", three
    times on CI, and nothing told a slow runner from a lease left behind."""
    import sys
    import traceback
    now = time.time()
    lines = []
    lock = vault / LOCK_NAME
    try:
        lines.append(f"lock ({now - lock.stat().st_mtime:.1f}s old): {lock.read_text(encoding='utf-8')!r}")
    except OSError as e:
        lines.append(f"lock: {type(e).__name__}")
    tickets = sorted((vault / f"{LOCK_NAME}.q").glob("*.json"))
    lines.append(f"tickets: {[(t.name, round(now - t.stat().st_mtime, 1)) for t in tickets]}")
    frames = sys._current_frames()
    for t in stuck:
        stack = "".join(traceback.format_stack(frames[t.ident])[-4:]) if t.ident in frames else "(no frame)\n"
        lines.append(f"{t.name} is waiting at:\n{stack}")
    return "\n".join(lines)


def _foreign_canon(vault: Path, host: str) -> Canon:
    """A Canon whose lease looks like a distinct live session (foreign host), so two of them genuinely
    contend on the one vault lock instead of sharing it as the same owner."""
    c = Canon(vault)
    c.lock.host = host
    return c


def test_full_wave_of_concurrent_writers_all_commit_none_corrupted(tmp_path: Path):
    """A full max-size wave (10) of concurrent foreign-session writers all serialize on the lease and
    commit: every node lands, none is corrupted, none is silently dropped, and no writer raises."""
    WAVE = 10
    canons = [_foreign_canon(tmp_path, f"writer-host-{i}") for i in range(WAVE)]
    # Generous budget on purpose. What this test pins is that contended writers SERIALIZE and every node
    # lands — not that a wave fits inside the production budget on whatever hardware CI hands us. Running
    # it at the production 30s to "prove" that claim is exactly what made it flake again on a Windows
    # runner (the queue leaked a ticket there, see LOCK_QUEUE_TICKET_TTL); the budget was load-bearing
    # margin, and spending it to assert a timing claim bought a red main for a claim a timing-dependent
    # test cannot honestly make anyway.
    for c in canons:
        c.lock_acquire_timeout = 120.0
    errors: list[str] = []
    start = threading.Barrier(WAVE)

    def writer(i: int, c: Canon) -> None:
        try:
            start.wait()  # release all writers at once -> maximal contention on the single lease
            info = c.write_nodes([Node(id=f"n{i}", label=f"N{i}", body=f"body {i}")],
                                 message=f"wave write {i}")
            if info.rolled_back:
                errors.append(f"writer {i} rolled back: {info.error}")
        except Exception as e:  # noqa: BLE001 — a contended writer must retry+serialize, never raise
            errors.append(f"writer {i} raised {type(e).__name__}: {e}")

    threads = [threading.Thread(target=writer, args=(i, c), name=f"writer-{i}", daemon=True)
               for i, c in enumerate(canons)]
    for t in threads:
        t.start()
    # One shared deadline above the lease budget (not a per-thread join timeout, which would stack
    # to WAVE× on a genuine deadlock): the whole wave must drain within it. Above the budget on
    # purpose, so a writer that exhausts its budget surfaces the specific locked-vault error below
    # rather than the blunt "a writer deadlocked" assertion. Through 0.14.2 the deadline EQUALLED the
    # budget, so a spent budget read as a deadlock, and the log could not tell the two apart (0.14.3).
    deadline = time.monotonic() + canons[0].lock_acquire_timeout + 30
    for t in threads:
        t.join(timeout=max(0.0, deadline - time.monotonic()))

    stuck = [t for t in threads if t.is_alive()]
    assert not stuck, "a writer deadlocked on the lease\n" + _lease_diagnosis(tmp_path, stuck)
    assert not errors, errors
    got = {n.id: n for n in Canon(tmp_path).all_nodes()}
    assert set(got) == {f"n{i}" for i in range(WAVE)}, f"missing/extra nodes: {sorted(got)}"
    for i in range(WAVE):
        assert got[f"n{i}"].body == f"body {i}", f"n{i} body corrupted: {got[f'n{i}'].body!r}"
    # the lease is released and the vault is clean (lock gone, no sidelined leftovers)
    assert not (tmp_path / LOCK_NAME).exists()
    assert not list(tmp_path.glob(f"{LOCK_NAME}.release-*"))


def test_contended_writer_waits_for_lease_then_commits(tmp_path: Path):
    """A writer that finds the lease held by a live foreign session BLOCKS (bounded) until it is released,
    then commits — it serializes rather than failing (the wave-finishing-near-simultaneously case)."""
    holder = _foreign_canon(tmp_path, "holder-host")
    assert holder.lock.acquire()  # hold the lease as a foreign live session
    writer = _foreign_canon(tmp_path, "writer-host")
    writer.lock_acquire_timeout = 10.0
    done: dict = {}
    # Count the writer's acquire attempts (instance attr shadows the method) so "still waiting" is
    # asserted only AFTER the writer has provably attempted — and failed — at least one acquire. The
    # old bare sleep(0.3) could pass vacuously on a starved machine where the thread had not even
    # been scheduled yet (review-r4: sleep-based-blocked-assert).
    attempts: list = []
    real_acquire = writer.lock.acquire

    def counting_acquire(*a, **k):
        attempts.append(1)
        return real_acquire(*a, **k)

    writer.lock.acquire = counting_acquire

    def do_write() -> None:
        done["info"] = writer.write_nodes([Node(id="late", label="Late", body="landed")],
                                          message="late write")

    t = threading.Thread(target=do_write)
    t.start()
    deadline = time.time() + 10.0
    while not attempts and time.time() < deadline:
        time.sleep(0.01)
    assert attempts, "writer thread never attempted the lease"
    # it has attempted at least once while the lease is HELD, and cannot have finished: it is waiting
    assert "info" not in done, "writer should still be WAITING for the held lease, not done/failed"
    holder.lock.release()  # free the lease — the waiter now acquires on its next retry
    t.join(timeout=10)
    assert not t.is_alive()
    assert done["info"] and not done["info"].rolled_back
    assert Canon(tmp_path).read_node("late").body == "landed"


# --------------------------------------------------------------------------- fair (FIFO) lease handoff
# The blocking acquire waits in a ticket queue rather than each contender polling the lease on its own
# capped backoff. That fixed two measured defects in the wave case: handoff cost up to LOCK_RETRY_MAX
# even though the critical section is ~10ms (a 10-writer wave spent 96% of its wall time asleep with the
# lease FREE), and nothing ordered the contenders, so a waiter could lose race after race until it
# exhausted the whole budget and surfaced the by-design locked-vault error (observed on CI: 3 of 10
# writers failed that way while the other 7 drained past them). These pin the ordering, the crash
# tolerance, the degradation path, and the "uncontended writes pay nothing" fast path.


def _queued_tickets(c: Canon) -> list[Path]:
    # `.tmp-*` are _atomic_write temporaries mid-flight, not waiters (see LeaseLock._ticket_names);
    # pathlib's `*` matches leading dots, so they must be filtered explicitly.
    return sorted(p for p in c.lock.queue_dir.glob("*.json") if not p.name.startswith(".tmp-"))


def _wait_until(pred, timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if pred():
            return True
        time.sleep(0.005)
    return pred()


def test_contended_writers_are_served_in_arrival_order(tmp_path: Path):
    """FIFO: writers that queue in a known order are served in that order. Without the ticket queue the
    winner of each handoff was whichever backoff sleep happened to expire first, so a waiter could be
    passed over indefinitely — the starvation that burned the 30s budget on CI."""
    holder = _foreign_canon(tmp_path, "holder-host")
    assert holder.lock.acquire()  # everyone must queue behind this live foreign session
    N = 5
    writers = [_foreign_canon(tmp_path, f"writer-host-{i}") for i in range(N)]
    served: list[int] = []
    served_lock = threading.Lock()

    def run(i: int, c: Canon) -> None:
        c.write_nodes([Node(id=f"n{i}", label=f"N{i}")], message=f"wave write {i}")
        with served_lock:
            served.append(i)

    threads = []
    for i, w in enumerate(writers):
        t = threading.Thread(target=run, args=(i, w))
        t.start()
        threads.append(t)
        # Start the next writer only once THIS one holds a ticket, so arrival order is unambiguous
        # (otherwise the assertion below would be testing thread-start luck, not the queue).
        assert _wait_until(lambda i=i: len(_queued_tickets(holder)) == i + 1), \
            f"writer {i} never queued for the lease"

    holder.lock.release()  # the queue now drains, front first
    for t in threads:
        t.join(timeout=30)
    assert not any(t.is_alive() for t in threads)
    assert served == list(range(N)), f"served out of arrival order: {served}"
    assert not _queued_tickets(holder), "tickets leaked after the queue drained"


def test_a_stale_ticket_from_a_crashed_waiter_never_parks_the_queue(tmp_path: Path):
    """A waiter that dies mid-wait leaves its ticket behind. If that ticket kept its place forever, one
    crashed process would wedge every future writer — so a stale ticket (the lease's own TTL/pid-probe
    rule) is reaped by the next waiter that queues behind it."""
    holder = _foreign_canon(tmp_path, "holder-host")
    assert holder.lock.acquire()
    writer = _foreign_canon(tmp_path, "writer-host")
    writer.lock_acquire_timeout = 30.0
    # A ghost ticket that sorts FIRST (timestamp 0) and is long past its TTL — a foreign host, so it is
    # judged stale by the TTL alone, exactly as an unprobeable dead lease holder is.
    ghost = writer.lock.queue_dir / f"{0:020d}-ghost-host-1-deadbeef.json"
    ghost.parent.mkdir(parents=True, exist_ok=True)
    ghost.write_text(json.dumps({"pid": 999999, "host": "ghost-host", "ttl": 1.0,
                                 "acquired_at": 0.0, "heartbeat_at": time.time() - 3600.0}),
                     encoding="utf-8")

    done: dict = {}

    def do_write() -> None:
        done["info"] = writer.write_nodes([Node(id="late", label="Late", body="landed")],
                                          message="late write")

    t = threading.Thread(target=do_write)
    t.start()
    assert _wait_until(lambda: not ghost.exists()), "the dead waiter's ticket was never reaped"
    holder.lock.release()
    t.join(timeout=30)
    assert not t.is_alive(), "the writer stayed parked behind a dead waiter's ticket"
    assert done["info"] and not done["info"].rolled_back
    assert Canon(tmp_path).read_node("late").body == "landed"


def test_writer_still_serializes_when_the_ticket_queue_is_unavailable(tmp_path: Path,
                                                                     monkeypatch: pytest.MonkeyPatch):
    """Fairness is an optimization, never a precondition for writing: on a vault where the queue cannot
    be created (read-only dir, permissions) the writer degrades to the old unfair backoff loop and still
    serializes behind the live holder rather than failing the write."""
    monkeypatch.setattr(canon_mod.LeaseLock, "enqueue", lambda self, now=None: None)
    holder = _foreign_canon(tmp_path, "holder-host")
    assert holder.lock.acquire()
    writer = _foreign_canon(tmp_path, "writer-host")
    writer.lock_acquire_timeout = 30.0
    done: dict = {}

    def do_write() -> None:
        done["info"] = writer.write_nodes([Node(id="late", label="Late", body="landed")],
                                          message="late write")

    t = threading.Thread(target=do_write)
    t.start()
    time.sleep(0.2)
    assert "info" not in done, "writer should still be WAITING for the held lease"
    holder.lock.release()
    t.join(timeout=30)
    assert not t.is_alive()
    assert done["info"] and not done["info"].rolled_back
    assert not writer.lock.queue_dir.exists(), "the degraded path must not create a queue"


def test_a_leaked_ticket_expires_on_the_ticket_ttl_not_the_lease_ttl(tmp_path: Path):
    """A ticket whose owner could not delete it (Windows: unlink fails with a sharing violation while
    any waiter has it open for the liveness read) must stop blocking the queue in SECONDS. Carrying the
    lease's 120s TTL meant the front waiter's leaked ticket — the one every other waiter re-reads, hence
    the one most likely to leak — parked the whole queue far past LOCK_ACQUIRE_TIMEOUT, which is how the
    fair queue reintroduced the very flake it was written to remove."""
    c = _foreign_canon(tmp_path, "writer-host")
    leaked = c.lock.enqueue()
    assert leaked is not None
    mine = _foreign_canon(tmp_path, "other-host").lock.enqueue()
    assert mine is not None
    rec = json.loads(leaked.read_text(encoding="utf-8"))
    assert rec["ttl"] == canon_mod.LOCK_QUEUE_TICKET_TTL, "a ticket must carry its OWN short TTL"

    # Its owner has taken the lease and stopped refreshing it. Just past the ticket TTL it is reaped...
    still_live = canon_mod.LOCK_QUEUE_TICKET_TTL / 2
    assert c.lock.queue_position(mine, time.time() + still_live) == 1, "reaped while still fresh"
    assert leaked.exists()
    expired = canon_mod.LOCK_QUEUE_TICKET_TTL + 1
    assert c.lock.queue_position(mine, time.time() + expired) == 0, "leaked ticket still parks the queue"
    assert not leaked.exists()
    # ...and well before the lease TTL, which is what it used to wait for.
    assert canon_mod.LOCK_QUEUE_TICKET_TTL < c.lock.ttl / 4


def test_an_unreadable_ticket_is_respected_not_reaped(tmp_path: Path):
    """Reads of the tickets ahead are fail-CLOSED, like the live-lock reader. A transient Windows
    sharing violation makes a perfectly live ticket unreadable for an instant; treating that as 'stale'
    would reap a healthy waiter, which sends it to the BACK of the queue on its next poll — starvation
    strictly worse than the unfairness the queue removes."""
    c = _foreign_canon(tmp_path, "writer-host")
    ahead = c.lock.enqueue()
    assert ahead is not None
    mine = _foreign_canon(tmp_path, "other-host").lock.enqueue()
    assert mine is not None

    real_read_text = Path.read_text

    def unreadable(self, *a, **k):
        if self.name == ahead.name:
            raise PermissionError(32, "sharing violation")  # ERROR_SHARING_VIOLATION
        return real_read_text(self, *a, **k)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(Path, "read_text", unreadable)
        assert c.lock.queue_position(mine) == 1, "an unreadable ticket was treated as gone"
        assert ahead.exists(), "a live-but-unreadable ticket was reaped"
        # Only once it ages past the ticket TTL is it reclaimable without ever being read.
        old = time.time() - canon_mod.LOCK_QUEUE_TICKET_TTL - 60
        os.utime(ahead, (old, old))
        assert c.lock.queue_position(mine) == 0
    assert not ahead.exists(), "an aged unreadable orphan was never reclaimed"


def test_a_dead_ticket_that_cannot_be_deleted_still_yields_its_place(tmp_path: Path):
    """Queue LIVENESS must not depend on the reaping unlink landing. Skipping a proved-dead ticket only
    when its unlink succeeded meant that on a filesystem where deletes persistently fail, a dead ticket
    could never be cleared and parked every writer until its budget ran out — 8 of 10 writes failing in
    a simulated wave. Ordering is advisory (the lease CAS is what serializes), so a ticket proved dead
    yields its place regardless."""
    c = _foreign_canon(tmp_path, "writer-host")
    ghost = c.lock.enqueue()
    mine = _foreign_canon(tmp_path, "other-host").lock.enqueue()
    assert ghost is not None and mine is not None

    def no_delete(self, *a, **k):
        raise PermissionError(32, "sharing violation")

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(Path, "unlink", no_delete)
        past_ttl = time.time() + canon_mod.LOCK_QUEUE_TICKET_TTL + 1
        assert c.lock.queue_position(mine, past_ttl) == 0, "an undeletable dead ticket kept its place"
        assert ghost.exists()  # still there — we just refuse to let it block anyone


def test_a_wedged_queue_degrades_to_the_unfair_loop_rather_than_failing_the_write(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The liveness valve: if our position never improves, the queue is not to be trusted and the write
    finishes on the unfair loop. Fairness is an optimization and must never make a writer do WORSE than
    the pre-queue behavior, so no queue pathology may turn a free lease into a locked-vault error."""
    monkeypatch.setattr(canon_mod, "LOCK_QUEUE_STALL_SECS", 0.2)
    # The lease must be HELD at the first attempt, or the writer takes the uncontended fast path and
    # never enters the queue at all — which is what made an earlier version of this test vacuous.
    holder = _foreign_canon(tmp_path, "holder-host")
    assert holder.lock.acquire()
    writer = _foreign_canon(tmp_path, "writer-host")
    writer.lock_acquire_timeout = 10.0
    # A ticket that sorts FIRST and can never go stale (heartbeat in the future, foreign host so the
    # pid can't be probed): the queue will never hand our writer the front.
    stuck = writer.lock.queue_dir / f"{0:020d}-stuck-host-1-deadbeef.json"
    stuck.parent.mkdir(parents=True, exist_ok=True)
    stuck.write_text(json.dumps({"pid": 999999, "host": "stuck-host",
                                 "ttl": canon_mod.LOCK_QUEUE_TICKET_TTL,
                                 "acquired_at": 0.0, "heartbeat_at": time.time() + 3600.0}),
                     encoding="utf-8")
    done: dict = {}

    def do_write() -> None:
        try:
            done["info"] = writer.write_nodes([Node(id="through", label="Through", body="landed")],
                                              message="wedged-queue write")
        except Exception as e:  # noqa: BLE001 — the pre-valve behavior: budget spent, write fails
            done["error"] = e

    t = threading.Thread(target=do_write)
    t.start()
    assert _wait_until(lambda: len(_queued_tickets(writer)) == 2), "writer never queued behind the ghost"
    holder.lock.release()  # the LEASE is free from here — only the QUEUE is wedged
    t.join(timeout=30)
    assert not t.is_alive()
    assert "error" not in done, f"a free lease was reported locked: {done.get('error')}"
    assert done["info"] and not done["info"].rolled_back
    assert Canon(tmp_path).read_node("through").body == "landed"


def test_position_without_probe_opens_no_ticket(tmp_path: Path):
    """The throttled path must not open the tickets ahead at all: holding one open is what makes its
    owner's dequeue fail on Windows, and doing it on every poll aimed that pressure at the front
    ticket. Position then comes from the directory listing alone."""
    c = _foreign_canon(tmp_path, "writer-host")
    ahead = c.lock.enqueue()
    mine = _foreign_canon(tmp_path, "other-host").lock.enqueue()
    assert ahead is not None and mine is not None

    def must_not_read(self, *a, **k):
        raise AssertionError(f"queue_position(probe=False) opened {self.name}")

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(Path, "read_text", must_not_read)
        assert c.lock.queue_position(mine, probe=False) == 1
        assert c.lock.queue_position(ahead, probe=False) == 0


def test_atomic_write_temporaries_are_not_mistaken_for_tickets(tmp_path: Path):
    """A ticket is written with _atomic_write, whose mkstemp temp lands in the SAME directory carrying
    the ticket's own `.json` suffix — and `.` sorts ahead of every arrival stamp. Counting one as a
    waiter parks the whole queue behind a file that is about to be renamed away, and reaping it (it
    parses as corrupt, hence 'stale') deletes another waiter's in-flight write out from under its
    os.replace, silently degrading that writer to the unfair path."""
    c = _foreign_canon(tmp_path, "writer-host")
    ticket = c.lock.enqueue()
    assert ticket is not None
    temp = c.lock.queue_dir / ".tmp-abcd1234.json"  # a half-written ticket, mid-_atomic_write
    temp.write_text("", encoding="utf-8")
    assert c.lock.queue_position(ticket) == 0, "an in-flight atomic-write temp took a place in the queue"
    assert temp.exists(), "queue_position reaped another waiter's in-flight atomic-write temp"
    c.lock.dequeue(ticket)


def test_uncontended_write_never_touches_the_ticket_queue(tmp_path: Path):
    """The fast path: nearly every write is uncontended (a wave funnels through the ONE server process),
    so it must take the lease directly and pay nothing at all for fairness."""
    c = Canon(tmp_path)
    info = c.write_nodes([Node(id="solo", label="Solo", body="alone")], message="solo write")
    assert not info.rolled_back
    assert not c.lock.queue_dir.exists(), "an uncontended write created the ticket queue"


def test_writer_fails_fast_when_lease_held_and_retry_budget_zero(tmp_path: Path):
    """With the retry budget zeroed, a writer that finds the lease held by a foreign live session fails
    immediately with the locked-vault error — confirming the bounded retry is what serializes a real
    wave (timeout=0 restores the pre-retry immediate-fail behavior)."""
    holder = _foreign_canon(tmp_path, "holder-host")
    assert holder.lock.acquire()
    try:
        writer = _foreign_canon(tmp_path, "writer-host")
        writer.lock_acquire_timeout = 0.0
        with pytest.raises(RuntimeError, match="locked by another live session"):
            writer.write_nodes([Node(id="x", label="X")], message="should fail fast")
    finally:
        holder.lock.release()
    # the failed write left nothing behind (atomic: no partial node persisted)
    assert not Canon(tmp_path).exists("x")
