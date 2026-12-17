"""0.38.14: no two dirs the provision lock sets aside in one process share a name.

dirlock names each dir it makes or moves aside beside the lock: a steal's `.stale-*`, an acquire's `.acquire-*`, a
release's `.release-*`. Through 0.38.13 the rest of the name was the pid and `time.time_ns()`, and a clock moves in
steps, of up to 15.6 ms on Windows before Python 3.13. One release can need two names within a step:
1. Just before our release's move, a steal moves our live dir aside and a successor takes the path. Our move takes the
   successor's dir.
2. The path is taken again before we can put that dir back, so it stays in our sideline, for its holder's release.
3. The release looks for our dir again, and finds it in the steal's sideline, or at the path if the steal has put it
   back, and moves it aside to remove it.
4. That move got the name of the first. A dir is never moved onto one that holds files, so it failed, and the release
   returned with our dir where it was: at the path, or where the steal puts it back from.

A name now ends in a count that no other name of the process has. The clock stands still in these tests, which plays
one step of it on any platform, and each of them fails on 0.38.13.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from kg_engine import dirlock
from test_fix_dirlock_acquire_window import _holder_dir
from test_fix_dirlock_steal_race import LOCK, STALE_SECS, _hold, _stale_lock, clock


@pytest.fixture
def stopped(clock):
    """dirlock's `time`, its `time_ns()` standing still for the whole test."""
    now = time.time_ns()
    clock.time_ns = lambda: now
    return clock


@pytest.mark.parametrize("put_back", [False, True], ids=["in_the_steals_sideline", "back_at_the_path"])
def test_a_release_that_left_a_successors_dir_aside_still_removes_its_own(tmp_path, monkeypatch, stopped, put_back):
    lock = tmp_path / LOCK
    _hold(lock, "ours")
    stolen = lock.parent / f"{LOCK}.stale-1001-1"
    real_replace = os.replace
    raced: list[bool] = []

    def replace(src, dst, *a, **k):
        if Path(src) != lock or raced:
            return real_replace(src, dst, *a, **k)
        raced.append(True)
        real_replace(lock, stolen)                                   # a steal moves our live dir aside
        _holder_dir(lock, "successor")                               # and a successor takes the path
        real_replace(src, dst, *a, **k)                              # our release's move takes the successor's dir
        if put_back:
            real_replace(stolen, lock)                               # the steal puts ours back: it is live
        else:
            _holder_dir(lock, "another")                             # another successor takes the path, ours aside
        return None

    monkeypatch.setattr(dirlock.os, "replace", replace)
    dirlock.release(lock)
    left = {p.name: dirlock.parse_info(p).get("token") for p in tmp_path.iterdir()}
    assert raced, "the release never moved the dir at the path: this test replays nothing"
    assert "ours" not in left.values(), f"our dir outlived our release: {left}"
    assert sorted(left.values()) == (["successor"] if put_back else ["another", "successor"]), left


def test_every_dir_set_aside_gets_a_name_of_its_own_that_the_sweep_finds(tmp_path, monkeypatch, stopped):
    # Each place in dirlock that names a dir, twice: a steal, an acquire, a release of the dir at the path, and a
    # release of one in a steal's sideline.
    lock = tmp_path / LOCK
    names: list[str] = []
    real_replace, real_mkdir = os.replace, Path.mkdir

    def replace(src, dst, *a, **k):
        names.append(Path(dst).name)
        return real_replace(src, dst, *a, **k)

    def mkdir(self, *a, **k):
        if ".acquire-" in self.name:
            names.append(self.name)
        return real_mkdir(self, *a, **k)

    monkeypatch.setattr(dirlock.os, "replace", replace)
    monkeypatch.setattr(Path, "mkdir", mkdir)
    for _ in range(2):
        _stale_lock(lock)
        assert dirlock.try_acquire(lock, STALE_SECS)
        dirlock.release(lock)
        _hold(lock, "ours")
        real_replace(lock, lock.parent / f"{LOCK}.stale-1001-1")     # a steal moved our live dir aside
        dirlock.release(lock)
    monkeypatch.undo()
    kinds = [name.removeprefix(f"{LOCK}.").partition("-")[0] for name in names]
    assert kinds == ["stale", "acquire", "release", "release"] * 2, "not every place that names a dir was played"
    repeated = sorted({name for name in names if names.count(name) > 1})
    assert not repeated, f"two dirs got one name: {repeated}"

    # A crash can leave any of them behind. The next steal sweeps them all once they are stale.
    old = time.time() - STALE_SECS - 60
    for name in names:
        (tmp_path / name).mkdir()
        os.utime(tmp_path / name, (old, old))
    _stale_lock(lock)
    assert dirlock.try_acquire(lock, STALE_SECS)
    dirlock.release(lock)
    assert not list(tmp_path.iterdir()), "the sweep missed a name"
