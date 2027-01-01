"""0.38.29: the answer to a grounder's own request reaches it whole.

Field run of 2026-12-30 (the phase-3 project, on 0.38.28). A claim waited for the work it cites. That work was
registered, a long article, and `/burgess:kg-ground` judged the claim. Its grounder read the first answer, found nothing
that states the claim, and asked for passages with its own words, as its contract says. The answer came to 59,021
characters: the sections it had asked for, and once more every view of the first answer. Claude Code saves an answer
past 50,000 characters to a file, a grounder has no tool to read one, and the claim came back with no verdict and no
record. The first words stand while the sources do, so every later grounder would have met the same. It had happened to
an idea of the first project on 2026-12-05 (55.5 KB).

The texts here are made up, from no graph a run judged.
"""
from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path

import pytest

from kg_engine.model import EpistemicState, Node, Provenance, edge_id
from kg_engine.server import _WHOLE_ANSWER, KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
SHOWN = 50_000   # what Claude Code shows of an MCP tool's answer that declares nothing, in characters

SPAN = "careful sorting of the parcels lets the depot repair its vans in a better order"
EID = edge_id("careful-sorting", "enables", "repair-order")
PIN = "idea-sorting-first"
PIN_TEXT = "Careful sorting first: the depot sorts parcels by weight, and the repair order of its vans follows."
ASKED = "vans repaired by severity of their faults"
ITEM_KEYS = {"ok", "kind", "edge", "source_node", "target_node", "span_in_source", "requested_context", "not_repeated"}


def _answer(out: dict) -> str:
    """An answer as the server sends it."""
    return json.dumps(out, ensure_ascii=False, indent=2, default=str)


def _article() -> str:
    """A long article, its sections of about 3,000 characters: some share the claim's words, six the scout's and six
    the grounder's own, so no view gives an excerpt another one has."""
    parts = []
    for i in range(8):
        body = " ".join(f"Careful sorting of parcels at depot {i}-{j} changes the repair order of its vans, as note "
                        f"{i * 100 + j} says." for j in range(28))
        parts.append(f"<h2>Sorting site {i}</h2><p>{body}</p>")
    for i in range(6):
        body = " ".join(f"Ledger {i}-{j}: the clerk counted handling accuracy, page {i * 100 + j}." for j in range(48))
        parts.append(f"<h2>Ledger {i}</h2><p>{body}</p>")
    for i in range(6):
        body = " ".join(f"Workshop {i}-{j}: vans repaired by severity of faults, sheet {i * 100 + j}." for j in range(40))
        parts.append(f"<h2>Workshop {i}</h2><p>{body}</p>")
    return "<html><head><title>Depots</title></head><body><main>" + "".join(parts) + "</main></body></html>"


@pytest.fixture
def eng(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes.md"
    notes.write_text("## Notes\n\nHeat flows from hot to cold.\n", encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    e.tmp = tmp_path
    review = tmp_path / "review.md"
    review.write_text(f"## Depots\n\nThe study of 2019 (Ortiz et al.) says that {SPAN}.\n", encoding="utf-8")
    source = e.kg_source_add(path=str(review), level=1, role="secondary", build=True)
    assert source["ok"], source
    out = e.kg_write({"nodes": [{"id": "careful-sorting", "label": "Careful sorting of parcels", "node_type": "operation",
                                 "body": "The clerks sort the parcels by hand."},
                                {"id": "repair-order", "label": "Repair order of the vans", "node_type": "operation",
                                 "body": "Which van goes to the workshop first."}],
                      "edges": [{"source": "careful-sorting", "relation": "enables", "target": "repair-order",
                                 "span": SPAN, "source_file": source["name"]}]})
    assert out["dispositions"]["ACCEPTED"] == 3, out
    e.canon.write_nodes([Node(id=PIN, label=PIN_TEXT[:40] + "...", node_type="claim", provenance=Provenance.HYPOTHESIZED,
                              body=PIN_TEXT + "\n\n[diverge] pinned candidate=c1a brief=sorting")], message="pin")
    for item, kind in ((EID, "edge"), (PIN, "node")):
        out = e.kg_record_unsupported(item, kind, "reported: Ortiz et al. (2019)")
        assert out["ok"], out
    return e


def _register(e) -> str:
    """The article registered for both items, with the searches that found it on record."""
    page = e.tmp / "depots.html"
    page.write_text(_article(), encoding="utf-8")
    for item, kind in ((EID, "edge"), (PIN, "node")):
        assert e._log_source_search([{"type": "search", "kind": kind, "item": item, "stance": "for",
                                      "query": "clerk counted handling accuracy"}]) is None
    out = e.kg_source_add(path=str(page), level=1, role="primary", for_items=f"{EID},{PIN}")
    assert out["ok"], out
    return out["name"]


@pytest.mark.parametrize("item,kind", [(EID, "edge"), (PIN, "node")])
def test_the_answer_to_a_request_is_short_enough_to_be_shown(eng, item, kind):
    name = _register(eng)
    first = eng.kg_ground_item(item, kind)
    assert first["search_context"]["sections"] and first["waited"]["new_files"] == [name]
    asked = eng.kg_ground_item(item, kind, terms=ASKED)
    assert len(asked["requested_context"]["sections"]) == 6
    assert len(_answer(asked)) < SHOWN * 0.6, len(_answer(asked))
    # what 0.38.28 sent: both together
    assert len(_answer({**first, "requested_context": asked["requested_context"]})) > SHOWN


def test_it_holds_the_item_and_what_was_asked_for(eng):
    _register(eng)
    first, asked = eng.kg_ground_item(EID), eng.kg_ground_item(EID, terms=ASKED)
    assert set(asked) == ITEM_KEYS
    for key in ("edge", "source_node", "target_node", "span_in_source"):
        assert asked[key] == first[key], key
    ctx = asked["requested_context"]
    assert ctx["repeated"] is False and "second grounder" in " ".join(ctx["note"].split())
    assert all(s["title"].startswith("Workshop") for s in ctx["sections"])
    assert "without `terms`" in asked["not_repeated"]
    node = eng.kg_ground_item(PIN, "node", terms=ASKED)
    assert set(node) == {"ok", "kind", "node", "requested_context", "not_repeated"}
    assert node["node"] == eng.kg_ground_item(PIN, "node")["node"]


def test_the_first_answer_is_as_it_was_and_can_be_read_again(eng):
    _register(eng)
    first = eng.kg_ground_item(EID)
    eng.kg_ground_item(EID, terms=ASKED)
    assert eng.kg_ground_item(EID) == first and "not_repeated" not in first


def test_a_request_recorded_before_the_update_is_answered_the_new_way(eng):
    """The field's claim: its request is on record, and the next grounder's words are answered with its sections."""
    _register(eng)
    asked = eng.kg_ground_item(EID, terms=ASKED)["requested_context"]
    again = eng.kg_ground_item(EID, terms="parcels weight ledger")
    assert set(again) == ITEM_KEYS and again["requested_context"]["repeated"] is True
    assert again["requested_context"]["sections"] == asked["sections"]


def test_a_refused_request_and_a_leads_nodes_are_as_they_were(eng):
    _register(eng)
    assert eng.kg_ground_item(EID, terms="the of and")["error"] == "terms-empty"
    out = eng.kg_ground_item(EID, terms=ASKED, known_nodes=True)
    assert {"careful-sorting", "repair-order"} <= {n["id"] for n in out["known_nodes"]}


def test_support_found_after_it_is_still_held(eng):
    _register(eng)
    passage = eng.kg_ground_item(EID, terms=ASKED)["requested_context"]["sections"][0]["excerpt"].split(". ")[1]
    out = eng.kg_ground(EID, "grounded", kind="edge", note="the workshop's sheet", support_span=passage)
    assert out.get("needs_confirmation"), out
    assert eng._owner_of_edge(EID).edges[0].epistemic_state == EpistemicState.UNVERIFIED


def test_the_tool_declares_the_answer_a_grounder_must_read(eng):
    """A first answer can pass 50,000 characters too, and its grounder has no tool to read the file it would go to."""
    pytest.importorskip("mcp.server.fastmcp")
    from mcp.server.fastmcp import FastMCP

    from kg_engine.server import _register as register_tools
    mcp = FastMCP("burgess-test")
    register_tools(mcp, eng)
    meta = {t.name: t.model_dump(by_alias=True).get("_meta") for t in asyncio.run(mcp.list_tools())}
    assert meta["kg_ground_item"] == _WHOLE_ANSWER == {"anthropic/maxResultSizeChars": 100_000}
    # the matcher (0.41.0) has no tool to read a file either
    assert {name for name, m in meta.items() if m} == {"kg_ground_item", "kg_concept_list", "kg_same_concepts"}
    assert meta["kg_concept_list"] == meta["kg_same_concepts"] == _WHOLE_ANSWER


def test_the_grounder_is_told():
    flat = {rel: " ".join((REPO / rel).read_text(encoding="utf-8").split())
            for rel in ("agents/grounder.md", "commands/kg-ground.md", "skills/burgess/references/tools.md")}
    assert "with the item and nothing else (0.38.29)" in flat["agents/grounder.md"]
    assert "your first answer still stand, so judge the item on both" in flat["agents/grounder.md"]
    assert "none of the excerpts you already have: judge the item on both" in flat["commands/kg-ground.md"]
    assert "`not_repeated`" in flat["skills/burgess/references/tools.md"]
