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
    step = _step_one()
    rule = ("That first line comes first even when notices have come back by then (0.36.2). Say what you are "
            "building, then answer the notices. In an interactive session each extractor starts as soon as its call "
            "is written, so the first ones often report before you write the line.")
    assert rule in step
    # It qualifies the first wave's line, and comes before the rule on answering notices.
    assert step.index("The first wave's line also says what you are building") < step.index(rule)
    assert step.index(rule) < step.index("Each notice wakes you. Answer it in a line at most")


def test_the_field_case_is_stated():
    step = _step_one()
    assert ("In the first field build on 0.36.1 five of the first wave's six had reported before that line. The "
            "line then gave way to «Cinco de seis extractores de la primera ola han vuelto», and the build said what "
            "it was building only in its report.") in step


def test_leads_mode_says_its_line_first_too():
    leads = _flat(BUILD.split("## Leads mode", 1)[1] if "## Leads mode" in BUILD else BUILD)
    assert ("Otherwise tell the user in a line how many leads, in how many sections, at what wave size: the first "
            "wave's line, which comes first even when notices have come back by then, as in a build.") in leads
