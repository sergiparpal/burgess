"""0.38.9: the provision lock's steal never leaves a released holder's lock dir at the path.

`dirlock._steal` is the twin of `canon.LeaseLock._reclaim_stale` that 0.38.8 fixed. It moved a stale lock dir aside
with `_replace_with_retry`, which retries a sharing violation (Windows) for up to 2 s, and a retry renames whatever
sits at the path by then:
1. A dead provisioner's lock dir is stale. Contenders C1 and C2 both judge it so.
2. C1's move fails with a sharing violation (a peer is reading `lock/info`), and C1 retries 20 ms later.
3. Meanwhile C2 moves the stale dir aside, removes it, creates its own and holds the lock.
4. C1's retry moves C2's LIVE dir aside.
5. C2 finishes and releases. Its release finds no dir at the path and returns.
6. C1 sees the dir it moved is live and puts it back. C2's dir now sits at the path although C2 has released.

The retry only widened the window: a steal descheduled between its judgment and its single move does the same. A
dir left behind is stolen once its holder's pid probes dead, which for bootstrap's workers is the moment they exit,
but a holder whose pid still probes alive keeps it there until its heartbeat ages past STALE_LOCK_SECS (30 min).

Now:
- the steal makes ONE move; a failed move loses the attempt, and the waiter's next poll judges the lock again;
- a release that does not find its dir at the path takes it from the sideline a steal or another release moved it
  to, by renaming it to a sideline of its own before removing it, so a put-back racing it finds nothing; found
  nowhere, it looks once more, since a dir can be moving while its holder looks;
- a dir put back by mistake that cannot go back stays aside, never deleted: the release used to remove it;
- a put-back renames with `os.rename`, which on Windows refuses a path that holds a dir with FileExistsError, so it
  gives up at once. `os.replace` refused with PermissionError there, which the retry took for a sharing violation: a
  release putting a foreign dir back waited out its budget against its own dir, returned to the path by a steal.

Every test here but `test_a_release_leaves_other_holders_sidelines_alone`, a guard on the new search, fails on
0.38.8.
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path

import pytest

from kg_engine import dirlock

STALE_SECS = 1800.0     # bootstrap.STALE_LOCK_SECS
LOCK = ".kg-provision.lock"


class _Who(threading.local):
    pid = 0
    host = ""


@pytest.fixture
def as_process(monkeypatch):
    """Each thread here plays one provisioner process: the info it writes and the dirs it moves aside carry its own pid,
    the info its host too, and it keeps its own ownership tokens (`dirlock._OWNED_TOKENS` is per process). Returns the
    setter a thread calls first."""
    who = _Who()
    real_getpid = os.getpid

    def info_record(token: str) -> str:
        return f"pid={who.pid} host={who.host} token={token} t={time.time():.0f}\n"

    class Tokens(dict):
        @staticmethod
        def _k(key):
            return (threading.current_thread().name, key)

        def __setitem__(self, key, value):
            super().__setitem__(self._k(key), value)

        def __getitem__(self, key):
            return super().__getitem__(self._k(key))

        def __contains__(self, key):
            return super().__contains__(self._k(key))

        def get(self, key, default=None):
            return super().get(self._k(key), default)

        def pop(self, key, *default):
            return super().pop(self._k(key), *default)

    monkeypatch.setattr(dirlock, "_info_record", info_record)
    monkeypatch.setattr(dirlock, "_OWNED_TOKENS", Tokens())
    monkeypatch.setattr(dirlock.os, "getpid", lambda: who.pid or real_getpid())

    def be(pid: int, host: str) -> None:
        who.pid, who.host = pid, host

    return be


class _Clock:
    """`time` as dirlock sees it, its monotonic clock counting what dirlock sleeps and not what the machine takes. The
    budget (`_REPLACE_TIMEOUT`, 2 s) then runs out by the code's own waits: a machine that stalled for seconds inside a
    release ended it after its first look, and failed the test (2026-12-16, DECISIONS.md). Each reading moves the clock
    a millisecond, so a loop that only watches it still ends."""

    def __init__(self) -> None:
        self.now, self.last_ns = 0.0, 0

    def monotonic(self) -> float:
        self.now += 0.001
        return self.now

    def sleep(self, secs: float) -> None:
        time.sleep(secs)                                             # a sharing violation (Windows) clears in real time
        self.now += secs

    def time_ns(self) -> int:
        # Never one value twice, which dirlock's sideline names count on. The machine's moves in steps of up to 15.6 ms
        # on Windows before Python 3.13, and two sidelines of one release can share a name there: a defect of its own,
        # found here and left for its own change (DECISIONS.md).
        self.last_ns = max(self.last_ns + 1, time.time_ns())
        return self.last_ns

    def __getattr__(self, name: str):
        return getattr(time, name)                                   # time() stays the machine's


@pytest.fixture
def clock(monkeypatch) -> _Clock:
    """For a test in which a release looks more than once, or a move is tried again, within dirlock's budget."""
    ticking = _Clock()
    monkeypatch.setattr(dirlock, "time", ticking)
    return ticking


def _stale_lock(lock: Path) -> None:
    """A dead provisioner's lock dir, its heartbeat two hours old."""
    lock.mkdir()
    (lock / "info").write_text("pid=999 host=dead-host token=dead t=0\n", encoding="utf-8")
    (lock / "heartbeat").write_text("pid=999 t=0\n", encoding="utf-8")
    old = time.time() - 7200
    for p in (lock / "info", lock / "heartbeat", lock):
        os.utime(p, (old, old))


def _left_behind(lock: Path, released: "list[str]") -> "str | None":
    """The host of a holder whose release() has returned, if its lock dir is still at the path."""
    host = dirlock.parse_info(lock).get("host")
    return host if host in released else None


def _aside(lock: Path) -> "list[Path]":
    return sorted(lock.parent.glob(f"{lock.name}.stale-*")) + sorted(lock.parent.glob(f"{lock.name}.release-*"))


# How long a thread of a replay waits for another's step before the replay is given up as hung. It is no schedule: the
# steps follow one another, and a machine that stalls for seconds only makes a replay longer.
HANG_SECS = 120.0
_RAISED: "list[BaseException]" = []     # what the threads of the running replay raised


def _hold_until(*steps: threading.Event) -> None:
    """Hold this thread until one of `steps` is set. A wait used to give up after 5 s and let its thread go on, with the
    steps out of order (2026-12-16, DECISIONS.md); one that runs out now fails the test. A step that an implementation
    may never take is waited for together with the end of the attempt that would take it, so it holds nobody."""
    deadline = time.monotonic() + HANG_SECS
    while not any(step.is_set() for step in steps):
        assert not _RAISED, "another thread of this replay raised: its steps will not come"
        assert time.monotonic() < deadline, f"{threading.current_thread().name} waited {HANG_SECS:.0f}s for a step"
        time.sleep(0.001)


def _run(**parts) -> None:
    """Play each function in a thread of that name, to its end, and fail with the first thing any of them raised."""
    _RAISED.clear()

    def play(part) -> None:
        try:
            part()
        except BaseException as exc:
            _RAISED.append(exc)

    threads = [threading.Thread(target=play, args=(part,), name=name, daemon=True) for name, part in parts.items()]
    for t in threads:
        t.start()
    for t in threads:
        t.join(2 * HANG_SECS)                                        # a wait gives up first, and says where
    if _RAISED:
        raise _RAISED[0]
    assert not any(t.is_alive() for t in threads)


def test_a_steal_whose_move_failed_never_leaves_the_next_holders_lock_behind(tmp_path, monkeypatch, as_process,
                                                                             clock):
    lock = tmp_path / LOCK
    _stale_lock(lock)
    c1_failed, c2_in, c1_moved, c1_done, c2_out = (threading.Event() for _ in range(5))
    real_replace = os.replace

    def replace(src, dst, *a, **k):
        if threading.current_thread().name == "c1" and Path(src) == lock:
            if not c1_failed.is_set():
                c1_failed.set()
                raise PermissionError(32, "sharing violation")       # a peer is reading lock/info (Windows)
            # Only a retry of that move gets here: it lands once C2 holds the lock, and returns once C2 has
            # released, which makes the steps above happen in that order every time.
            _hold_until(c2_in)
            real_replace(src, dst, *a, **k)
            c1_moved.set()
            _hold_until(c2_out)
            return None
        return real_replace(src, dst, *a, **k)

    monkeypatch.setattr(dirlock.os, "replace", replace)
    results: dict = {}
    released: list[str] = []

    def first() -> None:
        as_process(1001, "c1-host")
        try:
            results["c1"] = dirlock.try_acquire(lock, STALE_SECS)
        finally:
            c1_done.set()
        if results["c1"]:
            _hold_until(c2_out)
            dirlock.release(lock)
            released.append("c1-host")

    def second() -> None:
        as_process(1002, "c2-host")
        _hold_until(c1_failed, c1_done)
        results["c2"] = dirlock.try_acquire(lock, STALE_SECS)        # steals the stale dir and holds the lock
        c2_in.set()
        _hold_until(c1_moved, c1_done)                               # C1 moves our dir, or gives up
        dirlock.release(lock)
        released.append("c2-host")
        c2_out.set()

    _run(c1=first, c2=second)
    assert results["c2"] is True
    assert _left_behind(lock, released) is None, "a released holder's lock dir is back at the path"
    as_process(1003, "c3-host")
    assert dirlock.try_acquire(lock, STALE_SECS)                    # the next provisioner gets in at once
    dirlock.release(lock)
    assert not lock.exists() and not _aside(lock)


def test_a_release_finds_its_lock_where_a_steal_moved_it(tmp_path, monkeypatch, as_process):
    # The same steps without a retry: C1 is descheduled between its judgment and its single move, which lands after
    # C2's create, and again between that move and its put-back, while C2 releases.
    lock = tmp_path / LOCK
    _stale_lock(lock)
    c1_at_move, c2_in, c1_moved, c1_done, c2_out = (threading.Event() for _ in range(5))
    real_replace = os.replace

    def replace(src, dst, *a, **k):
        if threading.current_thread().name == "c1" and Path(src) == lock and not c1_moved.is_set():
            c1_at_move.set()                  # C1 has judged the dead holder's dir stale and is about to move it
            _hold_until(c2_in)
            real_replace(src, dst, *a, **k)
            c1_moved.set()
            _hold_until(c2_out)
            return None
        return real_replace(src, dst, *a, **k)

    monkeypatch.setattr(dirlock.os, "replace", replace)
    results: dict = {}
    released: list[str] = []

    def first() -> None:
        as_process(1001, "c1-host")
        try:
            results["c1"] = dirlock.try_acquire(lock, STALE_SECS)
        finally:
            c1_done.set()
        if results["c1"]:
            dirlock.release(lock)
            released.append("c1-host")

    def second() -> None:
        as_process(1002, "c2-host")
        _hold_until(c1_at_move, c1_done)
        results["c2"] = dirlock.try_acquire(lock, STALE_SECS)
        c2_in.set()
        _hold_until(c1_moved, c1_done)
        dirlock.release(lock)
        released.append("c2-host")
        c2_out.set()

    _run(c1=first, c2=second)
    assert results["c2"] is True
    assert _left_behind(lock, released) is None, "a released holder's lock dir is back at the path"
    as_process(1003, "c3-host")
    assert dirlock.try_acquire(lock, STALE_SECS)
    dirlock.release(lock)
    assert not lock.exists() and not _aside(lock)


# ---- the release ------------------------------------------------------------------------------------------

def _hold(lock: Path, token: str, host: str = "holder-host") -> None:
    """Plant a held lock dir, as try_acquire leaves it, and record its ownership in this process."""
    lock.mkdir()
    (lock / "info").write_text(f"pid=1002 host={host} token={token} t={time.time():.0f}\n", encoding="utf-8")
    (lock / "heartbeat").write_text("pid=1002\n", encoding="utf-8")
    dirlock._OWNED_TOKENS[str(lock)] = token


def test_a_release_takes_its_dir_from_a_steals_sideline(tmp_path):
    # A steal moved our live dir aside and is about to put it back. The release finds it in the steal's sideline
    # and removes it there, so the put-back finds nothing. Through 0.38.8 the release found no dir at the path and
    # returned, and the put-back then left our dir at the path.
    lock = tmp_path / LOCK
    _hold(lock, "ours")
    aside = lock.parent / f"{LOCK}.stale-1001-1"
    os.replace(lock, aside)                                          # the steal's move
    dirlock.release(lock)
    if aside.exists():
        os.replace(aside, lock)                                      # the steal's put-back: our dir is live
    assert not lock.exists(), "the steal's put-back left our dir at the path after our release"
    assert not _aside(lock)


def test_a_release_leaves_other_holders_sidelines_alone(tmp_path):
    lock = tmp_path / LOCK
    _hold(lock, "ours")
    other = lock.parent / f"{LOCK}.stale-1001-1"
    other.mkdir()
    (other / "info").write_text("pid=1003 host=other-host token=theirs t=0\n", encoding="utf-8")
    dirlock.release(lock)
    assert not lock.exists()
    assert _aside(lock) == [other] and dirlock.parse_info(other)["token"] == "theirs"


def test_a_release_that_finds_its_dir_nowhere_looks_once_more(tmp_path, monkeypatch, clock):
    # Our dir can be moving while we look for it. A steal had moved it aside and puts it back after our read of the
    # path, before our look at the sidelines; a second steal moves it aside again before our second read of the
    # path. Found nowhere, the release returned, and the second steal's put-back then left our dir at the path. It
    # now looks once more, when the dir has come to rest.
    lock = tmp_path / LOCK
    _hold(lock, "ours")
    first = lock.parent / f"{LOCK}.stale-1001-1"                    # the first steal's sideline
    second = lock.parent / f"{LOCK}.stale-1003-1"                   # the second's
    os.replace(lock, first)                                          # the first steal's move
    real_parse = dirlock.parse_info
    reads: list[int] = []

    def parse_info(p):
        if Path(p) == lock:
            reads.append(len(reads) + 1)
            if len(reads) == 2:
                os.replace(lock, second)                             # the second steal's move
            elif len(reads) == 3:
                os.replace(second, lock)                             # its put-back: our dir is live
        rec = real_parse(p)
        if Path(p) == lock and len(reads) == 1:
            os.replace(first, lock)                                  # the first steal's put-back
        return rec

    monkeypatch.setattr(dirlock, "parse_info", parse_info)
    dirlock.release(lock)
    monkeypatch.undo()
    for q in (first, second):
        if q.exists():
            os.replace(q, lock)                                      # a put-back still to come lands now
    assert not lock.exists(), "a put-back after the release left our dir at the path"
    assert not _aside(lock)


def test_a_release_never_deletes_a_foreign_dir_it_could_not_put_back(tmp_path, monkeypatch, clock):
    # Between our read of the path (our dir) and our move, a steal moved our dir aside and a successor took the
    # path: our move took the successor's live dir, and putting it back failed. Through 0.38.8 the release then
    # deleted it, leaving a live successor with no lock dir; now it stays aside, where the successor's own release
    # takes it.
    lock = tmp_path / LOCK
    _hold(lock, "ours")
    stolen = lock.parent / f"{LOCK}.stale-1001-1"
    real_replace, real_rename = os.replace, os.rename

    def put_back_fails(src, dst) -> None:
        if Path(dst) == lock and ".release-" in Path(src).name:
            raise OSError(5, "input/output error")                  # the put-back fails, whichever call makes it

    def replace(src, dst, *a, **k):
        if Path(src) == lock and ".release-" in Path(dst).name and not stolen.exists():
            real_replace(lock, stolen)                               # a steal moves our dir aside
            lock.mkdir()                                             # and a successor takes the path
            (lock / "info").write_text("pid=1003 host=successor-host token=theirs t=0\n", encoding="utf-8")
        put_back_fails(src, dst)
        return real_replace(src, dst, *a, **k)

    def rename(src, dst, *a, **k):
        put_back_fails(src, dst)
        return real_rename(src, dst, *a, **k)

    monkeypatch.setattr(dirlock.os, "replace", replace)
    monkeypatch.setattr(dirlock.os, "rename", rename)
    dirlock.release(lock)
    kept = [dirlock.parse_info(q).get("token") for q in _aside(lock)]
    assert kept == ["theirs"], f"the successor's dir was deleted: {kept}"
    assert not lock.exists()
    monkeypatch.undo()
    dirlock._OWNED_TOKENS[str(lock)] = "theirs"                     # the successor releases, in its own process
    dirlock.release(lock)
    assert not lock.exists() and not _aside(lock)


def _windows_renames(monkeypatch) -> None:
    """Windows rename semantics, played on any platform (measured on Python 3.14, 2026-12-11): a directory never
    replaces an existing one. `os.replace` refuses with PermissionError (WinError 5), the error a sharing violation
    raises too, and `os.rename` with FileExistsError (WinError 183). POSIX replaces an empty dir and refuses a full one
    with ENOTEMPTY."""
    real_replace, real_rename = os.replace, os.rename

    def replace(src, dst, *a, **k):
        if Path(dst).exists():
            raise PermissionError(13, "Access is denied")
        return real_replace(src, dst, *a, **k)

    def rename(src, dst, *a, **k):
        if Path(dst).exists():
            raise FileExistsError(17, "Cannot create a file when that file already exists")
        return real_rename(src, dst, *a, **k)

    monkeypatch.setattr(dirlock.os, "replace", replace)
    monkeypatch.setattr(dirlock.os, "rename", rename)


def test_a_release_never_waits_out_its_budget_against_its_own_dir(tmp_path, monkeypatch, clock):
    # Traced on Windows, a steal descheduled before its single move: it moved our live dir aside while our release's
    # move was on its way, a successor took the path, and our move took the successor's dir. The steal then put ours
    # back, and putting the successor's back met our own dir at the path. On Windows `os.replace` onto an existing dir
    # raises PermissionError, which the retry took for a sharing violation: the release spent its whole budget against
    # its own dir and returned with it there. A put-back now never waits for a path that holds a dir; the release
    # looks again, finds its dir at the path and releases it.
    _windows_renames(monkeypatch)
    lock = tmp_path / LOCK
    _hold(lock, "ours")
    stolen = lock.parent / f"{LOCK}.stale-1001-1"
    move = os.replace                                                # the Windows one, installed above
    raced: list[bool] = []

    def replace(src, dst, *a, **k):
        if Path(src) == lock and ".release-" in Path(dst).name and not raced:
            raced.append(True)
            move(lock, stolen)                                       # a steal moves our live dir aside
            lock.mkdir()                                             # and a successor takes the path
            (lock / "info").write_text("pid=1003 host=successor-host token=theirs t=0\n", encoding="utf-8")
            move(src, dst, *a, **k)                                  # our move takes the successor's dir
            move(stolen, lock)                                       # the steal puts ours back: it is live
            return None
        return move(src, dst, *a, **k)

    monkeypatch.setattr(dirlock.os, "replace", replace)
    start = clock.monotonic()
    dirlock.release(lock)
    waited = clock.monotonic() - start
    assert dirlock.parse_info(lock).get("token") != "ours", "our dir is at the path after our release"
    assert waited < dirlock._REPLACE_TIMEOUT / 2, f"the release waited {waited:.2f}s against a path that holds a dir"
    kept = [dirlock.parse_info(q).get("token") for q in _aside(lock)]
    assert kept == ["theirs"], f"the successor's dir is not kept aside for its release: {kept}"
    monkeypatch.undo()
    dirlock._OWNED_TOKENS[str(lock)] = "theirs"                     # the successor releases, in its own process
    dirlock.release(lock)
    assert not lock.exists() and not _aside(lock)


def test_a_release_checks_the_dir_it_took_is_where_it_moved_it(tmp_path, monkeypatch, clock):
    # Traced on Windows: `MoveFileExW` opens its source and renames the object it opened, so two renames of one dir
    # that overlap both succeed, and the dir ends where the later one puts it. Our release renamed our dir out of a
    # steal's sideline while the steal's put-back, which had opened it first, was landing: both returned success, the
    # put-back landed last, and the release removed an empty name and returned with its dir at the path. The release
    # now checks that the dir it renamed holds its token where it renamed it to, and otherwise looks again.
    lock = tmp_path / LOCK
    _hold(lock, "ours")
    aside = lock.parent / f"{LOCK}.stale-1001-1"
    os.replace(lock, aside)                                          # a steal moved our live dir aside
    real_replace = os.replace

    def replace(src, dst, *a, **k):
        out = real_replace(src, dst, *a, **k)
        if Path(src) == aside and ".release-" in Path(dst).name:
            os.rename(dst, lock)                                     # the steal's put-back, opened first, lands last
        return out

    monkeypatch.setattr(dirlock.os, "replace", replace)
    dirlock.release(lock)
    monkeypatch.undo()
    assert dirlock.parse_info(lock).get("token") != "ours", "our dir is back at the path after our release"
    assert not lock.exists() and not _aside(lock)
