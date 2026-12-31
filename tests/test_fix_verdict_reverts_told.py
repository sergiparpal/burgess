"""Regression pins for 0.38.34: the user is told when a verdict changed outside /burgess:kg-ground is undone, and
the merge question of a grounding pass is asked in the language of its report.

Both come from the end-to-end test of 2026-12-31. A verdict written by hand into canon/ was put back at the next
session (2 of 2), and the only trace was a line in provision.log: the sweep runs in a detached worker started by an
async SessionStart hook, and Claude Code shows the user nothing an async hook returns. The sweep now leaves what it
undid in `.kg-verdict-reverts.json`, and a PostToolUse hook shows it at the next Burgess call. The other finding was
the fixed line `Merge A and B? [y/N]`, at the end of a report written in Spanish.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from kg_engine.canon import Canon, GROUND_AUDIT, VERDICT_REVERTS
from kg_engine.model import EpistemicState, edge_id
from kg_engine.reconciler import Reconciler

REPO = Path(__file__).resolve().parents[1]
HOOK = REPO / "hooks" / "reverted-line.mjs"
NODE = shutil.which("node")
EID = edge_id("degree", "approximates", "importance")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not on PATH")


def _judged(engine, verdict: str | None) -> None:
    engine.kg_write({"edges": [{"source": "degree", "target": "importance", "relation": "approximates",
                                "span": "Degree approximates importance", "authored_by": "agent"}]})
    if verdict:
        engine.kg_ground(EID, verdict, by="agent", note="x")
    Reconciler(engine.canon).scan(full_sweep=True)


def _write_by_hand(canon: Canon, state: str) -> None:
    node = canon.read_node("degree")
    next(e for e in node.edges if e.id == EID).epistemic_state = EpistemicState(state)
    canon.write_one(node)


def _waiting(root: Path) -> list[dict]:
    path = Path(root) / VERDICT_REVERTS
    return json.loads(path.read_text(encoding="utf-8"))["reverts"] if path.exists() else []


# ---- the sweep -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("before, written, now", [
    (None, "grounded", "unverified"),          # a verdict nobody gave
    ("grounded", "rejected", "unverified"),    # another verdict over a recorded one
    ("rejected", "grounded", "rejected"),      # over a rejection, which stands (§1.7)
    ("rejected", "unverified", "rejected"),    # a rejection erased, restored
])
def test_a_sweep_leaves_what_it_undid(engine, before, written, now):
    _judged(engine, before)
    _write_by_hand(engine.canon, written)
    report = Reconciler(engine.canon).scan(full_sweep=True)
    assert report.requarantined == [EID]
    assert report.reverts == _waiting(engine.canon.root) == [{"id": EID, "written": written, "now": now}]
    assert next(e for e in engine.canon.all_edges() if e.id == EID).epistemic_state.value == now


def test_a_node_is_told_too(engine):
    _judged(engine, None)
    node = engine.canon.read_node("degree")
    node.epistemic_state = EpistemicState.GROUNDED
    engine.canon.write_one(node)
    Reconciler(engine.canon).scan(full_sweep=True)
    assert _waiting(engine.canon.root) == [{"id": "degree", "written": "grounded", "now": "unverified"}]


def test_a_sweep_that_undoes_nothing_leaves_no_file(engine):
    _judged(engine, "grounded")
    _write_by_hand(engine.canon, "unverified")     # a grounding may be taken back by hand
    assert Reconciler(engine.canon).scan(full_sweep=True).reverts == []
    assert not (Path(engine.canon.root) / VERDICT_REVERTS).exists()


def test_what_nobody_was_told_yet_is_kept_once_per_claim(engine):
    root = Path(engine.canon.root)
    _judged(engine, None)
    other = {"id": "another", "written": "grounded", "now": "unverified"}
    (root / VERDICT_REVERTS).write_text(json.dumps({"reverts": [
        other, {"id": EID, "written": "failed", "now": "unverified"}]}), encoding="utf-8")
    _write_by_hand(engine.canon, "grounded")
    Reconciler(engine.canon).scan(full_sweep=True)
    assert _waiting(root) == [other, {"id": EID, "written": "grounded", "now": "unverified"}]


@pytest.mark.parametrize("left", ["not json", "[]", '{"reverts": null}', '{"reverts": [1]}', "{}"])
def test_a_file_it_cannot_read_is_replaced(engine, left):
    root = Path(engine.canon.root)
    _judged(engine, None)
    (root / VERDICT_REVERTS).write_text(left, encoding="utf-8")
    _write_by_hand(engine.canon, "grounded")
    Reconciler(engine.canon).scan(full_sweep=True)
    assert [r["id"] for r in _waiting(root)] == [EID]


def test_a_note_that_could_not_be_written_is_not_told_as_undone(engine, monkeypatch):
    _judged(engine, None)
    _write_by_hand(engine.canon, "grounded")

    def refuse(node):
        raise OSError("read-only")

    with monkeypatch.context() as m:
        m.setattr(engine.canon, "write_one", refuse)
        report = Reconciler(engine.canon).scan(full_sweep=True)
    assert report.requarantined == [EID] and report.reverts == [] and _waiting(engine.canon.root) == []
    Reconciler(engine.canon).scan(full_sweep=True)     # the next sweep undoes it, and says so
    assert [r["id"] for r in _waiting(engine.canon.root)] == [EID]


def test_the_message_is_left_as_soon_as_the_notes_are_corrected(engine, monkeypatch):
    # No later sweep sees a corrected note again, so a sweep that dies saving its state must have left the message.
    _judged(engine, None)
    _write_by_hand(engine.canon, "grounded")

    def die(self, state):
        raise KeyboardInterrupt

    monkeypatch.setattr(Reconciler, "_save_state", die)
    with pytest.raises(KeyboardInterrupt):
        Reconciler(engine.canon).scan(full_sweep=True)
    assert [r["id"] for r in _waiting(engine.canon.root)] == [EID]


def test_a_busy_vault_does_not_break_the_sweep(engine, monkeypatch):
    _judged(engine, None)
    recon = Reconciler(engine.canon)

    def busy():
        raise RuntimeError("canon vault is locked by another live session")

    monkeypatch.setattr(engine.canon, "acquire_lock", busy)
    recon._note_reverts([{"id": EID, "written": "grounded", "now": "unverified"}])
    assert _waiting(engine.canon.root) == []


def test_the_file_stays_out_of_git(engine):
    _judged(engine, None)
    exclude = (Path(engine.canon.root) / ".git" / "info" / "exclude").read_text(encoding="utf-8").split()
    assert f"{VERDICT_REVERTS}*" in exclude         # `*`: the hook claims the file under another name
    assert f"{VERDICT_REVERTS}*" in (REPO / ".gitignore").read_text(encoding="utf-8").split()


# ---- the hook ------------------------------------------------------------------------------------------------------

def _hook(project, payload=None) -> subprocess.CompletedProcess:
    data = payload if isinstance(payload, str) else json.dumps(payload or {"tool_name": "x", "tool_response": []})
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project) if project else ""}
    return subprocess.run([NODE, str(HOOK)], input=data, capture_output=True, text=True, encoding="utf-8", env=env,
                          timeout=30)


def _line(out: subprocess.CompletedProcess) -> str:
    assert out.returncode == 0, out.stderr
    message = json.loads(out.stdout)
    assert list(message) == ["systemMessage"]       # the user's alone: nothing here reaches the model
    return message["systemMessage"]


def _leave(root: Path, *reverts, ledger: bool = True) -> Path:
    root.mkdir(exist_ok=True)
    items = [dict(zip(("id", "written", "now"), r)) for r in reverts]
    (root / VERDICT_REVERTS).write_text(json.dumps({"reverts": items}, ensure_ascii=False), encoding="utf-8")
    if ledger:
        (root / GROUND_AUDIT).write_text("{}\n", encoding="utf-8")
    return root


@needs_node
def test_the_user_is_told_once(engine):
    _judged(engine, "rejected")
    _write_by_hand(engine.canon, "grounded")
    Reconciler(engine.canon).scan(full_sweep=True)
    root = Path(engine.canon.root)
    assert _line(_hook(root)) == (
        f"Burgess undid 1 change of verdict that it has no record of making: {EID} (written grounded, now rejected). "
        "Only /burgess:kg-ground sets a verdict, so one written in the files of canon/ does not stay. "
        f"To have a rejected claim judged again, type: /burgess:kg-ground --rejudge {EID}")
    again = _hook(root)
    assert again.returncode == 0 and again.stdout == ""
    assert not list(root.glob(f"{VERDICT_REVERTS}*"))


@needs_node
def test_each_state_gets_its_own_advice(tmp_path):
    line = _line(_hook(_leave(tmp_path / "p", ("e_a__grounds__b", "grounded", "unverified"),
                              ("idea-ñ", "unverified", "rejected"), ("e_a__attacked-by__c", "grounded", "failed"))))
    assert line.startswith("Burgess undid 3 changes of verdict that it has no record of making: "
                           "e_a__grounds__b (written grounded, now unverified), idea-ñ (written unverified, now "
                           "rejected), e_a__attacked-by__c (written grounded, now failed). ")
    assert "What is unverified waits for the next /burgess:kg-ground." in line
    assert "--rejudge" not in line                  # it takes no node, and never a failed claim


@needs_node
def test_a_long_list_is_cut_and_counted(tmp_path):
    line = _line(_hook(_leave(tmp_path / "p", *[(f"e_{i}", "grounded", "rejected") for i in range(500)])))
    assert "undid 500 changes" in line and "e_4 (written grounded, now rejected) and 495 more." in line
    assert line.endswith("--rejudge e_0 e_1 e_2 e_3 e_4") and "e_5" not in line and len(line) < 800


@needs_node
def test_a_copy_without_its_record_says_what_to_copy(engine, tmp_path):
    # A git clone has no ledger (it is ignored), so its first sweep resets every verdict. The line says what to copy,
    # and copying it does bring them back.
    _judged(engine, "rejected")
    original, copy = Path(engine.canon.root), tmp_path / "copy"
    shutil.copytree(original / "canon", copy / "canon")
    Reconciler(Canon(copy)).scan(full_sweep=True)
    assert _waiting(copy) == [{"id": EID, "written": "rejected", "now": "unverified"}]
    line = _line(_hook(copy))
    assert (f"This project has no grounding record ({GROUND_AUDIT}): if the graph is a copy, copy that file and "
            "canon/ again from the original, and open a new session. Otherwise, what is unverified waits for the "
            "next /burgess:kg-ground.") in line
    shutil.copytree(original / "canon", copy / "canon", dirs_exist_ok=True)
    shutil.copy(original / GROUND_AUDIT, copy / GROUND_AUDIT)
    assert Reconciler(Canon(copy)).scan(full_sweep=True).reverts == []
    assert next(e for e in Canon(copy).all_edges() if e.id == EID).epistemic_state.value == "rejected"


@needs_node
def test_a_subagents_call_leaves_the_line_for_the_user(tmp_path):
    root = _leave(tmp_path / "p", ("e_a", "grounded", "unverified"))
    out = _hook(root, {"agent_id": "a1", "agent_type": "burgess:kg-grounder", "tool_response": []})
    assert out.returncode == 0 and out.stdout == ""
    assert "e_a" in _line(_hook(root))


@needs_node
def test_calls_that_end_together_show_it_once(tmp_path):
    root = _leave(tmp_path / "p", ("e_a", "grounded", "unverified"))
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(root)}
    procs = [subprocess.Popen([NODE, str(HOOK)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)
             for _ in range(6)]
    for p in procs:
        p.stdin.write(b"{}")
        p.stdin.flush()
    outs = [p.communicate(timeout=30)[0] for p in procs]
    assert [bool(o) for o in outs].count(True) == 1 and all(p.returncode == 0 for p in procs)


@needs_node
@pytest.mark.parametrize("content", [None, "not json", "[]", "{}", '{"reverts": []}', '{"reverts": [1, {"id": "e_a"}]}'])
def test_the_hook_stays_silent_otherwise(tmp_path, content):
    if content is not None:
        (tmp_path / VERDICT_REVERTS).write_text(content, encoding="utf-8")
    for project, payload in ((tmp_path, None), (tmp_path, "not json at all"), (None, None)):
        out = _hook(project, payload)
        assert out.returncode == 0 and out.stdout == "", (out.stdout, out.stderr)


def test_the_hook_runs_for_every_command():
    hooks = json.loads((REPO / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    (entry,) = [e for e in hooks["PostToolUse"] if "reverted-line.mjs" in e["hooks"][0]["command"]]
    (hook,) = entry["hooks"]
    assert hook == {"type": "command", "command": 'node "${CLAUDE_PLUGIN_ROOT}/hooks/reverted-line.mjs"', "timeout": 5}
    # Letters, digits, `_` and `|` alone make a list of exact names (Claude Code reads anything else as a pattern).
    assert re.fullmatch(r"[A-Za-z0-9_|]+", entry["matcher"])
    names = entry["matcher"].split("|")
    server = (REPO / "scripts" / "kg_engine" / "server.py").read_text(encoding="utf-8")
    for name in names:
        tool = name.removeprefix("mcp__plugin_burgess_burgess__")
        assert tool != name and f"def {tool}(" in server, name
    for command in (REPO / "commands").glob("kg-*.md"):
        allowed = re.search(r"^allowed-tools: (.*)$", command.read_text(encoding="utf-8"), re.M).group(1).split(", ")
        assert set(allowed) & set(names), command.name
    source = HOOK.read_text(encoding="utf-8")
    assert f'const REVERTS = "{VERDICT_REVERTS}";' in source and f'const LEDGER = "{GROUND_AUDIT}";' in source


# ---- the merge question --------------------------------------------------------------------------------------------

def test_the_merge_question_is_asked_in_the_reports_language():
    text = (REPO / "commands" / "kg-ground.md").read_text(encoding="utf-8")
    stage = " ".join(text.split("## §Stage 6", 1)[1].split("## Invariants", 1)[0].split())
    assert "```" not in stage                       # no fixed line to copy
    assert "Ask it in the language of the report" in stage
    assert "Give the exact replies to type" in stage
    assert "keep the nodes separate**: merge nothing unless the user's reply says so" in stage
    manual = (REPO / "docs" / "COMMANDS.md").read_text(encoding="utf-8")
    assert "[y/N]" not in manual and "in the language of the report" in " ".join(manual.split())
