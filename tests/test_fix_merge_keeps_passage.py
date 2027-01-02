"""0.37.6: a merge keeps the passage of the edge it folds away.

When kg_merge rewrote two edges onto one id, `_merge_edge_pair` kept the winner's span and notes and dropped the
other edge's span. The section that span quoted then held no claim, so the next /burgess:kg-build read it again as
never extracted, and its extractor, which saw the merged-into node only if the section named it, was free to coin
the retired id once more, where the build would not offer the merge again (0.30.0 pairs only nodes one build wrote).

Field case, the first test project, 2026-12-07: the user merged `a-estrella-optimo` into `optimalidad-de-a-estrella`.
Both had a grounded `enables` edge from `heuristica-admisible`, one quoting §4.1.1 of the classical-AI report and one
a cell of its §5 comparison table, the only claim §5 had given. The merge kept §4.1.1's, and on a copy of the project
the next build planned §5 again. Now the folded edge's span, and the `also stated:` passages its notes held, stay on
the merged edge as `also stated:` segments, which coverage counts as it has since 0.23.1.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from kg_engine import evidence as ev
from kg_engine.model import Edge, EpistemicState, Provenance, edge_id
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
ARCH = (REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")

ONE = "A* is optimal when its heuristic is admissible, that is, when it never overestimates the real cost"
TWO = "Optimal with an admissible heuristic (A*)"
THREE = "an admissible heuristic keeps A* optimal on every graph we tried"
DOC = (f"## Search\n\n{ONE}.\n\n"
       f"## Comparison\n\n| Family | Guarantees |\n|---|---|\n| Search | {TWO} |\n\n"
       f"## Experiments\n\nIn short, {THREE}.\n")
NODES = [{"id": "admissible-heuristic", "label": "Admissible heuristic", "node_type": "primitive"},
         {"id": "a-star-optimality", "label": "Optimality of A*", "node_type": "claim"},
         {"id": "a-star-is-optimal", "label": "A* is optimal", "node_type": "claim"}]
KEPT = edge_id("admissible-heuristic", "enables", "a-star-optimality")
FOLDED = edge_id("admissible-heuristic", "enables", "a-star-is-optimal")


def _flat(text: str) -> str:
    return " ".join(text.split())


@pytest.fixture
def eng(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    src = tmp_path / "doc.md"
    src.write_text(DOC, encoding="utf-8")
    return KGEngine(project, tmp_path / "data", source_path=src, pack_path=PACK)


def _edge(target: str, span: str) -> dict:
    return {"source": "admissible-heuristic", "target": target, "relation": "enables", "span": span,
            "source_file": "doc.md"}


def _seed(eng, *, folded_span: str = TWO, kept_state: str = "grounded", folded_state: str = "grounded"):
    """The field's pair: one node's two edges, to the node kept and to the node folded, each judged."""
    assert eng.kg_write({"nodes": NODES, "edges": [_edge("a-star-optimality", ONE)]})["dispositions"]["ACCEPTED"] == 4
    assert eng.kg_write({"edges": [_edge("a-star-is-optimal", folded_span)]})["dispositions"]["ACCEPTED"] == 1
    for eid, state in ((KEPT, kept_state), (FOLDED, folded_state)):
        assert eng.kg_ground(eid, state, by="agent", note=f"{state} on its passage")["ok"]


def _merged(eng) -> Edge:
    out = eng.kg_merge("a-star-is-optimal", "a-star-optimality", user_accepts_loss=True)   # one test loses a grounding
    assert out["ok"], out
    assert [d["id"] for d in out["edges_deduped"]] == [KEPT]
    (edge,) = [e for e in eng.canon.all_edges() if e.id == KEPT]
    return edge


def _passages(edge: Edge) -> list:
    return [edge.span] + [span for span, _f in ev.also_passages(edge.notes)]


def test_the_folded_edges_passage_stays_and_its_section_stays_covered(eng):
    _seed(eng)
    assert eng.kg_build_plan("", "")["sections_uncovered"] == 1     # the experiments section was never extracted
    edge = _merged(eng)
    assert edge.epistemic_state == EpistemicState.GROUNDED and edge.verdict_by == "agent"
    assert edge.span == ONE and ev.also_passages(edge.notes) == [(TWO, "doc.md")]
    assert edge.notes.startswith("grounded on its passage | also stated: ")
    covered = [s["covered"] for s in eng._coverage([edge])["sections"]]
    assert covered == [True, True, False]
    plan = eng.kg_build_plan("", "")
    assert plan["sections_uncovered"] == 1                          # the comparison table is not planned again
    assert [s["title"] for f in plan["files"] for s in f["sections"] if not s.get("covered")] == ["Experiments"]


def test_the_passages_the_folded_edge_held_come_along(eng):
    # the folded edge was written again from another section while unverified, so it held a second passage
    assert eng.kg_write({"nodes": NODES, "edges": [_edge("a-star-optimality", ONE)]})["dispositions"]["ACCEPTED"] == 4
    eng.kg_write({"edges": [_edge("a-star-is-optimal", TWO)]})
    assert eng.kg_write({"edges": [_edge("a-star-is-optimal", THREE)]})["also_stated"] == [FOLDED]
    for eid in (KEPT, FOLDED):
        assert eng.kg_ground(eid, "grounded", by="agent", note="checked")["ok"]
    edge = _merged(eng)
    assert _passages(edge) == [ONE, TWO, THREE]
    assert eng.kg_build_plan("", "")["sections_uncovered"] == 0


def test_the_same_passage_is_kept_once(eng):
    _seed(eng, folded_span=ONE)
    edge = _merged(eng)
    assert edge.span == ONE and ev.also_passages(edge.notes) == []


def test_negative_information_keeps_its_verdict_and_the_other_passage(eng):
    _seed(eng, kept_state="grounded", folded_state="rejected")
    edge = _merged(eng)
    assert edge.epistemic_state == EpistemicState.REJECTED            # sticky, as since kg_merge began (§1.7)
    assert edge.span == TWO and edge.notes.startswith("rejected on its passage")
    assert ev.also_passages(edge.notes) == [(ONE, "doc.md")]            # the grounded edge's passage stays beside it
    assert [s["covered"] for s in eng._coverage([edge])["sections"]][:2] == [True, True]


def test_the_folded_edges_verdict_segments_are_not_carried():
    support = ev.support_segment("a passage of another source", "other.md")
    was = ev.span_was_segment("the span it rested on before", "doc.md")
    kept = Edge(source="h", target="x", relation="enables", span=ONE, source_file="doc.md",
                provenance=Provenance.SPAN_PRESENT, epistemic_state=EpistemicState.GROUNDED, notes="kept")
    folded = Edge(source="h", target="x", relation="enables", span=TWO, source_file="doc.md",
                  provenance=Provenance.SPAN_PRESENT, epistemic_state=EpistemicState.UNVERIFIED,
                  notes=f"folded | {support} | {was}")
    merged = KGEngine._merge_edge_pair(kept, folded)
    assert merged.notes == "kept | " + ev.also_segment(TWO, "doc.md")
    assert ev.supports_of(merged.notes) == [] and ev.spans_was(merged.notes) == []


def test_either_order_keeps_the_same_state_and_passages():
    a = Edge(source="h", target="x", relation="enables", span=ONE, source_file="doc.md",
             provenance=Provenance.SPAN_PRESENT, epistemic_state=EpistemicState.GROUNDED,
             verdict_by="agent", verdict_at="2026-12-07T12:24:54+00:00", notes="a")
    b = Edge(source="h", target="x", relation="enables", span=TWO, source_file="doc.md",
             provenance=Provenance.SPAN_PRESENT, epistemic_state=EpistemicState.GROUNDED,
             verdict_by="agent", verdict_at="2026-12-07T12:24:48+00:00", notes="b")
    ab, ba = KGEngine._merge_edge_pair(a, b), KGEngine._merge_edge_pair(b, a)
    assert ab.epistemic_state == ba.epistemic_state == EpistemicState.GROUNDED
    assert sorted(_passages(ab)) == sorted(_passages(ba)) == sorted([ONE, TWO])
    assert (ab.span, ab.notes, ab.verdict_at) == (ONE, "a | " + ev.also_segment(TWO, "doc.md"), a.verdict_at)


def test_a_full_edge_keeps_no_more_than_eight_passages_beside_its_span():
    held = " | ".join(ev.also_segment(f"passage {i} of the kept edge", "doc.md") for i in range(ev.ALSO_MAX))
    kept = Edge(source="h", target="x", relation="enables", span=ONE, source_file="doc.md",
                provenance=Provenance.SPAN_PRESENT, epistemic_state=EpistemicState.GROUNDED, notes=held)
    folded = Edge(source="h", target="x", relation="enables", span=TWO, source_file="doc.md",
                  provenance=Provenance.SPAN_PRESENT, epistemic_state=EpistemicState.UNVERIFIED)
    merged = KGEngine._merge_edge_pair(kept, folded)
    assert len(ev.also_passages(merged.notes)) == ev.ALSO_MAX and TWO not in merged.notes


def test_a_spanless_winner_takes_the_span_without_an_also_segment():
    winner = Edge(source="h", target="x", relation="enables", provenance=Provenance.INFERRED,
                  epistemic_state=EpistemicState.GROUNDED, verdict_by="agent", notes="inferred")
    spanned = Edge(source="h", target="x", relation="enables", span=TWO, source_file="doc.md",
                   provenance=Provenance.SPAN_PRESENT, epistemic_state=EpistemicState.UNVERIFIED)
    merged = KGEngine._merge_edge_pair(winner, spanned)
    assert merged.span == TWO and merged.provenance == Provenance.SPAN_PRESENT and merged.notes == "inferred"


def test_the_reference_and_the_architecture_state_the_rule():
    assert ("The edge folded away keeps its passages: its span, and the `also stated:` passages its notes held, "
            "stay on the merged edge as `also stated:` segments (0.37.6)") in _flat(TOOLS)
    assert "a merge keeps the passages of the edge it folds away (0.37.6, `KGEngine._carry_passages`)" in _flat(ARCH)
