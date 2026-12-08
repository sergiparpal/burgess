"""0.38.0: the extractor writes the limits a sheet sets against its concept, and a weakness is an attack too.

0.34.0 taught the extractor that an attack does not have to refute (test_fix_extractor_attack_rule.py). That reached a
limit whose passage names the claim it limits. It did not reach a fact sheet: a heading names one concept, and each
field below it («Garantías y coste», «Fortalezas y limitaciones») speaks of that concept without naming it again.

Field, 2026-12-07 and -08 (the first test project, a report of 34 such sheets): two readings wrote 6 of the 18 limits
or requirements the sheets state. Their extractors recorded the sheets as holding nothing to write («descriptive»),
or left a limit out as «a property of one thing, not a relation between two nodes». A study on copies of that project
then ran the 15 sheet pieces twice with the field's briefs. Main's contract wrote 3 of the 15 limits still missing, and
recorded 9 of the 15 pieces as holding nothing to write. The two paragraphs below wrote 14, and the grounders grounded
13. The one rejection, the same on main's contract, reused a known node for the limit. The grounders read the heading
as naming the HEAD without being told. The rule also wrote fewer of the sheets' other relations, hence the sentence
that the limits come in addition to them.
"""
from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
AGENTS = REPO / "agents"
EXTRACTOR = AGENTS / "extractor.md"

WEAKNESS = "**A weakness is an attack too (0.38.0).**"
SHEET = "**A sheet names its concept in its heading (0.38.0).**"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def _paragraph(heading: str, path: Path = EXTRACTOR) -> str:
    """A rule's paragraph, flattened: from its heading to the next blank line."""
    text = _read(path)
    start = text.index(heading)
    return _flat(text[start:text.index("\n\n", start)])


def test_a_limit_of_one_concept_is_written_as_an_attack_on_it():
    rule = _paragraph(WEAKNESS)
    assert ("A limit the source states of one concept, as a weakness, a cost, a shortcoming or a case it handles "
            "badly, is not a property of that one node to leave out: a node holds no claim, and the graph keeps the "
            "limit only as an edge.") in rule
    assert ("Name the limit as a node of its own, a `failure` labelled in the text's words, and write `<the concept> "
            "attacked_by <the limit>`, with the limit's words as the span.") in rule
    assert ("«Drip irrigation saves water, but its emitters clog in hard water» states `drip-irrigation attacked_by "
            "emitter-clogging-in-hard-water`.") in rule


def test_a_missing_limit_node_is_created_and_a_requirement_is_enables():
    rule = _paragraph(WEAKNESS)
    # The field's planning extractor skipped a limit «for want of a known failure node».
    assert ("When no known node is that limit, create one: `known_nodes` are what other sections wrote, not the only "
            "nodes you may name.") in rule
    # «Requiere X» is a precondition, which the shared table gives to `enables`: in the study both requirements the
    # sheets state came out as `enables` under the rule (one came out as an attack under main's contract).
    assert ("A requirement («needs X», «requiere X») is `enables` from X, as the table says, not an attack.") in rule


def test_a_sheets_heading_names_the_head_and_the_span_is_the_fields_words():
    rule = _paragraph(SHEET)
    assert ("A sheet describes one concept under its own heading, field by field: what it is, its origin, its "
            "guarantees and cost, its strengths and limitations, its tools, its status.") in rule
    assert ("Each field speaks of that concept without naming it again, so the heading names the HEAD of what the "
            "field states, and the span is the field's own words.") in rule
    assert ("Under the heading **Drip irrigation**, the field «Strengths and limitations: saves water; the emitters "
            "clog in hard water» states `drip-irrigation attacked_by emitter-clogging-in-hard-water`, with the span "
            "«the emitters clog in hard water».") in rule
    # Most of the field's missed limits were marked as the report's own analysis or as unverified.
    assert "A limit the source marks as its own analysis, or as unverified, is still what it states." in rule


def test_the_limits_come_in_addition_to_the_sheets_other_relations():
    # On the study's copies the rule without this sentence wrote one other relation where main's contract wrote four.
    rule = _paragraph(SHEET)
    assert ("The limits come in addition to the other relations the fields state, never in their place: a means the "
            "concept rests on, an effect it has, a threat it defends against, the reason a table gives for its "
            "decision. Write those as you would anywhere else.") in rule


def test_a_sheet_with_a_limit_is_not_a_section_with_nothing_to_write():
    rule = _paragraph(SHEET)
    assert ("A sheet is no section with nothing to write while one of its fields sets a limit against its concept or "
            "states another relation of it.") in rule
    edgeless = _flat(_read(EXTRACTOR).split("## A section that states no relation", 1)[1].split("\n## ", 1)[0])
    assert ("A list of limits or evidence set against a claim is not one of them (**An attack does not have to "
            "refute**, above), nor is a sheet whose fields set limits against its concept (**A sheet names its "
            "concept in its heading**, above).") in edgeless


def test_the_span_rule_points_to_the_sheet():
    text = _flat(_read(EXTRACTOR))
    assert ("Prefer the tightest substring that still names both ideas and the relation. In a sheet, its heading "
            "names the concept, and the span is the field's words (**A sheet names its concept in its heading**, "
            "above).") in text


def test_the_rules_follow_the_attack_rule_outside_the_shared_block():
    text = _read(EXTRACTOR)
    block = text[text.index("<!-- relation-roles:begin"):text.index("<!-- relation-roles:end")]
    assert WEAKNESS not in block and SHEET not in block      # the block stays identical in the three contracts
    assert (text.index("**An attack does not have to refute (0.34.0).**") < text.index(WEAKNESS)
            < text.index(SHEET) < text.index("### Do NOT reach for a region-spanning relation"))


def test_only_the_extractor_holds_the_sheet_rule():
    # The study's grounders read a sheet's heading as naming the HEAD of each field on their own (14 of 14 target
    # edges; no rejection for the HEAD), so their contract is left as it is, and so are the annotators'.
    for name in ("grounder.md", "adversarial-grounder.md", "annotator.md"):
        text = _read(AGENTS / name)
        assert "A sheet names its concept" not in text, name
        assert "A weakness is an attack too" not in text, name


def test_the_rules_examples_give_no_verdict_of_a_graph_away():
    # A pending field claim used as an example primed a grounder once (0.18.1). The examples are a made-up drip
    # irrigation sheet, and the paragraphs name nothing of the report that raised them.
    demo = _read(REPO / "examples" / "source.md").lower()
    for word in ("drip", "irrigation", "emitter", "hard water"):
        assert word not in demo, word
    rules = (_paragraph(WEAKNESS) + " " + _paragraph(SHEET)).lower()
    for word in ("cdcl", "sat", "mycin", "dmn", "bayes", "funsearch", "picard", "hearsay", "harpy", "pddl",
                 "asp", "casp", "elk", "iccma", "dung", "wu", "situaci", "producci", "fortalezas", "garantías",
                 "simbólica", "clásica"):
        assert f" {word}" not in rules and f"«{word}" not in rules and f"`{word}" not in rules, word
