"""0.29.7: the reason a text gives for its own hypothesis grounds that hypothesis.

Since 0.29.0 the relation table the extractor, the grounder and the annotator share says that a hypothesis or an
expectation states no effect, so it gets no `increases` or `decreases` edge, and the grounder's step b rejects
`no-support` an effect edge whose span only expects the effect. Nothing said what the reason a text gives for its
own hypothesis states. In a field pass on 0.29.6 (prueba-burgess-n1, 2026-11-29) a grounder rejected `no-support`
the reason a reviewed paper gives for one of its hypotheses («An expectation offers no evidence or reason that the
effect holds»), while an earlier pass had grounded the reason the same paper gives for its other hypothesis as «a
reason to expect it». The pack's own comment gives `grounds` «HEAD = evidence/reason», and since 0.29.5 the
grounder's contract counts the text's own argument, «…which is why we expect the effect to fade in winter»
included. A rejection is kept for good, so the two verdicts would have stayed apart.

The user approved the line (2026-11-29, «Sí, prepárala»): the reason is `grounds`, to the hypothesis as the text
states it, and no effect; a hedge marks a hypothesis, not a missing reason; a premise the text assumes or takes from
the works it cites can be its reason. The engine cannot tell any of it, so the line lives in the agents' text, and
these tests pin it wherever an agent or the user reads it.

The examples in the contract are made up, from no graph a run judged: a pending field claim used as an example
primed a grounder's verdict once (0.18.1).

The live test of this release (2026-11-29) also showed one pass's summary offering `/burgess:kg-ground --reexamine
<edge id>` to have a grounded claim judged again. `--reexamine` queues nodes only, so that call judges nothing; the
command now says so, and the last tests pin both the text and the engine behaviour it states.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _text(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


def _roles(rel: str) -> str:
    """The relation table between the relation-roles markers, flattened."""
    after_begin = _text(rel).split("<!-- relation-roles:begin", 1)[1].split("-->", 1)[1]
    return _flat(after_begin.split("<!-- relation-roles:end", 1)[0])


def _between(flat: str, start: str, end: str) -> str:
    return flat.split(start, 1)[1].split(end, 1)[0]


GROUNDER = _flat(_text("agents/grounder.md"))
EXTRACTOR = _flat(_text("agents/extractor.md"))
ANNOTATOR = _flat(_text("agents/annotator.md"))
GROUND_CMD = _flat(_text("commands/kg-ground.md"))
CONTRACT = _flat(_text("skills/burgess/references/contract.md"))
ARCH = _flat(_text("docs/ARCHITECTURE.md"))

TABLE_LINE = ("The reason a text gives for its own hypothesis is `grounds`, to the hypothesis as the text states it "
              "(0.29.7): «singers who cannot hear the others drift off pitch, so we expect a ring arrangement to "
              "keep the choir in tune» states `unheard-singers-drift-off-pitch grounds "
              "ring-arrangement-keeps-choir-in-tune`, and no effect.")


def test_the_shared_relation_table_gives_the_reason_for_a_hypothesis_to_grounds():
    # one table, three readers: the extractor writes by it, the grounder judges by it, the annotator labels by it
    for rel in ("agents/extractor.md", "agents/grounder.md", "agents/annotator.md"):
        table = _roles(rel)
        assert TABLE_LINE in table, rel
        # it follows the 0.29.0 sentence it qualifies, which stays as it was
        assert table.index("None of these states an effect: a hypothesis or an expectation") \
            < table.index(TABLE_LINE), rel
        assert "What another relation covers stays there. " + TABLE_LINE + " What makes the TAIL possible is " \
            "`enables`." in table, rel


def test_the_grounder_has_the_rule_and_its_limits():
    assert ("**A reason the text gives for its own hypothesis (0.29.7).** A hypothesis or an expectation states no "
            "effect (**What each relation asserts**): it gets no `increases` or `decreases` edge, and it supports no "
            "claim that the effect holds. The reason the text gives for putting it forward is another matter:") \
        in GROUNDER
    assert ("**That reason grounds the hypothesis.** `grounds` takes evidence or a reason as its HEAD.") in GROUNDER
    assert ("An edge from that reason to the hypothesis, as the text states it, is the text's own argument, judged "
            "by the usual rules (b to d): the span must give this reason for this hypothesis.") in GROUNDER
    assert ("**The hedge marks a hypothesis, not a missing reason.** «might», «we expect», «we hypothesize» say that "
            "the text puts the claim forward to be tested, which is no span «hedged into untestability» (c). A "
            "vague hypothesis is still rejected `vague`.") in GROUNDER
    assert ("**The reason may be a premise.** A premise the text assumes, or takes from the works it cites") \
        in GROUNDER
    assert ("can be its reason: the edge says what the text argues, not that the premise holds. A claim that the "
            "premise itself holds, as the cited work found it, is still that work's (**What an outside text shows, "
            "and what it reports**).") in GROUNDER
    assert ("**What does not change.** An effect edge on an expectation stays `no-support`: that span does not "
            "state `ring-arrangement increases pitch-accuracy`. What the text's results later show about its "
            "hypothesis is another claim, judged on the passage that reports them. A hypothesis the text raises and "
            "then sets aside still supports nothing.") in GROUNDER
    assert "(Through 0.29.6 this contract did not say. In a field pass of 2026-11-29," in GROUNDER
    # the sections it points to exist under those names
    assert "## What each relation asserts" in GROUNDER
    assert "**What an outside text shows, and what it reports (0.29.5).**" in GROUNDER


def test_the_procedure_report_and_invariants_carry_it():
    # step b: right after the effect rule's list, which keeps its 0.29.0 wording
    assert ("a span that only expects or hypothesizes the effect, or finds no significant difference → "
            "`no-support`") in GROUNDER
    assert ("on a TAIL that names none → `wrong-node`. The reason a text gives for its own hypothesis is no effect: "
            "it grounds the hypothesis (0.29.7, **A reason the text gives for its own hypothesis**).") in GROUNDER
    # step c: a hypothesis put forward to be tested is not hedged into untestability
    assert ("a span hedged into untestability (a hypothesis the text puts forward to be tested is not, 0.29.7); a "
            "relation that survives no possible counterexample.") in GROUNDER
    report = _between(GROUNDER, "4. **Report.**", "## Invariants you enforce")
    assert ("Name too every edge you grounded as the reason a text gives for its own hypothesis, with that "
            "hypothesis (0.29.7).") in report
    invariants = _between(GROUNDER, "## Invariants you enforce", "## Worked example")
    assert ("**A text's own hypothesis is a claim it puts forward, not a finding** (0.29.7). The reason the text "
            "gives for it grounds it, and no effect edge rests on it until a passage states the effect.") \
        in invariants


def test_the_extractor_writes_the_hypothesis_as_a_claim_with_its_reason():
    assert ("A hypothesis, an association or a difference the source calls not significant gets no effect edge. A "
            "hypothesis is a claim node, and the reason the text gives for it is `grounds` to it (0.29.7).") \
        in EXTRACTOR


def test_kg_ground_briefs_the_grounders_and_lists_what_was_grounded_this_way():
    brief = GROUND_CMD.split("Do NOT write verdicts into any kg_write payload", 1)[0]
    assert ("- the reason a text gives for its own hypothesis («…so we expect…») grounds that hypothesis (0.29.7). "
            "An expectation states no effect, so no increases or decreases edge rests on it, but the reason is the "
            "text's own argument, and a hedge such as «might» or «we expect» marks a hypothesis, not a missing "
            "reason.") in brief
    assert ("Name too every edge grounded as the reason a text gives for its own hypothesis (0.29.7), with the "
            "hypothesis: it records the text's argument for a claim it puts forward to be tested, not that the "
            "effect holds.") in GROUND_CMD


def test_the_references_say_it():
    assert ("- An expectation states no effect, so no `increases` or `decreases` edge rests on it; the reason a text "
            "gives for its own hypothesis is `grounds` to that hypothesis (0.29.7).") in CONTRACT
    assert ("An expectation states no effect, and the reason a text gives for its own hypothesis is `grounds` to "
            "that hypothesis (0.29.7): the line is drawn in the relation table the extractor, the grounder and the "
            "annotator share.") in ARCH


def test_kg_ground_never_offers_reexamine_for_a_grounded_edge():
    # 0.31.0: a grounded edge is judged again on request too (`--rejudge`), and the report says how
    assert ("Never offer `--reexamine` to have a grounded edge judged again (0.29.7): it queues nodes only, the "
            "rejected hypothesized nodes and, with a focus, the grounded nodes a promotion grounded. A grounded edge "
            "is judged again when its passage leaves its file (0.27.0), or when the user asks for it (0.31.0): of any "
            "grounding you list for the user to check, say that its verdict stands, and that "
            "`/burgess:kg-ground --rejudge <its id>` has it judged again.") in GROUND_CMD


NOTES = ("## Choir\n\nSingers who cannot hear the others drift off pitch, so we expect a ring arrangement to keep the "
         "choir in tune.\n\n## Hall\n\nThe hall seats two hundred.\n")
SPAN = "Singers who cannot hear the others drift off pitch, so we expect a ring arrangement to keep the choir in tune."
EDGE = "e_unheard-singers-drift-off-pitch__grounds__ring-arrangement-keeps-choir-in-tune"


def test_reexamine_queues_no_grounded_edge_and_a_gone_passage_does(tmp_path):
    # what the command's line states, held against the engine: a focus naming a grounded edge, with
    # `--reexamine`, queues nothing; the edge comes back once its passage leaves its file (0.27.0)
    from kg_engine.server import KGEngine

    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes.md"
    notes.write_text(NOTES, encoding="utf-8")
    eng = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    out = eng.kg_write({
        "nodes": [{"id": "unheard-singers-drift-off-pitch", "label": "Singers who cannot hear the others drift",
                   "node_type": "claim", "body": "They drift off pitch."},
                  {"id": "ring-arrangement-keeps-choir-in-tune", "label": "A ring arrangement keeps the choir in tune",
                   "node_type": "claim", "body": "The hypothesis."}],
        "edges": [{"source": "unheard-singers-drift-off-pitch", "relation": "grounds",
                   "target": "ring-arrangement-keeps-choir-in-tune", "span": SPAN, "source_file": "notes.md",
                   "provenance": "span-present"}]})
    assert out["dispositions"]["ACCEPTED"] == 3, out
    assert eng.kg_ground(EDGE, "grounded", kind="edge", note="the reason the text gives for its hypothesis")["ok"]

    def queued(plan):
        return [i["id"] for b in plan["batches"] for i in b]

    for focus in (EDGE, "ring arrangement", ""):
        plan = eng.kg_ground_plan(focus=focus, reexamine=True)
        assert EDGE not in queued(plan), focus
        assert plan["queue"]["reexamine"] == 0, focus

    notes.write_text("## Choir\n\nThe choir rehearses on Mondays.\n\n## Hall\n\nThe hall seats two hundred.\n",
                     encoding="utf-8")
    assert EDGE in queued(eng.kg_ground_plan(focus=""))


def test_the_examples_are_made_up():
    # A pending field claim used as an example primed a grounder's verdict once (0.18.1): the new examples come
    # from no graph a run judged, and the demo every fresh install measures holds none of them.
    demo = (REPO / "examples" / "source.md").read_text(encoding="utf-8").lower()
    for word in ("choir", "singer", "pitch", "ring arrangement", "in tune", "haldane"):
        assert word not in demo, word
    # and none of the field case's words is named in a text an agent reads
    for text in (GROUNDER, EXTRACTOR, ANNOTATOR, GROUND_CMD, CONTRACT):
        for word in ("novice", "frustration", "help request", "interruption", "copilot", "mixed-effect"):
            assert not re.search(rf"(?<![\w-]){re.escape(word)}", text, re.IGNORECASE), word
