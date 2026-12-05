"""0.36.2: the first wave's line on what the build builds comes first, even when notices have come back by then.

Field case, 2026-12-04 (Windows, Claude Code 2.1.337, Opus 5.5, Burgess 0.36.1): the first `/burgess:kg-build` on
0.36.1 in the first test project waited for every wave, as 0.36.1 asked. In an interactive session each extractor
starts as soon as its Agent call is written, though, and each call streams for about 7 s. So five of the first wave's
six had reported by the time the orchestrator wrote the line that ends the wave's message, and their notices came
with it. It answered them («Cinco de seis extractores de la primera ola han vuelto; queda §1…») and never said what it
was building: the files, the 35 sections, the wave size from the option, the long section cut into 34 pieces. Its
report said it at the end. The same night's `--leads` run said its line at once, because no notice had come back
yet. A headless run never meets the case: there a message's calls start together once it is written.

So the command says the first line comes first, before any notice is answered, in a build and under `--leads`.

In the first field build on 0.36.2 the line gave way to the notices again, and a line asked for before the wave's
calls stayed in the model's thinking in four headless checks. Since 0.36.3 the plugin says it: the first plan's
`announce`, shown by a PostToolUse hook as soon as the plan returns (`test_fix_build_line_hook.py`). These tests keep
what 0.36.2 was for: what the build builds reaches the user before any notice, the 0.36.1 field case stays stated,
and `--leads` is told the same way.
"""
from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BUILD = (REPO / "commands" / "kg-build.md").read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def _step_one() -> str:
    return _flat(BUILD.split("### 1. Launch the `kg-extractor` subagent per section", 1)[1].split("### 2.", 1)[0])


def test_the_first_line_comes_first_even_when_notices_have_come_back():
    # Since 0.36.3 the plugin shows it when the plan returns, before any extractor starts, so no notice can come first.
    step = _step_one()
    assert ("What the build is building the user has already seen, in the plan's `announce` (0.36.3): do not repeat "
            "it.") in step
    assert "That first line comes first even when notices have come back by then" not in step
    plan = _flat(BUILD.split("### 1. Launch", 1)[0])
    assert ("The plugin's own hook shows it to the user as soon as the plan returns, before you write anything or "
            "launch an extractor, so do not repeat it.") in plan


def test_the_field_case_is_stated():
    step = _step_one()
    assert ("In the first field build on 0.36.1 five of the first wave's six had reported before that line. The "
            "line then gave way to «Cinco de seis extractores de la primera ola han vuelto», and the build said what "
            "it was building only in its report.") in step


def test_leads_mode_says_its_line_first_too():
    leads = _flat(BUILD.split("## Leads mode", 1)[1])
    assert ("Otherwise the plan's `announce` tells the user how many leads, in how many sections, at what wave size, "
            "as in a build (0.36.3): do not repeat it.") in leads
