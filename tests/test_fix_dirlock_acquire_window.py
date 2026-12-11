"""The provision lock's acquire: a dir at the lock path always carries its holder's `info`.

Through 0.38.9 `dirlock.try_acquire` made its dir at the path with `lock.mkdir()` and wrote `lock/info` a moment
later, by path. A steal that judged the old dir stale moves whatever sits at the path when its single move lands, and
a move that lands in that moment takes the new dir aside before its `info` exists:
1. A dead provisioner's lock dir is stale. B judges it so, and is descheduled before its move.
2. A judges it stale too, moves it aside, removes it and makes its own dir at the path.
3. B's move lands now and takes A's new dir aside, without `info`.
4. A writes `lock/info` by path. What it finds there decides the rest:
   - nothing: the write fails, and A removes whatever sits at the path by then and gives up. B finds the dir it moved
     young and without `info`, takes it for a provisioner mid-acquire and puts it back: an orphan nobody holds, which
     the info grace (`_INFO_GRACE_SECS`, 5 s) keeps from every steal;
   - a dir a third provisioner C made meanwhile and already holds: A's `rmtree` of the path removes it when A's write
     failed first, and A's write replaces C's `info` with its own when C was quicker. Either way C builds without a
     lock dir that names it, and another provisioner gets in beside it.

Since 0.38.10 a dir is made aside with its `info` inside and renamed into place. On Windows that alone brought back
another orphan: `MoveFileExW` renames the object it opened, so a steal's move that had opened the stale dir before
another steal moved it aside and emptied it carried the empty dir on to its own sideline, and its re-check, finding no
`info`, put it back while the other steal was still making its own dir aside. A steal now drops a moved dir that has
no `info` file.
"""
from __future__ import annotations

import os
import shutil
import threading
import time
from pathlib import Path

from kg_engine import dirlock
from test_fix_dirlock_steal_race import LOCK, STALE_SECS, _aside, _run, _stale_lock, as_process


def _wait_until(predicate, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while not predicate() and time.monotonic() < deadline:
        time.sleep(0.001)


def _choreography(lock: Path, monkeypatch, *, a_writes_after_c: bool = False) -> dict:
    """The steps above, held in order with threads named a, b and c. Every hold is on a step one implementation
    takes; one that a fix never reaches just never holds.

    - B is held at its move of the path until a dir other than the dead holder's sits there (A's new dir).
    - A is held at its `info` record while its new dir sits at the path without `info`, until B's move has landed.
    - A's `rmtree` of the path, if its write fails, is held until C has made its attempt.
    - C makes its attempt once B's move has landed and A's attempt is past its `info` write; with
      `a_writes_after_c`, A's write waits for C's attempt instead.
    - B's put-back is held until A's attempt and C's have returned.
    """
    ev = {name: threading.Event() for name in ("b_at_move", "b_moved", "a_at_rmtree", "a_done", "c_tried")}
    real_replace, real_rename, real_rmtree = os.replace, os.rename, shutil.rmtree
    record = dirlock._info_record                                    # as_process's

    def me() -> str:
        return threading.current_thread().name

    def new_dir_at_path() -> bool:
        return lock.is_dir() and dirlock.parse_info(lock).get("token") != "dead"

    def replace(src, dst, *a, **k):
        if me() == "b" and Path(src) == lock and not ev["b_at_move"].is_set():
            ev["b_at_move"].set()                                    # B has judged the dead holder's dir stale
            _wait_until(new_dir_at_path)
            out = real_replace(src, dst, *a, **k)
            ev["b_moved"].set()
            return out
        return real_replace(src, dst, *a, **k)

    def rename(src, dst, *a, **k):
        if me() == "b" and Path(dst) == lock:                        # B puts back the dir it moved
            ev["a_done"].wait(5)
            ev["c_tried"].wait(5)
        return real_rename(src, dst, *a, **k)

    def info_record(token: str) -> str:
        if me() == "a" and lock.is_dir() and not dirlock.parse_info(lock):
            ev["b_moved"].wait(5)                                    # A's new dir is at the path without its info
            if a_writes_after_c:
                ev["c_tried"].wait(5)
        return record(token)

    def rmtree(path, *a, **k):
        if me() == "a" and Path(path) == lock:                       # A's write failed: it removes the path
            ev["a_at_rmtree"].set()
            ev["c_tried"].wait(5)
        return real_rmtree(path, *a, **k)

    monkeypatch.setattr(dirlock.os, "replace", replace)
    monkeypatch.setattr(dirlock.os, "rename", rename)
    monkeypatch.setattr(dirlock, "_info_record", info_record)
    monkeypatch.setattr(dirlock.shutil, "rmtree", rmtree)
    return ev


def test_a_new_lock_dir_moved_aside_before_its_info_never_comes_back_ownerless(tmp_path, monkeypatch, as_process):
    lock = tmp_path / LOCK
    _stale_lock(lock)
    ev = _choreography(lock, monkeypatch)
    ev["c_tried"].set()                                              # no third provisioner in this one
    results: dict = {}

    def a() -> None:
        as_process(1001, "a-host")
        ev["b_at_move"].wait(5)
        try:
            results["a"] = dirlock.try_acquire(lock, STALE_SECS)
        finally:
            ev["a_done"].set()
        if results["a"]:
            ev["b_moved"].wait(5)                                    # B has moved our dir, and puts it back
            dirlock.release(lock)

    def b() -> None:
        as_process(1002, "b-host")
        results["b"] = dirlock.try_acquire(lock, STALE_SECS)

    _run(threading.Thread(target=a, name="a"), threading.Thread(target=b, name="b"))
    monkeypatch.undo()
    assert results["b"] is False
    assert not (lock.is_dir() and not dirlock.parse_info(lock)), "a lock dir nobody holds, without info, is at the path"
    as_process(1003, "c-host")
    assert dirlock.try_acquire(lock, STALE_SECS), "the next provisioner waits out the info grace"
    dirlock.release(lock)
    assert not lock.exists() and not _aside(lock)


def _third_provisioner(tmp_path, monkeypatch, as_process, *, a_writes_after_c: bool) -> "tuple[str | None, list[str]]":
    lock = tmp_path / LOCK
    _stale_lock(lock)
    ev = _choreography(lock, monkeypatch, a_writes_after_c=a_writes_after_c)
    checked = threading.Event()
    results: dict = {}

    def a() -> None:
        as_process(1001, "a-host")
        ev["b_at_move"].wait(5)
        try:
            results["a"] = dirlock.try_acquire(lock, STALE_SECS)
        finally:
            ev["a_done"].set()
        checked.wait(5)
        if results["a"]:
            dirlock.release(lock)

    def b() -> None:
        as_process(1002, "b-host")
        results["b"] = dirlock.try_acquire(lock, STALE_SECS)

    def c() -> None:
        as_process(1003, "c-host")
        ev["b_moved"].wait(5)
        if not a_writes_after_c:
            _wait_until(lambda: ev["a_at_rmtree"].is_set() or ev["a_done"].is_set())
        try:
            results["c"] = dirlock.try_acquire(lock, STALE_SECS)
        finally:
            ev["c_tried"].set()
        checked.wait(5)
        if results["c"]:
            dirlock.release(lock)

    threads = [threading.Thread(target=f, name=f.__name__) for f in (a, b, c)]
    for t in threads:
        t.start()
    threads[1].join(15)                                              # B has put its dir back, or failed to
    ev["a_done"].wait(5)
    ev["c_tried"].wait(5)                                            # and A and C have made their attempts
    at_path = dirlock.parse_info(lock).get("host") if results.get("c") else None
    checked.set()
    for t in threads:
        t.join(15)
    assert not any(t.is_alive() for t in threads)
    monkeypatch.undo()
    assert results["b"] is False
    assert results["c"] is True, "the third provisioner never got in: this test replays nothing"
    left = [p.name for p in ([lock] if lock.exists() else []) + _aside(lock)]
    return at_path, left


def test_a_failed_acquire_never_removes_a_third_provisioners_lock_dir(tmp_path, monkeypatch, as_process):
    # A's write finds the path empty, C takes the path before A's rmtree, and the rmtree removed C's dir.
    at_path, left = _third_provisioner(tmp_path, monkeypatch, as_process, a_writes_after_c=False)
    assert at_path == "c-host", f"C holds the lock, but the dir at the path names {at_path!r}"
    assert not left, f"lock dirs outlived every release: {left}"


def test_an_acquire_never_writes_its_info_into_another_provisioners_dir(tmp_path, monkeypatch, as_process):
    # C takes the path before A's write, and A's write by path replaced C's info with its own.
    at_path, left = _third_provisioner(tmp_path, monkeypatch, as_process, a_writes_after_c=True)
    assert at_path == "c-host", f"C holds the lock, but the dir at the path names {at_path!r}"
    assert not left, f"lock dirs outlived every release: {left}"


def test_a_steal_drops_a_moved_dir_without_info_instead_of_putting_it_back(tmp_path, monkeypatch):
    # Traced on Windows with the staged acquire alone, played here on any platform. Two steals opened one stale dir at
    # the path. The first moved it aside and removed its files; our move, opened before, landed then and took the
    # emptied dir on from the first steal's sideline to ours. Our re-check found a young dir without info, took it for
    # an acquire in flight and put it back, while the first steal was still making its own dir aside: a dir nobody
    # holds at the path, which every waiter waited out for 5 s.
    lock = tmp_path / LOCK
    _stale_lock(lock)
    first = lock.parent / f"{LOCK}.stale-1001-1"
    real_replace = os.replace
    played: list[bool] = []

    def replace(src, dst, *a, **k):
        if Path(src) == lock and ".stale-" in Path(dst).name and not played:
            played.append(True)
            real_replace(lock, first)                                # the first steal's move lands first
            for f in list(first.iterdir()):
                f.unlink()                                           # and it removes the stale dir's files
            return real_replace(first, dst, *a, **k)                 # our move lands now, on the emptied dir
        return real_replace(src, dst, *a, **k)

    monkeypatch.setattr(dirlock.os, "replace", replace)
    got = dirlock.try_acquire(lock, STALE_SECS)
    monkeypatch.undo()
    assert played
    assert not (lock.is_dir() and not dirlock.parse_info(lock)), "a dir without info was put back at the path"
    assert got and dirlock.parse_info(lock).get("pid") == str(os.getpid()), "the steal dropped it, so we go in"
    dirlock.release(lock)
    assert not lock.exists() and not _aside(lock) and not _staged(lock)


# ---- the staged acquire ------------------------------------------------------------------------------------

def _staged(lock: Path) -> "list[Path]":
    return sorted(lock.parent.glob(f"{lock.name}.acquire-*"))


def _holder_dir(lock: Path, token: str = "theirs") -> None:
    lock.mkdir()
    (lock / "info").write_text(f"pid=1003 host=other-host token={token} t={time.time():.0f}\n", encoding="utf-8")
    (lock / "heartbeat").write_text("pid=1003\n", encoding="utf-8")


def test_an_acquires_dir_reaches_the_path_with_its_info_and_heartbeat_inside(tmp_path, monkeypatch):
    lock = tmp_path / LOCK
    real_rename, real_mkdir = os.rename, Path.mkdir
    arrived: list = []
    made: list[Path] = []

    def rename(src, dst, *a, **k):
        if Path(dst) == lock:
            arrived.append((dirlock.parse_info(Path(src)), (Path(src) / "heartbeat").exists()))
        return real_rename(src, dst, *a, **k)

    def mkdir(self, *a, **k):
        made.append(Path(self))
        return real_mkdir(self, *a, **k)

    monkeypatch.setattr(dirlock.os, "rename", rename)
    monkeypatch.setattr(Path, "mkdir", mkdir)
    assert dirlock.try_acquire(lock, STALE_SECS)
    monkeypatch.undo()
    assert lock not in made, "the acquire made its dir at the path, where its info lands only later"
    [(info, heartbeat)] = arrived
    assert info.get("pid") == str(os.getpid()) and info.get("token") == dirlock._OWNED_TOKENS[str(lock)]
    assert heartbeat, "the dir reached the path before its heartbeat"
    dirlock.release(lock)
    assert not lock.exists() and not _staged(lock)


def test_an_acquire_that_finds_the_path_taken_removes_only_its_own_dir(tmp_path, monkeypatch):
    # Another provisioner takes the free path between our look and our rename. The rename refuses (ENOTEMPTY on
    # POSIX, FileExistsError on Windows), and we remove our staged dir and nothing else.
    lock = tmp_path / LOCK
    real_rename = os.rename

    def rename(src, dst, *a, **k):
        if Path(dst) == lock and not lock.exists():
            _holder_dir(lock)                                        # the other provisioner gets in first
        return real_rename(src, dst, *a, **k)

    monkeypatch.setattr(dirlock.os, "rename", rename)
    assert dirlock.try_acquire(lock, STALE_SECS) is False
    monkeypatch.undo()
    assert dirlock.parse_info(lock).get("token") == "theirs", "the holder's dir was touched"
    assert not _staged(lock), "our staged dir was left behind"
    assert str(lock) not in dirlock._OWNED_TOKENS


def test_an_acquire_whose_info_cannot_be_written_touches_nothing_at_the_path(tmp_path, monkeypatch):
    # Through 0.38.9 a failed info write removed whatever sat at the path. Now it can only fail on our staged dir.
    lock = tmp_path / LOCK
    real_write = Path.write_text

    def write_text(self, *a, **k):
        if self.name == "info" and ".acquire-" in self.parent.name:
            raise OSError(28, "No space left on device")
        return real_write(self, *a, **k)

    monkeypatch.setattr(Path, "write_text", write_text)
    assert dirlock.try_acquire(lock, STALE_SECS) is False
    monkeypatch.undo()
    assert not lock.exists() and not _staged(lock)


def test_an_acquire_retries_a_sharing_violation_on_its_own_dir(tmp_path, monkeypatch):
    # Windows: a scanner may hold the info just written, and the rename of our own dir meets a sharing violation.
    # Retrying it can only move our dir, so it is retried, as the release's moves are.
    lock = tmp_path / LOCK
    real_rename = os.rename
    failed: list[bool] = []

    def rename(src, dst, *a, **k):
        if Path(dst) == lock and not failed:
            failed.append(True)
            raise PermissionError(32, "sharing violation")
        return real_rename(src, dst, *a, **k)

    monkeypatch.setattr(dirlock.os, "rename", rename)
    assert dirlock.try_acquire(lock, STALE_SECS)
    monkeypatch.undo()
    assert failed and dirlock.parse_info(lock).get("pid") == str(os.getpid())
    dirlock.release(lock)
    assert not lock.exists() and not _staged(lock)


def test_a_staged_dir_a_crash_left_is_reaped_once_stale_and_spared_while_fresh(tmp_path):
    lock = tmp_path / LOCK
    _stale_lock(lock)
    old, fresh = (lock.parent / f"{LOCK}.acquire-999-{n}" for n in (1, 2))
    for p in (old, fresh):
        p.mkdir()
        (p / "info").write_text("pid=999 host=dead-host token=crashed t=0\n", encoding="utf-8")
    then = time.time() - STALE_SECS - 60
    os.utime(old, (then, then))
    assert dirlock.try_acquire(lock, STALE_SECS)                    # its steal sweeps the sidelines first
    assert not old.exists(), "a staged dir past the staleness window was left"
    assert fresh.exists(), "a fresh staged dir may be an acquire in flight, and was removed"
    dirlock.release(lock)
    shutil.rmtree(fresh)
