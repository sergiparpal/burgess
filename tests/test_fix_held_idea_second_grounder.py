"""0.42.1: a grounding held on a rejected idea reaches its second grounder.

A grounder who judges a rejected idea again, because a source that bears on it came or the user asked, may find its
support with words of its own. That verdict is held for a second grounder (0.24.6). `kg_ground_plan` took a rejected
item among the held ones only when it was an edge, and its other loops leave a held item to that one, so the idea was
in no plan: it stayed rejected, its grounding waiting for a grounder nobody launched, and no report said so. Found in
the end-to-end run of 2027-01-01, where two passes left it out.

The second grounder was also told to decline by leaving the item unverified and recording it, which the engine refuses
for a rejected item: a hold declined that way stayed open. A rejected item is declined by rejecting it again.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from kg_engine.model import EpistemicState, edge_id
from tests.test_feat_attack_ideas import PIN as ATTACKED, _against_page, _attack
from tests.test_feat_attack_ideas import eng as attacked_eng  # noqa: F401 (fixture)
from tests.test_feat_grounder_search_terms import PIN, SPAN, _register
from tests.test_feat_grounder_search_terms import eng  # noqa: F401 (fixture)

REPO = Path(__file__).resolve().parents[1]
WORDS = "failure signal quorum threshold"
CONFIRM = {"id": PIN, "kind": "node", "confirm": True}


def _flat(path: str) -> str:
    return " ".join((REPO / path).read_text(encoding="utf-8").split())


def _items(plan) -> "list[dict]":
    return [i for b in plan["batches"] for i in b]


def _held(e, tmp, item=PIN, kind="node") -> None:
    """The item was rejected, and a grounder judging it again grounds it on a passage its own search found."""
    assert e.kg_ground(item, "rejected", kind=kind, note="no-support: nothing states it")["ok"]
    _register(e, tmp, for_items=item)
    assert e.kg_ground_item(item, kind, terms=WORDS)["ok"]
    out = e.kg_ground(item, "grounded", kind=kind, support_span=SPAN, note="the passage states it")
    assert out["held"] is True and out["needs_confirmation"] is True


def _state(e, node=PIN) -> EpistemicState:
    return e._canon_baseline()[node].epistemic_state


# ---- the plan ------------------------------------------------------------------------------------

def test_a_plain_pass_queues_it_for_its_second_grounder(eng):  # noqa: F811
    e, tmp = eng
    _held(e, tmp)
    assert _state(e) == EpistemicState.REJECTED
    plan = e.kg_ground_plan()
    assert plan["queue"]["confirm"] == 1 and plan["batches"][-1] == [CONFIRM]
    assert plan["waves"] == 1


@pytest.mark.parametrize("asked", [{"focus": PIN}, {"reexamine": True}, {"focus": PIN, "reexamine": True}])
def test_it_is_listed_once_however_the_pass_is_asked_for(eng, asked):  # noqa: F811
    """`--reexamine` used to list it as any rejected idea, `reexamine`; with its `confirm` row too it would go to two
    grounders at once."""
    e, tmp = eng
    _held(e, tmp)
    plan = e.kg_ground_plan(**asked)
    assert _items(plan) == [CONFIRM]
    assert (plan["queue"]["confirm"], plan["queue"]["reexamine"]) == (1, 0)


def test_a_focus_on_something_else_leaves_it_out(eng):  # noqa: F811
    e, tmp = eng
    _held(e, tmp)
    assert _items(e.kg_ground_plan(focus="entropía")) == []


def test_one_flagged_by_a_source_waits_only_for_its_second_grounder(eng):  # noqa: F811
    """The automatic road: a source that bears on a rejected idea flags it, and its first grounder asks for passages."""
    e, tmp = eng
    assert e.kg_ground(PIN, "rejected", kind="node", note="no-support: nothing states it")["ok"]
    e.kg_context()                                                    # the projection that sees the sources once
    _register(e, tmp, paragraphs=["Cada agente emite una señal; la señal se acumula hasta un umbral.",
                                  "Each worker emits a signal on failure; " + SPAN + "."])
    e.kg_context()
    first = e.kg_ground_plan()
    assert _items(first) == [{"id": PIN, "kind": "node", "reexamine": True}]
    assert first["queue"]["reexaminable"] == 1
    e.kg_ground_item(PIN, "node", terms=WORDS)
    assert e.kg_ground(PIN, "grounded", kind="node", support_span=SPAN)["held"]
    then = e.kg_ground_plan()
    assert _items(then) == [CONFIRM] and then["queue"]["reexaminable"] == 0


def test_a_grounded_idea_whose_refutation_is_held_is_listed_once(attacked_eng):  # noqa: F811
    e, tmp = attacked_eng
    assert e.kg_ground(ATTACKED, "grounded", kind="node", support_span="La entropía fija la flecha del tiempo.")["ok"]
    out = e.kg_source_add(path=str(_against_page(tmp)), level=1, role="primary", against_items=ATTACKED)
    assert e.kg_ground(ATTACKED, "failed", kind="node", refuted_by=_attack(e, out["name"]))["held"]
    rows = [i for i in _items(e.kg_ground_plan(focus=ATTACKED, reexamine=True)) if i["id"] == ATTACKED]
    assert rows == [{"id": ATTACKED, "kind": "node", "confirm": True}]


def test_with_no_usable_source_it_is_counted_and_not_queued(eng):  # noqa: F811
    e, tmp = eng
    _held(e, tmp)
    assert e.kg_source_policy(required_level=1)["ok"]
    plan = e.kg_ground_plan()
    assert _items(plan) == [] and plan["blocked"]["items"] == 1


# ---- the second grounder's two answers -----------------------------------------------------------

def test_confirmed_it_is_grounded_and_leaves_the_plan(eng):  # noqa: F811
    e, tmp = eng
    _held(e, tmp)
    out = e.kg_ground(PIN, "grounded", kind="node", support_span=SPAN, note="it states the quorum")
    assert (out["from"], out["to"], out["confirmed"]) == ("rejected", "grounded", True)
    plan = e.kg_ground_plan()
    assert plan["queue"]["confirm"] == 0 and _items(plan) == []


def test_declined_it_stays_rejected_and_leaves_the_plan(eng):  # noqa: F811
    e, tmp = eng
    _held(e, tmp)
    out = e.kg_ground(PIN, "rejected", kind="node", note="no-support: the passage speaks of workers, not agents")
    assert out["ok"] and (out["from"], out["to"]) == ("rejected", "rejected")
    plan = e.kg_ground_plan()
    assert plan["queue"]["confirm"] == 0 and _items(plan) == [] and _state(e) == EpistemicState.REJECTED


def test_it_is_told_to_decline_with_a_rejection(eng):  # noqa: F811
    e, tmp = eng
    _held(e, tmp)
    view = e.kg_ground_item(PIN, "node")["confirm"]
    assert (view["verdict"], view["was"], view["span"]) == ("grounded", "rejected", SPAN)
    assert "reject it again" in view["rule"] and "record it;" not in view["rule"]
    # what the old rule asked for is refused, and answers nothing
    assert e.kg_record_unsupported(PIN, "node", "the passage speaks of workers")["ok"] is False
    assert e.kg_ground(PIN, "unverified", kind="node", note="the passage speaks of workers")["ok"] is False
    assert e.kg_ground_plan()["queue"]["confirm"] == 1


def test_an_unverified_idea_keeps_its_rule(eng):  # noqa: F811
    e, tmp = eng
    _register(e, tmp, for_items=PIN)
    e.kg_ground_item(PIN, "node", terms=WORDS)
    assert e.kg_ground(PIN, "grounded", kind="node", support_span=SPAN)["held"]
    view = e.kg_ground_item(PIN, "node")["confirm"]
    assert "was" not in view and "leave the item unverified and record it" in view["rule"]
    assert e.kg_record_unsupported(PIN, "node", "the passage speaks of workers")["ok"]
    assert e.kg_ground_plan()["queue"]["confirm"] == 0


def test_a_rejected_proposed_relation_is_told_the_same(eng):  # noqa: F811
    """Queued since 0.32.0, with the rule that could not be followed."""
    e, tmp = eng
    e.kg_propose({"nodes": [{"id": "senal", "label": "señal de quórum", "node_type": "claim"}],
                  "edges": [{"source": PIN, "target": "senal", "relation": "enables"}]})
    eid = edge_id(PIN, "enables", "senal")
    _held(e, tmp, item=eid, kind="edge")
    assert {"id": eid, "kind": "edge", "confirm": True} in _items(e.kg_ground_plan())
    view = e.kg_ground_item(eid)["confirm"]
    assert view["was"] == "rejected" and "reject it again" in view["rule"]
    assert e.kg_ground(eid, "rejected", note="no-support: the passage joins neither")["ok"]
    assert e.kg_ground_plan()["queue"]["confirm"] == 0


# ---- the texts -----------------------------------------------------------------------------------

def test_the_texts_say_how_to_decline():
    grounder, command = _flat("agents/grounder.md"), _flat("commands/kg-ground.md")
    assert "When its `was` is `rejected` (0.42.1)" in grounder and "decline by rejecting it again" in grounder
    assert "and an item it marks `confirm` that already has a verdict" in grounder
    assert "one whose confirm.was is rejected: reject it again instead" in command
    assert "Since 0.42.1 it includes an idea rejected before" in command
    tools = _flat("skills/burgess/references/tools.md")
    assert "Through 0.42.0 a rejected idea was left out" in tools
