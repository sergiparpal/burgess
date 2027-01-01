"""0.39.0: the pack gains `descends_from`, where an idea came from.

End-to-end test of 2027-01-01, on a history of machine learning. Its sentences say again and again that one idea is
the root, the precursor or the inspiration of another, and the pack had no relation for it. So the extractors filed
some under `enables`, a precondition or a means, and left the others out: convolutional networks inspired by the
Neocognitron, diffusion models inspired by thermodynamics. One sentence, «El control óptimo y la programación
dinámica … son la raíz directa del aprendizaje por refuerzo y … de la propia retropropagación», gave four `enables`
claims that the grounders judged three to one, and a second look rejected all four, each note saying that the pack
has no relation for an origin. The user's other reports state origins too («muchos de esos solucionadores derivan
del procedimiento DPLL», «su antecedente es PICARD»).

Now the pack declares the relation, and the table the extractor, the grounder and the annotator share says what
states an origin and what does not: a means or a basis, who proposed the idea, when or in which paper, a bare
sequence, the source of a figure, a kind of something.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from kg_engine.groundplan import lead_of, parse_lead
from kg_engine.model import edge_id
from kg_engine.pack import load_pack
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK_PATH = REPO / "pack" / "pack.yaml"
PACK = load_pack(PACK_PATH)
REL = "descends_from"


def _read(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def _roles(text: str) -> str:
    """The lines strictly between the relation-roles markers."""
    lines = text.splitlines()
    begin = next(i for i, line in enumerate(lines) if line.startswith("<!-- relation-roles:begin"))
    end = next(i for i, line in enumerate(lines) if line.startswith("<!-- relation-roles:end"))
    return "\n".join(lines[begin + 1:end])


EXTRACTOR = _read("agents/extractor.md")
GROUNDER = _read("agents/grounder.md")
SPAN = "Las tarjetas perforadas de Jacquard son la raíz directa de la máquina tabuladora"
FILE = "historia.md"
DOC = (f"# Historia\n\nEne 1 · notas\n\n## Raíces\n{SPAN}, que Hollerith construyó en 1889.\n\n"
       "## Vocabulario\n- **Tarjeta:** una cartulina con agujeros.\n")
LATER, EARLIER = "maquina-tabuladora", "tarjetas-perforadas"
NODES = [{"id": LATER, "label": "Máquina tabuladora", "node_type": "operation"},
         {"id": EARLIER, "label": "Tarjetas perforadas", "node_type": "primitive"}]


def _edge(source: str, relation: str, target: str) -> dict:
    return {"source": source, "target": target, "relation": relation, "span": SPAN, "source_file": FILE}


@pytest.fixture
def eng(vault: Path, tmp_path: Path) -> KGEngine:
    src = tmp_path / FILE
    src.write_text(DOC, encoding="utf-8")
    return KGEngine(vault, source_path=src, pack_path=PACK_PATH)


def _edges(e: KGEngine) -> dict:
    return {x.id: x for n in e.canon.all_nodes() for x in n.edges}


# ---- the vocabulary ----------------------------------------------------------------------------------------

def test_the_pack_declares_the_origin():
    assert PACK.edge_types[-1] == REL and len(PACK.edge_types) == 14


def test_the_pack_reference_mirrors_the_pack_line():
    line = next(x for x in _read("pack/pack.yaml").splitlines() if x.strip().startswith(f"- {REL} "))
    reference = _read("skills/burgess/references/pack-schema.md")
    assert line in reference.splitlines()
    assert "### `edge_types` (14)" in reference


def test_an_origin_edge_is_accepted(eng):
    out = eng.kg_write({"nodes": NODES, "edges": [_edge(LATER, REL, EARLIER)], "complete": True})
    assert out["dispositions"] == {"ACCEPTED": 3, "DEMOTED": 0, "QUARANTINED": 0, "REJECTED": 0}, out
    assert _edges(eng)[edge_id(LATER, REL, EARLIER)].relation == REL


def test_an_origin_filed_as_a_means_is_rejected_with_the_origin_as_its_lead(eng):
    eng.kg_write({"nodes": NODES, "edges": [_edge(EARLIER, "enables", LATER)], "complete": True})
    wrong, lead = edge_id(EARLIER, "enables", LATER), f"{LATER} {REL} {EARLIER}"
    out = eng.kg_ground(wrong, "rejected", note="wrong-relation: «son la raíz directa» states an origin", lead=lead)
    assert out["ok"] and out["lead"] == lead, out
    assert lead_of(_edges(eng)[wrong].notes) == (LATER, REL, EARLIER)
    assert parse_lead(f"a {REL} b", PACK.edge_types) == (("a", REL, "b"), "")
    # the rejection is of the claim as filed: the origin itself may still be written, and grounded, on the same span
    assert eng.kg_write({"edges": [_edge(LATER, REL, EARLIER)], "complete": True})["dispositions"]["ACCEPTED"] == 1
    assert eng.kg_ground(edge_id(LATER, REL, EARLIER), "grounded", note="«son la raíz directa de»")["ok"]


# ---- what the contracts say --------------------------------------------------------------------------------

def test_the_shared_table_has_its_row():
    block = _roles(EXTRACTOR)
    rows = {r: (h, t) for r, h, t in re.findall(r"^\| (\w+)\s+\| (.+?)\s+\| (.+?)\s+\|$", block, flags=re.M)}
    assert rows[REL] == ("the later idea or system", "the earlier one it came from")
    assert _roles(GROUNDER) == block == _roles(_read("agents/annotator.md"))


def test_the_table_says_what_states_an_origin_and_what_does_not():
    flat = _flat(_roles(EXTRACTOR))
    for phrase in (
            "`descends_from` states where an idea came from (0.39.0)",
            "The HEAD is the later one, whichever the sentence names first",
            "states `tabulating-machine descends_from punched-cards`",
            "An origin is not a means. It happened once",
            "while `enables` says what makes the TAIL possible or makes it work, each time",
            "None of these states an origin: who proposed the HEAD, where, when or in which paper",
            "that one thing came after another, or replaced it",
            "the source a figure or a piece of data was taken from",
            "a kind or a case of something"):
        assert phrase in flat, phrase


def test_the_extractor_writes_an_origin_from_the_later_idea():
    flat = _flat(EXTRACTOR)
    assert "`descends_from`" in flat.split("## Relation DIRECTION")[0]                # the vocabulary list
    assert "→ `Y descends_from X`, the later one first, never `enables` (0.39.0)" in flat
    # in both live builds an extractor wrote «base de …» as an origin, and the authors of an idea as its TAIL
    assert "«X es la base de Y» is no origin: it is `enables`" in flat
    assert "Each end is an idea, never its author" in flat


def test_an_origin_an_earlier_build_filed_as_enables_is_still_to_be_written():
    # live, on a copy of the end-to-end graph: `--again` served the section with its four rejected `enables` claims in
    # `changed.written`, and the extractor left the origin out as already there
    rule = _flat(EXTRACTOR.split("## A section read again", 1)[1].split("\n## ", 1)[0])
    assert "**An origin filed as `enables` is not written yet (0.39.0).**" in rule
    assert "whether the `enables` edge is grounded or rejected" in rule


def test_the_grounder_names_the_rejection_for_each_wrong_origin():
    flat = _flat(GROUNDER)
    for phrase in (
            "For `descends_from` (0.39.0): an origin filed as `enables`, or with its two ends reversed → "
            "`wrong-relation`, its lead the `descends_from` edge with the later idea as its HEAD",
            "a means or a basis filed as `descends_from` → `wrong-relation`, its lead the `enables` edge",
            "or that one came after the other → `wrong-relation` with no lead"):
        assert phrase in flat, phrase


def test_the_annotator_counts_a_reversed_origin_as_wrong_type():
    assert ("So is an origin with its ends reversed (0.39.0): `descends_from` runs from the later idea to the "
            "earlier one") in _flat(_read("agents/annotator.md"))


# ---- the build ---------------------------------------------------------------------------------------------

def test_a_section_recorded_without_edges_before_the_relation_is_read_again(eng):
    def row() -> dict:
        return next(s for f in eng.kg_build_plan("", "")["files"] for s in f["sections"]
                    if s["title"] == "Vocabulario")
    current = eng.pack
    eng.pack = current.model_copy(update={"edge_types": [t for t in current.edge_types if t != REL]})
    section = row()["section"]
    assert eng.kg_section(FILE, section)["ok"]
    assert eng.kg_record_edgeless_section(FILE, section, "Un glosario: define términos, no los relaciona.")["ok"]
    assert "edgeless" in row()                                                        # 0.38.34's vocabulary
    eng.pack = current
    assert "edgeless" not in row() and not row()["covered"]                           # 0.39.0 reads it again
