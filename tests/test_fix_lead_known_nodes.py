"""0.35.2: a grounder's lead names the node the graph already has for its concept.

A `wrong-node` or `wrong-relation` rejection carries a lead, the edge its span does state, which `/kg-build --leads`
writes. Through 0.35.1 a grounder saw only the edge's two nodes, and the contract told it to coin a new slug id for a
concept «the canon lacks», with no way to see which concepts the canon has. Field of 2026-12-04 (the ledger project):
a claim judged again on request was rejected as `wrong-node`, held, and confirmed, and both grounders gave the lead
`… grounds problema-dominante-caducidad-o-trazabilidad-no-mentira`, a new id for a concept the graph held under another
one, with that very relation already grounded. No build could write it as given: its extractor reuses the existing
node, the relation then collapses into a known verdict and is quarantined, and the lead stays pending in every plan.

Now `kg_ground_item(…, known_nodes=true)` lists the canon's nodes that the span's section names (the list kg_section
gives an extractor), and `kg_ground` refuses a lead to a node the canon does not hold until its grounder has asked
(`nodes-not-asked`). The lead a held rejection already carries is not asked again of its second grounder.

The examples are made up, from no graph a run judged (0.18.1).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from kg_engine.model import EpistemicState, edge_id
from kg_engine.server import KGEngine
from kg_engine.sources import plan_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _read(rel: str) -> str:
    return _flat((REPO / rel).read_text(encoding="utf-8"))


FILE = "notas.md"
HEADER = "**El problema dominante puede ser el retraso o la falta de registro, no el fraude.**"
SURVEY = "En la encuesta de Ruiz: «ningún fraude confirmado»."
FOUND = "Lo que encontró fue un problema de registro, no retrasos."
OTHER = "Los envíos del norte llegan antes que los del sur."
DOC = f"## Matices\n\n- {HEADER} {SURVEY} {FOUND}\n\n## Logística\n\n{OTHER}\n"

SURVEY_NODE = "encuesta-ruiz"
NARROW = "el-retraso-es-lo-frecuente"                 # the node the rejected claim names
BROAD = "retraso-o-falta-de-registro-domina"           # the node the graph has for what the span states
NEW_ID = "problema-dominante-retraso-o-registro"       # the id a grounder coins when it cannot see BROAD
NODES = [{"id": SURVEY_NODE, "label": "Encuesta de Ruiz: ningún fraude confirmado", "node_type": "claim",
          "body": "La encuesta de Ruiz."},
         {"id": NARROW, "label": "Lo frecuente es el retraso, no el fraude", "node_type": "claim",
          "body": "El retraso es lo frecuente."},
         {"id": BROAD, "label": "Domina el retraso o la falta de registro, no el fraude", "node_type": "claim",
          "body": "En la práctica domina el retraso o la falta de registro."},
         {"id": "envios-del-norte", "label": "Envíos del norte", "node_type": "primitive", "body": "Los envíos."},
         {"id": "llegada-temprana", "label": "Llegada temprana", "node_type": "claim", "body": "Llegan antes."}]
CLAIM = edge_id(SURVEY_NODE, "grounds", NARROW)        # the claim a grounder rejects as wrong-node
SIBLING = edge_id(SURVEY_NODE, "grounds", BROAD)       # the relation the graph already grounds
EDGES = [{"source": SURVEY_NODE, "target": NARROW, "relation": "grounds", "span": SURVEY, "source_file": FILE,
          "provenance": "span-present"},
         {"source": SURVEY_NODE, "target": BROAD, "relation": "grounds", "span": FOUND, "source_file": FILE,
          "provenance": "span-present"},
         {"source": "envios-del-norte", "target": "llegada-temprana", "relation": "grounds", "span": OTHER,
          "source_file": FILE, "provenance": "span-present"}]
LEAD_NEW = f"{SURVEY_NODE} grounds {NEW_ID}"
LEAD_KNOWN = f"{SURVEY_NODE} grounds {BROAD}"
NOTE = "wrong-node: the survey is offered for delay OR missing records, not for delay alone"


def _section(eng: KGEngine, title: str, name: str = FILE) -> int:
    text = (Path(eng.source_path) / name).read_text(encoding="utf-8")
    index = next(s.index for s in plan_sections(text)[1] if s.title == title)
    assert eng.kg_section(name, index)["ok"]
    return index


@pytest.fixture
def rig(tmp_path: Path):
    """The survey's claim on the narrow node waits for a verdict; its relation to the broad node is grounded."""
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notas"
    notes.mkdir()
    (notes / FILE).write_text(DOC, encoding="utf-8")
    eng = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    _section(eng, "Matices")
    _section(eng, "Logística")
    out = eng.kg_write({"nodes": NODES, "edges": EDGES})
    assert out["dispositions"]["ACCEPTED"] == 8, out
    assert eng.kg_ground(SIBLING, "grounded", note="§Matices: what Ruiz found is offered for the broad claim")["ok"]
    return eng


def _state(eng: KGEngine, eid: str) -> str:
    return next(e for e in eng.canon.all_edges() if e.id == eid).epistemic_state.value


def _pending(eng: KGEngine) -> int:
    return eng.kg_ground_plan("", "")["queue"]["leads_pending"]


# ---- the list ------------------------------------------------------------------------------------------------------

def test_known_nodes_list_the_nodes_the_span_section_names(rig):
    plain = rig.kg_ground_item(CLAIM)
    assert "known_nodes" not in plain                    # only on request
    item = rig.kg_ground_item(CLAIM, known_nodes=True)
    ids = [n["id"] for n in item["known_nodes"]]
    assert BROAD in ids and SURVEY_NODE in ids and NARROW in ids
    assert "envios-del-norte" not in ids                 # another section's node
    assert item["known_nodes_more"] == 0
    assert set(item["known_nodes"][0]) >= {"id", "label", "node_type"}


# ---- the refusal ---------------------------------------------------------------------------------------------------

def test_a_lead_to_a_node_the_canon_lacks_is_refused_until_the_nodes_were_asked(rig):
    out = rig.kg_ground(CLAIM, "rejected", note=NOTE, lead=LEAD_NEW)
    assert out["ok"] is False and out["error"] == "nodes-not-asked" and out["missing"] == [NEW_ID]
    assert "known_nodes=true" in out["hint"]
    assert _state(rig, CLAIM) == EpistemicState.UNVERIFIED.value     # refused before any state change
    rig.kg_ground_item(CLAIM, known_nodes=True)
    assert rig.kg_ground(CLAIM, "rejected", note=NOTE, lead=LEAD_NEW)["ok"]   # asked: a new id is the grounder's call
    assert _pending(rig) == 1


def test_a_lead_to_nodes_the_canon_holds_needs_no_list(rig):
    assert rig.kg_ground(CLAIM, "rejected", note=NOTE, lead=LEAD_KNOWN)["ok"]
    assert _state(rig, CLAIM) == EpistemicState.REJECTED.value


def test_a_wrong_relation_lead_between_the_same_nodes_needs_no_list(rig):
    lead = f"{SURVEY_NODE} enables {NARROW}"
    assert rig.kg_ground(CLAIM, "rejected", note="wrong-relation: t", lead=lead)["ok"]


def test_the_field_case(rig):
    # through 0.35.1 the grounder could not see the broad node and coined an id for it: the lead stayed pending in
    # every plan, since a build reuses the broad node and the relation it would write is already grounded
    rig.kg_ground_item(CLAIM, known_nodes=True)
    assert rig.kg_ground(CLAIM, "rejected", note=NOTE, lead=LEAD_KNOWN)["ok"]
    assert _pending(rig) == 0                            # the relation it names is in the graph: nothing to write


def test_the_lead_a_held_rejection_carries_is_not_asked_again(rig):
    assert rig.kg_ground(CLAIM, "grounded", note="first reading: the survey is offered for it")["ok"]
    assert rig.kg_rejudge([CLAIM])["requested"] == [CLAIM]
    rig.kg_ground_item(CLAIM, known_nodes=True)          # the first grounder asked
    held = rig.kg_ground(CLAIM, "rejected", note=NOTE, lead=LEAD_NEW)
    assert held.get("needs_confirmation"), held
    rig._nodes_asked.clear()                             # a second grounder, who has not asked
    other = rig.kg_ground(CLAIM, "rejected", note=NOTE, lead=f"{SURVEY_NODE} grounds otro-id-nuevo")
    assert other["ok"] is False and other["error"] == "nodes-not-asked"
    assert rig.kg_ground(CLAIM, "rejected", note=NOTE, lead=LEAD_NEW)["ok"]   # the held lead itself
    assert _state(rig, CLAIM) == EpistemicState.REJECTED.value


# ---- the texts -----------------------------------------------------------------------------------------------------

def test_the_grounder_asks_for_known_nodes_before_a_new_id():
    contract = _read("agents/grounder.md")
    assert ("`kg_ground_item` shows the edge's two nodes; for any other node, ask it again with `known_nodes: true`, "
            "which lists the canon's nodes that the span's section names (0.35.2), and name the one that names the "
            "concept the span states.") in contract
    assert ("the engine refuses a lead to a node the canon does not hold until you have asked "
            "(`nodes-not-asked`)") in contract
    assert "a new slug id for a concept the canon lacks" not in contract


def test_the_brief_the_tools_and_the_reference_say_it():
    brief = _read("commands/kg-ground.md")
    assert ("Before a lead to a node the canon does not hold, ask kg_ground_item again with known_nodes: true, and "
            "name the node it lists for that concept when there is one; kg_ground refuses such a lead until you have "
            "(nodes-not-asked).") in brief
    server = _read("scripts/kg_engine/server.py")
    assert "def kg_ground_item(target_id: str, kind: str = \"edge\", terms: str = \"\", known_nodes: bool = False)" in server
    assert "is refused as `nodes-not-asked` until kg_ground_item was asked for the edge's `known_nodes` (0.35.2)" in server
    ref = _read("skills/burgess/references/tools.md")
    assert "**Known nodes for a lead (0.35.2).**" in ref
