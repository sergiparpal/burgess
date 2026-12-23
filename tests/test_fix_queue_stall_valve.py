"""0.38.23: the lease queue's stall valve no longer fires on a queue that is moving.

A writer that finds the lease held takes a ticket and waits its turn (`Canon._acquire_lease_blocking`). If its place
in the queue does not improve for `LOCK_QUEUE_STALL_SECS` (4 s), it stops trusting the queue and finishes on the
unfair loop: that valve is what keeps a wedged queue from failing a write. Through 0.38.22 the place was compared with
the best place ever seen. A first listing can miss tickets stamped before ours that are still being written; it shows
a better place than the real one, and the moves up that follow never beat it, so the valve fired 4 s after the first
listing on a queue that was moving. In 300 loaded waves on Windows (2026-12-11) all 8 unfair-loop entries were this:
a first place of 1 or 2, then 5 to 7, then steady progress.

Now a ticket ahead that the waiter had not listed before, appearing within `LOCK_QUEUE_STALL_SECS` of its first
listing, moves the baseline to the place listed then. A ticket stamped before ours that lands later than that window
(another host whose clock is behind) leaves the valve as it was.

These tests replay the queue step by step on a simulated clock: no thread, no wall time.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

import kg_engine.canon as canon_mod
from kg_engine.canon import Canon


class Clock:
    """A clock that moves only when the code under test sleeps."""

    def __init__(self) -> None:
        self.t = 0.0

    def monotonic(self) -> float:
        return self.t

    def time(self) -> float:
        return 1_800_000_000.0 + self.t

    def sleep(self, s: float) -> None:
        self.t += max(0.0, s)


class Queue:
    """A scripted queue: `steps` are (from_time, names ahead of our ticket), the last one in force."""

    def __init__(self, clock: Clock, steps) -> None:
        self.clock = clock
        self.steps = sorted(steps)

    def ahead(self) -> list:
        names: list = []
        for at, listed in self.steps:
            if self.clock.t >= at:
                names = list(listed)
        return names

    def position(self, ticket, now=None, *, probe=True, ahead=None):
        names = self.ahead()
        if ahead is not None:
            ahead.extend(names)
        return len(names)


def _names(*stamps) -> list:
    return [f"{s:020d}-host-1-0000000{i}.json" for i, s in enumerate(stamps)]


@pytest.fixture
def rig(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    clock = Clock()
    monkeypatch.setattr(canon_mod, "time", SimpleNamespace(monotonic=clock.monotonic, time=clock.time,
                                                           sleep=clock.sleep))
    c = Canon(tmp_path)
    c.lock.host = "writer-host"
    c.lock_acquire_timeout = 30.0
    calls = {"unfair": None}

    def unfair(deadline):
        calls["unfair"] = clock.t
        return True

    monkeypatch.setattr(c, "_acquire_lease_unfair", unfair)

    def run(steps, free_from=0.0):
        q = Queue(clock, steps)
        monkeypatch.setattr(c.lock, "queue_position", q.position)
        # The lease is held at the first (fast-path) attempt, and free once our ticket is at the front and
        # `free_from` has passed (the holder that no ticket shows is done).
        attempts = {"n": 0}

        def acquire():
            attempts["n"] += 1
            return attempts["n"] > 1 and not q.ahead() and clock.t >= free_from

        monkeypatch.setattr(c.lock, "acquire", acquire)
        assert c._acquire_lease_blocking()
        return SimpleNamespace(unfair=calls["unfair"], at=clock.t)

    return run


ONE = _names(5)
SIX = _names(1, 2, 3, 4, 5, 6)


def _moving(late_at=0.05, step=0.9):
    """The field case: one ticket listed first, five stamped earlier land 50 ms later, then one leaves every 0.9 s."""
    steps = [(0.0, ONE[:1]), (late_at, SIX)]
    for k in range(1, 7):
        steps.append((late_at + step * k, SIX[k:]))
    return steps


def test_a_moving_queue_after_late_tickets_keeps_its_order(rig):
    got = rig(_moving())
    assert got.unfair is None, f"the valve fired at {got.unfair:.2f}s on a moving queue"
    assert got.at == pytest.approx(0.05 + 0.9 * 6, abs=0.3), got.at  # served in its turn


def test_late_tickets_behind_an_empty_first_listing(rig):
    """A first listing with no one ahead (the lease still held) is a baseline too: late tickets move it."""
    steps = [(0.0, []), (0.05, SIX)] + [(0.05 + 0.9 * k, SIX[k:]) for k in range(1, 7)]
    got = rig(steps, free_from=0.05 + 0.9 * 6)
    assert got.unfair is None, f"the valve fired at {got.unfair:.2f}s on a moving queue"
    assert got.at == pytest.approx(0.05 + 0.9 * 6, abs=0.3)


def test_a_wedged_queue_still_degrades(rig):
    got = rig([(0.0, SIX)])
    assert got.unfair is not None
    assert canon_mod.LOCK_QUEUE_STALL_SECS < got.unfair < canon_mod.LOCK_QUEUE_STALL_SECS + 0.5


def test_late_tickets_then_a_wedge_still_degrade(rig):
    """The baseline moves to the place listed once the late tickets land; a queue that then stops still trips."""
    got = rig([(0.0, ONE[:1]), (0.05, SIX)])
    assert got.unfair is not None
    assert 0.05 + canon_mod.LOCK_QUEUE_STALL_SECS < got.unfair < 0.05 + canon_mod.LOCK_QUEUE_STALL_SECS + 0.5


def test_a_ticket_ahead_after_the_window_does_not_move_the_baseline(rig):
    """A ticket stamped before ours that lands after the window (a host whose clock is behind) changes nothing."""
    stall = canon_mod.LOCK_QUEUE_STALL_SECS
    got = rig([(0.0, ONE[:1]), (stall + 1.0, _names(1, 5))])
    assert got.unfair is not None
    assert stall < got.unfair < stall + 0.5


def test_a_moving_queue_without_late_tickets_is_unchanged(rig):
    steps = [(0.0, SIX)] + [(0.9 * k, SIX[k:]) for k in range(1, 7)]
    got = rig(steps)
    assert got.unfair is None
    assert got.at == pytest.approx(0.9 * 6, abs=0.3)


def test_queue_position_lists_the_tickets_ahead(tmp_path: Path):
    a = Canon(tmp_path)
    a.lock.host = "host-a"
    b = Canon(tmp_path)
    b.lock.host = "host-b"
    first = a.lock.enqueue()
    mine = b.lock.enqueue()
    listed: list = []
    assert b.lock.queue_position(mine, probe=False, ahead=listed) == 1
    assert listed == [first.name]
    listed = []
    assert a.lock.queue_position(first, ahead=listed) == 0 and listed == []
