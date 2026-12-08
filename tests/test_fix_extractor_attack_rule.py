"""0.34.0: the extractor reads an attack as the annotators and the grounders do. An attack does not have to refute.

0.29.1 settled what `attacked_by` asserts: a limit the source sets against a claim is an attack, whether or not it
refutes the claim. The annotators who measure the extractor have read it so since 0.29.1, and the grounders since
0.31.1 (test_fix_grounder_attack_rule.py), whose scope left the extractor's contract alone: it kept the relation
table only, whose worked example reads «a more specific claim, when it holds, defeats a vaguer one».

Field build of 2026-12-03 (the ledger project, 0.33.0): a note's card on each source ended with its limits, and its
synthesis closed with a list of evidence against the notes' claims and of their gaps. The extractor of the cards
wrote no limit, and the synthesis's extractor, whose one edge came back quarantined, recorded the section as holding
nothing to write: «figures and caveats with no pack relation». Now the extractor's contract holds the same rule, in
the same words where the contracts share their vocabulary, and says that a list of such limits is not a section
with nothing to write. `/kg-build --again <file>` reads such a recorded section again (test_feat_again_reads_edgeless.py).
"""
from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
AGENTS = REPO / "agents"
EXTRACTOR = AGENTS / "extractor.md"
GROUNDER = AGENTS / "grounder.md"
ANNOTATOR = AGENTS / "annotator.md"

HEADING = "**An attack does not have to refute"
# The annotators' words, which the grounders' rule repeats (test_fix_grounder_attack_rule.py pins the same string).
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


def test_the_extractor_states_that_an_attack_does_not_have_to_refute():
    rule = _paragraph(EXTRACTOR)
    assert rule.startswith("**An attack does not have to refute (0.34.0).**")
    assert SHARED in rule
    assert ("Write such an edge: whether the TAIL defeats or refutes the HEAD is not what `attacked_by` asserts, and "
            "never a reason to leave it out.") in rule
    assert "It is the wrong relation " + WRONG in rule
    assert "Every other rule holds for an attack, and each end must still be the concept its span names." in rule


def test_the_three_contracts_read_an_attack_by_the_same_words():
    # What the extractor writes, what the annotators measure and what the grounders judge is one rule: they differ
    # only in what each does with an attack (write it, label it, ground it) and in the name of the wrong relation.
    extractor, grounder, annotator = _paragraph(EXTRACTOR), _paragraph(GROUNDER), _paragraph(ANNOTATOR)
    for rule in (extractor, grounder, annotator):
        assert SHARED in rule
    assert "It is the wrong relation " + WRONG in extractor
    assert "It is `wrong-relation` " + WRONG in grounder
    assert "It is `wrong_type` " + WRONG in annotator
    assert ("The annotators who measure your edges (0.29.1) and the grounders who judge them (0.31.1) read an attack "
            "by the same rule.") in extractor


def test_a_list_of_limits_is_not_a_section_with_nothing_to_write():
    rule = _paragraph(EXTRACTOR)
    assert ("Under a header that sets its items against a claim, each item that limits that claim is such an attack, "
            "and a list of them is not, for being a list, a section with nothing to write.") in rule
    edgeless = _flat(_read(EXTRACTOR).split("## A section that states no relation", 1)[1].split("\n## ", 1)[0])
    # 0.38.0 goes on with a sheet whose fields set limits against its concept (test_feat_sheet_limits.py).
    assert ("A list of limits or evidence set against a claim is not one of them (**An attack does not have to "
            "refute**, above)") in edgeless


def test_the_rule_follows_the_relation_table_outside_the_shared_block():
    text = _read(EXTRACTOR)
    block = text[text.index("<!-- relation-roles:begin"):text.index("<!-- relation-roles:end")]
    assert HEADING not in block                        # the block stays identical in the three contracts
    assert (text.index("<!-- relation-roles:end -->") < text.index(HEADING)
            < text.index("### Do NOT reach for a region-spanning relation"))


def test_the_rules_example_gives_no_verdict_of_a_graph_away():
    # A pending field claim used as an example primed a grounder once (0.18.1). The example is the annotators'
    # made-up lawn, and the paragraph names nothing of the field note that raised it.
    demo = _read(REPO / "examples" / "source.md").lower()
    for word in ("lawn", "heatwave", "watering"):
        assert word not in demo, word
    rule = _paragraph(EXTRACTOR).lower()
    for word in ("síntesis", "synthesis", "lagunas", "matices", "eiberger", "sung", "frente", "ledger", "caducad",
                 "stale", "auditor"):
        assert word not in rule, word
