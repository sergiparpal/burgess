"""0.29.4: a /kg-eval log entry's `iterations` holds the refinements alone, in at most 300 characters.

In the live test of 0.29.3 (2026-11-28, WSL, a development checkout, one pass above target), the session passed
545 characters that began "No refinement made: precision 0.88 is above target, so no pass ran. Noted for
later: …". The rule of 0.28.1, which records a text that begins with "none" as that word alone, does not catch a
text that says the same in other words, so the entry kept it whole.

The text held three things: the precision and the passes, which the entry states; a refinement the session found
but did not make, since no pass ran; and an error whose rule the contract already states. Step 4.4 told the
session to "Record that its rule is already stated, instead of the refinement", and "record" in this command means
the log. The Windows field text that 0.28.1 collapsed carried such a note too ("breaks a rule the current
extractor.md Leads mode already states").

Now 4.4 sends that note to the user, the Record step says what goes to the user instead of the log, and the engine
refuses a longer text than 300 characters with `problems`, appending nothing until the session passes a shorter
one. It refuses rather than cut, so which words to keep stays the session's call.
"""
from __future__ import annotations

import csv
import json
import subprocess
from pathlib import Path

from kg_engine import measure
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
EVAL = REPO / "commands" / "kg-eval.md"
LINE = "- iterations:                        "
LIMIT = 300     # the bound the command, the tool's description and the skill state

# What the session of 0.29.3's first live test passed (2026-11-28), verbatim
LIVE = ("No refinement made: precision 0.88 is above target, so no pass ran. Noted for later: the vague edge "
        "e_compression__grounds__claim is the edge the extractor's own worked example (agents/extractor.md, "
        "Section 1) emits, the compression grounding the generic `claim` node without the source's \"survives "
        "specific attack\" condition, so the current contract allows it. The wrong_type edge "
        "e_span-present-provenance__grounds__authority-of-span-check breaks the grounds-vs-enables rule the "
        "extractor already states; the grounding has already rejected it.")

# Three refinements, each naming its file, its rule and the writer it is for: what the line is for
THREE = ("pack.yaml: `grounds` excludes a precondition, which is `enables` (extractor); extractor.md: a worked "
         "example of `enables` (extractor, lead); adversarial-grounder.md: a counter-edge names the passage it "
         "attacks (counter-edge)")


def _flat(text: str) -> str:
    return " ".join(text.split())


def _eval() -> str:
    return _flat(EVAL.read_text(encoding="utf-8"))


def _between(flat: str, start: str, end: str) -> str:
    i = flat.index(start)
    return flat[i:flat.index(end, i)]


def _problem(text: str):
    return measure._iterations_problem(measure._iterations_text(text))


def _scored_run(tmp_path):
    """A project with one grounded edge, sampled and scored: the log step's input."""
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notas"
    notes.mkdir()
    (notes / "notas.md").write_text("# Notas\n\n## Uno\nLa fábrica funciona cuando verifica cada cambio.\n",
                                    encoding="utf-8")
    eng = KGEngine(project, source_path=notes, pack_path=PACK)
    eng.kg_section("notas.md", 1)
    out = eng.kg_write({"nodes": [{"id": "fabrica", "label": "fábrica", "node_type": "claim",
                                   "body": "La fábrica de software."},
                                  {"id": "verificacion", "label": "verificación", "node_type": "operation",
                                   "body": "Verificar cada cambio."}],
                        "edges": [{"source": "fabrica", "target": "verificacion", "relation": "grounds",
                                   "span": "La fábrica funciona cuando verifica cada cambio",
                                   "source_file": "notas.md"}]})
    assert out["dispositions"]["ACCEPTED"] == 3, out
    sample = eng.kg_eval("sample")
    rows = list(csv.DictReader(open(sample["sheets"]["labels"], encoding="utf-8")))
    Path(sample["labels"]["labels"]).write_text(json.dumps(
        {r["edge_id"]: {"verdict": "correct", "span_found": "y", "notes": ""} for r in rows}), encoding="utf-8")
    assert eng.kg_eval("score", run=sample["run"])["score"]["precision"] == 1.0
    return eng, project, sample["run"]


# --------------------------------------------------------------------------- the engine

def test_the_engine_holds_the_bound_the_texts_state():
    assert measure.ITERATIONS_LIMIT == LIMIT


def test_the_live_text_is_refused_and_nothing_is_appended(tmp_path):
    assert len(LIVE) == 545
    eng, project, run = _scored_run(tmp_path)
    out = eng.kg_eval("log", run=run, iterations=LIVE)
    assert out["ok"] is False and out["step"] == "log" and "entry" not in out
    assert (out["limit"], out["length"]) == (LIMIT, 545)
    assert f"in at most {LIMIT} characters, and this text has 545" in out["problems"]
    # the refusal says what the line holds and where the rest goes
    assert "Name each refinement in a few words (its file, its rule and the writer it is for)" in out["problems"]
    assert "or pass `none` when you made or recommended none" in out["problems"]
    assert "Your reasons, the precision and your notes on single errors go to the user" in out["problems"]
    assert out["problems"].endswith("Nothing was appended to the log.")
    assert not (project / ".kg" / "PROGRESS.md").exists()
    # the session's next call goes through, and the log holds that entry alone
    again = eng.kg_eval("log", run=run, iterations="none")
    assert again["ok"] is True and LINE + "1 (none)\n" in again["entry"]
    assert (project / ".kg" / "PROGRESS.md").read_text(encoding="utf-8") == again["entry"]


def test_the_bound_is_counted_on_the_text_as_the_line_holds_it():
    assert _problem("x" * LIMIT) is None
    assert f"this text has {LIMIT + 1}" in _problem("x" * (LIMIT + 1))
    # whitespace collapses first: a text laid out on several lines is measured as its one line
    laid_out = "\n\n  ".join(["word"] * (LIMIT // 5)) + "\n"
    assert len(laid_out) > LIMIT and len(measure._iterations_text(laid_out)) <= LIMIT
    assert _problem(laid_out) is None


def test_a_text_that_begins_with_none_is_never_refused():
    # 0.28.1's rule comes first: the word alone is recorded, whatever follows it
    assert _problem("none (" + "a reason. " * 80 + ")") is None
    assert measure._iterations_text("None. " + LIVE) == "none"


def test_three_refinements_naming_file_rule_and_writer_fit():
    assert len(THREE) < LIMIT and _problem(THREE) is None
    entry = measure.render_eval_log({}, None, None, THREE, folder="run")
    assert LINE + f"0 ({THREE})" in entry.split("\n")


# --------------------------------------------------------------------------- the command

def test_step_4_4_sends_an_already_stated_rule_to_the_user():
    step = _between(_eval(), "Before you recommend a refinement", "### 4.5")
    assert "Record that its rule is already stated, instead of the refinement." not in step
    assert ("When the contract already states the rule an error breaks, the contract needs no refinement for it. "
            "Tell the user that its rule is already stated, in the summary after the log, instead of a "
            "refinement. It never goes into the log's `iterations`, which holds refinements alone (0.29.4).") in step


def test_the_record_step_says_what_goes_to_the_user_and_states_the_bound():
    step = _between(_eval(), "## Record the results", "Then print a one-line summary to the user")
    assert "Name each refinement in a few words: its file, its rule and the writer it is for." in step
    assert ("The errors whose rule is already stated (4.4) and, in a development checkout, a refinement you found "
            "but did not make go to the user too, never into `iterations` (0.29.4).") in step
    assert (f"The engine refuses a text longer than {LIMIT} characters (`ok: false` with `problems`) and appends "
            "nothing until you pass a shorter one.") in step
    # the field case, so a later reader sees why the bound came
    assert ("On 2026-11-28 a live test's session wrote 545 characters there, beginning \"No refinement made: "
            "precision 0.88 is above target, so no pass ran. Noted for later: …\", which the rule for `none` does "
            "not catch.") in step
    # 0.28.1's sentences stay
    assert "or just `none` when there were none" in step
    assert "The engine records a text that begins with `none` as that word alone" in step


def test_the_summary_gives_a_found_refinement_a_place():
    summary = _between(_eval(), "Then print a one-line summary to the user", "## Invariants this command upholds")
    assert "In a development checkout, name any refinement you found but did not make (0.29.4)." in summary
    assert "In an installed copy, list the refinements you recommended" in summary


def test_the_tool_and_the_skill_state_the_same_bound():
    server = _flat((REPO / "scripts" / "kg_engine" / "server.py").read_text(encoding="utf-8"))
    assert (f"any other text longer than {LIMIT} characters is refused with `problems`, and nothing is "
            "appended") in server
    tools = _flat((REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8"))
    assert (f"Any other text longer than {LIMIT} characters is refused, `ok: false` with `problems`, `limit` and "
            "`length`, and nothing is appended (0.29.4).") in tools
