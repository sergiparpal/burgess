"""0.38.16: two lines in the adversarial grounder's contract, each with field cases behind it.

A brace glob with a space. The adversarial grounder searches the notes with `Grep`, and it often narrows a search to
the configured files with a brace group in `glob`. Claude Code cuts `glob` at its spaces before ripgrep sees it, and a
piece that opens a brace group without closing it is cut again at its commas. So `{Field notes*,summary.md}` reaches
ripgrep as `{Field`, … and ripgrep refuses the search (`unclosed alternate group`) without searching. In one field
project's transcripts still on disk on 2026-12-23, 9 of the adversarial grounder's 264 searches failed so, in 7 of 29
runs, every one a brace group naming a file with a space in its name; all 14 brace groups without a space worked. The
agent saw a loud error each time and searched again; one call or two lost per run, no evidence. Now the contract and
the command's brief say to write `?` for each space.

A link inside one document. On 2026-12-03 an adversarial grounder wrote a counter-edge whose span, a caveat in the
notes' list of what is still unchecked, named the figure it attacked only through a mark the notes put on that figure
in another section. Its grounder rejected it `wrong-node`: the span does not state the attack where it stands, and
joining two passages builds a claim the source does not make there (0.33.0's entry in DECISIONS.md). The contract
already kept out a link between two documents (0.8.1); now it says the same of a link inside one, and asks for the two
passages in the report. The fix is then in the notes: in that case the caveat was written next to the figure, and since
0.33.0 a grounder can ground the rejected claim on that new passage.
"""
from __future__ import annotations

import fnmatch
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ADVERSARIAL = REPO / "agents" / "adversarial-grounder.md"
COMMAND = REPO / "commands" / "kg-ground.md"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _contract() -> str:
    return ADVERSARIAL.read_text(encoding="utf-8")


def _between(text: str, start: str, end: str) -> str:
    i = text.index(start)
    return _flat(text[i:text.index(end, i)])


def _claude_code_globs(glob: str) -> list[str]:
    """How Claude Code's Grep hands `glob` to ripgrep, as the field errors show it: cut at whitespace, and a piece that
    does not hold a whole brace group cut again at its commas."""
    pieces: list[str] = []
    for piece in glob.split():
        if "{" in piece and "}" in piece:
            pieces.append(piece)
        else:
            pieces.extend(p for p in piece.split(",") if p)
    return pieces


def _ripgrep_accepts(glob: str) -> bool:
    """ripgrep refuses a glob whose braces do not pair (`unclosed alternate group`)."""
    depth = 0
    for ch in glob:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def test_the_contract_says_to_write_no_space_in_a_glob():
    inputs = _between(_contract(), "## Inputs you read", "## The contract you must honor")
    assert "**Write no space in `Grep`'s `glob` (0.38.16).**" in inputs
    assert ("Claude Code cuts `glob` at every space before ripgrep reads it, so a brace group naming a file with a "
            "space in its name («{Field notes*,summary.md}») arrives in pieces, fails with `unclosed alternate group` "
            "and searches nothing.") in inputs
    assert ("Write `?` for each space («{Field?notes*,summary.md}»: `?` stands for any one character), or give that "
            "one file as `path`.") in inputs


def test_the_contracts_two_examples_fail_and_work_as_it_says():
    # the field's failure, replayed on the contract's own examples: the glob with a space reaches ripgrep in pieces
    # it refuses; the one with `?` reaches it whole, and still matches the file whose name holds the space
    bad, good = "{Field notes*,summary.md}", "{Field?notes*,summary.md}"
    assert not all(_ripgrep_accepts(p) for p in _claude_code_globs(bad))
    assert _claude_code_globs(good) == [good]
    assert _ripgrep_accepts(good)
    for name in ("Field notes 2026.md", "summary.md"):
        assert any(fnmatch.fnmatchcase(name, alt) for alt in good.strip("{}").split(","))


def test_the_field_globs_fail_only_with_a_space():
    # three of the field's failing globs, and two that worked, as the transcripts logged them (names shortened)
    failed = ["{Cómo*,Del LLM*,Fábricas*,capacidades-IA.md}",
              "{capacidades-IA.md,Cómo*.md,Del LLM*.md,Síntesis*.md}",
              "!{.kg/**,evidence/**,La IA clásica*}"]
    worked = ["{capacidades-IA,fronteras-de-centralizacion}.md", "{Cómo*,Fábricas*,Síntesis*}"]
    for glob in failed:
        assert not all(_ripgrep_accepts(p) for p in _claude_code_globs(glob)), glob
        assert all(_ripgrep_accepts(p) for p in _claude_code_globs(glob.replace(" ", "?"))), glob
    for glob in worked:
        assert _claude_code_globs(glob) == [glob]


def test_the_contract_shows_no_glob_with_a_space_inside_braces():
    # an example the contract gives to copy must work: the only glob-like brace group (alternatives on one line, no
    # JSON quotes) with a space is the one it warns about
    groups = re.findall(r'\{([^{}\n"]*,[^{}\n"]*)\}', _contract())
    assert [g for g in groups if " " in g] == ["Field notes*,summary.md"]
    assert "Field?notes*,summary.md" in groups


def test_item_2_names_a_link_inside_one_document():
    item = _between(_contract(), "2. **the counter must be the source's (0.8.1).**", "\n2b. ")
    assert "A contradiction that no single span states is not an edge: list it in your report." in item
    assert ("**So is a link inside one document (0.38.16).** A caveat that names its figure or claim only through a "
            "mark, a table row or a note in another passage («the figures marked † are unchecked», the † on a figure "
            "three sections up) does not state the attack where it stands: the grounders reject a counter-edge on it "
            "as `wrong-node`, since joining the two passages builds a claim neither makes.") in item
    assert ("Look for one passage that names both the claim and what limits it; if none does, report the link with "
            "both passages, as the notes would have to say it next to the claim.") in item


def test_the_report_lists_such_a_link():
    report = _between(_contract(), "## Report back", "`falsification_counters.failed_or_rejected_edges` before")
    assert ("Contradictions you found that no single span states, such as two documents that disagree, or a caveat "
            "that reaches its claim only through a mark in another passage (with both passages): reported, not "
            "written as edges.") in report


def test_the_commands_brief_carries_both_lines():
    brief = _between(COMMAND.read_text(encoding="utf-8"), "Source files to search for counter-spans:",
                     "Respect the per-run attack cap.")
    assert "In Grep's glob write ? for each space in a file name: Claude Code cuts a glob at its spaces." in brief
    assert ("A contradiction that no single span states goes in your report, not into an edge: one inside a single "
            "note too, a caveat that reaches its claim only through a mark, a row or a note in another passage.") in brief
