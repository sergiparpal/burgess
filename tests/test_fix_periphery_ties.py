"""0.38.22: the periphery slate is ranked by specificity, proposes a pair once and keeps the endpoint cap.

`periphery` (§5) proposes a `bridges` edge from each node of the graph's bottom degree quartile to its best
non-adjacent anchor, scored (1/(degree+1))·(shared+1). In a sparse graph that quartile is all degree 1: one
neighbour, at most one shared, so every candidate scores 1.0, and `_rank` broke the tie by source id. On the first
test project's graph of 2026-12-16 (1,295 nodes) all 415 candidates scored 1.0 and the slate was its first ten ids,
all under «a». Two degree-1 siblings that picked each other were also proposed twice, once each way (94 of 321
pairs), so the dedup surfaced fewer than k; and one shared hub could take every slot.

Now equal scores rank by pair specificity (the anchor rule's own tie-break, §4), a pair is proposed once, and the
slate keeps bridge's and seed's endpoint cap (`ENDPOINT_CAP`). The score still ranks first.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

import networkx as nx

from kg_engine import generate as gen

REPO = Path(__file__).resolve().parents[1]
TOOLS = " ".join((REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8").split())
ARCH = " ".join((REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8").split())


def _graph(edges, spec):
    """A ranked graph as `load_graph` gives one: `degree` and `specificity` on each node, live edges."""
    G = nx.MultiDiGraph()
    deg = Counter()
    for a, b in edges:
        deg[a] += 1
        deg[b] += 1
    for n in deg:
        G.add_node(n, degree=deg[n], specificity=spec.get(n, 1.0), label=n)
    for a, b in edges:
        G.add_edge(a, b, id=f"e_{a}__x__{b}", relation="x", epistemic_state="grounded")
    return G


# Two hubs joined by an edge, each with two degree-1 leaves. The «a» leaves are vague, the «z» leaves specific; the
# hubs are the vaguest, so each leaf's best anchor is its sibling.
TWO_HUBS = [("h1", "a1"), ("h1", "a2"), ("h2", "z1"), ("h2", "z2"), ("h1", "h2")]
TWO_SPEC = {"h1": 0.5, "h2": 0.5, "a1": 1.0, "a2": 1.0, "z1": 3.0, "z2": 3.0}


def _pairs(cands):
    return [frozenset((c.source, c.target)) for c in cands]


def test_every_candidate_ties_on_its_score():
    """The premise: a degree-1 source shares at most its one neighbour, so its score is always 1.0."""
    cands = gen.periphery(_graph(TWO_HUBS, TWO_SPEC), failures=set(), k=10)
    assert {c.score for c in cands} == {1.0}


def test_a_tie_goes_to_the_more_specific_pair_not_the_smaller_id():
    cands = gen.periphery(_graph(TWO_HUBS, TWO_SPEC), failures=set(), k=1)
    assert _pairs(cands) == [frozenset(("z1", "z2"))]


def test_a_pair_is_proposed_once():
    cands = gen.periphery(_graph(TWO_HUBS, TWO_SPEC), failures=set(), k=10)
    assert sorted(_pairs(cands), key=sorted) == [frozenset(("a1", "a2")), frozenset(("z1", "z2"))]
    assert [(c.source, c.target) for c in cands] == [("z1", "z2"), ("a1", "a2")]  # from the smaller id


def test_the_surfaced_slate_holds_k_pairs():
    """Through 0.38.21 a k of 2 surfaced a1→a2 and a2→a1, which the dedup made one."""
    out = gen.run_generators(_graph(TWO_HUBS, TWO_SPEC), mechanism="periphery", failures=set(), k=2)
    assert len(out) == 2 and len(set(_pairs(out))) == 2


def test_one_endpoint_takes_at_most_two_slots():
    """Five leaves of one hub, «l5» the most specific: l1–l4 all pick it as their anchor."""
    edges = [("h", f"l{i}") for i in range(1, 6)] + [("h", "m1"), ("m1", "m2"), ("m2", "m3")]
    spec = {"h": 0.5, "l1": 1.0, "l2": 1.1, "l3": 1.2, "l4": 1.3, "l5": 4.0}
    cands = gen.periphery(_graph(edges, spec), failures=set(), k=10)
    slots = Counter(n for c in cands for n in (c.source, c.target))
    assert slots["l5"] == gen.ENDPOINT_CAP == 2
    assert max(slots.values()) <= gen.ENDPOINT_CAP


def test_the_score_still_ranks_first():
    hi = gen._edge_cand("periphery", "a", "b", "bridges", score=2.0, specificity=1.0, rationale="r", section="§5")
    lo = gen._edge_cand("periphery", "c", "d", "bridges", score=1.0, specificity=9.0, rationale="r", section="§5")
    assert gen._rank([lo, hi], 2, specific_first=True) == [hi, lo]


def test_the_default_rank_is_unchanged():
    """Every other mechanism keeps (-score, identity): the default slate is byte-stable."""
    a = gen._edge_cand("bridge", "a", "b", "bridges", score=1.0, specificity=1.0, rationale="r", section="s")
    z = gen._edge_cand("bridge", "z", "y", "bridges", score=1.0, specificity=9.0, rationale="r", section="s")
    assert gen._rank([z, a], 2) == [a, z]
    assert gen._rank([z, a], 2, specific_first=True) == [z, a]


def test_the_same_graph_gives_the_same_slate():
    G = _graph(TWO_HUBS, TWO_SPEC)
    one = [(c.source, c.target, c.score, c.specificity) for c in gen.periphery(G, failures=set(), k=10)]
    two = [(c.source, c.target, c.score, c.specificity) for c in gen.periphery(G, failures=set(), k=10)]
    assert one == two


def test_the_docs_say_it():
    assert "of equal scores the more specific pair first, each pair once, at most two slots per node (0.38.22)" in TOOLS
    assert "of equal scores the more specific pair first, each pair once, at most two slots per node (0.38.22)" in ARCH
