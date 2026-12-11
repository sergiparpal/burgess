"""0.38.8: a stale lock's reclaim moves only the lock it judged, and puts back nothing whose writer has released.

Found on 2026-12-11 while studying a Windows CI failure of `test_a_widened_handoff_never_leaves_a_lease_behind` (a
slow runner, not this race). `LeaseLock._reclaim_stale` moved a stale lock aside with `_replace_lockfile`, which
retries a sharing violation for up to 5 s, and a retry renames whatever sits at the path by then:
1. A dead writer's lock is stale. Contenders C1 and C2 both judge it so.
2. C1's move fails with a sharing violation (a reader holds the file open, on Windows), and C1 retries 50 ms later.
3. Meanwhile C2 moves the stale lock aside, drops it, creates its own and enters the lease.
4. C1's retry moves C2's LIVE lock aside.
5. C2 finishes and releases. Its release finds nothing of its own at the path and returns.
6. C1 sees the lock it moved is live and puts it back. C2's record now sits at the path although C2 has released:
   every waiter fails with the locked-vault error until its TTL lapses, 120 s in production.

The retry only widened the window. A reclaim descheduled between its read and its single move can land that move
just after another contender's create, and it then moves a live lock just the same. A stress bench of five writers
and two crashing writers over a stale lock, in threads, left a lease behind in 10 of 200 rounds on 0.38.7 with no
fault injected at all.

Now:
- the reclaim makes ONE move; a failed move loses the acquire, and the next attempt reads and judges the lock again;
- it drops only the lock it judged (the same record, or the same old unparseable file), and puts any other back;
- a lock is put back by moving its file, never by writing its record, and on Windows never over a lock created
  meanwhile (a rename there refuses to overwrite);
- a release that does not find its record at the path drops it from the sideline it was moved to, so nothing
  puts it back after the release returns; found nowhere, it looks once more, since a record can be moving while
  its holder looks; and a lock file it cannot read for a moment is one more look, not an error;
- a heartbeat leaves a record younger than a twelfth of its TTL as it is: its rewrite would be a second copy, and a
  reclaim still in flight from before the lease changed hands could hold the first one aside.

Every test here fails on 0.38.7.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

from kg_engine import canon as canon_mod
from kg_engine.canon import LOCK_NAME, LeaseLock

STALE = {"pid": 999, "host": "dead-host", "acquired_at": 0.0, "ttl": 120, "heartbeat_at": 0.0}


def _stale_lock(p: Path) -> dict:
    rec = dict(STALE, heartbeat_at=time.time() - 500)            # a dead writer's lock, its TTL long lapsed
    p.write_text(json.dumps(rec), encoding="utf-8")
    return rec


def _left_behind(p: Path, released: "list[str]") -> "str | None":
    """The host of a released writer whose record is still at the lock path, if any."""
    try:
        rec = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    return rec.get("host") if rec.get("host") in released else None


def _aside(p: Path) -> "list[Path]":
    return sorted(p.parent.glob(f"{LOCK_NAME}.stale-*")) + sorted(p.parent.glob(f"{LOCK_NAME}.release-*"))


# ---- the race that was found -------------------------------------------------------------------------

def test_a_reclaim_whose_move_failed_never_moves_the_next_holders_lock(tmp_path: Path, monkeypatch):
    p = tmp_path / LOCK_NAME
    _stale_lock(p)
    c1 = LeaseLock(p, host="c1-host", pid=1001)
    c2 = LeaseLock(p, host="c2-host", pid=1002)
    c1_failed, c2_in, c1_moved, c1_done, c2_out = (threading.Event() for _ in range(5))
    real_replace = os.replace

    def replace(src, dst, *a, **k):
        if threading.current_thread().name == "c1" and Path(src) == p:
            if not c1_failed.is_set():
                c1_failed.set()
                raise PermissionError(13, "sharing violation")     # a reader holds the file (Windows)
            # Only a retry gets here (through 0.38.7): it lands once C2 holds the lease, and returns once
            # C2 has released, which makes the steps above happen in that order every time.
            c2_in.wait(5)
            real_replace(src, dst, *a, **k)
            c1_moved.set()
            c2_out.wait(5)
            return
        return real_replace(src, dst, *a, **k)

    monkeypatch.setattr(canon_mod.os, "replace", replace)
    results: dict = {}
    released: list[str] = []

    def first() -> None:
        try:
            results["c1"] = c1.acquire()
        finally:
            c1_done.set()

    def second() -> None:
        c1_failed.wait(5)
        results["c2"] = c2.acquire()                               # reclaims the stale lock and enters
        c2_in.set()
        deadline = time.monotonic() + 5
        while not (c1_moved.is_set() or c1_done.is_set()) and time.monotonic() < deadline:
            time.sleep(0.001)                                      # C1 moves our lock, or gives up
        c2.release()
        released.append(c2.host)
        c2_out.set()

    threads = [threading.Thread(target=first, name="c1"), threading.Thread(target=second, name="c2")]
    for t in threads:
        t.start()
    for t in threads:
        t.join(15)
    assert not any(t.is_alive() for t in threads)
    assert results == {"c1": False, "c2": True}
    assert _left_behind(p, released) is None, "C2's record is left at the path after its release (0.38.7)"
    assert LeaseLock(p, host="c3-host", pid=1003).acquire()       # the next writer gets in at once


def test_a_failed_move_loses_the_acquire_and_the_next_attempt_judges_again(tmp_path: Path, monkeypatch):
    p = tmp_path / LOCK_NAME
    _stale_lock(p)
    me = LeaseLock(p, host="me-host", pid=1001)
    moves: list[str] = []
    real_replace = os.replace

    def replace(src, dst, *a, **k):
        if Path(src) == p and ".stale-" in Path(dst).name:
            moves.append(Path(dst).name)
            if len(moves) == 1:
                raise PermissionError(13, "sharing violation")
        return real_replace(src, dst, *a, **k)

    monkeypatch.setattr(canon_mod.os, "replace", replace)
    assert me.acquire() is False                                   # 0.38.7 retried the move inside this call
    assert len(moves) == 1
    assert json.loads(p.read_text(encoding="utf-8"))["host"] == "dead-host"    # untouched
    assert me.acquire() is True                                    # the next attempt judges the lock again
    assert len(moves) == 2


# ---- a move that takes another lock ---------------------------------------------------------------------

def test_a_reclaim_puts_back_a_create_still_writing_its_record(tmp_path: Path, monkeypatch):
    # Between our read of the stale record and our move, another contender reclaimed it and created its own lock,
    # whose record O_EXCL has not let it write yet: our move takes an empty, young file. Through 0.38.7 the reclaim
    # read that as no record, dropped it and took the lease beside the writer that created it.
    p = tmp_path / LOCK_NAME
    judged = dict(STALE, heartbeat_at=time.time() - 500)
    p.write_text("", encoding="utf-8")                            # the other contender's create, in flight
    me = LeaseLock(p, host="me-host", pid=1001)
    monkeypatch.setattr(me, "_read", lambda: judged)              # what our read saw before the other's create
    assert me.acquire() is False
    assert p.exists() and p.read_text(encoding="utf-8") == ""     # put back, for its creator to write into
    assert not _aside(p)


def test_the_release_drops_its_record_from_a_reclaims_sideline(tmp_path: Path, monkeypatch):
    # The same steps without a retry: the reclaim's single move lands after the next holder's create (its read
    # came before), and the holder releases before the put-back. Its release finds its record aside and drops it,
    # so the put-back finds nothing to put back.
    p = tmp_path / LOCK_NAME
    holder = LeaseLock(p, host="holder-host", pid=1002)
    assert holder.acquire()
    me = LeaseLock(p, host="me-host", pid=1001)
    judged = dict(STALE, heartbeat_at=time.time() - 500)
    monkeypatch.setattr(me, "_read", lambda: judged)
    moved, out = threading.Event(), threading.Event()
    real_read_path = LeaseLock._read_path

    def read_path(q: Path, *, tolerant: bool = False):
        if threading.current_thread().name == "reclaim" and ".stale-" in q.name:
            moved.set()
            out.wait(5)                                            # the holder releases in between
        return real_read_path(q, tolerant=tolerant)

    monkeypatch.setattr(LeaseLock, "_read_path", staticmethod(read_path))
    results: dict = {}
    t = threading.Thread(target=lambda: results.update(me=me.acquire()), name="reclaim")
    t.start()
    assert moved.wait(5)
    holder.release()
    out.set()
    t.join(10)
    assert results == {"me": False}
    assert _left_behind(p, [holder.host]) is None, "the put-back left the released holder's record (0.38.7)"
    assert not _aside(p)
    assert LeaseLock(p, host="next-host", pid=1003).acquire()


def test_a_release_that_finds_its_record_nowhere_looks_once_more(tmp_path: Path, monkeypatch):
    # The holder's record can be moving while its holder looks for it. A reclaim had moved it aside and puts it back
    # after the holder's read of the path, before its look at the sidelines; a second reclaim moves it aside again
    # before the holder reads the path once more. Found nowhere, the release returned, and the second reclaim's
    # put-back then left the record at the path. It now looks once more, when the record has come to rest.
    p = tmp_path / LOCK_NAME
    holder = LeaseLock(p, host="holder-host", pid=1002)
    assert holder.acquire()
    first = p.with_name(f"{LOCK_NAME}.stale-1001-1")             # the first reclaim's sideline
    second = p.with_name(f"{LOCK_NAME}.stale-1003-1")            # the second's
    os.replace(p, first)                                           # the first reclaim's move
    real_read = LeaseLock._read
    reads: list[int] = []

    def read(self):
        if self is holder:
            reads.append(len(reads) + 1)
            if len(reads) == 2:
                os.replace(p, second)                              # the second reclaim's move
            elif len(reads) == 3:
                os.replace(second, p)                              # its put-back: not the lock it judged
        rec = real_read(self)
        if self is holder and len(reads) == 1:
            os.replace(first, p)                                   # the first reclaim's put-back
        return rec

    monkeypatch.setattr(LeaseLock, "_read", read)
    holder.release()
    for q in (first, second):
        if q.exists():
            os.replace(q, p)                                       # a put-back still to come lands now
    assert _left_behind(p, [holder.host]) is None, "a put-back after the release left its record behind"
    assert not _aside(p)


def test_a_heartbeat_on_a_lease_just_taken_writes_no_second_copy(tmp_path: Path):
    # write_nodes heartbeats as its batch starts, just after taking the lease, when a reclaim that judged the
    # previous, stale lock can still be in flight. Here it moves the holder's lock aside between the heartbeat's
    # read and its write. Through 0.38.7 the heartbeat then wrote a second copy of the record at the path: the
    # release dropped that copy, and the reclaim's put-back brought back the first one after the release.
    p = tmp_path / LOCK_NAME
    holder = LeaseLock(p, host="holder-host", pid=1002)
    assert holder.acquire()
    aside = p.with_name(f"{LOCK_NAME}.stale-1001-1")             # the reclaim's sideline
    real_read = holder._read

    def read():
        rec = real_read()
        os.replace(p, aside)                                       # the reclaim's move, after the heartbeat's read
        return rec

    holder._read = read
    holder.heartbeat()
    del holder._read
    holder.release()
    if aside.exists():
        os.rename(aside, p)                                        # its put-back: not the lock it judged
    assert _left_behind(p, [holder.host]) is None, "the heartbeat's second copy outlived the release (0.38.7)"
    assert not _aside(p)


def test_a_heartbeat_leaves_a_young_record_and_refreshes_an_older_one(tmp_path: Path):
    p = tmp_path / LOCK_NAME
    lock = LeaseLock(p, ttl=120, host="holder-host", pid=1002)
    assert lock.acquire(now=1000.0)
    lock.heartbeat(now=1005.0)                                     # 5 s of a 120 s TTL: left as it is
    assert json.loads(p.read_text(encoding="utf-8"))["heartbeat_at"] == 1000.0
    lock.heartbeat(now=1011.0)                                     # past a twelfth of the TTL: refreshed
    assert json.loads(p.read_text(encoding="utf-8"))["heartbeat_at"] == 1011.0


def test_a_release_that_cannot_read_its_lock_for_a_moment_still_releases(tmp_path: Path, monkeypatch):
    # On Windows a read of the lock file fails for a moment while another handle renames or deletes it. Through
    # 0.38.7 that PermissionError escaped release(), before any move: the record stayed at the path for its TTL,
    # and the writer's `finally` turned a write that had landed into an error. Seen on Windows 4 times in 200 rounds
    # of the stress bench.
    p = tmp_path / LOCK_NAME
    holder = LeaseLock(p, host="holder-host", pid=1002)
    assert holder.acquire()
    real_read = LeaseLock._read
    failed: list[int] = []

    def read(self):
        if self is holder and not failed:
            failed.append(1)
            raise PermissionError(13, "Permission denied")        # another handle mid-rename (Windows)
        return real_read(self)

    monkeypatch.setattr(LeaseLock, "_read", read)
    try:
        holder.release()
    except OSError as e:
        raise AssertionError(f"release() raised {e!r} and left its record at the path (0.38.7)") from e
    assert failed
    assert not p.exists() and not _aside(p)


# ---- the put-back ------------------------------------------------------------------------------------

def _no_way_back(p: Path, monkeypatch) -> None:
    """Every move of a sideline back to the lock path fails, with either call (os.rename since 0.38.8)."""
    for name in ("rename", "replace"):
        real = getattr(os, name)

        def op(src, dst, *a, _real=real, **k):
            if Path(dst) == p and ".stale-" in Path(src).name:
                raise OSError(5, "input/output error")
            return _real(src, dst, *a, **k)

        monkeypatch.setattr(canon_mod.os, name, op)


def test_a_put_back_that_fails_leaves_the_record_aside_for_its_owners_release(tmp_path: Path, monkeypatch):
    # Through 0.38.7 a failed put-back wrote the moved record's content to the path. Written after its owner had
    # released, that record was a lease left behind; so the record now stays in one place, the sideline, where its
    # owner's release finds it.
    p = tmp_path / LOCK_NAME
    owner = LeaseLock(p, host="owner-host", pid=1002)
    assert owner.acquire()
    me = LeaseLock(p, host="me-host", pid=1001)
    monkeypatch.setattr(me, "_read", lambda: dict(STALE, heartbeat_at=time.time() - 500))
    monkeypatch.setattr(canon_mod, "LOCK_REPLACE_RETRY_TIMEOUT", 0.2)
    _no_way_back(p, monkeypatch)
    assert me.acquire() is False
    assert not p.exists(), "the record was written back to the path (0.38.7)"
    [aside] = _aside(p)
    assert json.loads(aside.read_text(encoding="utf-8"))["host"] == "owner-host"
    owner.release()                                                # finds its record aside and drops it
    assert not p.exists() and not _aside(p)


def test_a_put_back_never_overwrites_a_lock_created_meanwhile(tmp_path: Path, monkeypatch):
    # Our move took a live lock, and before we put it back a third writer found the path free and created its own.
    # Overwriting it would leave that writer inside the lease with no lock, so the moved one waits aside instead.
    p = tmp_path / LOCK_NAME
    owner = LeaseLock(p, host="owner-host", pid=1002)
    assert owner.acquire()
    me = LeaseLock(p, host="me-host", pid=1001)
    third = LeaseLock(p, host="third-host", pid=1003)
    monkeypatch.setattr(me, "_read", lambda: dict(STALE, heartbeat_at=time.time() - 500))
    real_read_path = LeaseLock._read_path

    def read_path(q: Path, *, tolerant: bool = False):
        rec = real_read_path(q, tolerant=tolerant)
        if ".stale-" in q.name and not p.exists() and threading.current_thread().name == "MainThread":
            assert third.acquire()                                 # the path is free: the third writer enters
        return rec

    monkeypatch.setattr(LeaseLock, "_read_path", staticmethod(read_path))
    if os.name != "nt":
        # A POSIX rename replaces its target; Windows refuses with FileExistsError, which the put-back relies on
        # there. Play Windows, where the put-back waits out sharing violations and a create can land meanwhile.
        real_rename = os.rename

        def rename(src, dst, *a, **k):
            if Path(dst) == p and p.exists():
                raise FileExistsError(17, "file exists", str(dst))
            return real_rename(src, dst, *a, **k)

        monkeypatch.setattr(canon_mod.os, "rename", rename)
    assert me.acquire() is False
    assert json.loads(p.read_text(encoding="utf-8"))["host"] == "third-host"     # 0.38.7 overwrote it
    [aside] = _aside(p)
    assert json.loads(aside.read_text(encoding="utf-8"))["host"] == "owner-host"
    owner.release()                                                # drops its record from the sideline
    assert not _aside(p) and json.loads(p.read_text(encoding="utf-8"))["host"] == "third-host"
    third.release()
    assert not p.exists()


def test_a_release_never_deletes_a_foreign_record_it_could_not_put_back(tmp_path: Path, monkeypatch):
    # Our lease lapsed and a successor holds the path (F15): our release moved the successor's lock aside and could
    # not put it back. Through 0.38.7 it deleted it, leaving a live writer with no lock; now it stays aside, where
    # its writer's release drops it.
    p = tmp_path / LOCK_NAME
    successor = LeaseLock(p, host="successor-host", pid=1002)
    assert successor.acquire()
    me = LeaseLock(p, host="me-host", pid=1001)
    monkeypatch.setattr(me, "_read", lambda: dict(STALE, pid=me.pid, host=me.host))   # we believed we held it
    monkeypatch.setattr(canon_mod, "LOCK_REPLACE_RETRY_TIMEOUT", 0.2)
    for name in ("rename", "replace"):
        real = getattr(os, name)

        def op(src, dst, *a, _real=real, **k):
            if Path(dst) == p and ".release-" in Path(src).name:
                raise OSError(5, "input/output error")
            return _real(src, dst, *a, **k)

        monkeypatch.setattr(canon_mod.os, name, op)
    me.release()
    kept = [json.loads(q.read_text(encoding="utf-8"))["host"] for q in _aside(p)]
    assert kept == ["successor-host"], f"the successor's lock was deleted: {kept}"
    successor.release()
    assert not p.exists() and not _aside(p)
