"""0.36.0: a long `##` section is planned at its `###` subsections, one extractor each.

Field notes of 2026-12-03 (the ledger project): a research note's «Fuentes (fichas)» section, 44K characters
holding 38 source cards under `###` headings, went to ONE extractor. It wrote 4 claims from 2 cards and none of
the cards' caveats, and the section counted as covered from then on, so the other 36 cards never came back.
Measured on copies of that note on 2026-12-04 (Sonnet extractors): the whole section gave 4 and 6 claims from 4
cards; three `##` parts of about 15K gave 6 and 8 from 5 or 6 cards; one extractor per card gave 14 claims from 9
of the first 17 cards, 4 of them caveats, where the others wrote 3 or 4 there and no caveat. Past about 50 KB
Claude Code also stops showing a tool's answer and saves it to a file, which three sections of the field notes
passed (69K, 77K and 101K).

`sources.plan_sections` now plans a `##` section of `LONG_SECTION_CHARS` or more whose body holds two or more `###`
subsections at those subsections, titled «section › subsection» with `parent` set, as it already planned a file
whose only `##` heading is its title at its `###` subsections. The text before the first `###` is a section of its
own when it holds any. Since `plan_sections` is the one rule the plan numbers by and `kg_section` serves by,
coverage, edgeless records, the read ledger and the twin check all go piece by piece.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from kg_engine.buildplan import read_record, section_digest, section_units, skip_reason
from kg_engine.canon import READ_SECTIONS
from kg_engine.server import KGEngine
from kg_engine.sources import LONG_SECTION_CHARS, SUBSECTION_SEPARATOR, plan_sections, split_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
CMD = " ".join((REPO / "commands" / "kg-build.md").read_text(encoding="utf-8").split())
EXTRACTOR = " ".join((REPO / "agents" / "extractor.md").read_text(encoding="utf-8").split())
TOOLS = " ".join((REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8").split())

FILE = "notas.md"
PARENT = "Fuentes (fichas)"
CARDS = 12


def claim(i: int) -> str:
    return f"La tasa de fallos del caso {i} sube del {i}% al {i + 10}% al retirar la herramienta"


def card(i: int) -> str:
    method = " ".join(f"Detalle {i}.{k} del método, sin cifra nueva." for k in range(40))
    return (f"### E{i}. Fuente {i}\n"
            f"- Hallazgo: {claim(i)}.\n"
            f"- Matices: solo {i + 2} escenarios, diseñados contra un solo modelo.\n"
            f"- Método: {method}\n")


def doc(intro: str = "", cards: int = CARDS, parent: str = PARENT) -> str:
    return ("# Notas\n\n"
            "## Registro\nUna consulta por ronda.\n\n"
            f"## {parent}\n\n{intro}"
            + "\n".join(card(i) for i in range(1, cards + 1))
            + "\n## Síntesis\nLa caducidad domina sobre la mentira.\n")


def test_the_fixture_section_is_long_and_holds_subsections():
    whole = dict(split_sections(doc(), include_heading=True))[PARENT]
    assert len(whole) >= LONG_SECTION_CHARS
    assert whole.count("\n### ") == CARDS and "### E1." in whole


# ---- the cut -----------------------------------------------------------------------------------------

def test_a_long_section_is_planned_at_its_subsections():
    level, secs = plan_sections(doc())
    assert level == 2
    titles = [s.title for s in secs]
    assert titles == (["Registro"] + [f"{PARENT}{SUBSECTION_SEPARATOR}E{i}. Fuente {i}" for i in range(1, CARDS + 1)]
                      + ["Síntesis"])
    assert [s.index for s in secs] == list(range(1, CARDS + 3))
    pieces = [s for s in secs if s.parent]
    assert [s.parent for s in pieces] == [PARENT] * CARDS
    assert all(s.text.startswith(f"### E{n}. Fuente {n}\n") for n, s in enumerate(pieces, 1))
    assert pieces[3].heading_title == "E4. Fuente 4" and secs[0].heading_title == "Registro"
    assert not secs[0].parent and not secs[-1].parent


def test_every_line_of_the_long_section_lands_in_one_piece():
    whole = dict(split_sections(doc(), include_heading=True))[PARENT]
    pieces = [s.text for s in plan_sections(doc())[1] if s.parent]
    # the heading line and the blank line before the first card hold nothing, and no piece is made of them
    assert "\n".join(pieces) == "\n".join(whole.split("\n")[2:])


def test_the_text_before_the_first_subsection_is_a_section_titled_as_the_long_one():
    intro = "Cada ficha resume una fuente leída en su origen.\n\n"
    secs = plan_sections(doc(intro))[1]
    head = next(s for s in secs if s.parent and s.title == PARENT)
    assert head.text == f"## {PARENT}\n\n{intro.rstrip(chr(10))}\n"
    assert head.body.strip() == intro.strip() and head.heading_title == PARENT
    whole = dict(split_sections(doc(intro), include_heading=True))[PARENT]
    assert "\n".join(s.text for s in secs if s.parent) == whole
    assert [s.title for s in secs].index(PARENT) == 1            # it comes first, then the cards


@pytest.mark.parametrize("text", [
    doc(cards=3),                                                 # short: three cards stay one section
    "# N\n\n## Registro\nUna.\n\n## Una sola ficha\n\n" + card(1) + "Texto. " * 4000 + "\n## Fin\nNada.\n",
    "# N\n\n## Registro\nUna.\n\n## Sin fichas\n\n" + "Una frase larga sin subsecciones. " * 800 + "\n## Fin\nNada.\n",
])
def test_a_short_section_or_one_without_two_subsections_stays_whole(text):
    secs = plan_sections(text)[1]
    assert not any(getattr(s, "parent", "") for s in secs)   # what main did already
    assert len(secs) == 3


def test_a_subsection_heading_inside_fenced_code_does_not_cut():
    fenced = "```markdown\n### no es una ficha\n" + "línea de ejemplo\n" * 1500 + "```\n"
    text = "# N\n\n## Registro\nUna.\n\n## Ejemplos\n\n### Primero\nUno.\n\n" + fenced + "\n## Fin\nNada.\n"
    assert len(dict(split_sections(text, include_heading=True))["Ejemplos"]) >= LONG_SECTION_CHARS
    assert not any(getattr(s, "parent", "") for s in plan_sections(text)[1])     # one real `###` only
    text2 = text.replace("\n## Fin", "\n### Segundo\nDos.\n\n## Fin")
    pieces = [s for s in plan_sections(text2)[1] if s.parent]
    assert [s.heading_title for s in pieces] == ["Primero", "Segundo"]
    assert "### no es una ficha" in pieces[0].text                # the fenced line stays inside its piece


def test_a_file_planned_at_its_subsections_is_not_cut_further():
    long_sub = "### Largo\n" + "".join(f"#### Parte {i}\n" + "Texto de la parte. " * 300 + "\n" for i in range(6))
    text = "## Título del documento\n\n" + long_sub + "\n### Corto\nUna línea.\n"
    level, secs = plan_sections(text)
    assert level == 3 and [s.title for s in secs] == ["Largo", "Corto"]
    assert len(secs[0].text) >= LONG_SECTION_CHARS and not any(getattr(s, "parent", "") for s in secs)


def test_split_sections_still_reads_the_long_section_whole():
    assert [t for t, _b in split_sections(doc())] == ["", "Registro", PARENT, "Síntesis"]


def test_a_piece_of_a_long_reference_list_is_left_out_with_it():
    refs = "\n".join(f"### Grupo {i}\n" + "".join(f"- Autor {i}.{k}, *Obra {k}*, 2024.\n" for k in range(150))
                     for i in range(1, 6))
    text = "# N\n\n## Registro\nUna.\n\n## Referencias\n\n" + refs + "\n## Fin\nNada.\n"
    pieces = [s for s in plan_sections(text)[1] if s.parent]
    assert len(pieces) == 5 and sum(len(s.text) for s in pieces) >= LONG_SECTION_CHARS - 100
    assert {skip_reason(s.heading_title, s.text, s.parent) for s in pieces} == {"reference-list"}
    # a `###` subsection titled as a reference list, inside a long section of cards, is left out on its own
    inner = doc().replace("### E12. Fuente 12", "### Referencias")
    last = [s for s in plan_sections(inner)[1] if s.parent][-1]
    assert last.heading_title == "Referencias"
    assert skip_reason(last.heading_title, last.text, last.parent) == "reference-list"
    first = [s for s in plan_sections(inner)[1] if s.parent][0]
    assert skip_reason(first.heading_title, first.text, first.parent) == ""


# ---- the engine --------------------------------------------------------------------------------------

@pytest.fixture
def notes(tmp_path: Path) -> Path:
    folder = tmp_path / "notas"
    folder.mkdir()
    (folder / FILE).write_text(doc(), encoding="utf-8")
    return folder


@pytest.fixture
def eng(vault: Path, notes: Path) -> KGEngine:
    return KGEngine(vault, source_path=notes, pack_path=PACK)


def _rows(plan: dict) -> "dict[str, dict]":
    return {s["title"]: s for f in plan["files"] if f["file"] == FILE for s in f["sections"]}


def _covered(plan: dict) -> "list[str]":
    """The covered sections with nothing new to read, which the plan lists by number only (0.38.3), by title."""
    titles = {s.index: s.title for s in plan_sections(doc())[1]}
    return [titles[n] for f in plan["files"] if f["file"] == FILE for n in f["covered_sections"]]


def _piece(i: int) -> str:
    return f"{PARENT}{SUBSECTION_SEPARATOR}E{i}. Fuente {i}"


def _write_claim(e: KGEngine, i: int) -> dict:
    nodes = [{"id": f"retirar-herramienta-{i}", "label": f"retirar la herramienta {i}", "node_type": "operation",
              "body": "Retirar la herramienta del agente."},
             {"id": f"tasa-de-fallos-{i}", "label": f"tasa de fallos del caso {i}", "node_type": "claim",
              "body": "La tasa de fallos."}]
    edge = {"source": f"retirar-herramienta-{i}", "target": f"tasa-de-fallos-{i}", "relation": "increases",
            "span": claim(i), "source_file": FILE}
    out = e.kg_write({"nodes": nodes, "edges": [edge]})
    assert out["dispositions"]["ACCEPTED"] == 3, out
    return out


def test_the_plan_lists_the_pieces_and_kg_section_serves_them(eng):
    plan = eng.kg_build_plan("")
    entry = next(f for f in plan["files"] if f["file"] == FILE)
    assert [s["title"] for s in entry["sections"]] == [s.title for s in plan_sections(doc())[1]]
    assert entry["long_sections"] == [{"title": PARENT, "chars": entry["long_sections"][0]["chars"],
                                       "sections": [2, CARDS + 1]}]
    assert entry["long_sections"][0]["chars"] >= LONG_SECTION_CHARS - 100
    assert "planned at those subsections" in entry["note"]
    assert plan["sections_total"] == CARDS + 2 and plan["sections_uncovered"] == CARDS + 2
    got = eng.kg_section(FILE, 5)
    assert got["ok"] and got["title"] == _piece(4) and got["parent"] == PARENT
    assert got["heading_level"] == 3 and got["of"] == CARDS + 2
    assert got["text"].startswith("### E4. Fuente 4\n") and claim(4) in got["text"] and claim(5) not in got["text"]
    whole = eng.kg_section(FILE, 1)
    assert whole["heading_level"] == 2 and "parent" not in whole


def test_coverage_and_edgeless_records_go_piece_by_piece(eng):
    assert eng.kg_section(FILE, 4)["ok"]                       # the extractor of card 3 reads it, then writes
    _write_claim(eng, 3)
    plan = eng.kg_build_plan("")
    rows = _rows(plan)
    assert _covered(plan) == [_piece(3)] and _piece(3) not in rows
    assert not any(r["covered"] for r in rows.values())
    # a record needs a read of that very piece (0.14.1): reading card 3 does not stand behind card 4's
    refused = eng.kg_record_edgeless_section(FILE, 5, "Una ficha sin relación que escribir.")
    assert not refused["ok"] and "no kg_section call" in refused["error"]
    assert eng.kg_section(FILE, 5)["ok"]
    assert eng.kg_record_edgeless_section(FILE, 5, "Una ficha sin relación que escribir.")["recorded"] == "edgeless"
    plan = eng.kg_build_plan("")
    rows = _rows(plan)
    assert "edgeless" in rows[_piece(4)] and "edgeless" not in rows[_piece(5)]
    assert plan["sections_uncovered"] == CARDS + 2 - 2 and plan["sections_edgeless"] == 1


def _old_whole_read(e: KGEngine) -> None:
    """The read ledger as a build before 0.36.0 left it: the long section read whole, as one record."""
    whole = dict(split_sections(doc(), include_heading=True))[PARENT]
    line = read_record(FILE, 2, PARENT, section_digest(whole), section_units(whole), "2026-12-03T17:04:00+00:00",
                       "write")
    with open(e.canon.root / READ_SECTIONS, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def test_a_long_section_built_whole_before_comes_back_piece_by_piece(eng):
    # The field's case: one extractor wrote a claim from card 3 of the whole section, and the ledger recorded the
    # whole section as read. Card 3's piece is covered and nothing in it is new; every other card is offered, one
    # extractor each, as a section never built.
    _write_claim(eng, 3)
    _old_whole_read(eng)
    plan = eng.kg_build_plan("")
    rows = _rows(plan)
    assert _covered(plan) == [_piece(3)] and _piece(3) not in rows
    others = [r for t, r in rows.items() if t.startswith(PARENT)]
    assert len(others) == CARDS - 1 and not any(r["covered"] or "changed" in r or "edgeless" in r for r in others)
    assert plan["sections_uncovered"] == CARDS + 2 - 1 and plan["sections_changed"] == 0
    assert "baseline" not in plan                                 # the file has a record: no baseline laid


def test_new_text_in_a_piece_of_a_section_read_whole_before_counts_as_new(eng, notes):
    # 0.28.3's view of the paragraphs new to a claim reads a section as read when a record bears its title. A
    # piece's title is new, so it also counts when the record bears its parent's: the section was read whole.
    _write_claim(eng, 3)
    _old_whole_read(eng)
    added = "- Nota posterior: la cifra no se repitió en otro entorno."
    (notes / FILE).write_text(doc().replace(f"- Hallazgo: {claim(7)}.\n", f"- Hallazgo: {claim(7)}.\n{added}\n"),
                              encoding="utf-8")
    edge = next(e for n in eng.canon.all_nodes() for e in n.edges)
    entries, total = eng._new_text_view(edge, FILE, [], lambda t: t)
    assert total == 1 and entries[0]["excerpt"] == added and entries[0]["title"] == _piece(7)


def test_the_plan_of_the_field_shape_gives_one_section_per_card(tmp_path, vault):
    # The field note's shape: a short log, 38 cards (two of them round headers) under one `##`, a short synthesis.
    folder = tmp_path / "frente"
    folder.mkdir()
    cards = "\n".join(card(i) for i in range(1, 37))
    text = ("# Frente E\n\n## Registro de consultas por ronda\nUna consulta.\n\n## Fuentes (fichas)\n\n"
            + cards.replace("### E17.", "### Ronda 2 (2026-10-14)\nConsultas.\n\n### E17.")
            .replace("### E30.", "### Ronda 3 (2026-10-14)\nConsultas.\n\n### E30.")
            + "\n## Síntesis (inferencias mías)\nLos estudios de practicantes apuntan a la caducidad.\n")
    (folder / "frente-E.md").write_text(text, encoding="utf-8")
    plan = KGEngine(vault, source_path=folder, pack_path=PACK).kg_build_plan("")
    entry = plan["files"][0]
    assert len(entry["sections"]) == 40 and entry["long_sections"][0]["sections"] == [2, 39]


# ---- the texts ---------------------------------------------------------------------------------------

def test_the_extractor_reads_a_piece_as_a_section_and_a_saved_answer_whole():
    assert "A piece of a long section (0.36.0)." in EXTRACTOR
    assert "When `kg_section`'s answer has `parent`" in EXTRACTOR
    assert "read that file whole with `Read`" in EXTRACTOR and "`allow_large: true`" in EXTRACTOR
    assert "never extract from the preview alone" in EXTRACTOR


def test_the_build_command_and_the_tools_reference_name_the_long_sections():
    assert "`long_sections[]`" in CMD and "20,000 characters or more" in CMD
    # 0.36.3: the plan's `announce` names them, and the plugin shows it (test_fix_build_line_hook.py)
    assert "the pieces to extract of the sections planned at their subsections" in CMD   # 0.37.0's wording
    assert "`long_sections[]`" in TOOLS and "`parent` (0.36.0)" in TOOLS


def test_the_tool_descriptions_say_it():
    from kg_engine import server
    src = Path(server.__file__).read_text(encoding="utf-8")
    plan_doc = src[src.index("    def kg_build_plan(arguments: str"):]
    plan_doc = " ".join(plan_doc[:plan_doc.index("return engine.kg_build_plan")].split())
    assert "`long_sections` lists each such section" in plan_doc
    section_doc = src[src.index("    def kg_section(source_file: str, section: int"):]
    section_doc = " ".join(section_doc[:section_doc.index("return engine.kg_section")].split())
    assert "adds `parent`" in section_doc and "never the preview" in section_doc
