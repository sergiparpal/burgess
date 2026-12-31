"""0.36.3: the plugin itself tells the user what a build is building, as soon as its plan returns.

Field cases (Windows, Claude Code 2.1.337, Opus 5.5, interactive sessions). From 0.36.1 the orchestrator said what
it was building in the line that ended the first wave's message. Each extractor starts as soon as its Agent call is
written, about 7 s apart, so by the end of the wave's calls the first extractors had often reported, and their notices
came with the calls' results.
- In the first field build on 0.36.1, five of six had reported before that line, and the orchestrator answered them
  («Cinco de seis extractores de la primera ola han vuelto»).
- 0.36.2 asked for the line first even then. In its first field build, an `--again` of nine short sections, §1, §2
  and §3 had reported, and the orchestrator answered them again («§1 sin nada nuevo (registrada); §2 y §3 escribieron
  2 aristas cada una»).
- Both builds said what they were building only in their report. A draft asking for the line before the wave's calls
  failed four of four headless checks: the line stayed in the model's thinking.

So the line is code now. The first plan of a build with something to extract carries `announce`, one line the
engine writes. A PostToolUse hook on `kg_build_plan` (`hooks/build-line.mjs`) hands it to Claude Code as its
`systemMessage`, which Claude Code shows the user and not the model. A probe on Claude Code 2.1.337 showed that the
hook gets the MCP tool's result as its content blocks, and that the message reaches the stream as `system/
informational` («PostToolUse:mcp__plugin_burgess_burgess__kg_build_plan says: …»). That happens when the plan
returns, before the orchestrator writes anything or launches an extractor. A progress probe (`since`) carries no
`announce`, and the command tells the orchestrator not to repeat it.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
HOOK = REPO / "hooks" / "build-line.mjs"
BUILD = (REPO / "commands" / "kg-build.md").read_text(encoding="utf-8")
NODE = shutil.which("node")
NOTE = "".join(f"## {i}. Sección {i}\n\nLa afirmación {i} sostiene la {i + 1}.\n\n" for i in range(1, 8))


def _flat(text: str) -> str:
    return " ".join(text.split())


@pytest.fixture
def eng(vault: Path, tmp_path: Path) -> KGEngine:
    notes = tmp_path / "notas"
    notes.mkdir()
    (notes / "nota.md").write_text(NOTE, encoding="utf-8")
    return KGEngine(vault, source_path=notes, pack_path=PACK)


# ---- the engine's line ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("arguments,configured,origin", [
    ("6", "", "wave size from the command line"),
    ("", "6", "wave size from the extract_wave_size option"),
    ("", "", "the default wave size"),
])
def test_a_first_plan_announces_what_the_build_builds(eng, arguments, configured, origin):
    plan = eng.kg_build_plan(arguments, configured)
    assert plan["ok"] and plan["waves"] == 2, plan
    assert plan["announce"] == f"Burgess is building nota.md: 7 sections to extract, in 2 waves of 6 ({origin})."


def test_a_progress_probe_announces_nothing(eng):
    first = eng.kg_build_plan("6", "")
    probe = eng.kg_build_plan("6", "", since=first["planned_at"])
    assert "announce" in first and "announce" not in probe


def test_a_plan_with_nothing_to_extract_announces_nothing(eng):
    assert "announce" not in eng.kg_build_plan("--leads", "6")          # no pending leads: no wave
    assert KGEngine._announce({"ok": True, "waves": 0, "files": []}) is None
    assert KGEngine._announce({"ok": False, "waves": 2}) is None


def _row(i: int, **extra) -> dict:
    return {"section": i, "title": f"{i}. T", "chars": 10, "covered": False, **extra}


def test_the_line_says_again_changed_long_sections_and_many_files():
    again = {"ok": True, "again": True, "sections_uncovered": 0, "sections_changed": 9, "waves": 2, "wave_size": 6,
             "wave_size_from": "option",
             "files": [{"file": "fronteras.md", "sections": [
                 _row(i, covered=True, changed={"again": True, "units": 3}) for i in range(1, 10)]}]}
    assert KGEngine._announce(again) == ("Burgess is reading fronteras.md again (--again): 9 sections to extract, "
                                         "in 2 waves of 6 (wave size from the extract_wave_size option).")
    changed = {"ok": True, "sections_uncovered": 1, "sections_changed": 2, "waves": 1, "wave_size": 6,
               "wave_size_from": "argument",
               "files": [{"file": "a.md", "sections": [
                   _row(1), _row(2, covered=True, changed={"new_units": 1, "of": 4, "since": "t"}),
                   _row(3, covered=True, changed={"new_units": 2, "of": 5, "since": "t"}), _row(4, covered=True)]}]}
    assert KGEngine._announce(changed) == ("Burgess is building a.md: 3 sections to extract (2 of them changed since "
                                           "they were built), in 1 wave of 6 (wave size from the command line).")
    long = {"ok": True, "sections_uncovered": 4, "sections_changed": 0, "waves": 1, "wave_size": 6,
            "wave_size_from": "default",
            "files": [{"file": "m.md", "long_sections": [{"title": "4. Algoritmos", "chars": 30000,
                                                          "sections": [2, 6]}],
                       "sections": [_row(1)] + [_row(i) for i in (2, 3, 4)] + [_row(5, covered=True),
                                                                               _row(6, edgeless={"at": "t"})]}]}
    assert KGEngine._announce(long) == (
        "Burgess is building m.md: 4 sections to extract, in 1 wave of 6 (the default wave size). The section "
        "«4. Algoritmos» of m.md is built piece by piece: 3 pieces to extract, one extractor each.")   # 0.37.0: no «long»
    many = {"ok": True, "sections_uncovered": 5, "sections_changed": 0, "waves": 1, "wave_size": 6,
            "wave_size_from": "option",
            "files": [{"file": f"{c}.md", "sections": [_row(1)]} for c in "abcd"]
                     + [{"file": "e.md", "sections": [_row(1, covered=True)]}]}
    assert KGEngine._announce(many).startswith("Burgess is building 4 files: 5 sections to extract")


def test_the_leads_line():
    leads = {"ok": True, "mode": "leads", "leads_total": 3, "waves": 1, "wave_size": 6, "wave_size_from": "default",
             "leads": [{"source_file": "a.md", "section": 1, "leads": [{}, {}]},
                       {"source_file": "a.md", "section": 4, "leads": [{}]}]}
    assert KGEngine._announce(leads) == ("Burgess is writing 3 leads in 2 sections, in 1 wave of 6 "
                                         "(the default wave size).")


# ---- the hook ------------------------------------------------------------------------------------------------------

def _hook(payload) -> subprocess.CompletedProcess:
    data = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run([NODE, str(HOOK)], input=data, capture_output=True, text=True, encoding="utf-8",
                          timeout=30)


def _blocks(plan: dict) -> list:
    # Claude Code 2.1.337 hands the hook an MCP tool's result as its content blocks (live probe, 2026-12-05).
    return [{"type": "text", "text": json.dumps(plan, ensure_ascii=False, indent=2)}]


@pytest.mark.skipif(NODE is None, reason="node is not on PATH")
def test_the_hook_shows_the_first_plans_line(eng):
    plan = eng.kg_build_plan("6", "")
    out = _hook({"hook_event_name": "PostToolUse", "tool_name": "mcp__plugin_burgess_burgess__kg_build_plan",
                 "tool_input": {"arguments": "6", "configured_wave_size": ""}, "tool_response": _blocks(plan)})
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == {"systemMessage": plan["announce"]}


@pytest.mark.skipif(NODE is None, reason="node is not on PATH")
@pytest.mark.parametrize("shape", ["string", "object", "content"])
def test_the_hook_reads_a_result_of_another_shape(shape):
    plan = {"ok": True, "announce": "Burgess is building a.md: 1 section to extract, in 1 wave of 6 (x)."}
    response = {"string": json.dumps(plan), "object": plan, "content": {"content": _blocks(plan)}}[shape]
    out = _hook({"tool_input": {}, "tool_response": response})
    assert json.loads(out.stdout) == {"systemMessage": plan["announce"]}


@pytest.mark.skipif(NODE is None, reason="node is not on PATH")
@pytest.mark.parametrize("payload", [
    {"tool_input": {"since": "2026-12-05T10:49:15+00:00"},
     "tool_response": [{"type": "text", "text": json.dumps({"ok": True, "announce": "x"})}]},   # a probe
    {"tool_input": {}, "tool_response": [{"type": "text", "text": json.dumps({"ok": True})}]},   # nothing to say
    {"tool_input": {}, "tool_response": [{"type": "text", "text": json.dumps({"ok": False, "announce": "x"})}]},
    {"tool_input": {}, "tool_response": "Error: the engine is not ready"},                        # a failed call
    "not json at all",
    "",
])
def test_the_hook_stays_silent_otherwise(payload):
    out = _hook(payload)
    assert out.returncode == 0 and out.stdout == "", (out.stdout, out.stderr)


@pytest.mark.skipif(NODE is None, reason="node is not on PATH")
def test_the_hook_never_outlives_its_cap():
    # Input that never closes: the hook's own 4 s guard ends it, silent, inside the 5 s Claude Code gives it.
    proc = subprocess.Popen([NODE, str(HOOK)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        proc.stdin.write(b'{"tool_input": {}, "tool_response": ')
        proc.stdin.flush()
        assert proc.wait(timeout=10) == 0          # stdin is still open: only the guard can end it
        assert proc.stdout.read() == b""
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.stdin.close()


def test_the_hook_is_registered_on_the_plan_tool_alone():
    hooks = json.loads((REPO / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    (entry,) = [e for e in hooks["PostToolUse"] if "build-line.mjs" in e["hooks"][0]["command"]]
    plugin = json.loads((REPO / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]
    (server,) = json.loads((REPO / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    # A matcher of letters, digits and `_` alone is an exact name: it fires on this tool and no other.
    assert entry["matcher"] == f"mcp__plugin_{plugin}_{server}__kg_build_plan"
    assert re.fullmatch(r"[A-Za-z0-9_]+", entry["matcher"])
    (hook,) = entry["hooks"]
    assert hook["type"] == "command" and hook["command"] == 'node "${CLAUDE_PLUGIN_ROOT}/hooks/build-line.mjs"'
    assert 0 < hook["timeout"] <= 10 and HOOK.is_file()


# ---- the texts -----------------------------------------------------------------------------------------------------

def test_the_build_command_leaves_the_line_to_the_plugin():
    plan_step = _flat(BUILD.split("### 1. Launch", 1)[0])
    assert ("`announce` (0.36.3), on the first plan of a build with something to extract: one line on what the "
            "build builds") in plan_step
    assert ("The plugin's own hook shows it to the user as soon as the plan returns, before you write anything or "
            "launch an extractor, so do not repeat it.") in plan_step
    assert "Tell the user in a line or two what you are about to build" not in plan_step
    step = _flat(BUILD.split("### 1. Launch the `kg-extractor` subagent per section", 1)[1].split("### 2.", 1)[0])
    assert "That first line comes first even when notices have come back by then" not in step
    assert "The first wave's line also says what you are building" not in step
    assert ("0.36.2 asked for that line first even then, and in the first field build on 0.36.2 (an `--again` of "
            "nine short sections) it gave way again") in step
    assert ("So since 0.36.3 the plugin says it itself: its hook shows the first plan's `announce` as soon as the "
            "plan returns, before any extractor starts.") in step


def test_the_tool_description_says_not_to_repeat_it():
    from kg_engine import server
    src = Path(server.__file__).read_text(encoding="utf-8")
    doc = src[src.index("    def kg_build_plan(arguments: str"):]
    doc = " ".join(doc[:doc.index("return engine.kg_build_plan")].split())
    assert ("A first plan (no `since`) with something to extract carries `announce`, one line on what the build "
            "builds, which the plugin itself shows the user as soon as the plan returns: do not repeat it.") in doc
