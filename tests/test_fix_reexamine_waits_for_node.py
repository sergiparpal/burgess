"""0.38.11: a rejected proposal into a node judged not to stand is not sent back for a second look.

A proposal is an edge with no span of its own, such as one edge of a generated compression's star. `kg_ground` has
refused to ground one into a rejected, failed or obsolete node since 0.17.1 (`hypothesis-into-non-live-node`), and the
grounder's contract says to reject it, because what it reduces to does not stand. But when a source changed under such
an edge, the plan queued it again (0.22.4) whatever its node's state, for a grounder to give it the one verdict it
already had.

In the first test project, from 2026-11-22 to 2026-12-11, automatic second looks judged 89 rejected items again and
changed no verdict. 37 of them were such edges: 13 of the 20 on 2026-12-11, 10 of them the star of one compression.

Now the edge waits for its node: the plan leaves it out and counts it, the `kg_context` advisory and GRAPH_REPORT.md
list it no longer and say how many wait, and its flag stays stored, so it comes back once the node is live. An edge
that quotes a span is still judged on its span, as 0.17.1 decided.
"""
from __future__ import annotations

import json
import sqlite3
import subprocess
from pathlib import Path

import pytest

from kg_engine.export import build_report
from kg_engine.model import Edge, EpistemicState, Node, Provenance, edge_id
from kg_engine.server import KGEngine, _register

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
GROUND_CMD = (REPO / "commands" / "kg-ground.md").read_text(encoding="utf-8")
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")

NOTES = "## Notes\n\nDegree approximates importance in every sampled network.\n"
SPAN = "Degree approximates importance in every sampled network"
# Three words of each edge (approval, ceremonies and one of its other end's) and one of the compression's (review).
STUDY = "## Findings\n\nApproval ceremonies and nightly review queues grew in the factories we watched.\n"
# Every word of the compression, so it is flagged as well, and four words of its star edge.
STAR_STUDY = "## Findings\n\nReview theatre hides defects in every release we read.\n"

NODE = "theatre"                                             # the generated compression
STAR = edge_id("ceremonies", "collapses_into", NODE)         # one edge of its star
LIVE = edge_id("ceremonies", "bridges", "audits")            # a proposal between two nodes that stand
NON_LIVE = [EpistemicState.REJECTED, EpistemicState.FAILED, EpistemicState.OBSOLETE]


def _flat(text: str) -> str:
    return " ".join(text.split())


@pytest.fixture
def rig(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "notes.md").write_text(NOTES, encoding="utf-8")
    eng = KGEngine(project, source_path=notes, pack_path=PACK)
    eng.canon.write_one(Node(id="ceremonies", label="Approval ceremonies", node_type="operation"))
    eng.canon.write_one(Node(id="audits", label="Nightly audits", node_type="operation"))
    out = eng.kg_propose({
        "nodes": [{"id": NODE, "label": "Review theatre hides defects", "node_type": "compression"}],
        "edges": [{"source": "ceremonies", "target": NODE, "relation": "collapses_into"},
                  {"source": "ceremonies", "target": "audits", "relation": "bridges"}]})
    assert out["dispositions"]["ACCEPTED"] == 3, out
    return eng, tmp_path


def _judge(eng, node_state=EpistemicState.REJECTED):
    """The pass that leaves the compression out of live topology and both proposals rejected, then the projection that
    sees the sources once."""
    assert eng.kg_ground(NODE, node_state.value, kind="node", note="no-support: the notes never state it")["ok"]
    for eid in (STAR, LIVE):
        assert eng.kg_ground(eid, "rejected", note="no-support: the notes never join them")["ok"]
    eng.kg_context()


def _add(eng, tmp_path, name="study.md", text=STUDY, level=4):
    folder = tmp_path / "downloads"
    folder.mkdir(exist_ok=True)
    (folder / name).write_text(text, encoding="utf-8")
    out = eng.kg_source_add(path=str(folder / name), level=level, role="primary")
    assert out["ok"], out
    eng.kg_context()                                         # the projection that raises the flags
    return out["name"]


def _stored(eng) -> "set[str]":
    con = sqlite3.connect(eng.projector.db_path)
    try:
        row = con.execute("SELECT value FROM meta WHERE key='reexaminable_verdicts'").fetchone()
        return {f["item_id"] for f in json.loads(row[0])}
    finally:
        con.close()


def _queued(plan) -> "list[str]":
    return [i["id"] for b in plan["batches"] for i in b]


def _counts(plan) -> "tuple[int, int, int]":
    q = plan["queue"]
    return q["reexaminable"], q["reexaminable_held"], q["reexaminable_end_not_live"]


def _advisory(eng) -> dict:
    return eng.kg_context()["advisory"]


def _listed(eng) -> "set[str]":
    return {f["item_id"] for f in _advisory(eng)["reexaminable_verdicts"]}


def _report_section(eng) -> str:
    md = build_report(eng).read_text(encoding="utf-8")
    return md[md.index("## Re-examinable verdicts"):md.index("## Source files")]


# --------------------------------------------------------------------------- the plan


@pytest.mark.parametrize("state", NON_LIVE)
def test_a_flagged_proposal_waits_for_the_node_that_does_not_stand(rig, state):
    eng, tmp = rig
    _judge(eng, state)
    _add(eng, tmp)
    assert _stored(eng) == {STAR, LIVE}                      # the source bears on both
    plan = eng.kg_ground_plan()
    assert _queued(plan) == [LIVE]                           # through 0.38.10 the star edge came back too
    assert _counts(plan) == (1, 0, 1)


def test_the_proposal_held_is_one_kg_ground_refuses_to_ground(rig):
    eng, tmp = rig
    _judge(eng)
    _add(eng, tmp)
    out = eng.kg_ground(STAR, "grounded", support_span=SPAN)
    assert out["error"] == "hypothesis-into-non-live-node" and out["node"] == NODE
    assert eng.kg_ground(LIVE, "grounded", support_span=SPAN)["ok"]      # the one it queues can change


def test_it_comes_back_once_its_node_is_live(rig, monkeypatch):
    eng, tmp = rig
    _judge(eng)
    _add(eng, tmp)
    assert STAR not in _queued(eng.kg_ground_plan())
    assert eng.kg_ground(NODE, "grounded", kind="node", support_span=SPAN)["ok"]
    # the next progress probe, which never projects, already lists it
    monkeypatch.setattr(eng.projector, "project", lambda *a, **k: pytest.fail("the plan projected"))
    plan = eng.kg_ground_plan()
    assert {"id": STAR, "kind": "edge", "reexamine": True} in [i for b in plan["batches"] for i in b]
    assert _counts(plan) == (2, 0, 0)


def test_the_flag_is_kept_across_projections_while_the_edge_waits(rig):
    eng, tmp = rig
    _judge(eng)
    _add(eng, tmp)
    _add(eng, tmp, "other.md", "## Other\n\nAn unrelated page on tides and harbours.\n")
    assert STAR in _stored(eng) and _counts(eng.kg_ground_plan()) == (1, 0, 1)


def test_the_rejected_node_itself_still_comes_back(rig):
    eng, tmp = rig
    _judge(eng)
    _add(eng, tmp, text=STAR_STUDY)
    assert _stored(eng) == {NODE, STAR}
    plan = eng.kg_ground_plan()
    assert _queued(plan) == [NODE]                           # its star waits for what its grounder says
    assert _counts(plan) == (1, 0, 1)


def test_reexamine_queues_the_node_the_user_names_and_its_star_waits(rig):
    eng, tmp = rig
    _judge(eng)
    _add(eng, tmp)
    plan = eng.kg_ground_plan(NODE, reexamine=True)
    assert plan["batches"] == [[{"id": NODE, "kind": "node", "reexamine": True}]]
    assert _counts(plan) == (0, 0, 1)


def test_a_focus_counts_the_waiting_edges_it_names(rig):
    eng, tmp = rig
    _judge(eng)
    _add(eng, tmp)
    assert _counts(eng.kg_ground_plan("audits")) == (1, 0, 0)            # names an end of the live one only
    plan = eng.kg_ground_plan(NODE)
    assert _queued(plan) == [] and _counts(plan) == (0, 0, 1)


def test_a_flag_a_verdict_has_answered_is_not_counted(rig):
    eng, tmp = rig
    _judge(eng)
    _add(eng, tmp)
    assert eng.kg_ground(STAR, "rejected", note="no-support: its node does not stand")["ok"]
    assert _counts(eng.kg_ground_plan()) == (1, 0, 0)


def test_one_that_waits_for_its_node_is_not_counted_as_waiting_for_a_source(rig):
    """A source that counts would not bring it back, so `reexaminable_held`, whose hint says so, leaves it out."""
    eng, tmp = rig
    _judge(eng)
    _add(eng, tmp, "post.md", level=5)                       # below the project's level: it can support nothing
    plan = eng.kg_ground_plan()
    assert _queued(plan) == [] and _counts(plan) == (0, 1, 1)
    adv = _advisory(eng)
    assert adv["reexaminable_verdicts"] == []
    assert adv["reexaminable_held"]["total"] == 1 and adv["reexaminable_end_not_live"]["total"] == 1


# --------------------------------------------------------------------------- what is a proposal


def test_a_proposal_once_promoted_on_a_citation_waits_too(rig):
    """0.17.1's own field edge: grounded on an outside citation, so `inferred` since, and rejected when its node was.
    It came back twice, and both grounders' notes open with «the tail compression stays rejected»."""
    eng, tmp = rig
    assert eng.kg_ground(STAR, "grounded", support_note="Knight & Leveson 1986")["provenance_upgraded_to"] == "inferred"
    _judge(eng)
    _add(eng, tmp)
    edge = next(e for e in eng.canon.all_edges() if e.id == STAR)
    assert edge.provenance == Provenance.INFERRED and not edge.span
    assert STAR in _stored(eng)
    plan = eng.kg_ground_plan()
    assert _queued(plan) == [LIVE] and _counts(plan) == (1, 0, 1)


def test_an_edge_that_quotes_a_span_is_still_judged_on_it(rig):
    """0.17.1: an edge with a span states its relation in the source, and one into a rejected node puts that node's
    verdict in question, not the span's."""
    eng, tmp = rig
    _judge(eng)
    eng.canon.write_one(Node(id="degree", label="Degree", node_type="metric", edges=[
        Edge(source="degree", target=NODE, relation="approximates", span=SPAN, source_file="notes.md")]))
    quoted = edge_id("degree", "approximates", NODE)
    assert eng.kg_ground(quoted, "rejected", note="wrong-node: the span names importance")["ok"]
    eng.kg_context()
    (tmp / "notes" / "notes.md").write_text(
        NOTES + "\nDegree grows with review theatre, which hides defects.\n", encoding="utf-8")
    eng.kg_context()
    assert quoted in _stored(eng)
    assert quoted in _queued(eng.kg_ground_plan()) and quoted in _listed(eng)
    assert eng.kg_ground(quoted, "grounded", note="the span states it")["ok"]


# --------------------------------------------------------------------------- what else lists the flags


def test_the_advisory_lists_what_the_plan_queues_and_counts_the_rest(rig):
    eng, tmp = rig
    _judge(eng)
    _add(eng, tmp)
    adv = _advisory(eng)
    assert [f["item_id"] for f in adv["reexaminable_verdicts"]] == [LIVE]
    assert adv["reexaminable_verdicts_total"] == 1 and "reexaminable_held" not in adv
    waiting = adv["reexaminable_end_not_live"]
    assert waiting["total"] == 1 and "once its node is live" in waiting["hint"]
    assert eng.kg_ground(NODE, "grounded", kind="node", support_span=SPAN)["ok"]
    adv = _advisory(eng)
    assert {f["item_id"] for f in adv["reexaminable_verdicts"]} == {STAR, LIVE}
    assert "reexaminable_end_not_live" not in adv


def test_a_failed_proposal_stays_listed(rig):
    """The plan queues no refuted item, whatever its node, so there is nothing to hold back: the list goes on naming
    it, as it names every failed item a source changed under."""
    eng, tmp = rig
    assert eng.kg_ground(NODE, "rejected", kind="node", note="no-support")["ok"]
    assert eng.kg_ground(STAR, "failed", note="refuted: a counter-example")["ok"]
    assert eng.kg_ground(LIVE, "rejected", note="no-support")["ok"]
    eng.kg_context()
    _add(eng, tmp)
    assert _listed(eng) == {STAR, LIVE} and "reexaminable_end_not_live" not in _advisory(eng)
    plan = eng.kg_ground_plan()
    assert _queued(plan) == [LIVE] and _counts(plan) == (1, 0, 0)


def test_the_report_leaves_them_out_and_says_how_many(rig):
    eng, tmp = rig
    _judge(eng)
    _add(eng, tmp)
    section = _report_section(eng)
    assert "source set changed since judged): 1\n" in section
    assert LIVE in section and STAR not in section
    assert "1 more rejected proposal(s) not listed" in section and "a node judged not to stand" in section
    assert eng.kg_ground(NODE, "grounded", kind="node", support_span=SPAN)["ok"]
    eng.kg_context()
    section = _report_section(eng)
    assert "source set changed since judged): 2\n" in section and STAR in section
    assert "not listed" not in section


# --------------------------------------------------------------------------- the contracts


def test_the_command_says_why_they_wait():
    flat = _flat(GROUND_CMD)
    assert "`reexaminable_end_not_live` (0.38.11)" in flat
    assert "`queue.reexaminable_end_not_live`" in flat


def test_the_reference_documents_the_count_and_the_advisory():
    flat = _flat(TOOLS)
    assert "`queue.reexaminable_end_not_live`" in flat and "`advisory.reexaminable_end_not_live`" in flat
    assert '"reexaminable_end_not_live": 0' in flat


def test_the_tool_descriptions_name_it(tmp_path):
    pytest.importorskip("mcp.server.fastmcp")
    import asyncio

    from mcp.server.fastmcp import FastMCP

    (tmp_path / "project").mkdir()
    (tmp_path / "notes.md").write_text(NOTES, encoding="utf-8")
    mcp = FastMCP("burgess-test")
    _register(mcp, KGEngine(tmp_path / "project", source_path=tmp_path / "notes.md", pack_path=PACK))
    described = {t.name: t.description or "" for t in asyncio.run(mcp.list_tools())}
    assert "queue.reexaminable_end_not_live" in described["kg_ground_plan"]
    assert "advisory.reexaminable_end_not_live" in described["kg_context"]
