"""The idea engine's state lock: a wait ends at its timeout, and nobody removes a lock that is not theirs.

Through 0.38.14 the lock was an empty dir, and a steal or a release went by its path alone (2026-12-17, DECISIONS.md).

* A steal that could not move the abandoned dir aside was tried again at once, with no look at the deadline and no
  sleep, for as long as the obstacle lasted. The MCP server runs its tools on the thread that answers every call, so a
  ``kg_diverge_*`` call caught there kept all of them waiting, the graph's included. Two things were in its way: a dir
  with the name it moved to, left by an earlier steal, and on Windows another program that has the lock dir open.
* A steal took whatever sat at the path by then, also a lock taken since it had judged the old one.
* A holder that stayed past ``_LOCK_STALE`` removed, when it left, the lock of whoever had stolen its own.

Nothing here waits or races. The clock is the tests' own and moves by the lock's sleeps alone; a wait that looks at the
lock ``_Clock.LOOKS`` times without sleeping fails the test there, where the loop it replays would hang the suite. Where
two processes must meet at one step, the second runs from a hook on that step, inside the first one's call.
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path

import pytest

from kg_engine.divergence import state

DEAD = "0badc0de"     # the token of a holder that died inside
OTHER = "feedbeef"    # the token of another process, placed by hand


class _Clock:
    """``time`` for state.py."""

    LOOKS = 1000

    def __init__(self):
        self.slept = 0.0
        self.looks = 0
        self.on_sleep = lambda: None

    def monotonic(self):
        return self.slept

    def time(self):
        self.looks += 1
        if self.looks > self.LOOKS:
            raise AssertionError(f"{self.LOOKS} looks at the lock without a sleep: this wait never ends")
        return time.time() + self.slept

    def sleep(self, secs):
        self.slept += secs
        self.looks = 0
        self.on_sleep()


@pytest.fixture
def clock(monkeypatch):
    c = _Clock()
    monkeypatch.setattr(state, "time", c)
    return c


@pytest.fixture
def target(tmp_path):
    return tmp_path / "pins.json"


@pytest.fixture
def lock(target):
    return target.with_name("pins.json.lock")


def _age(lock: Path) -> None:
    old = time.time() - state._LOCK_STALE - 60
    os.utime(lock, (old, old))


def _abandon(lock: Path, token: str | None) -> None:
    """The lock of a process that died inside it. Without a token, an earlier version's, or one that died before it."""
    lock.mkdir()
    if token:
        (lock / token).touch()
    _age(lock)


abandoned = pytest.mark.parametrize("token", [DEAD, None], ids=["with a token", "empty"])


def _of_lock(path, lock: Path) -> bool:
    return Path(path) == lock or Path(path).parent == lock


STEPS = ("replace", "unlink", "utime", "rmdir")  # what changes the lock at its path, through 0.38.14 or since


def _refuse(monkeypatch, lock: Path, clock: _Clock, steps=(*STEPS, "touch"), until: float = float("inf")) -> None:
    """These steps fail on the lock and on what is inside it, until the waits have slept for this long."""
    def refused(real):
        def call(path, *args, **kwargs):
            if _of_lock(path, lock) and clock.slept < until:
                raise PermissionError(13, "The file is being used by another process")
            return real(path, *args, **kwargs)
        return call

    for name in steps:
        owner = Path if name == "touch" else state.os
        monkeypatch.setattr(owner, name, refused(getattr(owner, name)))


def _before_the_steal(monkeypatch, lock: Path, act) -> None:
    """Runs ``act`` once, right before the first step that changes anything of the lock at its path."""
    pending = [act]

    def hooked(name):
        real = getattr(os, name)

        def call(path, *args, **kwargs):
            if pending and _of_lock(path, lock):
                pending.pop()()
            return real(path, *args, **kwargs)
        return call

    for name in STEPS:
        monkeypatch.setattr(state.os, name, hooked(name))


def _hook_touch(monkeypatch, *, before=lambda path: None, after=lambda path: None) -> None:
    real = Path.touch

    def touch(self, *args, **kwargs):
        before(self)
        real(self, *args, **kwargs)
        after(self)

    monkeypatch.setattr(Path, "touch", touch)


# -- a wait ends ------------------------------------------------------------- #

@abandoned
def test_a_wait_ends_at_its_timeout_whatever_stops_the_steal(monkeypatch, clock, caplog, target, lock, token):
    _abandon(lock, token)
    _refuse(monkeypatch, lock, clock)
    with caplog.at_level(logging.WARNING, logger=state.__name__):
        with state._file_lock(target):
            waited = clock.slept
    assert waited == pytest.approx(state._LOCK_TIMEOUT, abs=1.5 * state._LOCK_POLL)
    assert "proceeding unlocked" in caplog.text
    assert "being used by another process" in caplog.text, "the log says what was in the way"
    assert lock.is_dir(), "a lock this wait never took is not its to remove"


@abandoned
def test_the_steal_is_tried_at_every_poll_and_lands_once_nothing_stops_it(monkeypatch, clock, target, lock, token):
    _abandon(lock, token)
    _refuse(monkeypatch, lock, clock, until=2.5 * state._LOCK_POLL)
    with state._file_lock(target):
        assert clock.slept == pytest.approx(3 * state._LOCK_POLL), "a steal that did not land is one more wait"
        assert lock.is_dir()
    assert not lock.exists()


@abandoned
def test_an_abandoned_dir_that_another_program_has_open_is_taken_over_all_the_same(monkeypatch, clock, caplog, target,
                                                                                   lock, token):
    """On Windows such a dir can neither move nor go, and what is inside it can (measured with a dir that another
    process had as its cwd)."""
    _abandon(lock, token)
    _refuse(monkeypatch, lock, clock, steps=("replace", "rmdir"))
    with caplog.at_level(logging.WARNING, logger=state.__name__):
        with state._file_lock(target):
            assert clock.slept == 0
            assert len(os.listdir(lock)) == 1
    assert not caplog.text


@abandoned
def test_a_date_that_cannot_be_renewed_does_not_stop_the_steal(monkeypatch, clock, target, lock, token):
    _abandon(lock, token)
    _refuse(monkeypatch, lock, clock, steps=("utime",))
    with state._file_lock(target):
        assert clock.slept == 0
    assert not lock.exists()


@abandoned
def test_a_dir_an_earlier_version_left_aside_is_in_nobodys_way(clock, target, lock, token):
    leftover = lock.with_name(f"{lock.name}.stale-{os.getpid()}")  # the name every steal of a process had until 0.38.14
    leftover.mkdir()
    (leftover / "kept").touch()
    _abandon(lock, token)
    with state._file_lock(target):
        assert clock.slept == 0
        assert lock.is_dir()
    assert list(target.parent.iterdir()) == [leftover], "the steal leaves nothing of its own behind"


# -- nobody removes a lock that is not theirs --------------------------------- #

@abandoned
def test_a_steal_does_not_take_a_lock_taken_since_it_judged_the_old_one(monkeypatch, clock, target, lock, token):
    """Both see the abandoned lock. The first takes it over while the second is about to."""
    _abandon(lock, token)
    first = state._file_lock(target)
    _before_the_steal(monkeypatch, lock, first.__enter__)
    with state._file_lock(target):
        assert clock.slept >= state._LOCK_TIMEOUT, "the second went in beside the first"
        assert lock.is_dir(), "the second removed the first one's lock"
    assert lock.is_dir()
    first.__exit__(None, None, None)
    assert not lock.exists(), "the first still knew its lock for its own"


def test_a_holder_that_outstays_the_stale_age_leaves_the_next_ones_lock_alone(clock, target, lock):
    outstayed = state._file_lock(target)
    outstayed.__enter__()
    _age(lock)
    with state._file_lock(target):
        assert clock.slept == 0, "a lock past the stale age is stolen"
        outstayed.__exit__(None, None, None)
        assert lock.is_dir(), "the holder that left removed the lock of the one that is inside"
    assert not lock.exists()


def test_a_lock_stolen_before_its_token_was_in_is_not_taken_back(monkeypatch, clock, target, lock):
    """The first stops for longer than the stale age between its dir and its token, which then lands in the dir of the
    process that took over. Only the look at the end tells the first that it is not alone."""
    second = state._file_lock(target)

    def taken_over(path, pending=[second.__enter__]):
        if pending:
            _age(lock)
            pending.pop()()

    _hook_touch(monkeypatch, before=taken_over)
    with state._file_lock(target):
        assert clock.slept >= state._LOCK_TIMEOUT, "the first went in beside the second"
        assert len(os.listdir(lock)) == 1, "a token that is not alone goes away again"
    second.__exit__(None, None, None)
    assert not lock.exists()


def test_a_token_that_lands_after_the_age_was_judged_stops_the_steal(monkeypatch, clock, target, lock):
    """The names are read before the age. The other way round, this token would be among the names of the old lock."""
    _abandon(lock, None)
    real, pending = os.stat, [OTHER]

    def stat(path, *args, **kwargs):
        seen = real(path, *args, **kwargs)
        if pending and isinstance(path, (str, Path)) and Path(path) == lock:
            (lock / pending.pop()).touch()
        return seen

    monkeypatch.setattr(state.os, "stat", stat)
    with state._file_lock(target):
        assert not pending
        assert os.listdir(lock) == [OTHER], "the steal took a lock it had not judged"
        assert clock.slept >= state._LOCK_TIMEOUT


def test_a_steal_that_comes_late_leaves_alone_a_dir_that_waits_for_its_token(monkeypatch, clock, target, lock):
    _abandon(lock, DEAD)
    _before_the_steal(monkeypatch, lock, lambda: os.unlink(lock / DEAD))  # another takes over; its token is to come
    with state._file_lock(target):
        assert clock.slept >= state._LOCK_TIMEOUT, "the steal took a dir that another process had just taken over"
        assert lock.is_dir()


def test_the_age_of_a_lock_that_was_taken_over_starts_again(monkeypatch, clock, target, lock):
    """Here a change inside a dir does not renew its date, as on some file systems (FAT)."""
    def keeps_its_date(change):
        def call(path, *args, **kwargs):
            before = os.stat(lock).st_mtime_ns
            change(path, *args, **kwargs)
            os_utime(lock, ns=(before, before))
        return call

    os_utime = os.utime
    _abandon(lock, DEAD)
    monkeypatch.setattr(state.os, "unlink", keeps_its_date(os.unlink))
    monkeypatch.setattr(Path, "touch", keeps_its_date(Path.touch))
    with state._file_lock(target):
        assert clock.slept == 0
        with state._file_lock(target):
            assert clock.slept >= state._LOCK_TIMEOUT, "the next process found this lock abandoned too"


def test_an_attempt_that_cannot_write_its_token_leaves_no_dir_behind(monkeypatch, clock, target, lock):
    def full_once(path, pending=[OSError(28, "No space left on device")]):
        if pending:
            raise pending.pop()

    _hook_touch(monkeypatch, before=full_once)
    with state._file_lock(target):
        assert clock.slept == pytest.approx(state._LOCK_POLL)
    assert not lock.exists()


def test_no_two_attempts_share_a_token(monkeypatch, clock, target, lock):
    """A steal that judged a token and then stopped would remove it here again, were it used for a later attempt."""
    tokens = []

    def meets_another(path):
        tokens.append(path.name)
        if len(tokens) == 1:
            os.close(os.open(lock / OTHER, os.O_CREAT | os.O_WRONLY))

    def the_other_leaves():
        os.unlink(lock / OTHER)
        os.rmdir(lock)

    _hook_touch(monkeypatch, after=meets_another)
    clock.on_sleep = the_other_leaves
    with state._file_lock(target):
        assert clock.slept == pytest.approx(state._LOCK_POLL), "two tokens in one dir: the one that sees it waits"
        assert os.listdir(lock) == tokens[1:]
    assert len(set(tokens)) == 2


def test_files_the_system_adds_do_not_count(monkeypatch, clock, target, lock):
    """macOS keeps the extended attributes of a file in a ``._<name>`` beside it on a volume that has none, and removes
    the two together. Neither the look nor a steal may stumble over it."""
    real_unlink, real_listdir = os.unlink, os.listdir

    def companion(path):
        return os.path.join(os.path.dirname(path), "._" + os.path.basename(path))

    def unlink(path, *args, **kwargs):
        real_unlink(path, *args, **kwargs)
        if os.path.exists(companion(path)):
            real_unlink(companion(path))

    def add_companion(path):
        if not path.name.startswith("._"):
            os.close(os.open(companion(path), os.O_CREAT | os.O_WRONLY))

    _hook_touch(monkeypatch, after=add_companion)
    monkeypatch.setattr(state.os, "unlink", unlink)
    monkeypatch.setattr(state.os, "listdir", lambda path: sorted(real_listdir(path), reverse=True))
    _abandon(lock, DEAD)
    assert len(real_listdir(lock)) == 2
    for _ in range(2):  # over the abandoned lock, then with nothing in the way
        with state._file_lock(target):
            assert clock.slept == 0
            assert len(real_listdir(lock)) == 2
        assert not lock.exists()


# -- beside a session that still runs an earlier version --------------------- #

def test_an_earlier_versions_empty_lock_is_waited_for(clock, target, lock):
    lock.mkdir()
    clock.on_sleep = lambda: clock.slept > 2.5 * state._LOCK_POLL and lock.exists() and lock.rmdir()
    with state._file_lock(target):
        assert clock.slept == pytest.approx(3 * state._LOCK_POLL)


def test_an_earlier_versions_release_does_not_remove_a_lock_that_is_held(clock, target, lock):
    with state._file_lock(target):
        with pytest.raises(OSError):
            lock.rmdir()  # what its release did, whoever had the lock by then
        assert lock.is_dir()
    assert not lock.exists()
