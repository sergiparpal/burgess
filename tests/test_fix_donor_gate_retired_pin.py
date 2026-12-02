"""A retired donor pin is checked by the Burgess commit that vendored its tree (2026-12-02).

The I11 gate (`scripts/check_donors_clean.py`) looked for each donor's checkout beside Burgess and for the pinned
Stage-0 commit in it. Sproutgraph was unpublished in July 2026, so its local checkout was the only copy of the tree
at its pin, and once that copy was no longer kept the gate failed on every commit with "donor directory missing",
though nothing about the fusion had changed. Its pin is now `retired` in `scripts/donor_pins.json` and names its
`record`, Burgess's Stage 1 commit `7bf43db`, which vendored that tree. A retired pin passes when its record is a
commit of this repository, names the pin in its message and is reachable from `HEAD`. A live pin (Cambrian) is
checked as before: its checkout must exist and hold the pinned commit, reachable from the donor's `HEAD`.
"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
PINS = json.loads((REPO / "scripts" / "donor_pins.json").read_text(encoding="utf-8"))
PIN = "0123456789abcdef0123456789abcdef01234567"   # a donor pin for the temporary repositories


@pytest.fixture
def gate():
    spec = importlib.util.spec_from_file_location("kg_check_donors_clean", REPO / "scripts" / "check_donors_clean.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", *args],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def _repo(path: Path) -> Path:
    path.mkdir(parents=True)
    _git(path, "init", "-q")
    return path


def _commit(repo: Path, message: str) -> str:
    _git(repo, "commit", "-q", "--no-verify", "--allow-empty", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _run(gate, monkeypatch, capsys, root: Path, donors: dict) -> tuple[int, str, str]:
    pins = root.parent / "donor_pins.json"
    pins.write_text(json.dumps({"donors": donors}), encoding="utf-8")
    monkeypatch.setattr(gate, "REPO_ROOT", root)
    monkeypatch.setattr(gate, "PINS_FILE", pins)
    code = gate.main()
    out = capsys.readouterr()
    return code, out.out, out.err


def test_a_retired_pin_passes_on_the_commit_that_vendored_it(gate, monkeypatch, capsys, tmp_path):
    burgess = _repo(tmp_path / "burgess")
    _commit(burgess, "chore: stage 0")
    record = _commit(burgess, f"feat: vendored from Donor @ {PIN[:7]} via git archive")
    _commit(burgess, "fix: later work")
    # No `path`: a retired pin has no checkout to look for.
    code, out, err = _run(gate, monkeypatch, capsys, burgess,
                          {"Donor": {"sha": PIN, "retired": "2026-12-02", "record": record}})
    assert code == 0, err
    assert "Donor is retired (2026-12-02)" in out
    assert f"Burgess commit {record[:7]}, present and reachable" in out
    assert "donor Stage-0 provenance intact OK" in out


def test_a_retired_pin_without_a_record_fails(gate, monkeypatch, capsys, tmp_path):
    burgess = _repo(tmp_path / "burgess")
    _commit(burgess, f"feat: vendored @ {PIN[:7]}")
    code, _, err = _run(gate, monkeypatch, capsys, burgess, {"Donor": {"sha": PIN, "retired": "2026-12-02"}})
    assert code == 1
    assert "names no `record` commit" in err


def test_a_retired_pin_fails_when_its_record_is_not_in_the_repository(gate, monkeypatch, capsys, tmp_path):
    burgess = _repo(tmp_path / "burgess")
    _commit(burgess, f"feat: vendored @ {PIN[:7]}")
    code, _, err = _run(gate, monkeypatch, capsys, burgess,
                        {"Donor": {"sha": PIN, "retired": "2026-12-02", "record": "f" * 40}})
    assert code == 1
    assert "is not in this repository" in err


def test_a_retired_pin_fails_when_its_record_does_not_name_the_pin(gate, monkeypatch, capsys, tmp_path):
    burgess = _repo(tmp_path / "burgess")
    record = _commit(burgess, "feat: some other commit")
    code, _, err = _run(gate, monkeypatch, capsys, burgess,
                        {"Donor": {"sha": PIN, "retired": "2026-12-02", "record": record}})
    assert code == 1
    assert f"does not name the pin {PIN[:7]}" in err


def test_a_retired_pin_fails_when_its_record_is_not_reachable_from_head(gate, monkeypatch, capsys, tmp_path):
    burgess = _repo(tmp_path / "burgess")
    _commit(burgess, "chore: stage 0")
    _git(burgess, "checkout", "-q", "-b", "side")
    record = _commit(burgess, f"feat: vendored @ {PIN[:7]}")
    _git(burgess, "checkout", "-q", "-")                     # back on the first branch, without the record
    code, _, err = _run(gate, monkeypatch, capsys, burgess,
                        {"Donor": {"sha": PIN, "retired": "2026-12-02", "record": record}})
    assert code == 1
    assert "is not reachable from this repository's HEAD" in err


def test_a_live_pin_still_needs_its_checkout(gate, monkeypatch, capsys, tmp_path):
    burgess = _repo(tmp_path / "burgess")
    _commit(burgess, "chore: stage 0")
    code, _, err = _run(gate, monkeypatch, capsys, burgess, {"Donor": {"path": "../donor", "sha": PIN}})
    assert code == 1
    assert "donor directory missing" in err


def test_a_live_pin_and_a_retired_one_pass_together(gate, monkeypatch, capsys, tmp_path):
    donor = _repo(tmp_path / "donor")
    pin = _commit(donor, "stage-0 state")
    _commit(donor, "the donor's own later work")             # a live donor may move on (2026-07-29)
    burgess = _repo(tmp_path / "burgess")
    record = _commit(burgess, f"feat: vendored @ {PIN[:7]}")
    code, out, err = _run(gate, monkeypatch, capsys, burgess, {
        "Retired": {"sha": PIN, "retired": "2026-12-02", "record": record},
        "Live": {"path": "../donor", "sha": pin},
    })
    assert code == 0, err
    assert out.count("I11 gate:") == 2


def test_the_real_pins_retire_sproutgraph_on_its_vendoring_commit(gate):
    sproutgraph, cambrian = PINS["donors"]["Sproutgraph"], PINS["donors"]["Cambrian"]
    assert sproutgraph["sha"] == "17c406632bb547a4abca3a824d9ffdc577e83891"     # the identity never moves
    assert sproutgraph["retired"] == "2026-12-02"
    assert "path" not in sproutgraph                                            # no checkout is expected
    assert re.fullmatch(r"[0-9a-f]{40}", sproutgraph["record"])
    assert sproutgraph["record"].startswith("7bf43db")                          # Stage 1, the vendoring commit
    assert cambrian == {"path": "../cambrian", "sha": "a2adfa1d8b83c52ba17a79382811ea82012f8f99"}
    present = subprocess.run(
        ["git", "-C", str(REPO), "cat-file", "-e", f"{sproutgraph['record']}^{{commit}}"],
        capture_output=True,
    ).returncode == 0
    if not present:
        pytest.skip("a shallow clone (CI's) does not hold the Stage 1 commit")
    assert gate._check_record("Sproutgraph", sproutgraph["sha"], sproutgraph["record"]) is None
