"""0.37.3: the view draws an obsolete edge as one, and a node's verdict as a badge.

Checked on the user's request (2026-12-06), whether the legend of the view `/burgess:kg-view` renders matches what
the graph now holds. The HTML legend was last changed in 0.15.2, the report's never since the foundation:

- An `obsolete` edge (0.27.0: its passage left its file) had no key. The template knew only the failure states, so
  it drew such an edge with the unverified line and let it pull the layout, while `projector._live_subgraph` leaves
  it out of every rank (`model.NON_LIVE_STATE_VALUES`). In another test project its one obsolete edge was the only
  dashed line of a graph with no unverified edge.
- A node's verdict had no channel. The view never received a node's state, so in the first test project 8 rejected
  clichés and compressions looked like the 120 ideas still waiting for a source, and 4 grounded nodes like any other.
- The report's legend, which says it mirrors the HTML, lacked 0.15.1's lighter inferred line, and both listed
  `hypothesized` among the states, though it is a provenance drawn dotted only while unverified.

Now an obsolete edge is drawn as a brown double line and pulls nothing; a node carries a badge in its state's edge
colour, and its state in the tooltip; the report's legend mirrors the HTML again and its summary counts the nodes
by state.
"""
from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from kg_engine import __version__, export
from kg_engine.model import FAILURE_STATE_VALUES, NON_LIVE_STATE_VALUES
from kg_engine.templates.graph_html import HTML_TEMPLATE

NODE = shutil.which("node")
GREEN, RED, GREY, BROWN = "#2e7d32", "#c62828", "#9e9e9e", "#8d6e63"


def _block(text: str, opener: str) -> str:
    """`opener` and the brace-balanced block that follows it, from `text`."""
    start = text.index(opener)
    i, depth = text.index("{", start), 0
    for j in range(i, len(text)):
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        if depth == 0:
            return text[start:j + 1]
    raise AssertionError(f"unbalanced block after {opener!r}")


def _run(*lines: str):
    """The template's own blocks under node, with the two state sets injected as export.build_html does."""
    script = "\n".join([
        f"var FAILURE_STATES = {json.dumps(sorted(FAILURE_STATE_VALUES))};",
        f"var NON_LIVE_STATES = {json.dumps(sorted(NON_LIVE_STATE_VALUES))};",
        "var els = {};",
        "var document = { getElementById: function (id) { return els[id] || (els[id] = { style: {} }); } };",
        _block(HTML_TEMPLATE, "var PALETTE = {") + ";",
        _block(HTML_TEMPLATE, "function edgeStyle(l) {"),
        _block(HTML_TEMPLATE, "function nodeMark(n) {"),
        _block(HTML_TEMPLATE, "function paintLegend() {"),
        _block(HTML_TEMPLATE, "function isLive(l) {"),
        *lines,
    ])
    out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@pytest.mark.skipif(NODE is None, reason="node not on PATH")
def test_an_obsolete_edge_has_a_line_of_its_own():
    got = _run(
        "var c = [['obsolete', 'span-present'], ['obsolete', 'inferred'], ['unverified', 'span-present']];",
        "console.log(JSON.stringify(c.map(function (x) {"
        " return edgeStyle({ epistemic_state: x[0], provenance: x[1] }); })));")
    present, inferred, unverified = got
    assert present == {"color": BROWN, "width": 1, "dash": [], "double": True, "alpha": 1}
    # an inferred obsolete edge is lighter, as in every state (0.15.1); the line itself stays the state's
    assert inferred == {**present, "alpha": 0.4}
    # through 0.37.2 it fell through to this line
    assert unverified["color"] == GREY and unverified["dash"] == [6, 4] and "double" not in unverified


@pytest.mark.skipif(NODE is None, reason="node not on PATH")
def test_the_layout_springs_live_edges_only():
    states = ["grounded", "unverified", "rejected", "failed", "obsolete"]
    got = _run(f"var states = {json.dumps(states)};",
               "console.log(JSON.stringify(states.map(function (s) { return isLive({ epistemic_state: s }); })));")
    live = dict(zip(states, got))
    assert live == {"grounded": True, "unverified": True, "rejected": False, "failed": False, "obsolete": False}
    # exactly the edges projector._live_subgraph leaves out of the ranks
    assert {s for s, ok in live.items() if not ok} == set(NON_LIVE_STATE_VALUES)


@pytest.mark.skipif(NODE is None, reason="node not on PATH")
def test_a_nodes_verdict_is_a_badge_in_its_edges_colour():
    states = ["grounded", "rejected", "failed", "obsolete", "unverified", None]
    got = _run(
        f"var states = {json.dumps(states)};",
        "console.log(JSON.stringify(states.map(function (s) {"
        " return [nodeMark({ epistemic_state: s }), s ? edgeStyle({ epistemic_state: s, provenance: 'span-present' }).color : null];"
        " })));")
    marks = dict(zip(map(str, states), got))
    assert marks["grounded"][0] == GREEN and marks["rejected"][0] == marks["failed"][0] == RED
    assert marks["obsolete"][0] == BROWN
    for s in ("grounded", "rejected", "failed", "obsolete"):
        assert marks[s][0] == marks[s][1]        # the badge is the colour the state gives an edge's line
    assert marks["unverified"][0] is None and marks["None"][0] is None


@pytest.mark.skipif(NODE is None, reason="node not on PATH")
def test_the_legend_paints_what_the_canvas_draws():
    got = _run("paintLegend();",
               "console.log(JSON.stringify({ els: els, mark: {"
               " grounded: nodeMark({ epistemic_state: 'grounded' }), rejected: nodeMark({ epistemic_state: 'rejected' }),"
               " obsolete: nodeMark({ epistemic_state: 'obsolete' }) },"
               " line: edgeStyle({ epistemic_state: 'obsolete', provenance: 'span-present' }).color }));")
    els = got["els"]
    assert els["badge-grounded"]["style"]["background"] == got["mark"]["grounded"] == GREEN
    assert els["badge-failed"]["style"]["background"] == got["mark"]["rejected"] == RED
    assert els["badge-obsolete"]["style"]["background"] == got["mark"]["obsolete"] == BROWN
    assert els["sw-obsolete"]["style"]["borderTopColor"] == got["line"] == BROWN


def test_the_legend_keys_obsolete_and_the_node_badge():
    t = HTML_TEMPLATE
    obsolete = next(ln.strip() for ln in t.splitlines() if 'id="sw-obsolete"' in ln)
    assert 'id="toggle-obsolete" checked' in obsolete                  # its own checkbox, default on
    assert 'style="border-top-style:double"' in obsolete               # the swatch is the canvas's double line
    assert "obsolete (double — superseded: its passage left its file; no layout pull)" in obsolete
    assert '<div class="ax">epistemic_state — node badge</div>' in t
    for item in ('<span class="badge" id="badge-grounded"></span>grounded</li>',
                 '<span class="badge" id="badge-failed"></span>rejected / failed</li>',
                 '<span class="badge" id="badge-obsolete"></span>obsolete</li>',
                 '<span class="badge"></span>unverified: no badge</li>'):
        assert item in t
    # hypothesized is a provenance, drawn dotted only while unverified
    assert "unverified proposal, provenance hypothesized (dotted)</li>" in t
    assert '"border-top-style:dotted"></span>hypothesized (dotted)</li>' not in t


def test_the_obsolete_toggle_hides_from_the_draw_only():
    t = HTML_TEMPLATE
    assert "var showObsolete = true;" in t
    assert 'if (!showObsolete && l.epistemic_state === "obsolete") return;' in t
    assert "showObsolete = toggleObsolete.checked; kick();" in t
    # the layout never reads the flag: springLinks is built once, from the live set
    assert "showObsolete" not in _block(t, "function step() {")


def test_the_tooltip_and_the_draw_carry_the_nodes_state():
    t = HTML_TEMPLATE
    assert '"</b><br>epistemic_state: " + esc(node.epistemic_state)' in _block(t, "function showTooltip(")
    draw = _block(t, "function draw() {")
    assert "var mark = nodeMark(n);" in draw
    # the badge is drawn after the border and before the label, at the circle's upper right
    assert draw.index("PALETTE.border[n.authored_by]") < draw.index("nodeMark(n)") < draw.index("ctx.fillText")
    assert "ctx.arc(n.x + r * BADGE_OFFSET, n.y - r * BADGE_OFFSET, BADGE_RADIUS, 0, TAU);" in draw
    # a placeholder node (a dangling endpoint) has no state, so no badge
    assert "epistemic_state: null" in _block(t, "function ensureNode(id) {")


def test_render_data_carries_each_nodes_state():
    model = {"gate_on": 0,
             "nodes": [{"id": "a", "label": "A", "epistemic_state": "rejected", "provenance": "hypothesized",
                        "authored_by": "agent", "degree": 1},
                       {"id": "b", "label": "B", "epistemic_state": "grounded", "provenance": "span-present",
                        "authored_by": "agent", "degree": 1}],
             "edges": [{"id": "e1", "source": "a", "target": "b", "relation": "grounds",
                        "epistemic_state": "obsolete", "provenance": "span-present"},
                       {"id": "e2", "source": "b", "target": "ghost", "relation": "grounds",
                        "epistemic_state": "grounded", "provenance": "span-present"}]}
    data = export._render_data(model)
    states = {n["id"]: n["epistemic_state"] for n in data["nodes"]}
    assert states == {"a": "rejected", "b": "grounded", "ghost": None}
    assert [link["epistemic_state"] for link in data["links"]] == ["obsolete", "grounded"]


def test_a_rendered_view_injects_both_state_sets(engine):
    engine.kg_write({"nodes": [{"id": "compression", "label": "Compression", "node_type": "compression"},
                               {"id": "claim", "label": "Claim", "node_type": "claim"}],
                     "edges": [
        {"source": "compression", "target": "claim", "relation": "grounds",
         "span": "A compression stands in for many observations and grounds the claims beneath it",
         "provenance": "span-present", "authored_by": "agent"}]})
    assert engine.kg_ground("claim", "rejected", kind="node", note="no passage states it")["ok"]
    engine.kg_export("html")
    html = (engine.projector.derived / "graph.html").read_text(encoding="utf-8")
    assert f"var FAILURE_STATES = {json.dumps(sorted(FAILURE_STATE_VALUES))};" in html
    assert f"var NON_LIVE_STATES = {json.dumps(sorted(NON_LIVE_STATE_VALUES))};" in html
    assert "__KG_NON_LIVE_STATES_JSON__" not in html
    # the nodes' states ride along, from the canon through the derived layer, a verdict included
    line = next(ln for ln in html.splitlines() if ln.startswith("window.__KG_DATA__ = "))
    data = json.loads(line[len("window.__KG_DATA__ = "):].rstrip(";"))
    assert {n["id"]: n["epistemic_state"] for n in data["nodes"]} == {"claim": "rejected",
                                                                      "compression": "unverified"}


def test_the_report_mirrors_the_html_legend_and_counts_nodes_by_state():
    legend = "\n".join(export._legend_lines("structural_bridge", 0))
    assert "brown double line = obsolete (superseded: its passage left its file)" in legend
    assert "Failed, rejected and obsolete edges pull nothing in the layout." in legend
    assert ("node badge, a dot at the node's upper right: green = grounded · red = rejected/failed · "
            "brown = obsolete · none = unverified") in legend
    assert "on an edge, an inferred line is drawn lighter, in any state" in legend      # 0.15.1, missing until now
    assert "dotted blue = an unverified proposal (provenance hypothesized)" in legend
    assert "dotted = hypothesized." not in legend
    metrics = {"nodes": 6, "edges": 0, "edges_by_epistemic_state": {}}
    nodes = [{"epistemic_state": s, "provenance": p} for s, p in (
        ("unverified", "span-present"), ("rejected", "hypothesized"), ("grounded", "hypothesized"),
        ("rejected", "hypothesized"), ("unverified", "hypothesized"), ("unverified", "span-present"))]
    summary = export._summary_lines(metrics, nodes)
    # 0.37.4 splits the unverified count by provenance: tests/test_fix_wake_share.py
    assert ("- **Nodes by epistemic_state:** grounded 1, rejected 2, unverified 3 (hypothesized 1, "
            "span-present 2)") in summary
    assert not any("Nodes by" in ln for ln in export._summary_lines(metrics))


def test_a_view_0_37_2_rendered_gets_the_new_legend_on_the_next_read(engine):
    """A view an older engine rendered is re-rendered on the next projecting read (0.15.1), so the badge and the
    obsolete key reach an existing view without a change to the graph."""
    engine.kg_write({"edges": [
        {"source": "compression", "target": "claim", "relation": "grounds",
         "span": "A compression stands in for many observations and grounds the claims beneath it",
         "provenance": "span-present", "authored_by": "agent"}]})
    engine.kg_export("all")
    d = engine.projector.derived
    html, report = d / "graph.html", d / "GRAPH_REPORT.md"
    old = html.read_text(encoding="utf-8").replace(f"Burgess {__version__}", "Burgess 0.37.2", 1)
    html.write_text(old.replace('id="toggle-obsolete"', 'id="gone"', 1), encoding="utf-8")
    report.write_text(report.read_text(encoding="utf-8").replace(f"Burgess {__version__}", "Burgess 0.37.2", 1),
                      encoding="utf-8")
    assert export.stale_views(engine) == ["html", "report"]
    engine.kg_context("")                     # the projection is current: only the marks are behind
    assert 'id="toggle-obsolete"' in html.read_text(encoding="utf-8")
    assert export.rendered_by(html) == export.rendered_by(report) == \
           tuple(int(p) for p in __version__.split(".")[:3])
