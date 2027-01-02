"""0.42.2: a merge says which verified claims it loses, and asks before it loses them.

Where the two nodes of a merge hold one claim with opposite verdicts, the rejection stays (§1.7), and a claim that
relates the two is dropped. The answer gave only the state left or the id dropped, so nobody was told. In the
end-to-end run of 2027-01-01 one of 19 merges cost a verified claim, and only after an earlier merge of the same answer
had joined the other end, so the pair alone showed nothing. The review of the whole graph then offered two pairs whose
merge would have undone a grounder's correction.

Now each pair offered lists what its merge would lose, `kg_merge` refuses such a merge until the user accepts the
loss, and the claim left rejected is judged again with the passage of the verified one.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from kg_engine import sameconcept
from kg_engine.model import Edge, EpistemicState, Node, Provenance, edge_id
from kg_engine.reconciler import Reconciler
from kg_engine.server import KGEngine
from test_fix_tool_descriptions_fit import LIMIT

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
BUILD = "2027-01-01T10:00:00+00:00"
ES = "El basalto contiene magnetita y puede distorsionar las lecturas de la brújula."
EN = "Basalt contains magnetite and can distort compass readings."
OTHER = "La magnetita registra el campo magnético terrestre al enfriarse."
JOINS = "La magnetita explica el magnetismo del mineral llamado magnetite en inglés."
NOTES = f"## Uno\n\n{ES}\n\n{OTHER}\n\n## Two\n\n{EN}\n\n## Tres\n\n{JOINS}\n"
KEPT, GONE = "magnetita", "magnetite"
CLAIM, FOLDED = edge_id(KEPT, "enables", "distorsion"), edge_id(GONE, "enables", "distorsion")
REASON = "wrong-node: the subject of «can distort» is basalt"


def _flat(path: str) -> str:
    return " ".join((REPO / path).read_text(encoding="utf-8").split())


def _edge(source, relation, target, span=ES) -> Edge:
    return Edge(source=source, target=target, relation=relation, span=span, source_file="notas.md",
                provenance=Provenance.SPAN_PRESENT)


@pytest.fixture
def eng(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notas.md"
    notes.write_text(NOTES, encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    e.canon.write_nodes([
        Node(id=KEPT, label="Magnetita", node_type="primitive", body="Mineral magnético.",
             edges=[_edge(KEPT, "enables", "distorsion")]),
        Node(id=GONE, label="Magnetite", node_type="primitive", body="A magnetic mineral.",
             edges=[_edge(GONE, "enables", "distorsion", EN)]),
        Node(id="distorsion", label="Distorsión de la brújula", node_type="claim", body="Lecturas falsas."),
        Node(id="registro", label="Registro del campo", node_type="claim", body="Campo fijado en la roca."),
    ], message="seed")
    return e


def _judge(e, verified=CLAIM, rejected=FOLDED, **kw):
    assert e.kg_ground(verified, "grounded", note="it states it")["ok"]
    assert e.kg_ground(rejected, "rejected", note=REASON, **kw)["ok"]


def _states(e) -> "dict[str, str]":
    return {x.id: x.epistemic_state.value for n in e.canon.all_nodes() for x in n.edges}


def _add(e, node_id, *edges):
    node = e.canon.read_node(node_id)
    node.edges.extend(edges)
    e.canon.write_nodes([node], message="more")


# ---- the merge ------------------------------------------------------------------------------------

def test_a_merge_that_loses_a_verified_claim_changes_nothing_until_it_is_accepted(eng):
    _judge(eng)
    before = {p.name: p.read_bytes() for p in eng.canon.note_paths()}
    out = eng.kg_merge(GONE, KEPT)
    assert out["ok"] is False and out["error"] == "the merge would lose verified claims"
    assert "Tell the user" in out["hint"] and "user_accepts_loss" in out["hint"]
    assert out["would_lose"] == {"verified": 1, "claims": [{
        "id": CLAIM, "claim": "magnetita enables distorsion", "span": ES, "becomes": "rejected",
        "against": {"id": FOLDED, "claim": "magnetite enables distorsion", "reason": REASON}}]}
    assert {p.name: p.read_bytes() for p in eng.canon.note_paths()} == before
    done = eng.kg_merge(GONE, KEPT, user_accepts_loss=True)
    assert done["ok"] and done["verified_lost"] == out["would_lose"] and done["judged_again"] == [CLAIM]
    assert _states(eng) == {CLAIM: "rejected"}                              # negative information still wins (§1.7)


def test_it_does_not_depend_on_which_name_stays(eng):
    _judge(eng)
    lost = eng.kg_merge(KEPT, GONE)["would_lose"]["claims"]
    assert [c["id"] for c in lost] == [CLAIM]


def test_a_verified_claim_that_relates_the_two_is_told(eng):
    _add(eng, KEPT, _edge(KEPT, "grounds", GONE, JOINS))
    eid = edge_id(KEPT, "grounds", GONE)
    assert eng.kg_ground(eid, "grounded", note="it states it")["ok"]
    claim, = eng.kg_merge(GONE, KEPT)["would_lose"]["claims"]
    assert (claim["id"], claim["becomes"]) == (eid, "dropped") and "relates the two" in claim["why"]
    out = eng.kg_merge(GONE, KEPT, user_accepts_loss=True)
    assert out["ok"] and "judged_again" not in out and len(out["self_loops_dropped"]) == 1


def test_a_rejected_claim_between_the_two_is_no_claim_to_judge_again(eng):
    """It stays as a self-loop (§1.7), under the id the verified one the other way round would have had."""
    _add(eng, KEPT, _edge(KEPT, "grounds", GONE, JOINS))
    _add(eng, GONE, _edge(GONE, "grounds", KEPT, EN))
    _judge(eng, edge_id(KEPT, "grounds", GONE), edge_id(GONE, "grounds", KEPT))
    claim, = eng.kg_merge(GONE, KEPT)["would_lose"]["claims"]
    assert claim["becomes"] == "dropped" and "against" not in claim
    assert "judged_again" not in eng.kg_merge(GONE, KEPT, user_accepts_loss=True)
    assert [i for i in _queued(eng) if i.get("reexamine")] == []


def test_a_loss_at_the_other_end_of_another_node_s_claims_is_told(eng):
    """The two nodes are the targets: the collision is in a third node's file."""
    _add(eng, "registro", _edge("registro", "attacks", KEPT, OTHER), _edge("registro", "attacks", GONE, EN))
    _judge(eng, edge_id("registro", "attacks", KEPT), edge_id("registro", "attacks", GONE))
    assert [c["claim"] for c in eng.kg_merge(GONE, KEPT)["would_lose"]["claims"]] == ["registro attacks magnetita"]


def test_an_earlier_merge_can_bring_a_loss_the_pair_did_not_show(eng):
    """The run's case: the two claims met only once their targets were one."""
    eng.canon.write_nodes([Node(id="distortion", label="Distortion of readings", node_type="claim", body="Wrong.")],
                          message="more")
    gone = eng.canon.read_node(GONE)
    gone.edges = [_edge(GONE, "enables", "distortion", EN)]
    eng.canon.write_nodes([gone], message="more", merge=False)
    _judge(eng, rejected=edge_id(GONE, "enables", "distortion"))
    nodes = eng._canon_baseline()
    assert eng._would_lose(GONE, KEPT, nodes) == [] and eng._would_lose("distortion", "distorsion", nodes) == []
    assert eng.kg_merge("distortion", "distorsion")["ok"]
    assert eng.kg_merge(GONE, KEPT)["would_lose"]["verified"] == 1


@pytest.mark.parametrize("other", ["grounded", None])
def test_a_merge_that_loses_nothing_verified_asks_nothing(eng, other):
    assert eng.kg_ground(CLAIM, "grounded", note="it states it")["ok"]
    if other:
        assert eng.kg_ground(FOLDED, other, note="it states it")["ok"]
    out = eng.kg_merge(GONE, KEPT)
    assert out["ok"] and "verified_lost" not in out and "judged_again" not in out
    assert _states(eng) == {CLAIM: "grounded"}


def test_a_merge_of_two_types_tells_the_loss_with_them(eng):
    _judge(eng)
    gone = eng.canon.read_node(GONE)
    gone.node_type = "operation"
    eng.canon.write_nodes([gone], message="type", merge=False)
    out = eng.kg_merge(GONE, KEPT)
    assert "node_type conflict" in out["error"] and out["would_lose"]["verified"] == 1
    assert eng.kg_merge(GONE, KEPT, "primitive")["error"] == "the merge would lose verified claims"
    assert eng.kg_merge(GONE, KEPT, "primitive", True)["ok"]


def test_an_idea_verified_by_itself_goes_with_its_node(eng):
    eng.kg_propose({"nodes": [{"id": "idea", "label": "La magnetita guarda el campo", "node_type": "primitive",
                               "body": "La magnetita guarda el campo."}]})
    assert eng.kg_ground("idea", "grounded", kind="node", support_span=OTHER)["ok"]
    claim, = eng.kg_merge("idea", KEPT)["would_lose"]["claims"]
    assert (claim["id"], claim["claim"], claim["becomes"]) == ("idea", "La magnetita guarda el campo", "dropped")
    assert "would_lose" not in eng.kg_merge(KEPT, "idea")                   # folded into it, the idea keeps its verdict


def test_the_verdict_left_survives_the_reconciler(eng):
    _judge(eng)
    recon = Reconciler(eng.canon)
    recon.scan(full_sweep=True)
    assert eng.kg_merge(GONE, KEPT, user_accepts_loss=True)["ok"]
    assert recon.scan(full_sweep=True).requarantined == []
    assert _states(eng) == {CLAIM: "rejected"}


# ---- judged again --------------------------------------------------------------------------------

def _queued(e) -> "list[dict]":
    return [i for b in e.kg_ground_plan()["batches"] for i in b]


def test_the_claim_left_rejected_is_judged_again_with_the_verified_one_s_passage(eng):
    _judge(eng)
    assert _queued(eng) == []
    assert eng.kg_merge(GONE, KEPT, user_accepts_loss=True)["ok"]
    plan = eng.kg_ground_plan()
    assert _queued(eng) == [{"id": CLAIM, "kind": "edge", "reexamine": True}] and plan["queue"]["restated"] == 1
    view = eng.kg_ground_item(CLAIM)["restated"]
    passage, = view["passages"]
    assert (passage["span"], passage["merged_from"], passage["was"]) == (ES, "magnetita enables distorsion", "grounded")
    assert passage["section"] == 1 and "merged two concepts" in view["rule"] and "an extraction read" not in view["rule"]
    assert "restated" not in eng.kg_build_plan("", "")                       # no extractor read it
    assert eng.kg_ground(CLAIM, "rejected", note="no-support: both speak of basalt")["ok"]
    assert _queued(eng) == [] and eng.kg_ground_item(CLAIM)["restated"] is None


def test_two_verdicts_on_one_passage_come_back_too(eng):
    """A correction quotes the passage of the claim it corrects, so the verdicts differ only by the name."""
    gone = eng.canon.read_node(GONE)
    gone.edges = [_edge(GONE, "enables", "distorsion", ES)]
    eng.canon.write_nodes([gone], message="same passage", merge=False)
    _judge(eng)
    assert eng.kg_merge(GONE, KEPT, user_accepts_loss=True)["judged_again"] == [CLAIM]
    out = eng.kg_ground(CLAIM, "grounded", support_span=ES, note="the two names are one mineral")
    assert out["ok"] and not out.get("held") and _states(eng) == {CLAIM: "grounded"}


def test_a_waiting_claim_folded_into_a_rejected_one_is_judged_on_its_own_passage(eng):
    assert eng.kg_ground(FOLDED, "rejected", note=REASON)["ok"]
    out = eng.kg_merge(GONE, KEPT)                                            # nothing verified goes: nothing to ask
    assert out["ok"] and "verified_lost" not in out and out["judged_again"] == [CLAIM]
    assert eng.kg_ground_item(CLAIM)["restated"]["passages"][0]["was"] == "unverified"


def test_a_waiting_claim_on_the_passage_already_judged_is_not(eng):
    gone = eng.canon.read_node(GONE)
    gone.edges = [_edge(GONE, "enables", "distorsion", ES)]
    eng.canon.write_nodes([gone], message="same passage", merge=False)
    assert eng.kg_ground(FOLDED, "rejected", note=REASON)["ok"]
    assert "judged_again" not in eng.kg_merge(GONE, KEPT) and _queued(eng) == []


def test_a_refuted_claim_is_told_and_never_reopened(eng):
    assert eng.kg_ground(CLAIM, "grounded", note="it states it")["ok"]
    assert eng.kg_ground(FOLDED, "failed", note="refuted")["ok"]
    out = eng.kg_merge(GONE, KEPT)
    assert out["would_lose"]["claims"][0]["becomes"] == "failed"
    done = eng.kg_merge(GONE, KEPT, user_accepts_loss=True)
    assert done["ok"] and "judged_again" not in done and _queued(eng) == []


def test_a_passage_no_longer_in_the_notes_brings_nothing_back(eng, tmp_path):
    _judge(eng)
    (tmp_path / "notas.md").write_text(NOTES.replace(ES, "Otra frase."), encoding="utf-8")
    out = eng.kg_merge(GONE, KEPT, user_accepts_loss=True)
    assert out["ok"] and out["verified_lost"]["verified"] == 1 and "judged_again" not in out


# ---- before the user answers ----------------------------------------------------------------------

def _created(e, node_id, at):
    node = e.canon.read_node(node_id)
    node.created_at = at
    e.canon.write_nodes([node], message="at", merge=False)


def test_the_reader_and_the_user_see_the_loss_beside_the_pair(eng):
    _judge(eng)
    for nid in (KEPT, "distorsion", "registro"):
        _created(eng, nid, "2027-01-01T08:00:00+00:00")
    _created(eng, GONE, "2027-01-01T10:05:00+00:00")
    pair = {"a": GONE, "b": KEPT}
    read, = eng.kg_same_concepts([pair], BUILD)["pairs"]
    assert [c["id"] for c in read["would_lose"]["claims"]] == [CLAIM]
    offered, = eng.kg_same_concepts([{**pair, "keep": KEPT, "why": "traducción"}], BUILD, offer_to_user=True)["offered"]
    listed, = eng.kg_build_plan("", "", BUILD)["possible_duplicates"]
    assert offered == listed and listed["would_lose"]["claims"][0]["becomes"] == "rejected"


def test_a_pair_that_loses_nothing_says_nothing(eng):
    read, = eng.kg_same_concepts([{"a": GONE, "b": KEPT}])["pairs"]
    assert set(read) == {"a", "b"}


def test_a_grounder_s_correction_is_marked_and_comes_first(eng):
    _add(eng, KEPT, _edge(KEPT, "defends_against", "registro", OTHER))
    _add(eng, GONE, _edge(GONE, "defends_against", "registro", EN))
    _judge(eng, edge_id(KEPT, "defends_against", "registro"), edge_id(GONE, "defends_against", "registro"))
    eng.kg_ground_item(FOLDED, known_nodes=True)
    _judge(eng, lead="magnetita enables distorsion")
    claims = eng.kg_same_concepts([{"a": GONE, "b": KEPT}])["pairs"][0]["would_lose"]["claims"]
    assert [(c["id"], c.get("corrects")) for c in claims] == [(CLAIM, True),
                                                            (edge_id(KEPT, "defends_against", "registro"), None)]


def test_a_long_list_is_cut_and_counted():
    def edge(i, state):
        return Edge(source="a", target=f"t{i}", relation="enables", span="x " * 300, epistemic_state=state)
    lost = [(edge(i, EpistemicState.GROUNDED), None, None) for i in range(14)]
    out = sameconcept.losses(lost)
    assert out["verified"] == 14 and len(out["claims"]) == sameconcept.MAX_LOST
    assert all(len(c["span"]) <= sameconcept.PASSAGE_CHARS + 1 for c in out["claims"])
    assert sameconcept.losses([]) is None


@pytest.mark.parametrize("notes, reason", [
    (f"{REASON} | lead: a enables b | also stated: {{}}", REASON),
    ("no-support: first | wrong-relation: later | lead: none", "wrong-relation: later"),
    ("compression §7: miembro", ""), ("", ""), (None, "")])
def test_the_reason_shown_is_the_latest_rejection_s(notes, reason):
    assert sameconcept.rejection_reason(notes) == reason


def test_the_preview_changes_nothing(eng):
    _judge(eng)
    nodes = eng._canon_baseline()
    before = json.dumps([n.to_dict() if hasattr(n, "to_dict") else [e.to_dict() for e in n.edges]
                         for n in nodes.values()], default=str)
    eng._would_lose(GONE, KEPT, nodes)
    assert json.dumps([n.to_dict() if hasattr(n, "to_dict") else [e.to_dict() for e in n.edges]
                       for n in nodes.values()], default=str) == before


def test_a_secret_leaves_scrubbed(eng, tmp_path):
    token = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"      # GitHub-token SHAPED, not a real one
    assert eng.kg_ground(CLAIM, "grounded", note="it states it")["ok"]
    assert eng.kg_ground(FOLDED, "rejected", note=f"no-support: it only names {token}")["ok"]
    assert token not in json.dumps(eng.kg_merge(GONE, KEPT))


# ---- the texts -----------------------------------------------------------------------------------

def test_the_texts_say_it():
    matcher, build, ground = _flat("agents/matcher.md"), _flat("commands/kg-build.md"), _flat("commands/kg-ground.md")
    grounder, skill = _flat("agents/grounder.md"), _flat("skills/burgess/SKILL.md")
    assert "`corrects: true`" in matcher and "merging them would undo that" in matcher
    assert "give each verified claim the merge would lose" in matcher
    assert "user_accepts_loss: true only for a pair whose losses you showed" in matcher
    assert "When a pair has `would_lose` (0.42.2)" in build
    assert "Never pass `user_accepts_loss` for a loss the user has not read" in build
    assert "pass `user_accepts_loss: true` only if the user still wants the merge" in ground
    assert "**When a passage has `merged_from` (0.42.2)**" in grounder
    assert "pass `user_accepts_loss: true` only for a loss the user has read" in skill
    assert "**A merge can lose a verified claim, and Burgess tells you first** (since 0.42.2)" in _flat("docs/COMMANDS.md")
    assert "user_accepts_loss=false" in _flat("skills/burgess/references/tools.md")


def test_the_tool_asks_for_the_user_s_word():
    source = (REPO / "scripts" / "kg_engine" / "server.py").read_text(encoding="utf-8")
    text = source.split('def kg_merge(from_id: str, into_id: str, node_type: str = "", user_accepts_loss')[1]
    text = text.split('"""')[1]
    assert len(text) < LIMIT and "pass `user_accepts_loss: true` only when they still want the merge" in " ".join(text.split())
