"""0.31.1: the grounders read an attack as the annotators do. An attack does not have to refute.

0.29.1 settled what `attacked_by` asserts: a limit the source sets against a claim is an attack, whether or not it
refutes the claim (DECISIONS, «Three fixes in the text the agents read», Decision 2). The grounders had grounded such
counter-edges in both end-to-end runs, and the adversarial grounder's contract lets a counter-edge challenge a claim
without refuting it. But the rule went into the annotators' contract only, and the grounders' contract kept the
relation table alone, whose worked example reads «a more specific claim, when it holds, defeats a vaguer one».

On 2026-12-02 the first sampled `--rejudge` in the field (the notes project, 20 groundings) rejected one counter-edge
drawn from a caveat, and the second grounder confirmed it because the span «does not say» the TAIL defeats the HEAD,
«which is what attacked_by asserts»: the reading 0.29.1 ruled out. A rejection is permanent, and no command judges a
rejected claim again, so the grounders now carry the annotators' rule, word for word where the two contracts share
their vocabulary. The rule sits outside the shared relation-roles block: the extractor read what it read before,
until 0.34.0 gave it the rule too (test_fix_extractor_attack_rule.py).
"""
from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
AGENTS = REPO / "agents"
GROUNDER = AGENTS / "grounder.md"
ANNOTATOR = AGENTS / "annotator.md"
EXTRACTOR = AGENTS / "extractor.md"

HEADING = "**An attack does not have to refute"
# What both contracts say in the same words: everything before the verdict each one gives.
SHARED = ("`attacked_by` holds when the span sets a more specific case, condition or claim against the HEAD: a word "
          "turns it against the HEAD (*but*, *against*, «pero», «en contra», a caveat that limits it) or a header says "
          "so. A limit the source states is such an attack, the case its TAIL, even though the HEAD still holds "
          "elsewhere: «Watering every day keeps a lawn green, but in a heatwave it browns anyway» states "
          "`daily-watering attacked_by heatwave`.")
WRONG = "when the span relates the two another way: the TAIL supports the HEAD, explains it, or is a part of it."


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def _paragraph(path: Path) -> str:
    """The attack rule's paragraph, flattened: from its heading to the next blank line."""
    text = _read(path)
    start = text.index(HEADING)
    return _flat(text[start:text.index("\n\n", start)])


def test_the_grounder_states_that_an_attack_does_not_have_to_refute():
    rule = _paragraph(GROUNDER)
    assert rule.startswith("**An attack does not have to refute (0.31.1).**")
    assert SHARED in rule
    assert ("Ground such an edge: whether the TAIL defeats or refutes the HEAD is not what `attacked_by` asserts, and "
            "never a reason to reject it.") in rule
    assert "It is `wrong-relation` " + WRONG in rule


def test_the_grounder_and_the_annotator_read_an_attack_by_the_same_words():
    # The two contracts differ only in the verdict they give: the annotator labels `wrong_type`, the grounder
    # rejects `wrong-relation`. Everything else is one rule, so a measurement of the extractor and the verdicts it
    # measures cannot drift apart again.
    grounder, annotator = _paragraph(GROUNDER), _paragraph(ANNOTATOR)
    assert SHARED in grounder and SHARED in annotator
    assert "It is `wrong_type` " + WRONG in annotator
    assert "It is `wrong-relation` " + WRONG in grounder
    assert "label an attack by the same rule (0.29.1)" in grounder


def test_the_rule_follows_the_relation_table_and_keeps_the_end_rule():
    text = _read(GROUNDER)
    assert (text.index("<!-- relation-roles:end -->") < text.index(HEADING) < text.index("**Tables.**")
            < text.index("**Each end is the concept its span names.**"))
    # An attack is still an edge: its two ends are judged as every edge's are.
    assert "Every other rule holds for an attack, and each end must still be the concept its span names (below)." \
        in _paragraph(GROUNDER)


def test_the_rule_stays_outside_the_shared_block():
    # Scope of 0.31.1: the verdicts, not what the extractor writes. The shared block is pinned identical in the
    # three contracts by test_fix_relation_rules.py, and the rule is in none of those blocks. 0.34.0 gave the
    # extractor the rule too, after its own block, as here (test_fix_extractor_attack_rule.py).
    for path in (GROUNDER, ANNOTATOR, EXTRACTOR):
        text = _read(path)
        block = text[text.index("<!-- relation-roles:begin"):text.index("<!-- relation-roles:end")]
        assert HEADING not in block, path.name


def test_the_rules_example_gives_no_verdict_of_a_graph_away():
    # A pending field claim used as an example primed a grounder once (0.18.1). The example is the annotators'
    # made-up lawn, which the demo every fresh install grounds does not hold, and the paragraph names nothing of the
    # field case that raised it.
    demo = _read(REPO / "examples" / "source.md").lower()
    for word in ("lawn", "heatwave", "watering"):
        assert word not in demo, word
    rule = _paragraph(GROUNDER).lower()
    for word in ("judge", "juez", "scenario", "escenario", "strongdm", "holdout", "held-out"):
        assert word not in rule, word
