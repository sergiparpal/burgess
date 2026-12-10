"""0.38.4: the build plan counts the covered sections it lists by number (`sections_covered`).

0.38.3 took the covered sections with nothing new to read out of each file's `sections` rows and listed them by
number in the file's `covered_sections`, so that a built project's plan fits in an answer. No count took them:
`sections_total` counted every section, and the other counts the sections to extract, changed, edgeless or skipped.

Field case, the first test project, 2026-12-10, on 0.38.3. A `/burgess:kg-build` with nothing to extract got its plan
whole (24,983 characters, no file, no shell), and its orchestrator told the user that 184 sections were already
built. The plan's eleven `covered_sections` lists hold 204: 253 sections, 204 covered, 28 edgeless, 21 skipped. The
command never asked for that number; the orchestrator gave it in plain words and added the lists up by hand.

Now `sections_covered` counts them, the five counts add up to `sections_total`, and the command's report gives only
numbers the engine returned.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
CMD = (REPO / "commands" / "kg-build.md").read_text(encoding="utf-8")
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
ARCH = (REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
SERVER = (REPO / "scripts" / "kg_engine" / "server.py").read_text(encoding="utf-8")

FILE = "Informe.md"
CLAIM = "La fábrica funciona cuando verifica cada cambio"
CASE = "Un solo equipo redujo los fallos a la mitad"
LIMIT = "Solo un equipo lo ha probado, durante dos semanas"
ADDED = "El arnés aproxima el entorno de producción"
DOC = ("# Informe\n\n"
       f"## Argumento\n{CLAIM}.\n\n"
       f"## Matices\n- {LIMIT}.\n\n"
       f"## Casos\n- {CASE}.\n\n"
       "## Glosario\n- **Oráculo:** lo que decide si una salida es correcta.\n\n"
       "## Referencias\n- Ashby, *An Introduction to Cybernetics*, 1956.\n")
NODES = [{"id": "fabrica", "label": "fábrica", "node_type": "claim", "body": "La fábrica de software."},
         {"id": "verificacion", "label": "verificación", "node_type": "operation", "body": "Verificar cada cambio."},
         {"id": "fallos", "label": "fallos", "node_type": "metric", "body": "Los fallos en producción."},
         {"id": "un-solo-equipo", "label": "un solo equipo", "node_type": "failure", "body": "Lo probó un equipo."}]
COUNTS = ("sections_covered", "sections_uncovered", "sections_changed", "sections_edgeless", "sections_skipped")


def _edge(source: str, target: str, relation: str, span: str, source_file: str = FILE) -> dict:
    return {"source": source, "target": target, "relation": relation, "span": span, "source_file": source_file}


@pytest.fixture
def src(tmp_path: Path) -> Path:
    path = tmp_path / FILE
    path.write_text(DOC, encoding="utf-8")
    return path


@pytest.fixture
def eng(vault: Path, src: Path) -> KGEngine:
    e = KGEngine(vault, source_path=src, pack_path=PACK)
    # What a build leaves: Argumento and Casos written by their extractors, Glosario read and recorded as holding no
    # edge, Matices never reached, and Referencias a reference list the plan leaves out.
    assert e.kg_section(FILE, 1)["ok"] and e.kg_section(FILE, 3)["ok"]
    out = e.kg_write({"nodes": NODES, "edges": [_edge("fabrica", "verificacion", "grounds", CLAIM),
                                                _edge("verificacion", "fallos", "decreases", CASE)]})
    assert out["dispositions"]["ACCEPTED"] == 6, out
    assert e.kg_section(FILE, 4)["ok"]
    assert e.kg_record_edgeless_section(FILE, 4, "Un glosario: definiciones sin relación entre conceptos.")["ok"]
    return e


def _listed(plan: dict) -> int:
    return sum(len(f["covered_sections"]) for f in plan["files"])


def _adds_up(plan: dict) -> bool:
    return sum(plan[k] for k in COUNTS) == plan["sections_total"]


def test_the_plan_counts_the_sections_it_lists_by_number(eng):
    plan = eng.kg_build_plan("", "")
    assert plan["sections_covered"] == _listed(plan) == 2                # Argumento and Casos
    assert {k: plan[k] for k in COUNTS} == {"sections_covered": 2, "sections_uncovered": 1, "sections_changed": 0,
                                           "sections_edgeless": 1, "sections_skipped": 1}
    assert _adds_up(plan) and plan["sections_total"] == 5


def test_a_changed_section_is_counted_changed_not_covered(eng, src):
    src.write_text(DOC.replace(f"- {CASE}.\n", f"- {CASE}.\n- {ADDED}.\n"), encoding="utf-8")
    plan = eng.kg_build_plan("", "")
    assert plan["sections_covered"] == _listed(plan) == 1                # Casos has a row again, `changed`
    assert plan["sections_changed"] == 1 and _adds_up(plan)


def test_the_count_follows_a_write_between_waves(eng):
    first = eng.kg_build_plan("", "")
    assert eng.kg_section(FILE, 2)["ok"]                              # the extractor of Matices reads it, then writes
    out = eng.kg_write({"edges": [_edge("fabrica", "un-solo-equipo", "attacked_by", LIMIT)]})
    assert out["dispositions"]["ACCEPTED"] == 1, out
    probe = eng.kg_build_plan("", "", first["planned_at"])
    assert probe["sections_covered"] == _listed(probe) == 3
    assert probe["sections_uncovered"] == 0 and _adds_up(probe)


def test_again_counts_every_covered_section_of_its_file_as_changed(eng):
    plan = eng.kg_build_plan(f"--again {FILE}", "")
    assert plan["sections_covered"] == _listed(plan) == 0
    assert plan["sections_changed"] == 3 and _adds_up(plan)           # Argumento, Casos and the edgeless Glosario


def test_the_count_takes_every_file(vault, tmp_path):
    # Two files, as the field's eleven: every section of the first built, one of the second's two
    notes = tmp_path / "notas"
    notes.mkdir()
    (notes / "A.md").write_text(f"# A\n\n## Uno\n{CLAIM}.\n\n## Dos\n- {CASE}.\n\n## Tres\n- {LIMIT}.\n",
                                encoding="utf-8")
    (notes / "B.md").write_text(f"# B\n\n## Cuatro\n{ADDED}.\n\n## Cinco\nUn párrafo que nadie ha extraído.\n",
                                encoding="utf-8")
    e = KGEngine(vault, source_path=notes, pack_path=PACK)
    out = e.kg_write({"nodes": NODES + [{"id": "arnes", "label": "arnés", "node_type": "operation",
                                         "body": "El arnés de pruebas."}],
                      "edges": [_edge("fabrica", "verificacion", "grounds", CLAIM, "A.md"),
                                _edge("verificacion", "fallos", "decreases", CASE, "A.md"),
                                _edge("fabrica", "un-solo-equipo", "attacked_by", LIMIT, "A.md"),
                                _edge("arnes", "verificacion", "approximates", ADDED, "B.md")]})
    assert out["dispositions"]["ACCEPTED"] == 9, out
    plan = e.kg_build_plan("", "")
    assert [len(f["covered_sections"]) for f in plan["files"]] == [3, 1]
    assert plan["sections_covered"] == 4 and plan["sections_uncovered"] == 1 and _adds_up(plan)


def test_the_tool_sends_the_count(eng):
    pytest.importorskip("mcp.server.fastmcp")
    from mcp.server.fastmcp import FastMCP

    from kg_engine.server import _register

    mcp = FastMCP("burgess-test")
    _register(mcp, eng)
    out = asyncio.run(mcp.call_tool("kg_build_plan", {"arguments": "", "configured_wave_size": ""}))
    if isinstance(out, tuple):   # (content, structured) on mcp versions that return both
        out = out[0]
    got = json.loads(out[0].text)
    assert got["sections_covered"] == 2 and _adds_up(got)
    tools = {t.name: t.description for t in asyncio.run(mcp.list_tools())}
    described = _flat(tools["kg_build_plan"])
    assert "its number is in the file's `covered_sections`, and `sections_covered` counts them" in described
    assert len(tools["kg_build_plan"]) <= 4096                         # Claude Code cuts a description past 4096


# ---- the texts that wire it together ----------------------------------------------------------------------

def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_command_reports_only_numbers_the_engine_returned():
    flat = _flat(CMD)
    assert ("`sections_covered` (0.38.4), the covered sections with nothing new to read, the ones the files' "
            "`covered_sections` list;") in flat
    assert ("Every section is in one of those five counts, so they add up to `sections_total`.") in flat
    report = _flat(CMD.split("### 3. Report", 1)[1].split("\n### ", 1)[0])
    assert ("Every number you give is one the engine returned, or a sum of such numbers: the plan's `sections_*` "
            "counts and `waves`, the writes' `dispositions`, `kg_metrics()`. Never count the items of a list "
            "yourself.") in report


def test_the_engine_and_the_references_say_it():
    assert "``sections_covered`` (0.38.4) counts them, so that every section is in one count" in _flat(SERVER)
    tools = _flat(TOOLS)
    assert ("`sections_covered` (0.38.4) counts the covered sections with nothing new to read, the numbers the "
            "files' `covered_sections` list.") in tools
    assert "(`covered_sections`, counted in `sections_covered` since 0.38.4)" in _flat(ARCH)


def test_the_plan_example_in_the_reference_adds_up():
    example = TOOLS.split("### 1.19 `mcp__plugin_burgess_burgess__kg_build_plan", 1)[1].split("```json", 1)[1]
    plan = json.loads(example.split("```", 1)[0])
    assert plan["sections_covered"] == sum(len(f["covered_sections"]) for f in plan["files"])
    assert sum(plan.get(k, 0) for k in COUNTS) == plan["sections_total"]
