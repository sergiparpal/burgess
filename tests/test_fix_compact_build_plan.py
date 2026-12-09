"""0.38.3: the build plan lists a covered section with nothing new to read by its number only.

Through 0.38.2 `kg_build_plan` gave every section of every file a row (`section`, `title`, `chars`, `covered`). A
built section with no new text needs nothing from the build, yet its row was most of the plan once a project had
been built. Field case, the first test project, 2026-12-09: 11 files, 253 sections, 203 of them covered with
nothing new. Once the NeSy report joined it, the plan came to 58,206 characters (Claude Code: «Output too large
(61.9KB)»), and every plan and progress probe of the build was saved to a file instead of shown. The command
declares no tool to read one, and its orchestrator read each with a PowerShell script it wrote, against the
command's text. Claude Code stopped three of those calls in two builds for the user's approval. The day before,
with 213 sections, the plan had been 47–48 KB, just under the size Claude Code shows whole.

Now a file's `sections` holds the sections the build acts on or accounts for (to extract, `changed`, `edgeless`,
`skipped`), and its `covered_sections` lists the others by number. On a copy of that project the next build's plan
comes to 25,019 characters instead of 57,739.
"""
from __future__ import annotations

import json
from pathlib import Path

import pydantic_core
import pytest

from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
CMD = (REPO / "commands" / "kg-build.md").read_text(encoding="utf-8")
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
ARCH = (REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
SERVER = (REPO / "scripts" / "kg_engine" / "server.py").read_text(encoding="utf-8")

# The longest answer a headless Claude Code showed whole in the live check of 2026-12-03 (DECISIONS: «Live check»):
# 50,030 characters came back saved to a file.
SHOWN_WHOLE = 45_695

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


def _edge(source: str, target: str, relation: str, span: str) -> dict:
    return {"source": source, "target": target, "relation": relation, "span": span, "source_file": FILE}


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


def _rows(plan: dict) -> "dict[int, dict]":
    return {s["section"]: s for f in plan["files"] for s in f["sections"]}


def _covered(plan: dict) -> "list[int]":
    return [n for f in plan["files"] for n in f["covered_sections"]]


def _sent(plan: dict) -> str:
    """The plan as the MCP server sends it: FastMCP serializes a tool's dict with this call."""
    return pydantic_core.to_json(plan, fallback=str, indent=2).decode()


def test_a_covered_section_with_nothing_new_is_listed_by_its_number(eng):
    plan = eng.kg_build_plan("", "")
    assert _covered(plan) == [1, 3]
    rows = _rows(plan)
    assert sorted(rows) == [2, 4, 5]                                  # to extract, edgeless, skipped
    assert rows[2] == {"section": 2, "title": "Matices", "chars": rows[2]["chars"], "covered": False}
    assert "edgeless" in rows[4] and rows[5]["skipped"] == "reference-list"
    # the counts take every section, as before
    assert (plan["sections_total"], plan["sections_uncovered"], plan["sections_edgeless"], plan["sections_skipped"],
            plan["sections_changed"], plan["waves"]) == (5, 1, 1, 1, 0, 1)


def test_a_covered_section_with_new_text_keeps_its_row(eng, src):
    src.write_text(DOC.replace(f"- {CASE}.\n", f"- {CASE}.\n- {ADDED}.\n"), encoding="utf-8")
    plan = eng.kg_build_plan("", "")
    assert _covered(plan) == [1]
    casos = _rows(plan)[3]
    assert casos["covered"] is True and casos["changed"]["new_units"] == 1
    assert plan["sections_changed"] == 1 and plan["waves"] == 1
    # the line the hook shows is the one a plan with every row gave
    assert plan["announce"] == ("Burgess is building Informe.md: 2 sections to extract (1 of them changed since it "
                                "was built), in 1 wave of 6 (the default wave size).")


def test_a_section_the_build_writes_leaves_its_row_for_its_number(eng):
    first = eng.kg_build_plan("", "")
    assert 2 in _rows(first) and 2 not in _covered(first)
    assert eng.kg_section(FILE, 2)["ok"]                              # the extractor of Matices reads it, then writes
    out = eng.kg_write({"edges": [_edge("fabrica", "un-solo-equipo", "attacked_by", LIMIT)]})
    assert out["dispositions"]["ACCEPTED"] == 1, out
    probe = eng.kg_build_plan("", "", first["planned_at"])
    assert _covered(probe) == [1, 2, 3] and 2 not in _rows(probe)
    assert probe["sections_uncovered"] == 0 and probe["waves"] == 0 and "announce" not in probe


def test_again_lists_every_covered_section_of_its_file(eng):
    plan = eng.kg_build_plan(f"--again {FILE}", "")
    assert _covered(plan) == []
    rows = _rows(plan)
    assert rows[1]["changed"]["again"] is True and rows[3]["changed"]["again"] is True
    assert "was_edgeless" in rows[4]["changed"]                       # 0.34.0: the recorded section is read again
    assert plan["sections_changed"] == 3 and plan["waves"] == 1


def test_a_plan_of_many_built_sections_stays_small(vault, tmp_path):
    # 400 built sections with titles as long as the field reports', each quoting one sentence one claim holds
    sections = 400
    doc = "# Informe\n\n" + "".join(
        f"## {i}. Una sección de las fichas por familia, con un título tan largo como los del informe {i}\n"
        f"{CLAIM} en el caso {i}.\n\n" for i in range(1, sections + 1))
    path = tmp_path / FILE
    path.write_text(doc, encoding="utf-8")
    e = KGEngine(vault, source_path=path, pack_path=PACK)
    assert e.kg_write({"nodes": NODES[:2], "edges": [_edge("fabrica", "verificacion", "grounds", CLAIM)]})[
        "dispositions"]["ACCEPTED"] == 3
    plan = e.kg_build_plan("", "")
    assert plan["sections_total"] == sections and plan["waves"] == 0
    assert plan["baseline"]["sections"] == sections                    # a file with no read record
    assert _covered(plan) == list(range(1, sections + 1)) and _rows(plan) == {}
    # Through 0.38.2 each of these sections had a row, and the plan came to 85,136 characters; now 5,782
    assert len(_sent(plan)) < SHOWN_WHOLE / 4


# ---- the texts that wire it together ----------------------------------------------------------------------

def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_command_reads_the_numbers_and_never_reads_a_saved_plan_with_a_shell():
    flat = _flat(CMD)
    assert "its `covered_sections`, its `heading_level` and any `note`" in flat
    assert ("`covered_sections` (0.38.3) lists by number the covered sections with nothing new to read. They have "
            "no row in `sections[]`, so a row with `covered: true` always has `changed`.") in flat
    assert ("A section listed only by its number, in `covered_sections`, already has span-present edges, from an "
            "earlier or interrupted build, and no text that no extraction read: skip it.") in flat
    assert ("a section that now carries a span-present edge and holds nothing new has left `sections[]` for "
            "`covered_sections`") in flat
    assert ("Should Claude Code save a plan to a file all the same («Output too large»), `Read` that file whole "
            "(allow_large if Read asks): it is the one file this command reads. Never read it with a shell or a "
            "script, and never act on its preview alone.") in flat
    assert "A section whose `covered` is `true` already has" not in flat


def test_the_tool_and_the_references_say_it():
    assert ("A covered section with nothing new to read is no row: its number is in the file's "
            "`covered_sections`.") in _flat(SERVER)
    assert "**A covered section with nothing new to read is listed by its number (0.38.3).**" in SERVER
    tools = _flat(TOOLS)
    assert ("`files[].covered_sections` (0.38.3) — the numbers of the file's covered sections with nothing new to "
            "read") in tools
    assert "since 0.38.3 a covered section with nothing new to read only by its number (`covered_sections`)" in _flat(ARCH)


def test_the_plan_example_in_the_reference_parses():
    example = TOOLS.split("### 1.19 `mcp__plugin_burgess_burgess__kg_build_plan", 1)[1].split("```json", 1)[1]
    plan = json.loads(example.split("```", 1)[0])
    assert "covered_sections" in plan["files"][0]
