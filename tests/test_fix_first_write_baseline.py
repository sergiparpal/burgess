"""0.38.2: a file's first read record lays no baseline on a passage a section it records also holds.

0.26.0 gave a file built before the read-section ledger a baseline: at its first plan, or at its first extraction
record, each covered section of it is recorded as read, its current text taken as the text its extraction read
(`KGEngine._record_reads`). A section is covered when a span-present edge of its file quotes it. A new file's first
record is the first write of its first build, and that write's passages are the only ones the file has, so any
other section that repeated one of them was recorded `baseline`: read, with no extractor. No plan offered it again,
since it was covered and the ledger held its units.

Field case, the first test project, build of 2026-12-09 (0.38.1). The NeSy report's §2 «Resumen ejecutivo» wrote
`restricciones-de-formato decreases razonamiento-del-llm` on «las restricciones de formato degradan el
razonamiento», a sentence §16 «4.11 Decodificación restringida» repeats in its source table. That first write
recorded §16 `baseline`, every later plan counted it built, and the build ended with §16 never read: its two limit
lines and its tools never reached the graph. Now a passage that one of the sections recorded holds lays no baseline,
so §16 is covered but unread, and the next plan offers it `changed`.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from kg_engine.canon import READ_SECTIONS
from kg_engine.model import edge_id
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
ARCH = (REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
SERVER = (REPO / "scripts" / "kg_engine" / "server.py").read_text(encoding="utf-8")

FILE = "Informe NeSy.md"
SHARED = "las restricciones de formato degradan el razonamiento"
WHAT = "Una gramática formal restringe los tokens que puede generar el LLM"
LIMIT = "La decodificación por gramáticas deforma la distribución del LLM"
SUMMARY = "La salida estructurada garantiza la forma, no la calidad"
DOC = ("# Informe NeSy\n\n"
       f"## 1. Resumen ejecutivo\n{SUMMARY}: {SHARED}.\n\n"
       "## 4.11 Decodificación restringida\n"
       f"- **Qué es:** {WHAT}.\n"
       f"- **Limitación documentada:** {LIMIT}.\n\n"
       "| Fuente | Qué aporta |\n| --- | --- |\n"
       f"| «Let Me Speak Freely?» | Estudio empírico: {SHARED} de los LLM |\n\n"
       "## 9. Conclusiones\nLa decodificación restringida se aplica sin reentrenar.\n")
NODES = [{"id": "restricciones-de-formato", "label": "Restricciones de formato", "node_type": "operation",
          "body": "Restringir el formato de la salida del LLM."},
         {"id": "razonamiento-del-llm", "label": "Razonamiento del LLM", "node_type": "metric",
          "body": "Calidad del razonamiento del LLM."}]
EDGE = {"source": "restricciones-de-formato", "target": "razonamiento-del-llm", "relation": "decreases",
        "span": SHARED, "source_file": FILE}
EID = edge_id("restricciones-de-formato", "decreases", "razonamiento-del-llm")
OLD_NODES = [{"id": "gramatica-formal", "label": "Gramática formal", "node_type": "primitive",
              "body": "Una gramática que restringe la salida."},
             {"id": "tokens-del-llm", "label": "Tokens del LLM", "node_type": "primitive",
              "body": "Lo que el LLM genera."}]


@pytest.fixture
def src(tmp_path: Path) -> Path:
    path = tmp_path / FILE
    path.write_text(DOC, encoding="utf-8")
    return path


@pytest.fixture
def eng(vault: Path, src: Path) -> KGEngine:
    return KGEngine(vault, source_path=src, pack_path=PACK)


def _reads(e: KGEngine) -> "list[tuple[int, str]]":
    path = e.canon.root / READ_SECTIONS
    if not path.exists():
        return []
    return [(r["section"], r["by"]) for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())]


def _pending(plan: dict) -> "dict[int, str]":
    return {s["section"]: ("changed" if "changed" in s else "uncovered") for f in plan["files"] for s in f["sections"]
            if "changed" in s or not (s["covered"] or "edgeless" in s or "skipped" in s)}


def _row(plan: dict, section: int) -> dict:
    return next(s for f in plan["files"] for s in f["sections"] if s["section"] == section)


def _extract(e: KGEngine, section: int, payload: dict) -> dict:
    """What a /kg-build extractor does: read its section, then send one kg_write."""
    assert e.kg_section(FILE, section)["ok"]
    out = e.kg_write(json.loads(json.dumps(payload)))
    assert out["dispositions"]["REJECTED"] == 0 and not out["rolled_back"], out
    return out


def _legacy(e: KGEngine, span: str) -> None:
    """An edge written with no kg_section read: a build before 0.26.0, or the headless backend."""
    edge = {"source": "gramatica-formal", "target": "tokens-del-llm", "relation": "grounds", "span": span,
            "source_file": FILE}
    assert e.kg_write({"nodes": OLD_NODES, "edges": [edge]})["dispositions"]["REJECTED"] == 0
    assert _reads(e) == []


# ---- a new file ---------------------------------------------------------------------------------------------

def test_the_field_case_a_repeated_passage_lays_no_baseline(eng):
    start = eng.kg_build_plan("", "")
    assert _pending(start) == {1: "uncovered", 2: "uncovered", 3: "uncovered"}
    _extract(eng, 1, {"nodes": NODES, "edges": [EDGE]})
    assert _reads(eng) == [(1, "write")]              # through 0.38.1: [(2, "baseline"), (1, "write")]
    # the build's plan between waves, and every later one, offer §2: §1's passage covers it, no extraction read it
    for plan in (eng.kg_build_plan("", "", since=start["planned_at"]), eng.kg_build_plan("", "")):
        assert _pending(plan) == {2: "changed", 3: "uncovered"}           # through 0.38.1: {3: "uncovered"}
        row = _row(plan, 2)
        # 0.38.7: never built, since no build drew a claim from it (through 0.38.6: new_units == of, «changed»)
        assert row["covered"] is True and row["changed"]["never_built"] is True and "new_units" not in row["changed"]


def test_its_extractor_reads_it_whole_and_is_told_the_claim_is_written(eng):
    _extract(eng, 1, {"nodes": NODES, "edges": [EDGE]})
    out = eng.kg_section(FILE, 2)
    changed = out["changed"]
    assert changed["whole"] is True and "new" not in changed               # every unit of it is unread
    assert changed["never_built"] is True and changed["since"] is None    # 0.38.7: and its text did not change
    assert f"{LIMIT}." in out["text"]
    assert [w["id"] for w in changed["written"]] == [EID]                 # so it is not written again


def test_once_read_the_section_is_recorded_and_nothing_is_left(eng):
    _extract(eng, 1, {"nodes": NODES, "edges": [EDGE]})
    limit = {"id": "distribucion-deformada", "label": "Distribución deformada del LLM", "node_type": "failure",
             "body": "La gramática deforma la distribución del LLM."}
    dec = {"id": "decodificacion-por-gramaticas", "label": "Decodificación por gramáticas",
           "node_type": "operation", "body": "Restringir los tokens con una gramática."}
    _extract(eng, 2, {"nodes": [limit, dec], "edges": [
        {"source": "decodificacion-por-gramaticas", "target": "distribucion-deformada", "relation": "attacked_by",
         "span": LIMIT, "source_file": FILE}]})
    assert _reads(eng) == [(1, "write"), (2, "write")]
    assert _pending(eng.kg_build_plan("", "")) == {3: "uncovered"}


# ---- a file built before 0.26.0 ---------------------------------------------------------------------------

def test_a_file_built_before_the_ledger_keeps_the_baseline_its_old_passages_lay(eng):
    _legacy(eng, WHAT)                                # §2's «Qué es», written before the ledger
    _extract(eng, 1, {"nodes": NODES, "edges": [EDGE]})
    assert _reads(eng) == [(2, "baseline"), (1, "write")]
    assert _pending(eng.kg_build_plan("", "")) == {3: "uncovered"}        # §2 does not look new: as in 0.26.0


def test_an_old_passage_the_section_read_now_holds_too_leaves_the_other_one_to_be_read_once(eng):
    # the old passage lies in §1 and in §2: §1's read is where it shows, so §2 is offered once, as changed
    _legacy(eng, SHARED)
    _extract(eng, 1, {"nodes": NODES, "edges": [{**EDGE, "span": SUMMARY}]})
    assert _reads(eng) == [(1, "write")]
    assert _pending(eng.kg_build_plan("", "")) == {2: "changed", 3: "uncovered"}


def test_the_first_plan_of_a_file_built_before_still_lays_its_whole_baseline(eng):
    # the plan's own baseline (0.26.0) reads no section: every covered one is taken as read, as before
    _legacy(eng, SHARED)
    plan = eng.kg_build_plan("", "")
    assert plan["baseline"] == {"sections": 2, "files": [FILE]}
    assert _reads(eng) == [(1, "baseline"), (2, "baseline")] and _pending(plan) == {3: "uncovered"}


# ---- the docs -----------------------------------------------------------------------------------------------

def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_docs_say_it():
    assert "That record lays it on no passage a section it records also holds (0.38.2)" in _flat(TOOLS)
    assert "since 0.38.2 a file's first record lays it on no passage a section it records also holds" in _flat(ARCH)
    assert "A passage one of the sections recorded now also holds lays no baseline (0.38.2)" in _flat(SERVER)
