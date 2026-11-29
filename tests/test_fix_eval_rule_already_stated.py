"""0.29.2 — `/kg-eval` no longer says when an error's edge was written.

Step 4.4 checks a refinement against the current contract before recommending it (0.11.7). Through 0.29.1 it
also said that an error breaking a rule the contract already states "was written before the rule". That held
for the field canon of 0.11.7, whose errors came from first builds older than the rules. But the canon does not
record which plugin version wrote an edge, so the step could not know it in general.

In the live test of 0.29.1 (2026-11-28), the report said so of `span-present-provenance grounds
authority-of-span-check`, an edge of the end-to-end canon written on 0.25.1. The rule it broke, a precondition
is `enables`, never `grounds`, has been in the extractor since 0.8.0: the extractor had followed the author's
word.

Now 4.4 says only that the contract needs no refinement for such an error, and the closing summary says that its
edge is either older than its rule or its writer missed the rule.
"""
from __future__ import annotations

import dataclasses
from pathlib import Path

from kg_engine.model import Edge

REPO = Path(__file__).resolve().parents[1]
EVAL = REPO / "commands" / "kg-eval.md"
EXTRACTOR = REPO / "agents" / "extractor.md"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _eval() -> str:
    return _flat(EVAL.read_text(encoding="utf-8"))


def _between(flat: str, start: str, end: str) -> str:
    i = flat.index(start)
    return flat[i:flat.index(end, i)]


def _step_4_4() -> str:
    return _between(_eval(), "Before you recommend a refinement", "### 4.5")


def test_the_eval_no_longer_dates_an_error_by_the_rule_it_breaks():
    flat = _eval()
    assert "the edge was written before the rule. Record" not in flat
    assert "their edges were written before it" not in flat


def test_step_4_4_says_a_stated_rule_needs_no_refinement():
    step = _step_4_4()
    # 0.29.4: the note that its rule is already stated goes to the user, never into the log's `iterations`
    # (tests/test_fix_eval_iterations_bound.py); through 0.29.3 this step said to "Record" it.
    assert ("When the contract already states the rule an error breaks, the contract needs no refinement for it. "
            "Tell the user that its rule is already stated, in the summary after the log, instead of a "
            "refinement.") in step
    assert "A refinement is only for an error the current contract allows. Name the writer it is for." in step


def test_step_4_4_says_the_canon_cannot_tell_an_older_edge_from_a_missed_rule():
    step = _step_4_4()
    assert "Do not say that such an edge was written before its rule (0.29.2)." in step
    assert "It may have been, or its writer missed a rule it had, and the canon cannot tell which." in step
    # the field case, so a later reader sees why the sentence went
    assert ("on 2026-11-28 a report said so of an edge written on 0.25.1 that broke a rule the extractor has "
            "carried since 0.8.0") in step
    # the premise both sentences rest on stays stated
    assert "it does not record which plugin version wrote an edge" in step


def test_the_summary_names_those_errors_without_dating_them():
    summary = _between(_eval(), "Then print a one-line summary to the user", "## Invariants this command upholds")
    assert ("Name the errors whose rule the current contract already states, and say that the contract needs no "
            "change for them: each edge is either older than its rule or its writer missed the rule, and the "
            "canon cannot tell which (4.4).") in summary
    assert "If Step 0's `legacy_log` held a note, repeat it." in summary


def test_an_edge_records_neither_the_version_nor_the_time_it_was_written():
    # The premise of 4.4. An edge carries the time of its verdict (`verdict_at`), set when grounding judges it,
    # and nothing that dates its writing. A field that did would let the step tell an older edge from a missed
    # rule: revisit 4.4 then.
    names = {f.name for f in dataclasses.fields(Edge)}
    assert not {n for n in names if "version" in n or "created" in n or "written" in n}, names
    assert "verdict_at" in names


def test_the_rule_of_the_field_case_is_in_the_extractor():
    # the 0.29.1 report's edge: the author wrote *grounds* for a precondition, and the table says `enables`
    text = _flat(EXTRACTOR.read_text(encoding="utf-8"))
    assert ("a precondition or means that makes something possible, or makes it work → `enables`, "
            "never `grounds`") in text
