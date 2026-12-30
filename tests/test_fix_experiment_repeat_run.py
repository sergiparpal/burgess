"""0.29.9: a second /burgess:kg-experiment run in one project starts blind, and the graph arm keeps to its prompt.

Two gaps found in the field runs of 2026-11-30 on the level-1 project (docs/fusion/EXPERIMENT.md, "Another
corpus").

1. **An earlier run's answers on the evaluator's paths.** The evaluator writes `ideation_outputs.json` and its two
   drafts at the same paths on every run, and Claude Code's Write tool refuses to overwrite a file the agent has
   not read. So a second run's evaluator had to read the first run's answers before writing its own: a leak the
   order check cannot see. Through 0.29.8 nothing cleared those paths (the replication of 2026-11-11 escaped only
   because its session deleted the files with the shell). `start` now clears them: a file equal to the copy
   `score` kept under its run's name is removed, any other is renamed after the new run, and `set_aside` says
   which.
2. **The graph arm pooled the prompts' items.** The rag arm answers each prompt from its own file, "no other
   passage", within the 2000 tokens the graph arm's call gets. The graph arm had no such rule, and in the second
   run the evaluator reported answers built on items another prompt's call had returned.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from kg_engine import measure
from kg_engine.server import KGEngine, _register

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
EVALUATOR = (REPO / "agents" / "evaluator.md").read_text(encoding="utf-8")
EXPERIMENT = (REPO / "commands" / "kg-experiment.md").read_text(encoding="utf-8")

DOCS = {
    "revision.md": "El sistema RADAR aprueba solo cambios de bajo riesgo.\n\nLas reversiones bajaron a 1/3.\n",
    "agentes.md": "Uber atribuye a agentes más del 70 % de sus cambios.\n\nFaros mide un 154 % más de tamaño.\n",
}
PROMPTS = ["¿Qué decide RADAR?", "¿Qué mide Faros?"]
RUN1 = {"control": ["Revisar solo lo complejo.", "Medir lo que tarda la revisión."],
        "graph": ["RADAR aprueba cambios de bajo riesgo.", "Faros mide el tamaño de los cambios."],
        "rag": ["Las reversiones bajaron a 1/3.", "Uber atribuye a agentes el 70 %."]}
LIVE = ("ideation_outputs.json", "ideation_outputs.control.json", "ideation_outputs.graph.json")


@pytest.fixture
def lab(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    docs = tmp_path / "docs"
    docs.mkdir()
    for name, text in DOCS.items():
        (docs / name).write_text(text, encoding="utf-8")
    return KGEngine(project, source_path=docs, pack_path=PACK), project


def _write_outputs(start: dict, ideas: dict) -> dict:
    """What the evaluator writes, in its order: the control draft, the graph draft, the final file."""
    out = Path(start["outputs_path"])
    files = {
        "ideation_outputs.control.json": {"outputs": {"control": ideas["control"]}},
        "ideation_outputs.graph.json": {"outputs": {"control": ideas["control"], "graph": ideas["graph"]}},
        "ideation_outputs.json": {"outputs": ideas},
    }
    written = {}
    for name, blob in files.items():
        data = json.dumps(blob, ensure_ascii=False).encode("utf-8")
        (out.parent / name).write_bytes(data)
        written[name] = data
    return written


def _first_run(eng, *, score: bool) -> tuple[dict, dict]:
    start = eng.kg_experiment("start")
    assert start["ok"], start
    Path(start["prompts_path"]).write_text(json.dumps(PROMPTS, ensure_ascii=False), encoding="utf-8")
    written = _write_outputs(start, RUN1)
    if score:
        assert eng.kg_experiment("score", run=start["run"])["ok"]
    return start, written


def test_a_second_start_clears_a_scored_runs_answers_from_the_evaluators_paths(lab):
    eng, _project = lab
    first, written = _first_run(eng, score=True)
    base = Path(first["outputs_path"]).parent
    second = eng.kg_experiment("start")
    assert second["ok"] and second["run"] != first["run"]
    # the paths the second evaluator writes are free, so it has nothing to read before writing
    assert not any((base / name).exists() for name in LIVE)
    assert second["set_aside"] == [
        {"file": name, "removed": True, "kept_as": name.replace(".json", f"-{first['run']}.json")}
        for name in LIVE]
    # nothing is lost: each answer file is still there, under the first run's name
    for entry in second["set_aside"]:
        assert (base / entry["kept_as"]).read_bytes() == written[entry["file"]]


def test_a_run_that_never_reached_its_score_keeps_its_answers_under_the_new_runs_name(lab):
    eng, _project = lab
    first, written = _first_run(eng, score=False)
    base = Path(first["outputs_path"]).parent
    second = eng.kg_experiment("start")
    assert not any((base / name).exists() for name in LIVE)
    assert [e["removed"] for e in second["set_aside"]] == [False, False, False]
    for entry in second["set_aside"]:
        assert entry["kept_as"] == entry["file"].replace(".json", f".set-aside-{second['run']}.json")
        assert (base / entry["kept_as"]).read_bytes() == written[entry["file"]]


def test_a_file_changed_after_its_score_is_kept_and_not_removed(lab):
    eng, _project = lab
    first, _written = _first_run(eng, score=True)
    base = Path(first["outputs_path"]).parent
    changed = json.dumps({"outputs": {**RUN1, "rag": ["Otra respuesta.", "Y otra."]}}).encode("utf-8")
    (base / "ideation_outputs.json").write_bytes(changed)          # no longer the copy `score` kept
    second = eng.kg_experiment("start")
    by_file = {e["file"]: e for e in second["set_aside"]}
    assert by_file["ideation_outputs.json"]["removed"] is False
    assert (base / by_file["ideation_outputs.json"]["kept_as"]).read_bytes() == changed
    assert by_file["ideation_outputs.control.json"]["removed"] is True
    assert by_file["ideation_outputs.graph.json"]["removed"] is True


def test_a_first_run_sets_nothing_aside_and_the_record_keeps_what_it_did(lab):
    eng, project = lab
    first = eng.kg_experiment("start")
    assert first["set_aside"] == []
    _write_outputs(first, RUN1)
    second = eng.kg_experiment("start")
    record = json.loads((project / ".kg" / "experiment" / f"run-{second['run']}.json").read_text(encoding="utf-8"))
    assert record["set_aside"] == second["set_aside"] and len(second["set_aside"]) == 3


def test_a_file_that_cannot_be_moved_stops_the_run(lab, monkeypatch):
    eng, project = lab
    first, _written = _first_run(eng, score=False)
    live = Path(first["outputs_path"])
    source = eng._measure_source()
    replace = Path.replace

    def refuse(self, target):               # only the evaluator's files: every other write goes on as usual
        if self.name.startswith("ideation_outputs"):
            raise PermissionError(13, "the file is open in another program")
        return replace(self, target)
    monkeypatch.setattr(Path, "replace", refuse)
    with pytest.raises(measure.MeasureError, match="ideation_outputs"):
        measure.experiment_start(project, source_path=source)
    out = eng.kg_experiment("start")
    assert out["ok"] is False and "close whatever holds it open" in out["error"]
    assert live.exists()                       # left where it was, and the evaluator never started beside it


def test_the_graph_arm_answers_each_prompt_from_its_own_call():
    procedure = EVALUATOR.split("## Procedure", 1)[1].split("## Worked example", 1)[0]
    assert "**Each answer draws only on its own prompt's calls**" in procedure
    assert "Never an item that came back for another prompt, nor one from the\n     probe" in procedure
    assert "It is the RAG pass's rule" in procedure and "2000-token budget per prompt" in procedure
    # keeping clear of the failed edges is no drawing on them (the anti-smuggling invariant still asks for it)
    assert "keep clear of them is not drawing on them" in procedure
    table_row = next(line for line in EVALUATOR.splitlines() if line.startswith("| **graph** |"))
    assert "that this prompt's call returned" in table_row and "Never another prompt's items" in table_row
    checks = EVALUATOR.split("## Self-check before you write", 1)[1]
    assert "never another prompt's items or the probe's" in checks
    # the worked example no longer shows three answers resting on the first prompt's call
    example = EVALUATOR.split("## Worked example", 1)[1].split("## Self-check", 1)[0]
    assert "one `kg_context` call per prompt" in example
    assert "an item the first call returned stays with answer [0]" in example


def test_the_command_and_the_tool_say_what_set_aside_holds(engine):
    assert "- `set_aside` (0.29.9) lists what the engine cleared" in EXPERIMENT
    assert "Don't read, move or delete those files yourself." in EXPERIMENT

    class FakeMCP:
        def __init__(self):
            self.docs = {}

        def tool(self, **_kw):
            def deco(fn):
                self.docs[fn.__name__] = fn.__doc__ or ""
                return fn
            return deco

    mcp = FakeMCP()
    _register(mcp, engine)
    assert "`set_aside`" in mcp.docs["kg_experiment"] and "`kept_as`" in mcp.docs["kg_experiment"]
