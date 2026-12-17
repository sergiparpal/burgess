"""dirlock — a directory lock, taken by renaming into place a dir that already holds its owner's record,
with heartbeat liveness, steal-with-re-validation, and token-checked release. A stdlib-only LEAF (the
same constraint as ``atomicio``: bootstrap imports this with a bare system Python, before any venv
dependency exists).

Extracted from ``bootstrap.py`` in review-r5: it was a second, ~250-line lock implementation
living inside the installer, parallel-by-design to ``canon.LeaseLock`` (the lease-FILE twin that
guards canon writes) and kept correct only by keep-in-sync comments. The two protocols remain
deliberately separate — the dir lock here works with zero dependencies and guards a whole
venv build; the CAS lease file there guards brief canon writes under a TTL — but the dir side
now has ONE home with its own unit-test surface instead of being re-derived inside bootstrap.

The parallel-by-design pairs with ``canon.LeaseLock``, stated once here:
  - create discipline: a holder's record lands only in its own lock. The lease writes it through the
    descriptor its O_EXCL create returned. A dir cannot be made and opened in one call, so the dir here
    is made aside with its ``info`` and heartbeat inside and renamed into place (``try_acquire``, since
    0.38.10). Through 0.38.9 it was made at the path and its ``info`` written there by path, and a steal's
    move landing in between took the new dir aside before it had an owner (2026-12-11, DECISIONS.md);
  - steal discipline: sideline atomically (``os.replace``) in ONE move, never retried, RE-VALIDATE
    the exact dir moved aside, restore it when the holder proves live (``LeaseLock._reclaim_stale``;
    one move there since 0.38.8, here since 0.38.9). A restore is an ``os.rename``, never a copy, so on
    Windows it never takes a path another racer holds, and one that does not land leaves the dir aside,
    never deleted. Where the two still differ: the lease drops only the record it judged, compared
    whole, while the steal here drops a moved dir only when that dir is stale itself (a dead pid, an
    aged heartbeat, no ``info`` file since 0.38.10, an ``info`` that does not parse past its grace);
  - release ownership re-check via a nonce token, so a falsely-stolen holder never deletes the
    thief's fresh lock on its way out (F15). A release that does not find its own lock at the path
    takes it from the sideline a steal moved it to, and looks once more before it concludes none is
    left (``LeaseLock.release`` since 0.38.8, ``release`` here since 0.38.9; 2026-12-11, DECISIONS.md);
  - pid-probe semantics: cross-host or host-less records assume-alive; same-host records are probed
    on BOTH platforms — ``os.kill(pid, 0)`` on POSIX, ``OpenProcess`` (``_win_pid_alive``) on Windows,
    since ``os.kill(pid, 0)`` there is CTRL_C_EVENT, not an existence check (FALLO 2).

Every function takes the LOCK DIR path itself; the caller owns where that lives (bootstrap keys
it beside the venv, so a half-built venv can never shadow its own lock).
"""
from __future__ import annotations

import itertools
import os
import shutil
import socket
import time
import uuid
from pathlib import Path

# The owner token this process wrote into each lock it currently holds, keyed by the lock dir
# path. release() only rmtrees a lock whose ``info`` still carries OUR token — so a holder that
# was falsely stolen (suspend/resume past the staleness window) never deletes the thief's fresh
# lock (mirrors canon.LeaseLock.release's ownership re-check, F15). Cleared on release; a token
# surviving here for a lock we no longer own simply never matches the info.
_OWNED_TOKENS: dict[str, str] = {}
_HOST = socket.gethostname()

# Grace window protecting the brief just-mkdir'd, info-less window of a healthy acquirer: between
# ``lock.mkdir()`` and the ``info`` write in ``try_acquire`` (through 0.38.9) the dir has no ``info`` record, so
# ``parse_info`` -> {} -> ``pid_probe`` reads pid=0 -> "dead" -> stealable, and a racer would steal a
# perfectly-healthy lock a peer just claimed (two concurrent venv builds). An info-less lock younger
# than this is treated as a mid-acquire holder (NOT stealable); only past the grace is it a genuine
# crash-orphan that never got its info written and may be reclaimed (review: info-less-window steal).
# Since 0.38.10 this version's dirs reach the path with their ``info`` inside (``try_acquire``), so the
# window is an older version's: two plugin versions provisioning one venv during an update, or the
# crash leftover of one. And a steal no longer puts back a dir it moved that has no ``info`` file
# (``is_stealable_sidelined``): through 0.38.9 the grace protected such a dir, put back by a steal that
# had moved it before its ``info`` landed, after its creator had given up, and every waiter waited it out.
_INFO_GRACE_SECS = 5.0

# Bounded retry for the Windows sharing-violation case on the directory renames that must land: the
# release's move of its own dir, a put-back of a dir moved by mistake, and a release taking its dir from
# a sideline. They move a lock dir while every waiting provisioner is polling it — `try_acquire` ->
# `is_stealable` -> `parse_info` OPENS `lock/info` on each poll, and Python's open() does not grant
# FILE_SHARE_DELETE, so on Windows renaming a directory whose files are held open raises
# PermissionError (WinError 5 on Python 3.14, measured 2026-12-11). The reader closes within
# microseconds; retrying is what turns that into a non-event. An acquire's rename of the dir it made
# aside into place is retried too (0.38.10): nobody polls that dir, but a scanner may hold the files
# just written, and its source is the acquire's own dir, so a retry never moves another's. The steal's
# own move is NOT retried (0.38.9, `_steal`): a retry renames whatever sits at the path by then, not the
# dir judged stale. A put-back renames with ``os.rename`` (0.38.9, `_put_back`), and so does the acquire,
# whose refusal of a path that holds a dir is FileExistsError on Windows, never retried, where
# ``os.replace`` raises PermissionError there too.
#
# The budget is deliberately SHORTER than the 5s used by atomicio._replace_with_retry and
# canon._replace_lockfile, because the cost of giving up differs: there, a lost rename fails a WRITE
# (canon.write_nodes rolls back a whole build wave), so the deadline is sized to outlast an AV hold.
# Here, giving up leaks a lock that the next acquirer's pid_probe reclaims in milliseconds — so the
# budget is sized to outlast a normal reader window without stalling process exit, since `release`
# runs from bootstrap's `finally` as the session ends.
_REPLACE_TIMEOUT = 2.0     # seconds — deadline, not an attempt count
_REPLACE_BACKOFF = 0.02    # initial sleep; doubles per attempt
_REPLACE_BACKOFF_MAX = 0.2

# How long a release that found its dir nowhere waits before it looks once more (0.38.9, release). A dir
# can be moving while its holder looks: put back at the path by one steal between the holder's read of
# the path and its listing of the sidelines, and moved aside again by another before its second read of
# the path. A move and its put-back take microseconds, so a look this much later finds the dir at rest.
# canon.LOCK_RELEASE_RELOOK is its twin (0.38.8).
_RELEASE_RELOOK = 0.01

# Numbers the names this process gives to the dirs it makes or moves aside (0.38.14, `_aside_path`).
_ASIDE_COUNT = itertools.count()


def _new_token() -> str:
    return uuid.uuid4().hex


def _aside_path(lock: Path, kind: str) -> Path:
    """A path beside the lock for a dir made or moved aside: ``<lock>.<kind>-<pid>-<ns>-<n>``, a name no other
    dir has. A move onto a dir that holds files fails: with ENOTEMPTY on POSIX, and on Windows with
    PermissionError, which ``_replace_with_retry`` takes for a sharing violation and waits out.

    The pid tells apart the dirs of two processes alive at once; the time, those of two that had one pid one
    after the other, since a crash leaves its dirs behind; and the count, those of one process (0.38.14).
    Through 0.38.13 the time did that last part too, and the clock moves in steps, of up to 15.6 ms on Windows
    before Python 3.13. A release that had left a successor's dir aside (``_put_back``) and found its own
    within the same step gave both moves one name: the second failed, and the release returned with its own
    dir where a steal had it, or back at the path (2026-12-17, DECISIONS.md)."""
    return lock.parent / f"{lock.name}.{kind}-{os.getpid()}-{time.time_ns()}-{next(_ASIDE_COUNT)}"


def _replace_with_retry(src: Path, dst: Path, move=None) -> None:
    """``os.replace(src, dst)`` retrying ONLY the Windows sharing violation; ``move`` replaces
    ``os.replace`` (``_put_back`` and ``try_acquire`` pass ``os.rename``).

    PermissionError alone is retried. Every other OSError propagates immediately and unchanged, so
    the callers' existing ``except OSError`` arms keep their current meaning and timing: a
    FileNotFoundError in ``_steal`` is a genuinely lost race (another racer already moved the dir)
    and must back off NOW rather than sleep out a budget waiting for a dir that is gone. A no-op on
    POSIX, where renaming a directory with open files inside succeeds.

    A persistent violation still raises after the deadline — the callers degrade from there exactly
    as they did before this retry existed (a leaked lock stays reclaimable via the pid probe and the
    staleness window; it is never a wedge)."""
    move = move or os.replace
    deadline = time.monotonic() + _REPLACE_TIMEOUT
    backoff = _REPLACE_BACKOFF
    while True:
        try:
            move(src, dst)
            return
        except PermissionError:
            now = time.monotonic()
            if now >= deadline:
                raise
            time.sleep(min(backoff, _REPLACE_BACKOFF_MAX, deadline - now))
            backoff *= 2


def _info_record(token: str) -> str:
    # host+pid drive the liveness probe; the nonce token proves ownership across a stolen lock.
    return f"pid={os.getpid()} host={_HOST} token={token} t={time.time():.0f}\n"


def heartbeat_file(lock: Path) -> Path:
    return lock / "heartbeat"


def parse_info(lock: Path) -> dict[str, str]:
    """Parse the ``info`` record inside lock dir ``lock`` into a {key: value} map.

    Works on the live lock OR a sidelined copy, so the steal/release re-checks re-read the
    exact dir they moved aside. Missing/unreadable -> {}.
    """
    try:
        text = (lock / "info").read_text("utf-8")
    except OSError:
        return {}
    rec: dict[str, str] = {}
    for tok in text.split():
        key, sep, val = tok.partition("=")
        if sep:
            rec[key] = val
    return rec


def _win_pid_alive(pid: int) -> bool:
    """Windows liveness probe via ``OpenProcess`` + ``GetExitCodeProcess`` (ctypes — stdlib, so this
    stays importable with a bare system Python before any venv dep). Mirrors the POSIX ``os.kill(pid,
    0)`` semantics used below: a running pid → True, a pid that no longer exists → False, a pid we
    lack the rights to open (another user) → True (exists, assume alive).

    This is the FALLO 2 fix: on Windows ``os.kill(pid, 0)`` is CTRL_C_EVENT (it would interrupt the
    target), so the probe used to be skipped there and a crashed provisioner's lock could only be
    reclaimed once its heartbeat aged past ``STALE_LOCK_SECS`` (30 min). OpenProcess gives a real,
    cheap existence check, so a dead holder is reclaimed in milliseconds on Windows too. Any ctypes /
    loader hiccup returns True (fail SAFE: never steal a lock we cannot PROVE is dead). Its POSIX twin
    in ``canon._pid_probe`` carries the identical helper (the two locks are parallel-by-design)."""
    try:
        import ctypes
        from ctypes import wintypes

        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        ERROR_INVALID_PARAMETER = 87
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            # No handle. ONLY ERROR_INVALID_PARAMETER (87) definitively means "no such process" → dead.
            # Every other failure fails SAFE to alive: ERROR_ACCESS_DENIED (5) is a live process owned by
            # another account (POSIX EPERM), and a transient error (e.g. ERROR_NOT_ENOUGH_MEMORY) against a
            # genuinely-live provisioner PID must NOT be read as dead and let its lock be stolen — the
            # module's "never over-steal a lock we cannot PROVE is dead" invariant (review-low).
            return ctypes.get_last_error() != ERROR_INVALID_PARAMETER
        try:
            code = wintypes.DWORD()
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                # A still-running process reports STILL_ACTIVE; anything else is a real exit code, so
                # the handle refers to an already-terminated (not-yet-freed) process → dead.
                return code.value == STILL_ACTIVE
            return True  # couldn't read the exit code → assume alive (never over-steal)
        finally:
            kernel32.CloseHandle(handle)
    except Exception:  # noqa: BLE001 — a ctypes/loader failure must never over-steal a live lock
        return True


def pid_probe(rec: dict[str, str]) -> bool:
    """True if the lock's recorded holder is (possibly) alive. Mirrors canon._pid_probe: a pid on
    another host (or no host recorded) is treated as alive; on the same host the pid is probed —
    ``os.kill(pid, 0)`` on POSIX, ``_win_pid_alive`` (OpenProcess) on Windows (FALLO 2: the probe is
    no longer skipped on Windows, so a crashed holder is reclaimed in ms rather than after the 30-min
    stale window)."""
    try:
        pid = int(rec.get("pid", "0"))
    except ValueError:
        pid = 0
    if not pid:
        return False
    host = rec.get("host", "")
    if host and host != _HOST:
        return True
    if not host:
        return True  # an old info record without a host can't be probed — assume alive
    if os.name == "nt":
        return _win_pid_alive(pid)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # exists but owned by another user
    except OSError:
        return False


def lock_age(lock: Path) -> float:
    """Seconds since the holder last proved it is alive.

    Liveness is judged by the heartbeat file (refreshed by the holder's work loop, see
    ``heartbeat``), NOT by the lock-dir mtime: a long job (a cold igraph/leidenalg source
    build) can outlast the staleness window without ever touching the dir, and stealing a
    *live* holder's lock lets two jobs clobber the same target. Fall back to the dir
    mtime when no heartbeat has landed (an older version's dir right after its mkdir: since
    0.38.10 a dir reaches the path with its heartbeat; or a holder whose heartbeat writes fail).
    """
    hb = heartbeat_file(lock)
    try:
        return time.time() - hb.stat().st_mtime
    except OSError:
        try:
            return time.time() - lock.stat().st_mtime
        except OSError:
            return 0.0


def is_stealable(lock: Path, stale_secs: float) -> bool:
    """Whether the existing lock may be reclaimed: either its liveness signal has aged past
    ``stale_secs``, OR a cheap PID-liveness probe shows the recorded holder is dead on this
    host (mirrors canon.LeaseLock._rec_stale: TTL OR a failed os.kill probe). The probe makes
    a crashed holder reclaimable in milliseconds instead of the full staleness window.

    A lock whose heartbeat AND dir mtime are both unreadable reads as age 0 — NOT stealable:
    at the live path that is a dir gone since the caller saw it, or the brief just-mkdir'd
    window of an older version's acquirer (contrast ``is_stealable_sidelined``)."""
    if lock_age(lock) > stale_secs:
        return True
    rec = parse_info(lock)
    if not rec:
        # No info record yet: either a healthy acquirer mid-``try_acquire`` (between ``lock.mkdir()`` and
        # the info write: an older version's, since 0.38.10's dirs reach the path with their info) or a
        # crash-orphan that never wrote one. Protect the acquire window — only an
        # info-less lock older than the grace is stealable, so a racer can't steal a lock a peer just
        # claimed (review: info-less-window steal). Past the grace it is a genuine orphan, reclaim it.
        return lock_age(lock) > _INFO_GRACE_SECS
    return not pid_probe(rec)


def is_stealable_sidelined(lock: Path, stale_secs: float) -> bool:
    """Staleness re-check against a SPECIFIC (already sidelined) lock dir, by its own
    heartbeat/dir mtime and PID probe — so the reclaim path re-validates the exact dir it
    moved aside rather than whatever now sits at the live path. Unlike ``is_stealable``, a
    dir that VANISHED under us reads as stealable — there is nothing live left to protect — and
    so does one without an ``info`` file (0.38.10): no holder of this version has such a dir."""
    hb = heartbeat_file(lock)
    try:
        age = time.time() - hb.stat().st_mtime
    except OSError:
        try:
            age = time.time() - lock.stat().st_mtime
        except OSError:
            return True  # vanished under us — nothing live to protect
    if age > stale_secs:
        return True
    rec = parse_info(lock)
    if not rec:
        try:
            (lock / "info").stat()
        except FileNotFoundError:
            # No info file (0.38.10). This version's dirs reach the path with their ``info`` inside
            # (``try_acquire``), so a dir moved from the path without one holds nobody of this version: it
            # is being removed, or it is an older version's acquire whose ``info`` has not landed. That
            # acquire's write by path fails once its dir is gone, and it polls again; put back, its dir
            # stayed with no owner once it had given up (the orphan of 0.38.9). On Windows a rename moves
            # the object it opened, so a steal's move that opened the stale dir before another steal moved
            # it aside and emptied it lands the emptied dir here; put back, it too was a dir nobody held,
            # which every waiter waited out for ``_INFO_GRACE_SECS`` (2026-12-11, DECISIONS.md).
            return True
        except OSError:
            pass
        # An info file that does not parse: an older version's write in flight (``write_text`` creates
        # the file, then fills it), or a read that failed. The same grace as is_stealable: the dir keeps
        # its fresh mtime through os.replace, so a young one is a mid-acquire holder to RESTORE, not a
        # stale orphan to reclaim (review: info-less-window steal).
        return age > _INFO_GRACE_SECS
    return not pid_probe(rec)


def heartbeat(lock: Path) -> None:
    """Stamp the lock as alive. Called periodically by the holder's work loop so a slow but
    healthy job is never mistaken for an abandoned lock and stolen.

    If the heartbeat write fails (read-only fs, ENOSPC, AV/permission hiccup), touch the
    lock dir as a backstop so ``lock_age``'s fallback path still advances for a live holder
    instead of freezing at the mkdir-time mtime and getting the live job stolen (review-low).
    """
    hb = heartbeat_file(lock)
    try:
        if hb.exists():
            os.utime(hb, None)
        else:
            hb.write_text(f"pid={os.getpid()} t={time.time():.0f}\n", "utf-8")
    except OSError:
        try:
            os.utime(lock, None)
        except OSError:
            pass


def _reap_stale_orphans(lock: Path, stale_secs: float) -> None:
    """Sweep crash-orphaned ``<lock>.stale-*`` / ``<lock>.release-*`` sideline dirs, and
    ``<lock>.acquire-*`` dirs an acquire made aside and never renamed into place (0.38.10).

    Reap only STALE orphans (mtime older than ``stale_secs``). A FRESH sideline may be the
    IN-FLIGHT dir of a CONCURRENT stealer/releaser (names are unique, ``_aside_path``, so a
    fresh one isn't ours and isn't a crash orphan yet). rmtree-ing it out from under that
    racer would make its own re-validation see the dir "vanished" and STEAL a lock it meant
    to RESTORE — destroying a live holder. Gating on age spares the live racer while still
    reaping genuine crash orphans (the unique names already prevent ENOTEMPTY collisions).
    """
    now = time.time()
    for pattern in (f"{lock.name}.stale-*", f"{lock.name}.release-*", f"{lock.name}.acquire-*"):
        for orphan in lock.parent.glob(pattern):
            try:
                if (now - orphan.stat().st_mtime) <= stale_secs:
                    continue  # too fresh — may be a concurrent racer's in-flight sideline
            except OSError:
                continue  # vanished/unreadable under us — nothing to reap
            shutil.rmtree(orphan, ignore_errors=True)


def _steal(lock: Path, stale_secs: float) -> bool:
    """Atomically reclaim a presumed-stale lock; True iff the caller may put its own dir in place.

    Renaming a directory is atomic, so exactly one racer moves the stale lock aside (the
    loser finds it already gone and backs off) — rmtree+mkdir alone is not atomic together.
    The sideline name is collision-proof (``_aside_path``): a crash between os.replace() and
    rmtree() orphans a non-empty sideline, and a reused name would hit ENOTEMPTY on
    os.replace (masked as a lost race) and never reclaim; ``_reap_stale_orphans`` sweeps the
    genuinely-old ones first. After the move, RE-VALIDATE the exact dir we moved: if the
    holder refreshed its heartbeat between our staleness read and the move, we just
    sidelined a LIVE lock — put it back and lose the race rather than destroy a live job
    (closes the reclaim TOCTOU, mirroring LeaseLock._reclaim_stale).
    """
    _reap_stale_orphans(lock, stale_secs)
    sidelined = _aside_path(lock, "stale")
    try:
        # ONE move, never retried (0.38.9). A rename moves whatever sits at the path when it lands, not
        # the dir judged stale. Through 0.38.8 a sharing violation (Windows: a peer reading `lock/info` as
        # it judges the same dir) was retried for up to `_REPLACE_TIMEOUT`, and the retry could move a dir
        # another provisioner had created meanwhile: a live holder's, put back after that holder's release
        # had found nothing and returned, or one whose `info` had not landed yet. A failed move now loses
        # this attempt, and the caller's next poll judges the lock again, so every move follows its own
        # judgment.
        os.replace(lock, sidelined)
    except OSError:
        return False  # lost the steal race, or a sharing violation: the caller re-loops and judges again
    if not is_stealable_sidelined(sidelined, stale_secs):
        # We moved a LIVE dir aside: a holder that refreshed between our judgment and our move, or one
        # that stole the same stale dir and created its own in that gap. Put it back and lose the race.
        _put_back(sidelined, lock)
        return False
    shutil.rmtree(sidelined, ignore_errors=True)
    return True


def _put_back(sidelined: Path, lock: Path) -> bool:
    """Return a lock dir we moved aside to the path. True when it is back.

    ``os.rename``, never ``os.replace`` (0.38.9). Neither replaces a directory on Windows, but
    ``os.replace`` refuses a path that holds one with PermissionError (WinError 5), the error of a sharing
    violation, so the retry waited out its whole budget against a dir a third racer had put there. A
    release putting back a foreign dir it had moved could wait that way against its own dir, returned to
    the path meanwhile by a steal that had moved it, and return with it there (traced 2026-12-11).
    ``os.rename`` refuses with FileExistsError (WinError 183), and the put-back gives up at once; on
    POSIX both are rename(2), which replaces an empty dir and refuses a full one with ENOTEMPTY at once.
    An empty dir at the path is an older version's acquire not yet holding its ``info``, whose ``info``
    then lands in the dir put back: through 0.38.9 this version's too (0.38.10, ``try_acquire``).

    Retried for a sharing violation only: a peer's handle on a file inside the dir we just moved aside
    (it follows the file, not the path) can block putting a LIVE holder's lock back.

    A put-back that does not land leaves the dir where it is, never removed: it was JUST re-validated
    as a LIVE holder's, and rmtree would destroy that holder's lock mid-job (review-low). Its holder's
    release takes it from there (``_drop_own_sidelined``, 0.38.9); ``_reap_stale_orphans`` collects
    it only once it ages past ``stale_secs``. A put-back that finds nothing (FileNotFoundError) is a
    release that already took it: its holder has released, and the path is not ours to fill."""
    try:
        _replace_with_retry(sidelined, lock, os.rename)
        return True
    except OSError:
        return False


def try_acquire(lock: Path, stale_secs: float) -> bool:
    """One non-blocking acquire attempt: put this process's lock dir at the path, stealing the dir
    there first when it is stealable.

    On success the lock carries this process's ``info`` record (pid/host/nonce token) and a
    seeded heartbeat, and ``release`` becomes able to prove ownership. On any contention or
    hiccup, False — the caller re-loops/waits.

    The dir is made aside, as ``<lock>.acquire-*`` (``_aside_path``), with its ``info`` and heartbeat inside,
    and renamed to the path (0.38.10). The rename is the acquire. It never lands on a dir that holds
    files (Windows never renames onto a dir, POSIX only onto an empty one), so a dir at the path names
    its holder from the moment it is there, and nothing an acquire writes reaches another provisioner's
    dir. Through 0.38.9 the dir was made at the path with ``lock.mkdir()`` and its ``info`` written
    there by path a moment later. A steal that had judged the old dir stale moves whatever sits at the
    path when its single move lands, and one landing in that moment took the new dir aside before it
    had an owner:
      - the ``info`` write then failed, and ``shutil.rmtree(lock)`` removed whatever sat at the path by
        then, a third provisioner's lock included, which that provisioner went on holding without;
      - or the write landed in a dir a third provisioner had made meanwhile, or that a put-back had
        returned to the path (on POSIX rename(2) replaces an empty dir), and two held the lock;
      - and the steal put the moved dir back without an owner, which every waiter waited out for
        ``_INFO_GRACE_SECS`` (2026-12-11, DECISIONS.md).
    A steal now drops a moved dir that has no ``info`` file instead of putting it back
    (``is_stealable_sidelined``). On Windows the staged acquire alone gave such dirs more time to come
    back: a steal's move that had opened the stale dir before another steal emptied it carried the empty
    dir to its sideline and put it back, while the other steal was still making its own dir aside.

    A staged dir that does not go in is removed. One a crash leaves aside blocks nobody, and the next
    steal sweeps it once it is older than ``stale_secs`` (``_reap_stale_orphans``), as it does the
    steals' and releases' sidelines.
    """
    try:
        lock.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return False  # unwritable/read-only FS: degrade to a clean "not ready" (caller re-loops/exits),
                      # never a raw PermissionError traceback out of provisioning (review-low).
    if os.path.lexists(lock):
        if not is_stealable(lock, stale_secs):
            return False
        if not _steal(lock, stale_secs):
            return False
    token = _new_token()
    staged = _aside_path(lock, "acquire")
    try:
        staged.mkdir()
        (staged / "info").write_text(_info_record(token), "utf-8")
    except OSError:
        # The dir or its info could not be made (read-only/permission-denied FS, ENOSPC, a transient
        # AV/permission hold): a clean "not ready", as for the parent.mkdir guard above (review-low).
        # Only our own staged dir is removed; nothing at the path is ours to touch.
        shutil.rmtree(staged, ignore_errors=True)
        return False
    heartbeat(staged)  # seed liveness, so a lock is never stale the moment it is in place
    try:
        # Retried for a sharing violation only (Windows: a scanner holding the info just written). The
        # source is our own dir, so a retry never moves another provisioner's; a path another dir holds
        # refuses at once (FileExistsError on Windows, ENOTEMPTY on POSIX), and the caller polls again.
        _replace_with_retry(staged, lock, os.rename)
    except OSError:
        shutil.rmtree(staged, ignore_errors=True)
        return False
    _OWNED_TOKENS[str(lock)] = token
    return True


def release(lock: Path) -> None:
    """Release the lock — but ONLY if it is still the one THIS process acquired.

    Mirror canon.LeaseLock.release's ownership re-check (F15): a holder that was falsely
    stolen (laptop suspend/resume spanning the staleness window froze its heartbeat) must not
    rmtree the thief's brand-new lock on its way out. We rename the lock aside (only one
    mover wins), confirm the MOVED ``info`` still carries our token, and only then remove
    it; otherwise we put it back untouched.

    A dir of ours that is not at the path may sit in a sideline (0.38.9): a steal that moved our LIVE
    dir aside puts it back once it sees the dir is live, and a release that found nothing at the path
    used to return before that put-back, which then left our dir at the path after we had released.
    So a release that does not find its dir at the path takes it from the sideline it sits in
    (``_drop_own_sidelined``); if it went back to the path meanwhile, it is released from there. Found
    nowhere, the release looks once more ``_RELEASE_RELOOK`` later, since a dir can be moving while we
    look. Every look that finds it moving takes another provisioner's move, so the looks end;
    ``_REPLACE_TIMEOUT`` bounds them, and past it the pid probe is the backstop, as for a release whose
    rename never lands.
    """
    token = _OWNED_TOKENS.pop(str(lock), None)
    if token is None:
        return  # we never recorded ownership of this lock — leave it alone
    deadline = time.monotonic() + _REPLACE_TIMEOUT
    looked_again = False
    while True:
        if parse_info(lock).get("token") == token:
            if _release_at_path(lock, token):
                return
            # our dir left the path while we released it: look for it again
        else:
            dropped = _drop_own_sidelined(lock, token)
            if dropped:
                return
            if dropped is None and parse_info(lock).get("token") != token:
                # In no sideline, and not at the path on either read. It may still be moving between
                # them, so look once more when it has come to rest; found nowhere again, none is left
                # (removed by a steal that judged it stale, or never there).
                if looked_again:
                    return
                looked_again = True
                time.sleep(_RELEASE_RELOOK)
            # it left its sideline before we could take it, or it is back at the path: look again
        if time.monotonic() >= deadline:
            return


def _release_at_path(lock: Path, token: str) -> bool:
    """Move our dir at the path aside and remove it (F15's rename-then-verify). False when our dir left
    the path before our move landed, so release() looks for it again; True otherwise, including a move
    that failed past its retry budget (the pid probe reclaims the dir once this process exits).

    On Windows a steal's rename that opened our dir before our move landed still lands after it, since
    ``MoveFileExW`` renames the object it opened: landing during our removal, it takes the dir on to the
    steal's sideline, and the steal puts it back at the path. Nothing we check before the removal can see
    that, and ``shutil.rmtree`` ignores the entries that vanish under it: a residual, measured only with
    injected deschedules (2026-12-11, DECISIONS.md)."""
    sidelined = _aside_path(lock, "release")
    try:
        # THE leak site. A bare os.replace here made the release a no-op whenever a peer had
        # `lock/info` open on Windows: the OSError was read as "already reclaimed", the token was
        # dropped, and the lock dir outlived the process that owned it — reclaimable only via the
        # next acquirer's pid probe, or after STALE_LOCK_SECS if that pid had been recycled.
        _replace_with_retry(lock, sidelined)
    except FileNotFoundError:
        return False  # moved aside between our read and our move (a steal): look for it there
    except OSError:
        return True  # a persistent violation: nothing more to do here
    if parse_info(sidelined).get("token") == token:
        shutil.rmtree(sidelined, ignore_errors=True)
        return True
    # We moved a foreign dir aside (a successor took the path between our read and our move): put it
    # back. Never delete it (0.38.9): through 0.38.8 a put-back that failed past its retries removed
    # the dir, which belongs to a successor who may be live. Left in our sideline, it waits for that
    # successor's own release (``_drop_own_sidelined``). A put-back that meets a dir at the path gives up
    # at once, and release() looks again: that dir may be ours, put back by a steal.
    _put_back(sidelined, lock)
    return False


def _drop_own_sidelined(lock: Path, token: str) -> bool | None:
    """Remove our dir from the sideline it was moved to: a steal's (``.stale-*``) or another
    provisioner's release (``.release-*``), either about to put it back at the path. None when no
    sideline holds a dir of ours, False when ours left its sideline before we could take it (put back
    at the path), so release() looks again, True otherwise.

    We take it whole first, by renaming it to a sideline of our own, and only then remove it. An rmtree
    in place would race the put-back: landing half-way, it would leave a half-removed dir at the path,
    info-less, which the info grace then protects for ``_INFO_GRACE_SECS``. On POSIX a rename goes by
    name: either the put-back lands first and our rename finds nothing (the dir is at the path, where
    the next look finds it), or ours lands first and the put-back finds nothing. On Windows
    ``MoveFileExW`` opens its source and renames the object it opened, so a put-back that opened the dir
    before our rename still lands after it, and both succeed (traced 2026-12-11). So we remove the dir
    only once it holds our token where we renamed it to; gone from there, it went back to the path, and
    release() looks again. A put-back that lands later still, while we remove the dir, takes it back to
    the path, and no check made before can see that: a residual on Windows, measured only with injected
    deschedules (2026-12-11, DECISIONS.md)."""
    try:
        aside = [p for pattern in (f"{lock.name}.stale-*", f"{lock.name}.release-*")
                 for p in sorted(lock.parent.glob(pattern))]
    except OSError:
        return None
    for p in aside:
        if parse_info(p).get("token") != token:
            continue
        ours = _aside_path(lock, "release")
        try:
            _replace_with_retry(p, ours)  # a sharing violation while its mover re-validates it
        except FileNotFoundError:
            return False  # it left its sideline before our rename (put back at the path): look again
        except OSError:
            return True  # it would not move within the budget: nothing more to do here
        if parse_info(ours).get("token") != token:
            return False  # a put-back that opened it before our rename moved it on (Windows): look again
        shutil.rmtree(ours, ignore_errors=True)
        return True
    return None
