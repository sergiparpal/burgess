"""0.29.6: where the 0.29.5 report rule runs inside a passage about a cited method.

0.29.5 told grounders that a passage of a registered outside text attributing a finding or a claim to another work
supports nothing: the claim waits, recorded `reported: <work>`. It did not say what to do with a passage that
describes a cited method. In the first field pass under 0.29.5 (prueba-burgess-n1, 2026-11-29), one grounder
grounded a survey's descriptions of three cited methods («[…] cites the method, not a reported finding»), while
another grounder of the same pass recorded two more as reports («the cited system's own design claim»); an edge
the 0.29.5 live test had recorded as a report was grounded there, and an inference about what a cited study's
result demonstrates was grounded as the survey's own argument.

The user chose the middle line (2026-11-29, «Sí, prepárala»): how a cited method is built, and what its design
lets it do, is the text's own account; that the method works, or what a cited result shows, is a report; and the
text's own stance taken because of a cited result is its own argument. The engine cannot tell any of these apart,
so the line lives in the grounders' contract, and these tests pin its text wherever a grounder or the user reads it.

The examples in the contract are made up, from no graph a run judged: a pending field claim used as an example
primed a grounder's verdict once (0.18.1).
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _flat(text: str) -> str:
    return " ".join(text.split())


def _read(rel: str) -> str:
    return _flat((REPO / rel).read_text(encoding="utf-8"))


GROUNDER = _read("agents/grounder.md")
ADVERSARY = _read("agents/adversarial-grounder.md")
GROUND_CMD = _read("commands/kg-ground.md")
SOURCES_CMD = _read("commands/kg-sources.md")
TOOLS = _read("skills/burgess/references/tools.md")
CONTRACT = _read("skills/burgess/references/contract.md")
ARCH = _read("docs/ARCHITECTURE.md")


def test_the_grounder_tells_how_a_cited_method_is_built_from_what_its_results_show():
    assert "**A cited method, and what a cited result shows (0.29.6).**" in GROUNDER
    assert ("A passage that names another work can say two kinds of thing about it, and only one of them is a "
            "report:") in GROUNDER
    assert ("**How a cited method is built, and what its design lets it do, is the text's own account.**") \
        in GROUNDER
    assert ("the text describes a design that the method's description is enough to check, and describing the "
            "methods it covers is what a survey or a background section is in a position to do. An item that "
            "claims that design is judged by the usual rules (b to d).") in GROUNDER
    assert "**That a cited method works, or what a cited result shows, is a report.**" in GROUNDER
    assert ("A passage that says the method succeeded, improved, beat another, reduced an error or proved "
            "effective") in GROUNDER
    assert ("or that draws from a cited work's result what that result shows, suggests or demonstrates") in GROUNDER
    assert ("states what the other work found. Leave the item `unverified` and record it `reported: <the cited "
            "work>`, as above.") in GROUNDER


def test_the_grounder_gets_a_test_and_keeps_the_texts_own_stance():
    assert ("**The test is what you would have to read to check the item:** how the method is built, or what the "
            "cited work measured.") in GROUNDER
    assert ("an item that claims the design counts, and one that claims the outcome waits for the work.") \
        in GROUNDER
    assert ("**The text's own stance still counts.** What the text decides, recommends, expects or treats with "
            "caution because of a cited result") in GROUNDER
    assert "is its own argument. What it says the cited result shows is not." in GROUNDER
    # the 0.29.5 paragraph on what the text asserts itself points there, so «its own argument» is not read as
    # covering what a cited result shows (the field pass grounded such an inference «per contract»)
    assert ("Ask who asserts the relation the item claims: the text, in its own voice, or the cited work, "
            "reported. A passage about a cited method needs one more look (**A cited method, and what a cited "
            "result shows**, below).") in GROUNDER
    assert "(Through 0.29.5 this contract did not say. In the first field pass under 0.29.5, 2026-11-29," \
        in GROUNDER


def test_the_procedure_the_report_and_the_invariant_carry_the_line():
    assert ("it cannot ground it either: go to e. How a cited method is built is not a report; a claim that it "
            "works, or about what a cited result shows, is (0.29.6, **A cited method, and what a cited result "
            "shows**).") in GROUNDER
    assert ("Name too every item you grounded on a passage that describes a cited method, with the method "
            "(0.29.6).") in GROUNDER
    assert ("How a cited method is built is the text's own account; that it works, or what a cited result shows, "
            "is the cited work's (0.29.6).") in GROUNDER


def test_the_adversary_draws_the_same_line():
    assert ("So is a passage that says a cited method works, or what a cited result shows; how a cited method is "
            "built is the text's own account, and may well limit a claim (0.29.6, **A cited method, and what a "
            "cited result shows**).") in ADVERSARY
    assert ("- a passage that says a cited method works or fails, or what a cited result shows (0.29.6): that too "
            "is the cited work's finding, while how a cited method is built is the source's own account.") \
        in ADVERSARY


def test_kg_ground_briefs_the_line_and_lists_what_rests_on_a_cited_method():
    assert ("So does its account of how a cited method is built and what its design lets it do (0.29.6); that "
            "the method works, or what a cited result shows («these results suggest…»), is a report.") \
        in GROUND_CMD
    assert ("Name too every item grounded on a passage that describes a cited method (0.29.6), with the method: "
            "where a method's design ends and its results begin is the grounder's reading, and the user may read "
            "it otherwise.") in GROUND_CMD


def test_the_sources_command_and_the_references_say_it():
    assert ("How a cited method is built is the text's own account (0.29.6); that the method works, or what a "
            "cited result shows, is a report. The user's own notes are not concerned.") in SOURCES_CMD
    assert ("How a cited method is built is the text's own account, while that it works, or what a cited result "
            "shows, is a report (0.29.6).") in CONTRACT
    assert ("Since 0.29.6 the contract says where the line runs in a passage about a cited method: how it is "
            "built is the text's own account, and that it works, or what a cited result shows, is a report.") \
        in TOOLS
    assert ("Since 0.29.6 the contract also says where the first rule's line runs in a passage about a cited "
            "method: how it is built is the text's own account, and that it works, or what a cited result shows, "
            "is a report.") in ARCH


def test_the_examples_are_made_up():
    # A pending field claim used as an example primed a grounder's verdict once (0.18.1): the new examples come
    # from no graph a run judged, and the demo every fresh install measures holds none of them.
    demo = (REPO / "examples" / "source.md").read_text(encoding="utf-8").lower()
    for word in ("relay", "baton", "exchange zone", "ortiz", "false start", "lower bound", "runner"):
        assert word not in demo, word
    # and none of the field pass's methods, works or papers is named in a contract a grounder reads
    for text in (GROUNDER, ADVERSARY, GROUND_CMD, SOURCES_CMD, CONTRACT):
        for name in ("react", "reflexion", "swe-agent", "swe-bench", "metr", "beacon-td", "least-to-most",
                     "fill-in-the-middle", "lenarduzzi", "sonarqube", "copilot"):
            assert not re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text, re.IGNORECASE), name
