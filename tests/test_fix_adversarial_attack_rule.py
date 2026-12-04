"""0.35.1: the adversarial grounder reads an attack as the annotators, the grounders and the extractor do. An attack does
not have to refute.

0.29.1 settled what `attacked_by` asserts: a limit the source sets against a claim is an attack, whether or not it
refutes the claim. The annotators have read it so since 0.29.1, the grounders since 0.31.1
(test_fix_grounder_attack_rule.py) and the extractor since 0.34.0 (test_fix_extractor_attack_rule.py). The adversarial
grounder, whose whole work is writing attacks, kept a contract that asked for a span that «contradicts the hub» and an
`attacked_by` where the «more-specific defeats vaguer».

Field of 2026-12-04 (the ledger project): two attacks on one hub read the same limits apart. The user's focused attack
wrote a gap in the evidence and an audit author's own caveats as two counter-edges, each noted «limits, does not
refute». An hour later, in 0.35.0's live check on a copy of the project as it stood before that attack, the adversarial
grounder found the same passages, judged that «neither states the opposite of the hub, so neither is a counter-span»,
and recorded the attack with none. Now its contract holds the same rule, in the same words where the contracts share
them, and still keeps out a limit set against another claim or one that reaches the hub only across two documents.
"""
from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
AGENTS = REPO / "agents"
ADVERSARIAL = AGENTS / "adversarial-grounder.md"
EXTRACTOR = AGENTS / "extractor.md"
GROUNDER = AGENTS / "grounder.md"
ANNOTATOR = AGENTS / "annotator.md"
COMMAND = REPO / "commands" / "kg-ground.md"

HEADING = "**An attack does not have to refute"
# The annotators' words, which the grounders' and the extractor's rules repeat (test_fix_extractor_attack_rule.py and
# test_fix_grounder_attack_rule.py pin the same string).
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


def _item(path: Path = ADVERSARIAL) -> str:
    """The adversarial contract's item 2b, flattened: the contract's items run on without blank lines."""
    text = _read(path)
    start = text.index("2b. " + HEADING)
    return _flat(text[start:text.index("\n3. ", start)])


def test_the_adversarial_grounder_states_that_an_attack_does_not_have_to_refute():
    rule = _item()
    assert rule.startswith("2b. **An attack does not have to refute (0.35.1).**")
    assert SHARED in rule
    assert ("Write such an attack: whether the TAIL defeats or refutes the HEAD is not what `attacked_by` asserts, "
            "and never a reason to leave it out.") in rule
    assert ("A gap in the evidence a claim rests on, or a caveat the author of a figure states about it, is such a "
            "limit when the passage sets it against that claim or figure.") in rule
    assert ("A limit fails nothing: `failed` stays for a span that genuinely falsifies a claim (item 4).") in rule
    assert "It is the wrong relation " + WRONG in rule


def test_the_limit_rule_keeps_the_bar_of_item_2():
    # a limit is an attack only on the claim the passage sets it against, in one place: the cross-document mismatch
    # of the field stays in the report, as item 2 has said since 0.8.1
    rule = _item()
    assert ("Every other rule holds for an attack, and each end must still be the concept its span names: a limit the "
            "source sets against a different claim, or one that reaches the hub only through a link between two "
            "documents, is still no counter-edge (item 2).") in rule
    contract = _flat(_read(ADVERSARIAL))
    assert "A contradiction that no single span states is not an edge: list it in your report." in contract


def test_the_four_contracts_read_an_attack_by_the_same_words():
    adversarial = _item()
    for rule in (adversarial, _paragraph(EXTRACTOR), _paragraph(GROUNDER), _paragraph(ANNOTATOR)):
        assert SHARED in rule
    assert "It is the wrong relation " + WRONG in adversarial
    assert ("The annotators (0.29.1), the grounders who judge your counter-edges (0.31.1) and the extractor (0.34.0) "
            "read an attack by the same rule.") in adversarial


def test_no_line_asks_for_a_contradiction_or_a_defeat():
    contract = _flat(_read(ADVERSARIAL))
    assert "no span that contradicts the hub" not in contract
    assert ("if the source contains no span that sets itself against the hub or one of its claims (a limit it states "
            "counts, item 2b), you may not invent an attack") in contract
    assert "a stronger/more specific claim defeating the hub" not in contract
    assert "`attacked_by` (more-specific defeats vaguer)" not in contract
    assert ("The pack edge vocabulary names the weapon: `attacked_by` (a more specific case, condition or claim set "
            "against it), `confounded_by`") in contract
    stage = _flat(_read(COMMAND).split("## Stage 2", 1)[1].split("```", 1)[0])
    assert "`attacked_by`: a more specific claim defeats a vaguer one" not in stage
    assert ("`attacked_by`: a more specific case, condition or claim set against it, a limit the source states among "
            "them, which need not refute it, 0.35.1") in stage
