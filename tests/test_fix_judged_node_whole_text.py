"""0.38.12: a grounder judges a node on its whole text, and a neighbour's text that is cut says so.

A grounder reads no file: `kg_ground_item` gives it everything it judges an item by (0.7.0). For a node that is the
node itself, since its label and body are the claim, and the body came cut at 600 characters with no mark. Nothing else
the grounder may call returns a body, so it could not read the rest, and could only guess that there was one.

Seen live on 2026-12-16, in the first pass that ran 0.38.11 in a test project: «The body came back cut off partway
through prediction (a), so I did not see the rest». In the first test project 11 of the 137 nodes judged as claims say
more than 600 characters, all of them generated compressions, and 2 of the 11 are grounded.

A pin's `[diverge] pinned` line closes its body, and the contract's rule never to reject a pin hangs on it: a pin of
more than 600 characters would have come without it.

Now the judged node comes whole. The two ends of an edge stay short, since a star repeats its node once per edge, and a
short one says how many characters it leaves out and where to read them.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from kg_engine.groundplan import DIVERGE_MARK
from kg_engine.model import Node, edge_id
from kg_engine.server import KGEngine, _register

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
GROUNDER = (REPO / "agents" / "grounder.md").read_text(encoding="utf-8")
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")

NOTES = "## Reviews\n\nApproval ceremonies and nightly audits share their reviewers in every factory.\n"
NODE = "theatre"
STAR = edge_id("ceremonies", "collapses_into", NODE)
# A compression as the generator writes one: its mechanism, then what it predicts and what would refute it.
MECHANISM = " ".join(f"Part {i} of the mechanism: a review nobody reads hides the defect it was meant to catch." for i in range(9))
TESTS = "Earns its keep if it predicts that a factory with more approvals ships the same defects, only later."
CLAIM = f"{MECHANISM} {TESTS}"
SECRET = "sk-" + "Zk3Vx9Qm7Lp2Rt8Wb5Nc1Hd6Jf4Gs0Ya"


def _flat(text: str) -> str:
    return " ".join(text.split())


class _FakeMCP:
    def __init__(self):
        self.tools: dict[str, object] = {}

    def tool(self, **_kw):
        def deco(fn):
            self.tools[fn.__name__] = fn
            return fn
        return deco


@pytest.fixture
def rig(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes.md"
    notes.write_text(NOTES, encoding="utf-8")
    eng = KGEngine(project, source_path=notes, pack_path=PACK)
    eng.canon.write_one(Node(id="ceremonies", label="Approval ceremonies", node_type="operation",
                             body="The sign-off every change waits for."))
    mcp = _FakeMCP()
    _register(mcp, eng)
    return eng, mcp.tools["kg_ground_item"]


def _propose(eng, body: str) -> None:
    """The compression with `body` and one edge of its star."""
    out = eng.kg_propose({
        "nodes": [{"id": NODE, "label": "Review theatre", "node_type": "compression", "body": body}],
        "edges": [{"source": "ceremonies", "target": NODE, "relation": "collapses_into"}]})
    assert out["dispositions"]["ACCEPTED"] == 2, out


# --------------------------------------------------------------------------- the node judged


def test_the_judged_node_comes_with_its_whole_text(rig):
    eng, item = rig
    assert len(CLAIM) > 800
    _propose(eng, CLAIM)
    node = item(target_id=NODE, kind="node")["node"]
    assert node["body"].strip() == CLAIM
    assert node["body_more"] == 0


def test_a_long_pins_marker_reaches_its_grounder(rig):
    # the line that says a human chose this idea, so that no grounder rejects it, closes the body
    eng, item = rig
    line = f"{DIVERGE_MARK} candidate=c1a brief=b rep=2"
    _propose(eng, f"{CLAIM}\n\n{line}")
    assert line in item(target_id=NODE, kind="node")["node"]["body"]


def test_a_second_look_shows_why_the_first_one_failed_whatever_the_claims_length(rig):
    # an edge's grounder gets the notes of its earlier verdicts whole, and so did a short node's
    eng, item = rig
    _propose(eng, CLAIM)
    assert eng.kg_ground(NODE, "rejected", kind="node", note="no-support: the notes never say who reads a review")["ok"]
    assert "verdict (rejected): no-support: the notes never say who reads" in item(target_id=NODE, kind="node")["node"]["body"]


def test_a_text_past_the_cap_is_cut_after_the_claim_and_says_so(rig):
    from kg_engine.groundplan import NODE_BODY_CHARS
    eng, item = rig
    line = f"{DIVERGE_MARK} candidate=c1a brief=b rep=2"
    notes = "\n\n".join(f"verdict (rejected): no-support, look {i}: " + "nothing new here. " * 40 for i in range(30))
    _propose(eng, f"{CLAIM}\n\n{line}\n\n{notes}")
    whole = eng.canon.read_node(NODE).body
    node = item(target_id=NODE, kind="node")["node"]
    assert len(whole) > NODE_BODY_CHARS >= len(node["body"]) - 1
    assert node["body"].startswith(CLAIM) and line in node["body"]        # what is left out is the later notes
    assert node["body"].endswith("…") and node["body_more"] == len(whole) - (len(node["body"]) - 1)


# --------------------------------------------------------------------------- the two ends of an edge


def test_a_long_end_is_its_start_and_says_how_much_is_left_out(rig):
    from kg_engine.groundplan import END_BODY_CHARS
    eng, item = rig
    _propose(eng, CLAIM)
    end = item(target_id=STAR)["target_node"]
    shown = end["body"].removesuffix("…")
    assert shown != end["body"] and len(shown) <= END_BODY_CHARS
    assert CLAIM.startswith(shown) and CLAIM[len(shown)] == " "           # cut between two words
    assert end["body_more"] == len(eng.canon.read_node(NODE).body) - len(shown) > 0
    # and the rest is one read-only call away
    assert item(target_id=NODE, kind="node")["node"]["body"].strip() == CLAIM


def test_a_short_end_is_whole_and_unmarked(rig):
    eng, item = rig
    _propose(eng, CLAIM)
    end = item(target_id=STAR)["source_node"]
    assert (end["body"].strip(), end["body_more"]) == ("The sign-off every change waits for.", 0)


def test_a_secret_the_cut_falls_in_is_not_left_half_shown(rig):
    # through 0.38.11 the text was cut first and scrubbed after, so half a key matched no pattern and went out
    eng, item = rig
    filler = "word " * 118                                               # 590 characters: the key starts just before 600
    _propose(eng, f"{filler}{SECRET} closes the sentence. {CLAIM}")
    blob = json.dumps(item(target_id=STAR), ensure_ascii=False)
    assert not any(SECRET[:n] in blob for n in range(6, len(SECRET) + 1))
    whole = item(target_id=NODE, kind="node")["node"]["body"]
    assert "⟦SECRET:" in whole and SECRET not in whole


# --------------------------------------------------------------------------- the cut itself


@pytest.mark.parametrize("body, limit, shown, more", [
    ("", 10, "", 0),
    (None, 10, "", 0),
    ("ten chars.", 10, "ten chars.", 0),                                 # exactly the limit: whole
    ("alpha beta gamma", 10, "alpha beta…", 6),                          # the limit falls on a space
    ("alpha beta gamma", 12, "alpha beta…", 6),                          # inside a word: back to the last whole one
    ("alpha\n\nbeta gamma", 13, "alpha\n\nbeta…", 6),                    # a paragraph break is a space too
    ("alphabetagamma", 5, "alpha…", 9),                                  # no space to go back to
])
def test_a_body_is_cut_between_words_and_counts_what_is_left(body, limit, shown, more):
    from kg_engine.groundplan import cut_body
    assert cut_body(body, limit) == (shown, more)


# --------------------------------------------------------------------------- the texts a grounder and a model read


def test_the_contract_says_where_the_rest_of_an_end_is():
    contract = _flat(GROUNDER)
    assert "`body_more`" in contract
    assert 'kg_ground_item(<its id>, kind="node")' in contract


def test_the_reference_documents_both_views():
    section = _flat(TOOLS[TOOLS.index("### 1.22 "):TOOLS.index("### 1.23 ")])
    assert "`body_more`" in section and "whole" in section and "600" in section


def test_the_tool_description_names_the_count(rig):
    assert "`body_more`" in (rig[1].__doc__ or "")
