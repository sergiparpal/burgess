"""0.38.5: a passage that several sections repeat is placed in the section that names its claim's nodes.

A report of fact sheets can close every sheet with the same line, and since 0.38.0 such a line is a whole limit,
written against the sheet's concept. Only the sheet around it says which concept. Through 0.38.4 the engine placed a
span in the first section that holds it: kg_ground_item showed that section to the grounder, the known nodes of a
lead came from it, `--leads` gave the lead to its extractor, a proposal's shared context counted it there, and the
projector read a file's new text against it. In the field ground of 2026-12-10 an attack on one concept of the NeSy
report cited a line that three of its sheets close with, and its grounder was shown the first of them, the sheet of
another concept.

Now the section whose text around the passage names the claim's nodes best is chosen, then the one whose whole
text does, then the first (`groundplan.naming_index`); and a grounder's `context` lists the other sections in
`also_in`, with their excerpts.

The examples are made up, from no graph a run judged (0.18.1).
"""
from __future__ import annotations

import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from kg_engine import projector as projector_mod
from kg_engine import server as server_mod
from kg_engine.buildplan import names_found
from kg_engine.groundplan import claim_names, naming_index
from kg_engine.model import EpistemicState, edge_id
from kg_engine.server import KGEngine
from kg_engine.sources import plan_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
FILE = "fichas.md"
LINE = "Sin ensayo de campo"
LONELY = "un disipador de aletas con un ventilador que mueve el aire"
AIR_EVIDENCE = f"61 °C frente a 74 °C sin él, en banco. {LINE}."
WATER_EVIDENCE = f"48 °C en el mismo banco. {LINE}."
DOC = ("## 4.1 Refrigeración por aire\n\n"
       "**4.1.1 Disipador con ventilador**\n\n"
       f"- **Qué es:** {LONELY}.\n"
       f"- **Evidencia:** {AIR_EVIDENCE}\n\n"
       "## 4.2 Refrigeración líquida\n\n"
       "**4.2.1 Circuito cerrado de agua**\n\n"
       "- **Qué es:** un circuito cerrado que lleva el calor a un radiador.\n"
       f"- **Evidencia:** {WATER_EVIDENCE}\n\n"
       "## 4.3 Inmersión\n\n"
       "**4.3.1 Baño dieléctrico**\n\n"
       "- **Qué es:** placas sumergidas en un líquido que no conduce.\n"
       f"- **Evidencia:** 41 °C en el mismo banco. {LINE}.\n")

AIR, AIR_LIMIT = "disipador-con-ventilador", "disipador-con-ventilador-sin-ensayo-de-campo"
WATER, WATER_LIMIT = "circuito-cerrado-de-agua", "circuito-cerrado-de-agua-sin-ensayo-de-campo"
OUTSIDER, OUTSIDER_LIMIT = "sistema-externo", "sistema-externo-sin-comparacion"
WATER_NAMES = [WATER, "Circuito cerrado de agua"]
NODES = [{"id": AIR, "label": "Disipador con ventilador", "node_type": "primitive", "body": "Un disipador."},
         {"id": AIR_LIMIT, "label": "Disipador con ventilador sin ensayo de campo", "node_type": "failure",
          "body": "Sin ensayo de campo."},
         {"id": WATER, "label": "Circuito cerrado de agua", "node_type": "primitive",
          "body": "Un circuito que lleva el calor a un radiador."},
         {"id": WATER_LIMIT, "label": "Circuito cerrado de agua sin ensayo de campo", "node_type": "failure",
          "body": "Sin ensayo de campo."},
         {"id": OUTSIDER, "label": "Sistema externo", "node_type": "primitive", "body": "Otro sistema."},
         {"id": OUTSIDER_LIMIT, "label": "Sistema externo sin comparación", "node_type": "failure",
          "body": "Sin comparación."}]
ON_WATER = edge_id(WATER, "attacked_by", WATER_LIMIT)          # its line closes 4.2's sheet
ON_AIR = edge_id(AIR, "attacked_by", AIR_LIMIT)                # the same line, in 4.1's sheet
ON_OUTSIDER = edge_id(OUTSIDER, "attacked_by", OUTSIDER_LIMIT)  # names no sheet: the first section, as before
WHAT_IT_IS = edge_id(AIR, "attacked_by", WATER)                # a passage one section holds
SPAN_FILE = "span-file-changed-since-judged"


def _edge(src: str, tgt: str, span: str) -> dict:
    return {"source": src, "target": tgt, "relation": "attacked_by", "span": span, "source_file": FILE,
            "provenance": "span-present"}


def _index(title_start: str) -> int:
    return next(s.index for s in plan_sections(DOC)[1] if (s.title or "").startswith(title_start))


def _engine(tmp_path: Path) -> KGEngine:
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notas"
    notes.mkdir()
    (notes / FILE).write_text(DOC, encoding="utf-8")
    eng = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    for s in plan_sections(DOC)[1]:
        assert eng.kg_section(FILE, s.index)["ok"]
    return eng


@pytest.fixture
def rig(tmp_path: Path):
    return _engine(tmp_path)


def _write(eng: KGEngine, *edges: dict) -> None:
    out = eng.kg_write({"nodes": NODES, "edges": list(edges)})
    assert out["dispositions"]["ACCEPTED"] == len(NODES) + len(edges), out


# ---- what the grounder is shown -------------------------------------------------------------------------------------

def test_a_repeated_passage_is_shown_in_the_section_that_names_its_claim(rig):
    _write(rig, _edge(WATER, WATER_LIMIT, LINE))
    context = rig.kg_ground_item(ON_WATER)["context"]
    assert context["section"] == _index("4.2") and context["title"].startswith("4.2")
    assert "lleva el calor a un radiador" in context["excerpt"]
    # the other sheets that state it come with it, in source order, each with its excerpt
    assert [a["section"] for a in context["also_in"]] == [_index("4.1"), _index("4.3")]
    assert all(LINE in a["excerpt"] for a in context["also_in"])
    assert "Disipador con ventilador" in context["also_in"][0]["excerpt"]


def test_the_same_line_of_the_first_sheet_stays_in_the_first(rig):
    _write(rig, _edge(AIR, AIR_LIMIT, LINE))
    context = rig.kg_ground_item(ON_AIR)["context"]
    assert context["section"] == _index("4.1")
    assert [a["section"] for a in context["also_in"]] == [_index("4.2"), _index("4.3")]


def test_a_claim_that_names_no_sheet_keeps_the_first_section(rig):
    # through 0.38.4 every repeated passage was placed so; with nothing to tell them apart it still is
    _write(rig, _edge(OUTSIDER, OUTSIDER_LIMIT, LINE))
    context = rig.kg_ground_item(ON_OUTSIDER)["context"]
    assert context["section"] == _index("4.1")
    assert len(context["also_in"]) == 2


def test_a_passage_one_section_holds_has_no_also_in(rig):
    _write(rig, _edge(AIR, WATER, LONELY))
    context = rig.kg_ground_item(WHAT_IT_IS)["context"]
    assert context["section"] == _index("4.1") and "also_in" not in context


def test_also_in_is_capped():
    assert KGEngine.ALSO_IN_SECTIONS == 3


def test_the_known_nodes_come_from_the_section_shown(rig):
    _write(rig, _edge(WATER, WATER_LIMIT, LINE))
    ids = [n["id"] for n in rig.kg_ground_item(ON_WATER, known_nodes=True)["known_nodes"]]
    assert WATER in ids and WATER_LIMIT in ids
    assert AIR not in ids                        # 4.1's concept: through 0.38.4 the list came from 4.1


def test_a_held_passage_is_shown_where_its_claim_is(rig):
    # a grounded verdict found after the grounder's own `terms` is held, and its second grounder sees the cited
    # passage in the same section the first one judged
    _write(rig, _edge(WATER, WATER_LIMIT, LINE))
    asked = rig.kg_ground_item(ON_WATER, terms="ensayo de campo")
    assert asked.get("ok", True) and "requested_context" in asked, asked
    held = rig.kg_ground(ON_WATER, "grounded", note="4.2.1: the sheet states it", support_span=LINE)
    assert held.get("needs_confirmation"), held
    confirm = rig.kg_ground_item(ON_WATER)["confirm"]
    assert confirm["context"]["section"] == _index("4.2")
    assert [a["section"] for a in confirm["context"]["also_in"]] == [_index("4.1"), _index("4.3")]


# ---- where a lead is written -----------------------------------------------------------------------------------------

def test_a_lead_from_a_repeated_passage_goes_to_the_section_that_names_it(rig):
    # an attack on the wrong concept: the line is the limit of 4.2's circuit, written against the air cooler
    _write(rig, _edge(AIR, WATER_LIMIT, LINE))
    wrong = edge_id(AIR, "attacked_by", WATER_LIMIT)
    out = rig.kg_ground(wrong, "rejected", note="wrong-node: the line closes 4.2.1's sheet",
                        lead=f"{WATER} attacked_by {WATER_LIMIT}")
    assert out["ok"], out
    plan = rig.kg_build_plan("--leads")
    assert [(g["section"], [x["lead"] for x in g["leads"]]) for g in plan["leads"]] == [
        (_index("4.2"), [f"{WATER} attacked_by {WATER_LIMIT}"])]
    assert [x["from_edge"] for x in rig.kg_section(FILE, _index("4.2"), leads=True)["leads"]] == [wrong]
    assert rig.kg_section(FILE, _index("4.1"), leads=True)["leads"] == []   # through 0.38.4 it went to 4.1
    assert next(e for e in rig.canon.all_edges() if e.id == wrong).epistemic_state == EpistemicState.REJECTED


# ---- what new text bears on a judged claim --------------------------------------------------------------------------

class Clock:
    """`utcnow` for the engine and the projector, one minute apart on each call, as in the 0.37.2 tests: a read and
    a projection each get a time of their own."""

    def __init__(self) -> None:
        self.t = datetime(2026, 12, 10, 10, 0, 0, tzinfo=timezone.utc)

    def __call__(self) -> str:
        self.t += timedelta(minutes=1)
        return self.t.isoformat(timespec="seconds")


@pytest.fixture
def judged(tmp_path: Path, monkeypatch):
    """The claim on the water circuit rejected, and the index projected: the next edit of the file is a change."""
    clock = Clock()
    monkeypatch.setattr(server_mod, "utcnow", clock)
    monkeypatch.setattr(projector_mod, "utcnow", clock)
    eng = _engine(tmp_path)
    _write(eng, _edge(WATER, WATER_LIMIT, LINE))
    assert eng.kg_ground(ON_WATER, "rejected", note="no-support: the sheet names no trial it lacks")["ok"]
    eng.kg_context(query="")
    return eng, tmp_path / "notas" / FILE


def _add_after(path: Path, anchor: str, paragraph: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert text.count(anchor) == 1
    path.write_text(text.replace(anchor, f"{anchor}\n\n{paragraph}"), encoding="utf-8")


def _flagged(eng: KGEngine) -> "dict[str, str]":
    eng.kg_context(query="")
    return {f["item_id"]: f["reason"] for f in eng.kg_context()["advisory"]["reexaminable_verdicts"]}


def test_new_text_in_the_sheet_its_claim_was_judged_in_flags_it(judged):
    # it shares no word of what the claim says: it bears on it by where it lies, the section its grounder read
    eng, path = judged
    _add_after(path, WATER_EVIDENCE, "El radiador se limpia cada mes.")
    assert _flagged(eng).get(ON_WATER) == SPAN_FILE


def test_new_text_in_another_sheet_that_repeats_its_line_does_not(judged):
    # through 0.38.4 the first sheet that holds the line was read as the claim's section, and this flagged it
    eng, path = judged
    _add_after(path, AIR_EVIDENCE, "El ventilador se cambia cada año.")
    assert ON_WATER not in _flagged(eng)


# ---- the rule --------------------------------------------------------------------------------------------------------

def test_the_words_around_the_passage_outweigh_the_whole_section():
    sections = [s for s in plan_sections(DOC)[1] if LINE.lower() in s.text.lower()]
    assert KGEngine._naming_section(sections, LINE, WATER_NAMES) == 1
    assert KGEngine._naming_section(sections, LINE, None) == 0
    assert KGEngine._naming_section(sections[:1], LINE, WATER_NAMES) == 0
    # the excerpt decides before the whole text: a section that names the concept far from the passage loses
    # to one that names it beside it
    far = ("## A\n\n" + "Circuito cerrado de agua, en otra parte.\n\n" + ("Relleno sin nombres. " * 200)
           + "\n\n" + ("Más relleno. " * 200) + f"\n\n{LINE}.\n")
    near = f"## B\n\nCircuito cerrado de agua: {LINE}.\n"
    cut = plan_sections(far + "\n" + near)[1]
    assert [s.title for s in cut] == ["A", "B"]
    assert KGEngine._naming_section(cut, LINE, WATER_NAMES) == 1
    assert naming_index([s.text for s in cut], LINE, WATER_NAMES) == 1


def test_claim_names_are_ids_and_labels():
    class N:
        label = "Circuito cerrado de agua"
    assert claim_names((WATER, "nodo-nuevo"), {WATER: N()}) == [WATER, "Circuito cerrado de agua", "nodo-nuevo"]


def test_names_found_reads_names_as_known_nodes_do():
    assert names_found("Los circuitos cerrados de agua enfrían.", [WATER]) == 3
    assert names_found("El circuito cerrado de agua enfría.", ["Circuitos cerrados de agua"]) == 3
    assert names_found("Nada que ver.", [WATER]) == 0
    assert names_found("C# compila.", ["c-sharp", "C#"]) == 1
    assert names_found("texto", []) == 0
