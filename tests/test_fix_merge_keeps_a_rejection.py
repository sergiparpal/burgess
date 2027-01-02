"""0.42.4: a merge never drops a rejection.

`kg_merge` keeps the surviving node's verdict and takes the other's away with its note. So a rejected idea merged into
a concept went with its rejection and the reason, and a concept of the notes merged into a rejected idea became
rejected, and the answer said neither. A rejection is permanent negative memory (§1.7), which no write, edit by hand
or withdrawal lifts. So a node judged not to stand now merges only with one that has the same verdict, and the refusal
gives the reason and the command that has the idea judged again.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from kg_engine import sameconcept
from kg_engine.model import Edge, EpistemicState, Node, Provenance
from kg_engine.reconciler import Reconciler
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
SPAN = "Las dorsales oceánicas forman corteza nueva."
IDEA, TWIN, CONCEPT = "cliche-placas-o3", "compression-dorsales-1a2b3c4d", "empuje-de-las-dorsales"
REASON = "no-support: no source says that the ridges' height pushes the plates"


def _flat(path: str) -> str:
    return " ".join((REPO / path).read_text(encoding="utf-8").split())


def _idea(nid: str, label: str) -> Node:
    return Node(id=nid, label=label, node_type="claim", provenance=Provenance.HYPOTHESIZED, body=f"{label}.")


@pytest.fixture
def eng(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notas.md"
    notes.write_text(f"## Uno\n\n{SPAN}\n", encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    e.canon.write_nodes([
        _idea(IDEA, "Las dorsales empujan las placas"), _idea(TWIN, "El empuje de las dorsales mueve las placas"),
        Node(id=CONCEPT, label="Empuje de las dorsales", node_type="claim", body="Las dorsales empujan.",
             edges=[Edge(source=CONCEPT, target="corteza", relation="enables", span=SPAN, source_file="notas.md",
                         provenance=Provenance.SPAN_PRESENT)]),
        Node(id="corteza", label="Corteza nueva", node_type="primitive"),
    ], message="seed")
    return e


def _reject(e, nid=IDEA, note=REASON):
    assert e.kg_ground(nid, "rejected", kind="node", note=note)["ok"]


def _bytes(e) -> "dict[str, bytes]":
    return {p.name: p.read_bytes() for p in e.canon.note_paths()}


# ---- the refusal ----------------------------------------------------------------------------------

@pytest.mark.parametrize("frm, into", [(IDEA, CONCEPT), (CONCEPT, IDEA)])
@pytest.mark.parametrize("accepted", [False, True])
def test_a_rejected_idea_and_a_concept_do_not_merge(eng, frm, into, accepted):
    _reject(eng)
    before = _bytes(eng)
    out = eng.kg_merge(frm, into, user_accepts_loss=accepted)
    assert out["ok"] is False and out["error"] == "one of the two nodes is judged not to stand"
    assert out["judged"] == {"id": IDEA, "label": "Las dorsales empujan las placas", "state": "rejected",
                             "reason": REASON}
    assert out["other"] == {"id": CONCEPT, "state": "unverified"}
    assert out["judge_again"] == f"/burgess:kg-ground --reexamine {IDEA}"
    assert "Tell the user why" in out["hint"] and (out["from"], out["into"]) == (frm, into)
    assert _bytes(eng) == before


def test_nor_a_rejected_idea_and_one_that_waits_or_is_verified(eng):
    _reject(eng)
    assert eng.kg_merge(IDEA, TWIN)["judged"]["id"] == IDEA
    assert eng.kg_merge(TWIN, IDEA)["judged"]["id"] == IDEA
    assert eng.kg_ground(TWIN, "grounded", kind="node", support_span=SPAN, note="stated")["ok"]
    assert eng.kg_merge(TWIN, IDEA, user_accepts_loss=True)["other"] == {"id": TWIN, "state": "grounded"}


def test_the_command_it_names_queues_that_idea_alone(eng):
    _reject(eng)
    command, flag, nid = eng.kg_merge(IDEA, CONCEPT)["judge_again"].split()
    assert (command, flag) == ("/burgess:kg-ground", "--reexamine")
    assert [i["id"] for b in eng.kg_ground_plan(nid, "", reexamine=True)["batches"] for i in b] == [IDEA]


def test_once_judged_again_and_verified_the_two_merge(eng):
    _reject(eng)
    assert eng.kg_ground(IDEA, "grounded", kind="node", support_span=SPAN, note="stated")["ok"]
    out = eng.kg_merge(CONCEPT, IDEA)
    assert out["ok"] and eng.canon.read_node(IDEA).epistemic_state == EpistemicState.GROUNDED


def test_a_refuted_idea_is_not_offered_to_be_judged_again(eng):
    assert eng.kg_ground(IDEA, "failed", kind="node", note="the notes say the opposite")["ok"]
    _reject(eng, TWIN)
    for frm, into in ((IDEA, CONCEPT), (IDEA, TWIN), (TWIN, IDEA)):
        out = eng.kg_merge(frm, into)
        assert out["judged"]["id"] == IDEA and out["judged"]["state"] == "failed" and "judge_again" not in out
        assert out["judged"]["reason"] == "the notes say the opposite"


def test_it_comes_before_the_types_and_the_losses(eng):
    _reject(eng)
    node = eng.canon.read_node(CONCEPT)
    node.node_type = "operation"
    eng.canon.write_nodes([node], message="type")
    assert eng.kg_merge(IDEA, CONCEPT)["error"] == "one of the two nodes is judged not to stand"


# ---- two with one verdict -------------------------------------------------------------------------

def test_two_rejected_ideas_merge_and_keep_both_reasons(eng):
    other = "vague: it does not say which force"
    _reject(eng)
    _reject(eng, TWIN, other)
    out = eng.kg_merge(IDEA, TWIN)
    assert out["ok"] and not eng.canon.exists(IDEA)
    left = eng.canon.read_node(TWIN)
    assert left.epistemic_state == EpistemicState.REJECTED
    assert sameconcept.verdict_paragraphs(left) == [f"verdict (rejected): {other}", f"verdict (rejected): {REASON}"]
    assert Reconciler(eng.canon).scan(full_sweep=True).requarantined == []


def test_one_reason_given_twice_is_kept_once(eng):
    _reject(eng)
    _reject(eng, TWIN)
    assert eng.kg_merge(IDEA, TWIN)["ok"]
    assert eng.canon.read_node(TWIN).body.count(REASON) == 1


def test_two_live_nodes_merge_as_before(eng):
    out = eng.kg_merge(TWIN, CONCEPT)
    assert out["ok"] and eng.canon.read_node(CONCEPT).body == "Las dorsales empujan."


# ---- what the user is shown -----------------------------------------------------------------------

def test_the_reason_shown_is_the_latest_one_given_as_a_reason():
    node = _idea(IDEA, "X")
    node.epistemic_state = EpistemicState.REJECTED
    node.body = ("X.\n\nverdict (rejected): no-support: first\n\nverdict (unverified): support withdrawn\n\n"
                 "verdict (rejected): vague: second\n\nverdict (rejected): a second grounder agreed")
    assert sameconcept.judged_view(node)["reason"] == "vague: second"
    node.body = "X."
    assert "reason" not in sameconcept.judged_view(node)


def test_a_pair_judged_apart_since_it_was_found_is_not_offered(eng):
    pair = {"first": CONCEPT, "second": "corteza", "found_at": "2027-01-02T10:00:00+00:00", "node_type": "claim"}
    assert [p["second"]["id"] for p in eng._pairs_view([pair], None)] == ["corteza"]
    assert eng.kg_ground("corteza", "rejected", kind="node", note=REASON)["ok"]
    assert eng._pairs_view([pair], None) == []


def test_the_texts_say_it():
    for path in ("commands/kg-build.md", "commands/kg-ground.md", "skills/burgess/SKILL.md"):
        assert "`judge_again`" in _flat(path), path
    assert "one of the two nodes is judged not to stand" in _flat("skills/burgess/references/tools.md")
    assert "rejected idea" in _flat("docs/COMMANDS.md")
