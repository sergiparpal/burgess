"""0.36.1: a launch is not a return. A wave waits for its agents' reports, and every launch names its agent in full.

Field case, 2026-12-03 and 2026-12-04 (Windows, Claude Code 2.1.332 and 2.1.336, Opus 5.5 orchestrator). In current
Claude Code a Task (Agent) call answers at once «Async agent launched»: the agent runs in the background, and its
report comes later as a completion notice (`<task-notification>`), in a message of its own or attached while the
orchestrator works. `/burgess:kg-build` said to «wait for that whole wave to finish», which a launch that has
already answered seems to satisfy. In the 0.36.0 field build (33 pieces, wave size 6) the orchestrator made each
later launch as extractors reported, never waited for a wave, probed only at the end, and reported that the
sections ran «en tandas de 6». It gave no line before its first calls either; the 12-03 build did the same with
6 + 1 launches. On Claude Code 2.1.330 (2026-11-22 and 11-23, 138 and 69 extractors) the same text, unchanged
since, waited for each wave. Nothing broke: every launch streams a long prompt (~7 s), so at most two extractors
ran at once. The risk is in the steps that read the agents' work: a probe taken while an extractor runs shows its
section as still to extract, a hub search made before the last grounder returns counts claims with no verdict yet,
and a judge score taken before a judge writes its verdict drops that prompt.

So the build and the ground say when an agent has returned (its call's own result, or its first completion
notice), end their message after a wave's calls, and launch nothing until the whole wave has returned. The probe
waits for every launched agent, Stage 2 for the last wave's grounders, and `/burgess:kg-eval`'s α,
`/burgess:kg-experiment`'s judge score and `/burgess:kg-sources find`'s candidates for every agent they launched.

The launches also name their agent in full (`burgess:kg-extractor`), as `/burgess:kg-sources` did for its scouts
since 0.24.0. In eight headless runs of 0.36.0's checks (WSL, Claude Code 2.1.316, Sonnet orchestrator) the bare
`kg-extractor` of the template was refused («Agent type 'kg-extractor' not found») and launched again with the
prefix. In the field every launch since 2026-11-20 (1,175) already used it.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
COMMANDS = REPO / "commands"
BUILD = (COMMANDS / "kg-build.md").read_text(encoding="utf-8")
GROUND = (COMMANDS / "kg-ground.md").read_text(encoding="utf-8")
EVAL = (COMMANDS / "kg-eval.md").read_text(encoding="utf-8")
EXPERIMENT = (COMMANDS / "kg-experiment.md").read_text(encoding="utf-8")
SOURCES = (COMMANDS / "kg-sources.md").read_text(encoding="utf-8")
PLUGIN = json.loads((REPO / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]


def _flat(text: str) -> str:
    return " ".join(text.split())


def _agent_names() -> set[str]:
    names = set()
    for path in (REPO / "agents").glob("*.md"):
        m = re.search(r"^name:\s*(\S+)\s*$", path.read_text(encoding="utf-8"), re.MULTILINE)
        assert m, f"{path.name} declares no name"
        names.add(m.group(1))
    return names


# ---- every launch names its agent in full -------------------------------------------------------------------

def test_every_launch_names_an_agent_of_this_plugin_in_full():
    agents = _agent_names()
    seen = []
    for path in sorted(COMMANDS.glob("*.md")):
        for value in re.findall(r'subagent_type: "([^"]+)"', path.read_text(encoding="utf-8")):
            seen.append((path.name, value))
            plugin, _, name = value.partition(":")
            assert plugin == PLUGIN, f"{path.name} launches {value!r} without the plugin's name"
            assert name in agents, f"{path.name} launches {value!r}, which no agent file declares"
    # kg-build (3: the matcher since 0.41.0), kg-ground (2), kg-eval (3), kg-experiment (2), kg-perturb (2), kg-generate (1)
    assert len(seen) == 13, seen
    assert {name for name, _ in seen} == {"kg-build.md", "kg-ground.md", "kg-eval.md", "kg-experiment.md",
                                         "kg-perturb.md", "kg-generate.md"}


def test_no_command_launches_a_bare_agent_name():
    for path in sorted(COMMANDS.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r'subagent_type: "kg-', text), path.name
    # The scouts were named in full from the start (0.24.0).
    assert "Launch `burgess:kg-scout` subagents with the Task tool" in SOURCES


# ---- /burgess:kg-build -----------------------------------------------------------------------------------------

def _build_step_one() -> str:
    return BUILD.split("### 1. Launch the `kg-extractor` subagent per section", 1)[1].split("### 2.", 1)[0]


def test_the_build_says_a_launch_is_not_a_return():
    step = _build_step_one()
    rule = _flat(step.split("**A launch is not a return (0.36.1).**", 1)[1].split("Exact Task invocation", 1)[0])
    assert "A `Task` (Agent) call may answer at once that the agent was launched and runs in the background " \
           "(«Async agent launched»). That extractor has not finished." in rule
    assert "a `<task-notification>` with `<status>completed</status>` and the launch's description in its " \
           "summary, in a message of its own or attached while you work" in rule
    assert "An extractor has returned when its report is back: the call's own result, or its first notice (a " \
           "later notice of the same agent adds nothing)." in rule


def test_the_build_ends_its_message_after_a_wave_and_launches_nothing_until_it_has_returned():
    step = _flat(_build_step_one())
    assert "Once a wave's calls are made, end your message with one line naming the wave (which of how many, and " \
           "its sections), and call nothing else." in step
    assert "Each notice wakes you. Answer it in a line at most, and launch nothing until every extractor of the " \
           "wave has returned. Then probe (below) and launch the next wave." in step
    assert "Never put a later section in the place of an extractor that has returned while the rest of its wave " \
           "runs." in step
    # The wave rule it sharpens is still the one that sets the waves.
    assert "issue `wave_size` `Task(...)` calls **in a single message** (so they run in parallel), wait for that " \
           "whole wave to finish, then launch the next wave" in step
    # And it comes before the template the orchestrator copies.
    assert step.index("A launch is not a return") < step.index('subagent_type: "burgess:kg-extractor"')


def test_the_first_wave_line_says_what_the_build_builds():
    # The live check: a line asked for before the first calls came in one of two runs; the line that ends a wave's
    # message came in both. So the first wave's line carried what the plan's line said. In the field that line gave
    # way to early notices twice, and since 0.36.3 the plugin shows it, from the plan's `announce`
    # (test_fix_build_line_hook.py); the wave's line only names the wave.
    step = _flat(_build_step_one())
    assert "What the build is building the user has already seen, in the plan's `announce` (0.36.3): do not " \
           "repeat it." in step
    assert "opens with the line on what you are about to build" not in step
    plan = _flat(BUILD.split("### 1. Launch", 1)[0])
    assert "What you are about to build reaches the user without you (`announce`, above): the files, the number " \
           "of sections, the wave size and where it came from, and the pieces to extract of the sections planned at " \
           "their subsections." in plan


def test_the_build_states_the_field_case():
    step = _flat(_build_step_one())
    assert "In the field builds of 2026-12-03 and 2026-12-04 (Claude Code 2.1.332 and 2.1.336) the orchestrator " \
           "launched later sections as extractors reported, never waiting for a wave" in step
    assert "On 2.1.330 the same text waited for each wave." in step
    assert "A line asked for before the first calls was skipped in one of two checks; in those checks the line " \
           "that ends a wave's message never was." in step


def test_the_build_probes_once_its_extractors_have_returned():
    probe = _flat(BUILD.split("**Resume / progress probe (projection-free).**", 1)[1].split("### 2.", 1)[0])
    assert "Probe once every extractor launched so far has returned: a section whose extractor has not returned " \
           "still reads as to extract, and is never re-launched while that extractor runs." in probe


def test_leads_mode_waits_for_each_wave_the_same_way():
    leads = _flat(BUILD.split("2. **Launch one extractor per section,**", 1)[1].split("```", 1)[0])
    assert "launch nothing more until every extractor of it has returned, its result or its completion notice " \
           "(step 1's «A launch is not a return»)" in leads


# ---- /burgess:kg-ground ------------------------------------------------------------------------------------------

def test_the_ground_waits_for_each_wave_of_grounders():
    stage = _flat(GROUND.split("## Stage 1 — Verdict the queue in waves (kg-grounder)", 1)[1].split("```", 1)[0])
    assert "**A launch is not a return (0.36.1).** A `Task` (Agent) call may answer at once that the grounder " \
           "was launched and runs in the background («Async agent launched»)." in stage
    assert "It has returned only when its report is back: the call's own result, or its first completion notice" \
           in stage
    assert "Once a wave's calls are made, end your message with one line naming the wave, and launch nothing more " \
           "until every grounder of it has returned. Then probe and launch the next wave." in stage


def test_the_ground_probes_once_its_grounders_have_returned():
    probe = _flat(GROUND.split("**Progress probe.**", 1)[1].split("\n\n", 1)[0])
    assert "Probe once every grounder launched so far has returned: an item whose grounder has not returned has " \
           "no verdict yet, so it is listed again, and is never re-launched while that grounder runs." in probe


def test_stage_two_starts_after_the_last_grounder_has_returned():
    stage = _flat(GROUND.split("## Stage 2 — Attack the hubs (kg-adversarial-grounder)", 1)[1].split("```", 1)[0])
    assert stage.startswith("After every grounder of the last wave has returned (its result or its completion "
                            "notice: a launch is not a return), take the hub candidates from the **last progress "
                            "probe**, made after that")
    assert "After the last wave returns" not in stage


# ---- the other commands that wait for their agents ----------------------------------------------------------

def test_eval_computes_alpha_once_both_passes_have_returned():
    passes = _flat(EVAL.split("### 7.1 Two independent annotator passes", 1)[1].split("### 7.2", 1)[0])
    assert "Compute α only once both passes have returned (0.36.1). A pass has returned when its report is back: " \
           "the call's own result, or, when the call answered that the annotator runs in the background («Async " \
           "agent launched»), its completion notice. A launch is not a return." in passes


def test_experiment_scores_the_judges_once_every_judge_has_returned():
    step = _flat(EXPERIMENT.split("4. **Aggregate**", 1)[1].split("It returns:", 1)[0])
    assert "once every judge has returned (0.36.1: its call's own result, or, when the call answered that the " \
           "judge runs in the background («Async agent launched»), its completion notice; a launch is not a " \
           "return, and a verdict a judge has not written yet drops its prompt from the score)" in step


def test_find_waits_for_every_scout_to_return():
    step = _flat(SOURCES.split("2. Launch `burgess:kg-scout` subagents", 1)[1].split("3. Show the candidates", 1)[0])
    assert "Wait for every scout to return: its call's own result, or, when the call answered that the scout runs " \
           "in the background («Async agent launched»), its completion notice. A launch is not a return (0.36.1)." \
           in step
