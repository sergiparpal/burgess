"""0.38.20: a heading inside a section is a unit of its own, so a piece cut from a section read whole is not changed.

0.37.0's «Not done»: a section of six `###` subsections or more is planned at them once it reaches 6,000 characters
(0.37.0; 20,000 with two or more since 0.36.0). A section read whole before it was cut keeps its read record, and
each piece counts as read through its parent's title. But `buildplan.section_units` joined a heading to a paragraph
written right under it, with no blank line between: the record held `### 3.1 Title` and that paragraph as one unit,
while the piece, whose own heading is not a unit, held the paragraph alone. Every such piece came back once as
changed, its first paragraph shown as text no build had read.

None of the test projects' notes has such a heading: all their units stay as they were (measured on 2026-12-23 over
1,762 sections of the four projects). Two of the user's notes outside them write a line right under each `###`
(«### c1b · …» then «*Ronda 1*»).

A `#` line in fenced code is a comment, not a heading, and keeps its unit, as `sources._chunks` keeps it in its
section.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from kg_engine.buildplan import read_record, section_digest, section_units
from kg_engine.canon import READ_SECTIONS
from kg_engine.server import KGEngine
from kg_engine.sources import SUBSECTION_SEPARATOR, plan_sections, split_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
ARCH = " ".join((REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8").split())

FILE = "ideas.md"
PARENT = "Qué tareas le tocan"


def claim(i: int) -> str:
    return f"Añadir la estructura {i} sube la cobertura del {i}% al {i + 10}%"


def item(i: int, size: int) -> str:
    """One `###` idea with a line right under its heading, as the user writes ideas: «### c1b · …» then «*Ronda 1*»."""
    filler = " ".join(f"Detalle {i}.{k} de la idea." for k in range(max(1, size // 28)))
    return f"### c{i} · Idea {i}\n*Ronda {i}*\n\n{claim(i)}. {filler}\n"


def doc(items: int, size: int) -> str:
    return ("# Ideas\n\n## Introducción\nUna nota de prueba.\n\n"
            f"## {PARENT}\n\n" + "\n".join(item(i, size) for i in range(1, items + 1)) + "\n## Cierre\nNada más.\n")


def _piece(i: int) -> str:
    return f"{PARENT}{SUBSECTION_SEPARATOR}c{i} · Idea {i}"


# ---- the units -----------------------------------------------------------------------------------------------------

def test_a_heading_is_a_unit_of_its_own():
    assert section_units("## P\n\n### A\n*Ronda 1*\n\ntexto\n\n#### B\nmás texto\n") == [
        "### A", "*Ronda 1*", "texto", "#### B", "más texto"]


def test_a_piece_holds_the_units_its_parent_held():
    section = dict(split_sections(doc(6, 1_200), include_heading=True))[PARENT]
    held = set(section_units(section))
    for p in [s for s in plan_sections(doc(6, 1_200))[1] if s.parent]:
        assert set(section_units(p.text)) <= held, p.title


@pytest.mark.parametrize("text", [
    "## P\n\n### A\n\ntexto\n",                       # a blank line under the heading, as in the test projects
    "## P\n\n### A\n- un punto\n- otro\n",            # a list right under it
    "## P\n\n### A\n| a | b |\n|---|---|\n| 1 | 2 |\n",  # a table right under it
])
def test_units_the_projects_hold_do_not_change(text):
    """What a record written before 0.38.20 holds for such a section is what is cut now."""
    units = section_units(text)
    assert units[0] == "### A" and len(units) >= 2


def test_a_hash_line_in_fenced_code_is_a_comment_and_keeps_its_unit():
    text = "## Apéndice\n\n```turtle\n# Paso 1: jerarquías\nex:Elite rdfs:subClassOf ex:Customer .\n```\n"
    # the cut 0.38.19 made: the fence's opening line, then the comment joined to the code under it
    assert section_units(text) == ["```turtle", "# Paso 1: jerarquías\nex:Elite rdfs:subClassOf ex:Customer .\n```"]


def test_a_hash_without_a_space_starts_a_unit_as_before():
    """`#etiqueta` is no heading: it starts a unit (`_UNIT_START`), and the next line stays in it."""
    assert section_units("## P\n\n#etiqueta\nsigue aquí\n") == ["#etiqueta\nsigue aquí"]


# ---- the plan ------------------------------------------------------------------------------------------------------

@pytest.fixture
def eng(vault: Path, tmp_path: Path) -> KGEngine:
    folder = tmp_path / "notas"
    folder.mkdir()
    (folder / FILE).write_text(doc(6, 1_200), encoding="utf-8")
    return KGEngine(vault, source_path=folder, pack_path=PACK)


def _rows(plan: dict) -> "dict[str, dict]":
    return {s["title"]: s for f in plan["files"] if f["file"] == FILE for s in f["sections"]}


def test_a_piece_of_a_section_read_whole_is_not_changed(eng):
    """The «Not done» case: one claim written from the third idea of the whole section, the section recorded as
    read. That piece is covered with nothing new, and the five others are offered as never built. Through 0.38.19
    the third came back as changed, `*Ronda 3*` counted as one new unit."""
    assert [s.title for s in plan_sections(doc(6, 1_200))[1]][1:7] == [_piece(i) for i in range(1, 7)]
    nodes = [{"id": "anadir-estructura-3", "label": "añadir la estructura 3", "node_type": "operation",
              "body": "Añadir la estructura."},
             {"id": "cobertura-3", "label": "cobertura del caso 3", "node_type": "claim", "body": "La cobertura."}]
    edge = {"source": "anadir-estructura-3", "target": "cobertura-3", "relation": "increases", "span": claim(3),
            "source_file": FILE}
    assert eng.kg_write({"nodes": nodes, "edges": [edge]})["dispositions"]["ACCEPTED"] == 3
    section = dict(split_sections(doc(6, 1_200), include_heading=True))[PARENT]
    line = read_record(FILE, 2, PARENT, section_digest(section), section_units(section), "2026-12-23T10:00:00+00:00",
                       "write")
    with open(eng.canon.root / READ_SECTIONS, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    plan = eng.kg_build_plan("")
    rows = _rows(plan)
    assert _piece(3) not in rows                       # covered, nothing new: listed by number only (0.38.3)
    assert plan["sections_changed"] == 0
    others = [r for t, r in rows.items() if t.startswith(PARENT)]
    assert len(others) == 5 and not any(r["covered"] or "changed" in r for r in others)


def test_the_architecture_states_it():
    assert "a heading inside a section is a unit of its own (0.38.20, `buildplan.section_units`)" in ARCH
