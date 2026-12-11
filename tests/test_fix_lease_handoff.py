"""0.14.3: the lease is reclaimed only from a stale record, never from a read that finds nothing.

Found through a flaky CI test. `test_full_wave_of_concurrent_writers_all_commit_none_corrupted` failed now and
then on GitHub's Ubuntu runners with "a writer deadlocked on the lease": the failing leg ran about two minutes
longer, the lease's 120 s TTL. Seen on 2026-11-07, 2026-11-08 and 2026-11-13.

`LeaseLock.acquire()` sent a lock to `_reclaim_stale` on two reads that said nothing about staleness:
- **After a lost create race.** O_EXCL creates the lock file empty and writes the record a moment later. A
  contender that read the empty file took it for a vanished lock, moved it aside and dropped it, and both
  writers then held the lease. Measured on 30 waves of 10 writers: 47 times a writer found another one inside
  the lease, and up to 5 were inside at once.
- **On a re-read.** `is_stale()` read the lock again. When its holder had released in between, the re-read
  found nothing and called that stale, and the reclaim moved the next holder's fresh lock aside. If that
  holder finished and released before the reclaim put its record back, its release found no lock of its own,
  and the record put back named a writer that was gone. Every waiter then sat out the lease's TTL. This is
  the flaky test: with the two windows widened, every wave stalled for one TTL.

Now acquire() judges the record it read. A read that finds no record is retried, and an unparseable lock file is
reclaimed only once it is older than `LOCK_UNPARSEABLE_GRACE`, as an unreadable ticket already was.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

import pytest

from kg_engine.canon import LOCK_NAME, LOCK_UNPARSEABLE_GRACE, Canon, LeaseLock
from kg_engine.model import Node


def _wave(vault: Path, *, n: int = 10) -> "tuple[float, list[str]]":
    """Run one wave of `n` foreign-session writers; return its wall time and any errors."""
    canons = []
    for i in range(n):
        c = Canon(vault)
        c.lock.host = f"writer-host-{i}"
        c.lock_acquire_timeout = 30.0
        canons.append(c)
    start, errors = threading.Barrier(n), []

    def writer(i: int, c: Canon) -> None:
        try:
            start.wait()
            info = c.write_nodes([Node(id=f"n{i}", label=f"N{i}", body=f"body {i}")], message=f"wave {i}")
            if info.rolled_back:
                errors.append(f"writer {i} rolled back: {info.error}")
        except Exception as e:  # noqa: BLE001
            errors.append(f"writer {i} raised {type(e).__name__}: {e}")

    t0 = time.monotonic()
    threads = [threading.Thread(target=writer, args=(i, c), daemon=True) for i, c in enumerate(canons)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert not any(t.is_alive() for t in threads), "a writer is still waiting after 60 s"
    return time.monotonic() - t0, errors


# ---- the two reads that said nothing ---------------------------------------------------------------

def test_an_empty_young_lock_file_is_a_create_in_flight_and_is_respected(tmp_path: Path):
    p = tmp_path / LOCK_NAME
    p.write_text("", encoding="utf-8")                 # O_EXCL done, the record not written yet
    contender = LeaseLock(p, ttl=120, host="contender-host")
    assert contender.acquire() is False                # 0.14.2 moved it aside and took the lease
    assert p.read_text(encoding="utf-8") == ""         # untouched: the creator writes into this inode
    p.write_text("not json", encoding="utf-8")
    assert contender.acquire() is False                # damaged but young: still respected


def test_an_unparseable_lock_file_older_than_the_grace_is_reclaimed(tmp_path: Path):
    p = tmp_path / LOCK_NAME
    p.write_text("", encoding="utf-8")
    old = time.time() - LOCK_UNPARSEABLE_GRACE - 1
    os.utime(p, (old, old))                            # a crash between O_EXCL and the write
    contender = LeaseLock(p, ttl=120, host="contender-host")
    assert contender.acquire() is True
    assert json.loads(p.read_text(encoding="utf-8"))["host"] == "contender-host"


def test_acquire_judges_the_record_it_read_not_a_re_read(tmp_path: Path, monkeypatch):
    # The holder's live record is read; then the holder releases before any second look. 0.14.2's
    # is_stale() re-read found nothing, called it stale, and reclaimed.
    p = tmp_path / LOCK_NAME
    holder = LeaseLock(p, ttl=120, host="holder-host")
    assert holder.acquire()
    live = json.loads(p.read_text(encoding="utf-8"))
    contender = LeaseLock(p, ttl=120, host="contender-host")
    reads = iter([live, None, None, None])
    monkeypatch.setattr(contender, "_read", lambda: next(reads))
    reclaims: list = []
    monkeypatch.setattr(contender, "_reclaim_stale", lambda now, judged: reclaims.append(now) or True)
    assert contender.acquire() is False
    assert reclaims == []


def test_a_read_that_finds_the_lock_gone_after_a_lost_create_is_retried(tmp_path: Path, monkeypatch):
    # The create race is lost, and by the next read the winner has released: retry, never reclaim.
    p = tmp_path / LOCK_NAME
    contender = LeaseLock(p, ttl=120, host="contender-host")
    monkeypatch.setattr(contender, "_read", lambda: None)
    monkeypatch.setattr(contender, "_try_exclusive_create", lambda now: False)
    reclaims: list = []
    monkeypatch.setattr(contender, "_reclaim_stale", lambda now, judged: reclaims.append(now) or True)
    assert contender.acquire() is False
    assert reclaims == []


# ---- the wave --------------------------------------------------------------------------------------

def test_a_wave_never_has_two_writers_inside_the_lease(tmp_path: Path, monkeypatch):
    inside, peak, lock = [0], [0], threading.Lock()
    real = Canon._write_batch

    def counted(self, nodes, merge):
        with lock:
            inside[0] += 1
            peak[0] = max(peak[0], inside[0])
        try:
            time.sleep(0.002)                          # some work inside, as a merge and an fsync take
            return real(self, nodes, merge)
        finally:
            with lock:
                inside[0] -= 1

    monkeypatch.setattr(Canon, "_write_batch", counted)
    for k in range(5):
        vault = tmp_path / f"wave-{k}"
        vault.mkdir()
        _, errors = _wave(vault)
        assert not errors, errors
    assert peak[0] == 1, f"{peak[0]} writers were inside the lease at once"   # 0.14.2: up to 5


def test_a_widened_handoff_never_leaves_a_lease_behind(tmp_path: Path, monkeypatch):
    # Widen the two windows the races need: the moment between O_EXCL and the record write, and the moment
    # between moving a lock aside and putting it back. 0.14.2 left a lease behind in every such wave.
    def slow_create(self, now):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(self.path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            return False
        time.sleep(0.03)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(self._record(now)))
        return True

    real_put_back = LeaseLock._put_back

    def slow_put_back(self, sidelined):                # since 0.38.8 a reclaim moves once, then puts back
        time.sleep(0.05)
        return real_put_back(self, sidelined)

    # A lease left behind is a lock record whose writer has gone: another writer reads it after its owner's
    # release() returned. The test watches every read for one rather than timing the wave (2026-12-11). On
    # Windows a wave can take seconds and leave nothing behind (a slow runner's ten `git` starts inside the
    # lease, or a ticket that a sharing violation kept from being deleted, which costs the queue its 4 s stall
    # valve), and the bound this test had, 4.8 s against a 6 s TTL, could not tell such a wave from a lease left
    # behind. A lease left behind shows at the first read that finds it, whatever the TTL, so the lease keeps
    # its default TTL, far above anything a writer spends in its turn by design.
    # The stamps come from perf_counter, never monotonic: before Python 3.13, monotonic() on Windows is
    # GetTickCount64, which moves in 15.6 ms steps, so a read begun just after a release took the same time and
    # went unseen (the canary failed so on CI's Windows 3.12 leg). A tie is never counted, since the read may
    # have begun first.
    clock = time.perf_counter
    released: dict[str, float] = {}                    # writer -> when its release() returned
    left: list[str] = []                               # reads that found a released writer's record
    real_release, real_read = LeaseLock.release, LeaseLock._read

    def release(self):
        real_release(self)
        released[self.host] = clock()

    def read(self):
        began = clock()
        rec = real_read(self)
        owner = rec.get("host") if rec else None
        gone = released.get(owner) if owner and owner != self.host else None
        if gone is not None and gone < began:
            left.append(f"{self.host} read {owner}'s record {began - gone:.3f}s after its release returned")
            raise AssertionError(left[-1])             # it would wait out the TTL: stop this writer now
        return rec

    monkeypatch.setattr(LeaseLock, "_try_exclusive_create", slow_create)
    monkeypatch.setattr(LeaseLock, "_put_back", slow_put_back)
    monkeypatch.setattr(LeaseLock, "release", release)
    monkeypatch.setattr(LeaseLock, "_read", read)

    # The watch is on the read acquire() makes: a record left by a writer that has released stops the next one.
    canary = tmp_path / "canary" / LOCK_NAME
    assert LeaseLock(canary, host="gone-host").acquire()
    released["gone-host"] = clock()
    with pytest.raises(AssertionError, match="read gone-host's record"):
        LeaseLock(canary, host="next-host").acquire()
    left.clear()

    for k in range(2):
        vault = tmp_path / f"wave-{k}"
        vault.mkdir()
        released.clear()
        wall, errors = _wave(vault)
        assert not left, f"wave {k} left a lease behind (it took {wall:.2f}s): " + "; ".join(left[:3])
        assert not errors, errors
        assert sorted(released) == sorted(f"writer-host-{i}" for i in range(10))   # every release was watched
        assert not (vault / LOCK_NAME).exists()
        assert {n.id for n in Canon(vault).all_nodes()} == {f"n{i}" for i in range(10)}
