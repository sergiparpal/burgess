"""0.42.0: the text before a file's first heading is read, as section 0.

Through 0.41.2 `sources.plan_sections` left it out, as a title and a byline. Every reader of a source's sections goes
through that function, so no extractor read the text, no grounder was shown it, and no answer said so. In the
end-to-end run of 2027-01-01 an encyclopedia article's introduction (4,761 characters) was left out of a build that
reported no section left to read, and an idea it states was rejected as `no-support`. Three
reports of the first test project open with their summary or their conclusion there.

Now it is section 0, titled `PREAMBLE_TITLE`, when it says something: a sentence, a list item or a table row of five
words or more. A title, a date and a byline are still no section, and the headed sections keep their numbers.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from kg_engine.buildplan import section_digest, section_units
from kg_engine.model import Node, Provenance
from kg_engine.server import KGEngine
from kg_engine.sources import (PREAMBLE_TITLE, opens_with_a_byline, plan_sections, preamble_says_something,
                               section_numbered, split_sections)

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"

OPENING = ("# Tectónica de placas\n\nNov 6, 2026 · @Ana\n\n"
           "Las fuerzas de marea del Sol y de la Luna empujan las placas hacia el oeste.\n")
SPAN = "Las fuerzas de marea del Sol y de la Luna empujan las placas hacia el oeste"
REST = ("\n## 1. Límites\n\nEn los límites divergentes se forma corteza nueva.\n"
        "\n## 2. Historia\n\nWegener propuso la deriva continental en 1912.\n")
DOC = OPENING + REST
NAME = "placas.md"


def _edge(source, relation, target, span, **kw):
    return {"source": source, "relation": relation, "target": target, "provenance": "span-present",
            "authored_by": "agent", "epistemic_state": "unverified", "span": span, "source_file": NAME, **kw}


def _write(e, *edges, **kw):
    ids = sorted({x for d in edges for x in (d["source"], d["target"])})
    nodes = [{"id": i, "label": i.replace("-", " "), "node_type": "primitive", "provenance": "span-present"} for i in ids]
    out = e.kg_write({"nodes": nodes, "edges": list(edges), "complete": True}, **kw)
    assert out["dispositions"]["REJECTED"] == 0, out
    return out


@pytest.fixture
def eng(tmp_path):
    project = tmp_path / "project"
    (project / "notes").mkdir(parents=True)
    (project / "notes" / NAME).write_text(DOC, encoding="utf-8")
    return KGEngine(project, tmp_path / "data", source_path=project / "notes", pack_path=PACK)


def _row(plan, number):
    (f,) = plan["files"]
    return next((r for r in f["sections"] if r["section"] == number), None)


# ---- what says something -------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "La fábrica funciona cuando verifica cada cambio.",
    "# Título\n\nNov 6, 2026 · @Ana\n\nEl autor lo dijo así: «todo sistema que aprende olvida».",
    "**¿Por qué fallan los agentes en tareas largas?**",
    "- El coste baja con la escala",
    "1. El coste baja con la escala",
    "| Mecanismo | Efecto |\n|---|---|\n| La fábrica baja el coste | sí |",
    "Un párrafo partido\nen dos líneas que acaba aquí.",
    "机器学习需要大量数据。",
])
def test_a_sentence_an_item_or_a_row_says_something(text):
    assert preamble_says_something(text)


@pytest.mark.parametrize("text", [
    "", "\n\n", "# Un título con más de cinco palabras.",
    "# Título\n\nNov 6, 2026 · @Ana",
    "J. Yang, C. E. Jimenez, A. Wettig, K. Lieret, S. Yao",
    "Skip to main content\n\nWhy HTML? Back to Abstract Download PDF\n\nLicense: CC BY 4.0",
    "- Article\n- Published: 06 July 2011",
    "---\ntitle: x\ndescription: This front matter holds a long enough sentence.\n---\n# Title",
    "<!-- This file is generated, do not edit it by hand. -->\n# Title",
    "---",
])
def test_a_title_a_byline_and_a_page_menu_do_not(text):
    assert not preamble_says_something(text)


# ---- the section ---------------------------------------------------------------------------------

def test_the_opening_is_section_0_and_the_others_keep_their_numbers():
    level, secs = plan_sections(DOC)
    assert level == 2
    assert [(s.index, s.title, s.preamble) for s in secs] == [
        (0, PREAMBLE_TITLE, True), (1, "1. Límites", False), (2, "2. Historia", False)]
    assert secs[0].text == secs[0].body and secs[0].text in DOC and secs[0].text.startswith("# Tectónica")
    headed = plan_sections(DOC.replace(SPAN + ".\n", ""))[1]
    assert [(s.index, s.title, s.text) for s in headed] == [(s.index, s.title, s.text) for s in secs[1:]]
    assert section_numbered(secs, 2).title == "2. Historia" and section_numbered(secs, 3) is None


def test_a_file_planned_at_its_subsections_gives_what_comes_before_the_first():
    text = "## Título\n\nEl documento defiende una sola idea central.\n\n### A\n\nuno\n\n### B\n\ndos\n"
    level, secs = plan_sections(text)
    assert level == 3 and [(s.index, s.title) for s in secs] == [(0, PREAMBLE_TITLE), (1, "A"), (2, "B")]
    assert "una sola idea central" in secs[0].text


def test_a_file_with_no_heading_is_still_one_whole_section():
    (s,) = plan_sections("Una nota sin títulos que dice algo.\n")[1]
    assert (s.index, s.title, s.preamble) == (1, "", False)


def test_the_cut_of_a_long_section_keeps_counting_from_1():
    parts = "".join(f"### Parte {i}\n\n" + "texto " * 200 + "\n\n" for i in range(1, 7))
    secs = plan_sections(OPENING + "\n## Lista\n\n" + parts + "## Fin\n\nfin\n")[1]
    assert [s.index for s in secs] == list(range(0, 8))
    assert secs[1].parent == "Lista" and secs[-1].title == "Fin"


# ---- the build reads it --------------------------------------------------------------------------

def test_a_build_plans_it_and_serves_it(eng):
    plan = eng.kg_build_plan("", "")
    assert plan["sections_total"] == plan["sections_uncovered"] == 3
    row = _row(plan, 0)
    assert row["preamble"] is True and row["title"] == PREAMBLE_TITLE and row["covered"] is False
    assert "preamble" not in _row(plan, 1)
    assert "3 sections to extract" in plan["announce"]
    got = eng.kg_section(NAME, 0)
    assert got["ok"] and got["preamble"] is True and SPAN in got["text"]
    assert (got["section"], got["of"]) == (0, 2)
    assert "preamble" not in eng.kg_section(NAME, 1)


def test_a_claim_written_from_it_covers_it(eng):
    eng.kg_section(NAME, 0)
    _write(eng, _edge("fuerzas-de-marea", "enables", "movimiento-de-las-placas", SPAN))
    plan = eng.kg_build_plan("", "")
    assert plan["files"][0]["covered_sections"] == [0] and plan["sections_uncovered"] == 2
    reads = [json.loads(x) for x in (eng.canon.root / ".kg-read-sections.jsonl").read_text("utf-8").splitlines()]
    assert [(r["section"], r["title"]) for r in reads if r["by"] == "write"] == [(0, PREAMBLE_TITLE)]


def test_an_edit_to_it_is_offered_again(eng, tmp_path):
    eng.kg_section(NAME, 0)
    _write(eng, _edge("fuerzas-de-marea", "enables", "movimiento-de-las-placas", SPAN))
    path = tmp_path / "project" / "notes" / NAME
    path.write_text(DOC.replace(SPAN + ".\n", SPAN + ".\n\nEl agua lubrica las fallas de subducción.\n"), encoding="utf-8")
    row = _row(eng.kg_build_plan("", ""), 0)
    assert row["changed"]["new_units"] == 1
    assert [u for u in eng.kg_section(NAME, 0)["changed"]["new"]] == ["El agua lubrica las fallas de subducción."]


def test_an_extractor_can_record_it_as_holding_no_edge(eng):
    eng.kg_section(NAME, 0)
    assert eng.kg_record_edgeless_section(NAME, 0, "only says what the document is")["recorded"] == "edgeless"
    plan = eng.kg_build_plan("", "")
    assert plan["sections_edgeless"] == 1 and "edgeless" in _row(plan, 0)


def test_a_graph_built_before_gets_it_offered_once_and_nothing_else(eng):
    """The other sections were read under 0.41.2, which numbered them as they are numbered now."""
    for n, edge in ((1, _edge("limites-divergentes", "enables", "corteza-nueva",
                              "En los límites divergentes se forma corteza nueva")),
                    (2, _edge("wegener", "grounds", "deriva-continental",
                              "Wegener propuso la deriva continental en 1912"))):
        eng.kg_section(NAME, n)
        _write(eng, edge)
    plan = eng.kg_build_plan("", "")
    assert plan["files"][0]["covered_sections"] == [1, 2]
    assert [r["section"] for r in plan["files"][0]["sections"]] == [0] and plan["sections_changed"] == 0


def test_a_byline_alone_is_offered_to_no_one(tmp_path):
    project = tmp_path / "p"
    project.mkdir()
    (project / NAME).write_text("# Placas\n\nNov 6, 2026 · @Ana\n" + REST, encoding="utf-8")
    e = KGEngine(project, tmp_path / "d", source_path=project / NAME, pack_path=PACK)
    plan = e.kg_build_plan("", "")
    assert [r["section"] for r in plan["files"][0]["sections"]] == [1, 2] and plan["sections_total"] == 2
    refused = e.kg_section(NAME, 0)
    assert refused["ok"] is False and "no section 0" in refused["error"] and refused["of"] == 2


@pytest.mark.parametrize("number", [-1, 3])
def test_a_number_no_section_has_is_refused(eng, number):
    for out in (eng.kg_section(NAME, number), eng.kg_record_edgeless_section(NAME, number, "nada")):
        assert out["ok"] is False and f"no section {number}" in out["error"] and out["of"] == 2
        assert "a section 0, the text before its first heading" in out["error"]


# ---- the grounder sees it ------------------------------------------------------------------------

def test_a_grounder_is_shown_the_opening_that_states_an_idea(eng):
    """The field case: an idea the article's introduction states was rejected, its grounder shown every section but it."""
    idea = "cliche-mareas"
    eng.canon.write_nodes([Node(id=idea, label="Las fuerzas de marea de la Luna empujan las placas", node_type="claim",
                                provenance=Provenance.HYPOTHESIZED,
                                body="Las fuerzas de marea de la Luna empujan las placas.")], message="idea")
    (row,) = eng.kg_ground_item(idea, "node")["source_context"]["sections"]
    assert row["section"] == 0 and row["title"] == PREAMBLE_TITLE and SPAN in row["excerpt"]
    assert eng.kg_ground(idea, "grounded", kind="node", support_span=SPAN)["ok"]


def test_a_claim_on_the_opening_comes_with_its_context(eng):
    out = _write(eng, _edge("fuerzas-de-marea", "enables", "movimiento-de-las-placas", SPAN))
    edge_id = next(d["id"] for d in out["details"] if d["kind"] == "edge")
    context = eng.kg_ground_item(edge_id)["context"]
    assert context["section"] == 0 and SPAN in context["excerpt"]


# ---- status, and the second reading --------------------------------------------------------------

def test_status_counts_the_opening_only_when_it_says_something(eng, tmp_path):
    sections = eng.kg_status()["coverage"]["sections"]
    assert [s["title"] for s in sections] == [PREAMBLE_TITLE, "1. Límites", "2. Historia"]
    (tmp_path / "project" / "notes" / NAME).write_text("# Placas\n\nNov 6, 2026 · @Ana\n" + REST, encoding="utf-8")
    assert [s["title"] for s in eng.kg_status()["coverage"]["sections"]] == ["1. Límites", "2. Historia"]


def test_a_byline_opens_a_file_only_before_a_heading():
    assert opens_with_a_byline("# T\n\nNov 6\n\n## A\nx") and opens_with_a_byline("\n## A\nx")
    assert not opens_with_a_byline("## A\nx") and not opens_with_a_byline("una nota sin títulos")
    assert not opens_with_a_byline(DOC)
    assert split_sections(DOC)[0][0] == ""             # the shared splitter itself is unchanged


def test_a_second_reading_starts_at_the_opening(eng, tmp_path):
    other = tmp_path / "project" / "otra.md"
    other.write_text(DOC, encoding="utf-8")
    plan = eng.kg_perturb_plan("otra.md")
    assert (plan["sections"], plan["first_section"]) == (3, 0)
    got = eng.kg_section("otra.md", 0, construction=plan["construction"], source=plan["second_source"])
    assert got["ok"] and got["preamble"] is True and SPAN in got["text"] and "known_nodes" in got
    other.write_text("# T\n" + REST, encoding="utf-8")
    assert eng.kg_perturb_plan("otra.md")["first_section"] == 1


def test_units_and_digest_follow_the_text():
    s = plan_sections(DOC)[1][0]
    assert section_units(s.text) == ["Nov 6, 2026 · @Ana", SPAN + "."]
    assert section_digest(s.text) != section_digest(plan_sections(DOC)[1][1].text)


# ---- the texts that tell people and agents -------------------------------------------------------

def test_the_texts_say_it():
    def flat(path):
        return " ".join((REPO / path).read_text(encoding="utf-8").split())
    build, extractor, manual = flat("commands/kg-build.md"), flat("agents/extractor.md"), flat("docs/COMMANDS.md")
    assert "The text before a file's first heading is section 0, with `preamble: true`" in build
    assert "usually a title and a byline) is not a section" not in build
    assert "When the answer has `preamble: true`, your section, number 0" in extractor
    assert "The text before a file's first heading is a section too when it says something" in manual
    perturb = flat("commands/kg-perturb.md")
    assert "starting at section <first_section>" in perturb and "starting at section 1" not in perturb
