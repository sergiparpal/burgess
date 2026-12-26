"""0.38.18: a registration says why an item the source was found for does not come back.

`kg_source_add` records in `found_for` the items a source was found for: those the caller names and those the search
log shows it was read or proposed for. `comes_back` (0.24.5) lists the items that waited for a source before the
registration and wait no more. An item of `found_for` that was not waiting, or still waits, was in the first list and
not in the second, and nothing said why.

Field run of 2026-11-30 (the phase-3 project): the search log matched the registered page to two items. One had been
grounded the night before, so it was not waiting and did not come back. The session told the user «el motor no dice
por qué».

Now the answer gives `found_for_not_back`, each such item with `why`: `judged` (with its `state`), `not-waiting`,
`still-waiting` or `no-such-item`.
"""
from __future__ import annotations

from pathlib import Path

from kg_engine.model import edge_id

from test_fix_reexamine_needs_three_words import NOTES, _add, _flat, _pin, eng  # noqa: F401 — eng is a fixture

REPO = Path(__file__).resolve().parents[1]
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
SOURCES_CMD = (REPO / "commands" / "kg-sources.md").read_text(encoding="utf-8")

PAGE = ["Los agentes se reparten el trabajo pasando un token, sin ningún coordinador central."]
SPAN = "Degree approximates importance in every sampled network"


def _claim(e) -> str:
    """An unverified claim quoting the notes, which waits for no source."""
    out = e.kg_write({"nodes": [{"id": "degree", "label": "degree", "node_type": "primitive", "body": "degree"},
                                {"id": "importance", "label": "importance", "node_type": "primitive",
                                 "body": "importance"}],
                      "edges": [{"source": "degree", "target": "importance", "relation": "grounds", "span": SPAN,
                                 "source_file": "notes.md"}]})
    assert out["dispositions"]["REJECTED"] == 0, out
    return edge_id("degree", "grounds", "importance")


def test_an_item_with_a_verdict_is_named_with_its_state(eng):
    """The field case: the item was grounded before the source was registered for it."""
    e, tmp = eng
    eid = _claim(e)
    assert e.kg_ground(eid, "grounded", note="the notes state it")["ok"]
    out = _add(e, tmp, "reparto", PAGE, for_items=eid)
    assert out["found_for"] == [eid]
    assert out["comes_back"] == []
    assert out["found_for_not_back"] == [{"id": eid, "kind": "edge", "why": "judged", "state": "grounded"}]


def test_a_rejected_idea_is_named_too(eng):
    e, tmp = eng
    pid = "idea-reparto-c2d"
    _pin(e, pid, "Los agentes se reparten las tareas con un token que pasa de mano en mano sin coordinador.")
    assert e.kg_ground(pid, "rejected", kind="node", note="no-support: nothing states it")["ok"]
    out = _add(e, tmp, "reparto", PAGE, for_items=pid)
    assert out["found_for_not_back"] == [{"id": pid, "kind": "node", "why": "judged", "state": "rejected"}]


def test_an_item_that_waited_for_nothing_is_not_waiting(eng):
    e, tmp = eng
    eid = _claim(e)
    out = _add(e, tmp, "reparto", PAGE, for_items=eid)
    assert out["found_for_not_back"] == [{"id": eid, "kind": "edge", "why": "not-waiting"}]


def test_a_source_the_policy_does_not_accept_leaves_it_waiting(eng):
    e, tmp = eng
    pid = "idea-reparto-c2d"
    _pin(e, pid, "Los agentes se reparten las tareas con un token que pasa de mano en mano sin coordinador.")
    out = _add(e, tmp, "anuncio", PAGE, level=5, for_items=pid)
    assert out["source"]["usable"] is False and out["comes_back"] == []
    assert out["found_for_not_back"] == [{"id": pid, "kind": "node", "why": "still-waiting"}]


def test_an_id_the_search_log_matched_that_the_graph_no_longer_holds(eng, monkeypatch):
    """`for_items` refuses an unknown id (`item-not-found`), but the search log may name an item merged since."""
    e, tmp = eng
    monkeypatch.setattr(e, "_found_items", lambda *a, **k: (["idea-fusionada-c9z"], []))
    out = _add(e, tmp, "reparto", PAGE)
    assert out["found_for"] == ["idea-fusionada-c9z"]
    assert out["found_for_not_back"] == [{"id": "idea-fusionada-c9z", "why": "no-such-item"}]


def test_nothing_is_added_when_every_item_comes_back(eng):
    e, tmp = eng
    pid = "idea-reparto-c2d"
    _pin(e, pid, "Los agentes se reparten las tareas con un token que pasa de mano en mano sin coordinador.")
    out = _add(e, tmp, "reparto", PAGE, for_items=pid)
    assert [(i["id"], i["why"]) for i in out["comes_back"]] == [(pid, "found_for")]
    assert "found_for_not_back" not in out


def test_only_the_items_that_do_not_come_back_are_listed(eng):
    e, tmp = eng
    pid, eid = "idea-reparto-c2d", _claim(e)
    _pin(e, pid, "Los agentes se reparten las tareas con un token que pasa de mano en mano sin coordinador.")
    out = _add(e, tmp, "reparto", PAGE, for_items=f"{pid},{eid}")
    assert [i["id"] for i in out["comes_back"]] == [pid]
    assert [i["id"] for i in out["found_for_not_back"]] == [eid]


def test_the_command_and_the_reference_state_it():
    sources = _flat(SOURCES_CMD)
    assert "An item of `found_for` that is not in `comes_back` is in `found_for_not_back` (0.38.18)" in sources
    assert "never say the engine does not say why" in sources
    assert "`found_for_not_back` (0.38.18)" in _flat(TOOLS)
