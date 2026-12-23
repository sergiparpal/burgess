"""0.37.0: a mid-size `##` section with many `###` subsections is planned at them too, one extractor each.

Field notes of 2026-12-05 (the first test project, its long §4 built one extractor per `###` since 0.36.0): mid-size
`##` sections holding many `###` subsections held few claims. «3. Estructuras de representación» (13.4K, 10
structures) held 4 edges, «5. Herramientas…» (8.6K, 6 tools) 2, «1. El proceso, fase a fase» (6.3K, 8 phases) 1,
while the 34 pieces of the long §4 of the same note held 2.3 each.

Measured on byte copies of four such sections the same evening (WSL headless, Sonnet orchestrator and extractors,
Opus grounders, a build then the ground, one run per arm). Built whole, the four gave 11 grounded claims; for the
structures these were the field's own four. Built one extractor per `###` they gave 38, with 1 rejected of 39, and 12
attacks against 2. Per section, whole and cut, the structures gave 4 and 21, the tools 1 and 5 and the phases 3 and 9.
A section of four `###` of prose gave 3 and 3.

So the cut counts subsections. A `##` section of `MANY_SUBSECTIONS_CHARS` (6,000) characters or more whose body holds
`MANY_SUBSECTIONS` (6) `###` or more is cut as a long one is. The build line (0.36.3's `announce`) gave each cut section
a sentence of its own; two or more now share one. A plan with one section to extract, changed since it was built, no
longer reads «1 of them changed since they were built».
"""
from __future__ import annotations

from pathlib import Path

import pytest

from kg_engine.buildplan import read_record, section_digest, section_units
from kg_engine.canon import READ_SECTIONS
from kg_engine.server import KGEngine
from kg_engine.sources import (LONG_SECTION_CHARS, MANY_SUBSECTIONS, MANY_SUBSECTIONS_CHARS, SUBSECTION_SEPARATOR,
                               plan_sections, split_sections)

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"


def _flat(text: str) -> str:
    return " ".join(text.split())


CMD = _flat((REPO / "commands" / "kg-build.md").read_text(encoding="utf-8"))
TOOLS = _flat((REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8"))
ARCH = _flat((REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8"))

FILE = "mecanismos.md"
PARENT = "3. Estructuras de representación"


def claim(i: int) -> str:
    return f"Añadir la estructura {i} sube la cobertura del {i}% al {i + 10}%"


def item(i: int, size: int) -> str:
    """One `###` item of a catalog, of about ``size`` characters, with a claim and a weak point. A blank line follows
    its heading, as under all 165 `###` headings of the first test project's notes. Through 0.38.19 a paragraph right
    under a heading shared its read unit in a section read whole (`buildplan.section_units`), and a piece's own
    heading is no unit, so such a piece of a section read whole before the cut came back once as changed (DECISIONS,
    0.37.0); since 0.38.20 the heading is a unit of its own (tests/test_fix_heading_own_unit.py)."""
    filler = " ".join(f"Detalle {i}.{k} de la estructura." for k in range(max(1, size // 32)))
    return (f"### 3.{i} Estructura {i}\n\n"
            f"{claim(i)}. {filler}\n"
            f"Punto débil: la estructura {i} no escala con más de {i + 10} reglas.\n")


def doc(items: int, size: int, intro: str = "", parent: str = PARENT) -> str:
    """A short section, one `##` section of ``items`` subsections of about ``size`` characters each, a short end."""
    return ("# Mecanismos\n\n## 1. Introducción\nUna nota de prueba.\n\n"
            f"## {parent}\n\n{intro}" + "\n".join(item(i, size) for i in range(1, items + 1))
            + "\n## 4. Cierre\nNada más.\n")


def whole(text: str, parent: str = PARENT) -> str:
    return dict(split_sections(text, include_heading=True))[parent]


def sized(items: int, size: int, target: int) -> str:
    """``doc`` with an intro that brings the cut section to exactly ``target`` characters."""
    pad = target - len(whole(doc(items, size))) - 2
    assert pad > 0, (items, size, target)
    text = doc(items, size, intro="a" * pad + "\n\n")
    assert len(whole(text)) == target
    return text


def pieces(text: str) -> list:
    return [s for s in plan_sections(text)[1] if s.parent]


# ---- the rule ------------------------------------------------------------------------------------------------------

def test_the_thresholds():
    assert (MANY_SUBSECTIONS, MANY_SUBSECTIONS_CHARS, LONG_SECTION_CHARS) == (6, 6_000, 20_000)


@pytest.mark.parametrize("items,size", [(6, 1_200), (10, 1_300), (8, 750)])
def test_a_mid_size_section_with_six_subsections_or_more_is_planned_at_them(items, size):
    text = doc(items, size)
    assert MANY_SUBSECTIONS_CHARS <= len(whole(text)) < LONG_SECTION_CHARS
    level, secs = plan_sections(text)
    assert level == 2
    assert [s.title for s in secs] == (["1. Introducción"]
                                       + [f"{PARENT}{SUBSECTION_SEPARATOR}3.{i} Estructura {i}"
                                          for i in range(1, items + 1)] + ["4. Cierre"])
    assert [s.index for s in secs] == list(range(1, items + 3))
    cut = [s for s in secs if s.parent]
    assert [s.parent for s in cut] == [PARENT] * items
    assert all(claim(n) in s.text and claim(n + 1) not in s.text for n, s in enumerate(cut, 1))
    assert "\n".join(s.text for s in cut) == "\n".join(whole(text).split("\n")[2:])     # every line in one piece


@pytest.mark.parametrize("items,size", [(5, 1_600), (4, 2_100), (2, 4_000)])
def test_fewer_than_six_subsections_stay_whole_under_20000(items, size):
    text = doc(items, size)
    assert MANY_SUBSECTIONS_CHARS <= len(whole(text)) < LONG_SECTION_CHARS
    assert not pieces(text)
    assert [s.title for s in plan_sections(text)[1]] == ["1. Introducción", PARENT, "4. Cierre"]


def test_six_subsections_under_6000_characters_stay_whole():
    text = doc(6, 700)
    assert len(whole(text)) < MANY_SUBSECTIONS_CHARS
    assert not pieces(text)


def test_the_edges_of_the_rule():
    # 6,000 characters with six subsections is cut, 5,999 is not
    assert len(pieces(sized(6, 700, MANY_SUBSECTIONS_CHARS))) == 6 + 1          # the intro is a piece of its own
    assert not pieces(sized(6, 700, MANY_SUBSECTIONS_CHARS - 1))
    # three subsections: 19,999 characters stay whole, 20,000 are cut by the long rule (0.36.0)
    assert not pieces(sized(3, 6_000, LONG_SECTION_CHARS - 1))
    assert len(pieces(sized(3, 6_000, LONG_SECTION_CHARS))) == 3 + 1


def test_the_study_shapes():
    # The four sections of the 2026-12-05 study, by size and subsections: three lists of parallel items, cut; four
    # subsections of prose after an intro, whole (it gave 3 grounded claims whole and 3 cut).
    shapes = {"estructuras": (doc(10, 1_300), 10), "herramientas": (doc(6, 1_250), 6), "proceso": (doc(8, 700), 8),
              "forma": (doc(4, 2_100, intro="Cómo se trabaja de verdad, en cuatro partes.\n\n"), 0)}
    for name, (text, cut) in shapes.items():
        assert MANY_SUBSECTIONS_CHARS <= len(whole(text)) < LONG_SECTION_CHARS, name
        assert len(pieces(text)) == cut, name


def test_only_a_subsection_outside_fenced_code_counts():
    fenced = "```markdown\n### 3.9 no es una estructura\n```\n"
    text = doc(5, 1_600).replace("### 3.5 Estructura 5", fenced + "### 3.5 Estructura 5")
    assert MANY_SUBSECTIONS_CHARS <= len(whole(text)) < LONG_SECTION_CHARS
    assert not pieces(text)                                              # five real `###`
    six = text.replace("\n## 4. Cierre", "\n### 3.6 Estructura 6\nOtra.\n\n## 4. Cierre")
    assert [s.heading_title for s in pieces(six)][-1] == "3.6 Estructura 6"
    assert "### 3.9 no es una estructura" in pieces(six)[3].text           # the fenced line stays in its piece


def test_deeper_headings_are_not_subsections_and_a_file_planned_at_them_is_not_cut():
    parts = "".join(f"#### Parte {i}\n" + "Texto de la parte. " * 60 + "\n\n" for i in range(8))
    text = f"# N\n\n## Uno\nUna.\n\n## Partes\n\n{parts}## Fin\nNada.\n"
    assert MANY_SUBSECTIONS_CHARS <= len(whole(text, "Partes")) < LONG_SECTION_CHARS
    assert not pieces(text)                                              # `####` never counts
    level_three = "## Título del documento\n\n" + "".join(item(i, 1_300) for i in range(1, 8))
    level, secs = plan_sections(level_three)
    assert level == 3 and len(secs) == 7 and not any(s.parent for s in secs)


# ---- the engine ----------------------------------------------------------------------------------------------------

@pytest.fixture
def notes(tmp_path: Path) -> Path:
    folder = tmp_path / "notas"
    folder.mkdir()
    (folder / FILE).write_text(doc(6, 1_200), encoding="utf-8")
    return folder


@pytest.fixture
def eng(vault: Path, notes: Path) -> KGEngine:
    return KGEngine(vault, source_path=notes, pack_path=PACK)


def _piece(i: int) -> str:
    return f"{PARENT}{SUBSECTION_SEPARATOR}3.{i} Estructura {i}"


def _rows(plan: dict) -> "dict[str, dict]":
    return {s["title"]: s for f in plan["files"] if f["file"] == FILE for s in f["sections"]}


def _covered(plan: dict) -> "list[str]":
    """The covered sections with nothing new to read, which the plan lists by number only (0.38.3), by title."""
    titles = {s.index: s.title for s in plan_sections(doc(6, 1_200))[1]}
    return [titles[n] for f in plan["files"] if f["file"] == FILE for n in f["covered_sections"]]


def test_the_plan_lists_the_section_and_its_note_names_both_rules(eng):
    plan = eng.kg_build_plan("")
    entry = next(f for f in plan["files"] if f["file"] == FILE)
    assert entry["long_sections"] == [{"title": PARENT, "chars": entry["long_sections"][0]["chars"],
                                       "sections": [2, 7]}]
    assert MANY_SUBSECTIONS_CHARS - 100 <= entry["long_sections"][0]["chars"] < LONG_SECTION_CHARS
    assert entry["note"] == ("a ## section of 20,000 characters or more with two or more ### subsections, or of "
                             "6,000 or more with 6 or more, is planned at those subsections, one extractor each: "
                             "their titles read «section › subsection»")
    assert plan["sections_total"] == 8 and plan["sections_uncovered"] == 8
    got = eng.kg_section(FILE, 4)
    assert got["ok"] and got["title"] == _piece(3) and got["parent"] == PARENT and got["heading_level"] == 3
    assert claim(3) in got["text"] and claim(4) not in got["text"]


def test_a_section_built_whole_before_comes_back_piece_by_piece(eng):
    # The field's case: one extractor wrote a claim from the third structure of the whole section, and the ledger
    # recorded the whole section as read. That piece is covered and holds nothing new; the five others are offered,
    # one extractor each, as sections never built.
    nodes = [{"id": "anadir-estructura-3", "label": "añadir la estructura 3", "node_type": "operation",
              "body": "Añadir la estructura."},
             {"id": "cobertura-3", "label": "cobertura del caso 3", "node_type": "claim", "body": "La cobertura."}]
    edge = {"source": "anadir-estructura-3", "target": "cobertura-3", "relation": "increases", "span": claim(3),
            "source_file": FILE}
    assert eng.kg_write({"nodes": nodes, "edges": [edge]})["dispositions"]["ACCEPTED"] == 3
    text = doc(6, 1_200)
    section = whole(text)
    line = read_record(FILE, 2, PARENT, section_digest(section), section_units(section), "2026-12-05T17:04:00+00:00",
                       "write")
    with open(eng.canon.root / READ_SECTIONS, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    plan = eng.kg_build_plan("")
    rows = _rows(plan)
    assert _covered(plan) == [_piece(3)] and _piece(3) not in rows
    others = [r for t, r in rows.items() if t.startswith(PARENT)]
    assert len(others) == 5 and not any(r["covered"] or "changed" in r or "edgeless" in r for r in others)
    assert plan["sections_uncovered"] == 7 and plan["sections_changed"] == 0


def test_the_first_plan_sums_up_two_cut_sections(vault, tmp_path):
    folder = tmp_path / "dos"
    folder.mkdir()
    second = "5. Herramientas"
    tools = "\n".join(item(i, 1_000).replace("### 3.", "### 5.") for i in range(1, 8))
    text = doc(6, 1_200).replace("\n## 4. Cierre", f"\n## {second}\n\n{tools}\n## 4. Cierre")
    assert MANY_SUBSECTIONS_CHARS <= len(whole(text, second)) < LONG_SECTION_CHARS
    (folder / FILE).write_text(text, encoding="utf-8")
    plan = KGEngine(vault, source_path=folder, pack_path=PACK).kg_build_plan("")
    entry = plan["files"][0]
    assert [s["title"] for s in entry["long_sections"]] == [PARENT, second]
    assert plan["announce"] == (
        f"Burgess is building {FILE}: 15 sections to extract, in 3 waves of 6 (the default wave size). 13 of them "
        f"are pieces of 2 sections built piece by piece, one extractor each: «{PARENT}» (6) and «{second}» (7).")


# ---- the line ------------------------------------------------------------------------------------------------------

def _row(i: int, **extra) -> dict:
    return {"section": i, "title": f"{i}. T", "chars": 10, "covered": False, **extra}


def _plan(files: list, uncovered: int, changed: int = 0) -> dict:
    return {"ok": True, "sections_uncovered": uncovered, "sections_changed": changed, "waves": 1, "wave_size": 6,
            "wave_size_from": "default", "files": files}


def test_one_cut_section_keeps_a_sentence_of_its_own():
    files = [{"file": "m.md", "long_sections": [{"title": "4. Algoritmos", "chars": 9000, "sections": [2, 4]}],
              "sections": [_row(1), _row(2), _row(3), _row(4, covered=True)]}]
    assert KGEngine._announce(_plan(files, 3)) == (
        "Burgess is building m.md: 3 sections to extract, in 1 wave of 6 (the default wave size). The section "
        "«4. Algoritmos» of m.md is built piece by piece: 2 pieces to extract, one extractor each.")


def test_several_cut_sections_share_one_sentence_naming_the_first_three():
    def cut(title: str, first: int, last: int) -> dict:
        return {"title": title, "chars": 9000, "sections": [first, last]}

    files = [{"file": "a.md", "long_sections": [cut("Estructuras", 1, 10), cut("Herramientas", 11, 16)],
              "sections": [_row(i) for i in range(1, 17)]},
             {"file": "b.md", "long_sections": [cut("El proceso", 1, 8), cut("Mecanismos", 9, 12)],
              "sections": [_row(i) for i in range(1, 8)] + [_row(8, edgeless={"at": "t"})]
                          + [_row(i) for i in range(9, 13)] + [_row(13)]}]
    line = KGEngine._announce(_plan(files, 28))
    assert line == (
        "Burgess is building a.md, b.md: 28 sections to extract, in 1 wave of 6 (the default wave size). 27 of them "
        "are pieces of 4 sections built piece by piece, one extractor each: «Estructuras» (10), «Herramientas» (6), "
        "«El proceso» (7) and 1 more.")
    # a section whose pieces are all covered or recorded is not named
    files[1]["sections"] = [_row(i, covered=True) for i in range(1, 13)] + [_row(13)]
    assert KGEngine._announce(_plan(files, 17)).endswith(
        "16 of them are pieces of 2 sections built piece by piece, one extractor each: «Estructuras» (10) and "
        "«Herramientas» (6).")
    # when every section to extract is a piece, as in the first test project's next build on 0.37.0 (34 of 34)
    files[1]["sections"][-1] = _row(13, covered=True)
    assert KGEngine._announce(_plan(files, 16)) == (
        "Burgess is building a.md: 16 sections to extract, in 1 wave of 6 (the default wave size). All of them are "
        "pieces of 2 sections built piece by piece, one extractor each: «Estructuras» (10) and «Herramientas» (6).")


@pytest.mark.parametrize("uncovered,changed,head", [
    (0, 1, "1 section to extract (changed since it was built)"),
    (2, 1, "3 sections to extract (1 of them changed since it was built)"),
    (0, 3, "3 sections to extract (all of them changed since they were built)"),
    (1, 2, "3 sections to extract (2 of them changed since they were built)"),
])
def test_the_changed_sections_are_counted_in_plain_words(uncovered, changed, head):
    rows = ([_row(i) for i in range(1, uncovered + 1)]
            + [_row(i, covered=True, changed={"new_units": 1, "of": 3, "since": "t"})
               for i in range(uncovered + 1, uncovered + changed + 1)])
    line = KGEngine._announce(_plan([{"file": "a.md", "sections": rows}], uncovered, changed))
    assert line == f"Burgess is building a.md: {head}, in 1 wave of 6 (the default wave size)."


# ---- the texts -----------------------------------------------------------------------------------------------------

def test_the_texts_name_the_rule():
    assert ("So is a `## ` section of 6,000 characters or more whose body holds six or more `### ` subsections "
            "(0.37.0), and `long_sections[]` lists it with the long ones.") in CMD
    assert "the pieces to extract of the sections planned at their subsections" in CMD
    assert ("Since 0.37.0 so is a `## ` section of 6,000 characters or more whose body holds six or more `### ` "
            "subsections") in TOOLS
    assert "two or more share one that counts their pieces and names the first three (0.37.0)" in TOOLS
    assert "since 0.37.0 one of `MANY_SUBSECTIONS_CHARS` or more with `MANY_SUBSECTIONS` or more too" in ARCH
    assert "in one sentence for two or more (0.37.0)" in ARCH


def test_the_tool_descriptions_say_it():
    from kg_engine import server
    src = Path(server.__file__).read_text(encoding="utf-8")
    plan_doc = src[src.index("    def kg_build_plan(arguments: str"):]
    plan_doc = _flat(plan_doc[:plan_doc.index("return engine.kg_build_plan")])
    assert ("A `##` section of 20,000 characters or more with two or more `###` subsections, or of 6,000 or more "
            "with six or more, is planned at those subsections") in plan_doc
    section_doc = src[src.index("    def kg_section(source_file: str, section: int"):]
    section_doc = _flat(section_doc[:section_doc.index("return engine.kg_section")])
    assert ("A piece of a `##` section the plan cuts at its `###` subsections (a long one, or one with many "
            "subsections) adds `parent`") in section_doc
