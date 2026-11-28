"""0.29.3 — `/kg-eval` searches its contract with the `Grep` tool or `Read`, never through the shell.

Step 4.4 checks a refinement against the current contract, which Step 0 copies into the run's `contract/` folder
(0.28.0). The command runs no shell, and it declared only `Read` for files.

- Claude Code 2.1.316 in WSL offers no `Grep` tool, and tells a session to grep through the shell instead. In both
  live tests of `/kg-eval` there on 2026-11-28 (0.29.1 and 0.29.2) the session searched the folder with `grep`
  through the shell. The second time it changed into the folder first, and under
  `permissions.blockReadsOutsideWorkingDirectories` Claude Code refused the command: its path is computed at run
  time, so the read block cannot check it. In a person's session Claude Code asks them instead, which is what
  0.28.0 took the shell out of this command to avoid.
- Claude Code 2.1.332 on Windows has the `Grep` tool, and the field run of 2026-11-26 searched the folder with it.
- The first text of this fix named the `Grep` tool alone. In its live test (WSL) the session asked for `Grep`, was
  told the session has none, and read the file with `Read`: no shell, one failed call. The text below, with its
  condition, did the same in a second live test: a session asks for the tool the text names before it learns that
  it has none. That call costs one error message, and on a build with the tool it is the right one.

Now the command declares `Grep` beside `Read`, and 4.4 says to search the contract with the `Grep` tool if the
session has one, to read the file with `Read` if it has none, and never to use the shell.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
EVAL = REPO / "commands" / "kg-eval.md"
ANNOTATOR = REPO / "agents" / "annotator.md"


def _text() -> str:
    return EVAL.read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def _front(text: str) -> str:
    return text.split("---", 2)[1]


def _tools(front: str, key: str) -> list[str]:
    return [t.strip() for t in re.search(rf"^{key}:\s*(.+)$", front, re.M).group(1).split(",")]


def test_kg_eval_declares_grep_beside_read_and_no_shell():
    tools = _tools(_front(_text()), "allowed-tools")
    assert "Read" in tools and "Grep" in tools, tools
    assert "Bash" not in tools and "PowerShell" not in tools, tools
    assert "mcp__plugin_burgess_burgess__kg_eval" in tools


def test_step_4_4_says_to_search_the_contract_with_grep_or_read_never_the_shell():
    flat = _flat(_text())
    step = flat[flat.index("Before you recommend a refinement"):flat.index("### 4.5")]
    # `Grep` where the session has it, `Read` where it has none (Claude Code 2.1.316 in WSL), never the shell
    bullet = ("Search these files with the `Grep` tool, for a relation's name or a rule's words, if your session has "
              "one; if it has none, read the file with `Read`. Never use the shell for them (0.29.3), even where "
              "Claude Code says to grep through it: this command runs none, and under the read block Claude Code "
              "asks the person before a shell command whose path it cannot check.")
    assert bullet in step
    # right after the files it names, before the check that reads them
    assert step.index("`adversarial-grounder.md` for counter-edges.") < step.index(bullet)
    assert step.index(bullet) < step.index("When the contract already states the rule an error breaks")
    # the field case
    assert ("On a Claude Code with no `Grep` tool, two live tests grepped through the shell, and the second was "
            "refused.") in step


def test_the_invariant_says_how_the_contract_is_read():
    assert ("the documents and the contract the agents read are copies in the run's folder, and you search the "
            "contract with `Grep` or `Read`, never the shell (0.29.3).") in _flat(_text())


def test_no_shell_command_is_written_out_for_the_session_to_copy():
    # no shell block, and no shell `grep`, `cd` or reader spelled out with its arguments
    text = _text()
    assert not re.search(r"```(?:bash|sh|shell|powershell)\b", text)
    assert not re.search(r"`(?:grep|rg|cat|sed|head|tail|cd)\s", text)


def test_the_annotators_keep_read_grep_and_write():
    # the annotators search the source the same way, and have had `Grep` since 0.11.7
    assert _tools(_front(ANNOTATOR.read_text(encoding="utf-8")), "tools") == ["Read", "Grep", "Write"]
