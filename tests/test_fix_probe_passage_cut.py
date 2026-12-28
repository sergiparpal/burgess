"""0.38.24: the page read for a scout shows a long paragraph's matched words, and says when it leaves text out.

`kg_source_probe` returns the paragraphs of a candidate page that share the most of the scout's words. Through 0.38.23
a paragraph written as one line showed its first 900 characters, with nothing to say so, while `matched` named the
words of the whole line. An abstract is such a line. In the field run of 2026-12-28 (`/burgess:kg-sources find 4`) a
paper's abstract named its mechanism after that point: the scout proposed the paper as merely related, and the user was
told that the page was cut short. Another quote ended at «by 1», the first digit of its 19%. Of the 20 pages scouts had
read by then, 15 were cut and 8 had a matched word in the part left out.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from kg_engine import evidence as ev
from kg_engine.groundplan import text_forms
from test_feat_source_find import PIN, eng, web  # noqa: F401  (the faked network and the project with a waiting pin)

REPO = Path(__file__).resolve().parents[1]
SCOUT = (REPO / "agents" / "scout.md").read_text(encoding="utf-8")
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")

SHOWN = 2000                                             # the most characters of one line a passage shows
BACKGROUND = "Assistants write code for many teams and their cost keeps growing every single year. "      # 85 chars
MECHANISM = "We propose a gatekeeper mechanism that turns down hopeless prompts before the model runs. "
RESULT = "In the trial the gatekeeper saved 23.5 percent of the energy at a precision of 97.4 percent."
TERMS = ["gatekeeper", "hopeless", "prompts", "precision", "energy", "cost"]


def _abstract(before: int, after: int = 0) -> str:
    """One line: `before` background sentences, the mechanism, its result, and `after` more background sentences."""
    return BACKGROUND * before + MECHANISM + RESULT + (" " + BACKGROUND * after).rstrip()


def _lost(passage: dict) -> "list[str]":
    """The words `matched` claims that the text shown does not hold."""
    return [t for t in passage["matched"] if t not in text_forms(passage["text"])]


def test_an_abstract_is_shown_whole():
    line = _abstract(18)
    assert 1500 < len(line) < 1923                       # the lengths the field's abstracts had, up to the longest
    page = f"## A gatekeeper for prompts\n\n{line}\n\nSubmitted in May.\n"
    top = ev.best_passages(page, TERMS)[0]
    assert top["text"] == line and top["matched"] == TERMS
    assert "cut" not in top and "not_shown" not in top


def test_a_longer_line_shows_the_sentences_that_hold_the_words():
    line = _abstract(30, after=20)
    top = ev.best_passages(f"## Title\n\n{line}\n", TERMS)[0]
    assert MECHANISM.strip() in top["text"] and RESULT in top["text"]
    assert len(top["text"]) <= SHOWN and top["text"] in line           # verbatim, one piece
    assert top["matched"] == TERMS and not _lost(top) and "not_shown" not in top
    cut = top["cut"]
    assert cut["before"] > 0 and cut["after"] > 0
    assert line[cut["before"]:len(line) - cut["after"]] == top["text"]                  # what is left out, exactly
    assert re.match(r"[A-Z]", top["text"]) and top["text"].endswith(".")                # whole sentences


def test_a_word_left_out_is_named_and_not_claimed():
    line = "The gatekeeper refuses hopeless prompts. " + BACKGROUND * 40 + "Its precision is high."
    top = ev.best_passages(f"## Title\n\n{line}\n", ["gatekeeper", "hopeless", "prompts", "precision"])[0]
    assert top["text"].startswith("The gatekeeper refuses")
    assert top["matched"] == ["gatekeeper", "hopeless", "prompts"] and top["not_shown"] == ["precision"]
    assert top["cut"]["before"] == 0 and top["cut"]["after"] > 0
    # the scout reads that part by asking for those words alone
    again = ev.best_passages(f"## Title\n\n{line}\n", top["not_shown"])[0]
    assert "Its precision is high." in again["text"] and again["matched"] == ["precision"]


def test_a_rare_word_outweighs_a_common_one():
    """The window follows the page's own weights, as the ranking of its paragraphs does. `price` and `budget` are in
    every paragraph, so the two of them do not outweigh the one word that only this paragraph has."""
    line = "The price is known and the budget too. " + BACKGROUND * 40 + "Only a gatekeeper helps."
    others = "".join(f"The price of part {i} is a budget matter.\n\n" for i in range(12))
    got = ev.best_passages(others + line, ["price", "budget", "gatekeeper"], k=1)[0]
    assert "gatekeeper" in got["text"] and got["matched"] == ["gatekeeper"]
    assert got["not_shown"] == ["price", "budget"]


def test_a_sentence_without_a_stop_is_cut_between_words():
    line = "reading 1923 gatekeeper " * 200
    top = ev.best_passages(line, ["reading", "gatekeeper"])[0]
    assert len(top["text"]) <= SHOWN
    assert set(top["text"].split()) == {"reading", "1923", "gatekeeper"}                # no half word, no half number
    solid = "x" * 5000 + " gatekeeper prompts"                                          # no space to cut at: still bounded
    top = ev.best_passages(solid, ["gatekeeper", "prompts"])[0]
    assert "gatekeeper prompts" in top["text"] and len(top["text"]) <= SHOWN


@pytest.mark.parametrize("before", range(0, 60, 3))
def test_nothing_is_claimed_that_is_not_shown(before):
    line = _abstract(before, after=60 - before)
    for p in ev.best_passages(f"## Title\n\n{line}\n\nA note on cost and energy.\n", TERMS):
        assert not _lost(p) and len(p["text"]) <= SHOWN
        assert MECHANISM.strip() in p["text"] or p["text"].startswith("A note")


def test_the_ranking_is_unchanged():
    """A paragraph over 900 characters is still ranked line by line: a long table does not become one passage."""
    rows = [f"| tool {i} | a common row of the table about nothing in particular |" for i in range(20)]
    rows[13] = "| tool 13 | the gatekeeper refuses hopeless prompts |"
    table = "\n".join(rows)
    assert 900 < len(table) < SHOWN
    got = ev.best_passages(table, ["gatekeeper", "hopeless", "prompts"])
    assert got == [{"text": rows[13], "matched": ["gatekeeper", "hopeless", "prompts"]}]


def test_a_probe_carries_it_through(eng, web):  # noqa: F811
    pages, _ = web
    for name, line in (("whole", _abstract(18)), ("long", _abstract(30, after=20))):
        pages[f"https://example.org/{name}"] = (f"<html><head><title>A gatekeeper</title></head><body><main>"
                                                f"<p>{line}</p></main></body></html>".encode(), "text/html")
        out = eng.kg_source_probe(f"https://example.org/{name}", item_id=PIN, terms=" ".join(TERMS))
        top = out["passages"][0]
        assert out["ok"] and MECHANISM.strip() in top["text"] and RESULT in top["text"]
        assert ("cut" in top) == (name == "long")


def test_the_scout_is_told_what_a_cut_means():
    flat = " ".join(SCOUT.split())
    assert "`cut`" in flat and "`not_shown`" in flat
    assert "Never write that the page is cut short" in flat
    section = TOOLS[TOOLS.index("### 1.33"):TOOLS.index("### 1.34")]
    assert "`cut`" in section and "`not_shown`" in section and "2,000 characters" in section
