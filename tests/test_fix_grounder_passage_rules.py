"""0.29.5: two rules for the passage a grounder reads, from phase 3 of the field test (2026-11-22).

- **A relation the next sentence completes.** An extractor's span can stop short: it states one end, often a
  finding, and the sentence next to it states the rest («… In summary, …»). In phase 3 one grounder grounded such
  an edge on the two sentences, cited as `support_span`, and another rejected the same pattern because the
  relation lay outside the span. The user chose the first («Anclar el tramo», 2026-11-29). The engine already took
  such a run (0.22.0): the tests below pin that it still does, under the section title the grounder reads.
- **What an outside text shows, and what it reports.** Five grounded claims of phase 3 rested on related-work
  passages of two reviewed papers that only reported the works they cite, one of them a preprint. Through 0.29.4
  only a second grounder confirming a held verdict was told that such a sentence is no support. The user chose
  that it never is («Nunca», 2026-11-29): the claim is recorded, `reported: <work>`, never rejected, and
  `/burgess:kg-sources find` shows that note to its scouts. `kg_record_unsupported` refused such a record through
  0.29.4 (an edge whose span is usable got a verdict, nothing else), so the engine now takes it for an edge whose
  span lies in a registered outside text, and never for one whose span lies in the notes.

The examples in the contracts are made up, from no graph a run judged: a pending field claim used as an example
primed a grounder's verdict once (0.18.1).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from kg_engine.model import EpistemicState, edge_id
from kg_engine.server import KGEngine
from kg_engine.sources import plan_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _read(rel: str) -> str:
    return _flat((REPO / rel).read_text(encoding="utf-8"))


GROUNDER = _read("agents/grounder.md")
ADVERSARY = _read("agents/adversarial-grounder.md")
SCOUT = _read("agents/scout.md")
GROUND_CMD = _read("commands/kg-ground.md")
SOURCES_CMD = _read("commands/kg-sources.md")
TOOLS = _read("skills/burgess/references/tools.md")
CONTRACT = _read("skills/burgess/references/contract.md")
ARCH = _read("docs/ARCHITECTURE.md")


def _edge(eng: KGEngine, eid: str):
    return next(e for e in eng.canon.all_edges() if e.id == eid)


def _queued(plan: dict) -> "list[str]":
    return [item["id"] for batch in plan["batches"] for item in batch]


def _project(tmp_path: Path, notes_text: str) -> KGEngine:
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes.md"
    notes.write_text(notes_text, encoding="utf-8")
    return KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)


def _read_section(eng: KGEngine, name: str, text: str, title: str) -> None:
    """Read a section as a /kg-build extractor does (kg_section)."""
    index = next(s.index for s in plan_sections(text)[1] if s.title == title)
    assert eng.kg_section(name, index)["ok"]


# ------------------------------------------------------------------------- a relation the next sentence completes

FINDING = "Riders who trained in the heat began to sweat earlier in the race"
SUMMARY = "In summary, heat training teaches the body to cool itself sooner"
RUN = f"{FINDING}. {SUMMARY}"
NOTES = f"## Training\n\n{RUN}.\n\n## Other\n\nCold water slows the heart of a resting swimmer.\n"
HEAD, TAIL = "earlier-sweating-after-heat-training", "heat-training-speeds-cooling"
CUT = edge_id(HEAD, "grounds", TAIL)


@pytest.fixture
def cut(tmp_path):
    """Notes whose one claim was written with a span cut short: the finding, without its «In summary»."""
    eng = _project(tmp_path, NOTES)
    _read_section(eng, "notes.md", NOTES, "Training")
    out = eng.kg_write({"nodes": [{"id": HEAD, "label": "earlier sweating after heat training", "node_type": "claim",
                                   "body": "Riders who trained in the heat sweat earlier in a race."},
                                  {"id": TAIL, "label": "heat training speeds cooling", "node_type": "claim",
                                   "body": "Heat training teaches the body to cool itself sooner."}],
                        "edges": [{"source": HEAD, "target": TAIL, "relation": "grounds", "span": FINDING,
                                   "source_file": "notes.md"}]})
    assert out["dispositions"]["ACCEPTED"] == 3, out
    return eng


def test_the_excerpt_of_a_cut_span_holds_the_sentence_that_completes_it_under_its_title(cut):
    item = cut.kg_ground_item(CUT, "edge")
    assert item["ok"] and item["span_in_source"] is True
    ctx = item["context"]
    assert ctx["title"] == "Training" and FINDING in ctx["excerpt"] and SUMMARY in ctx["excerpt"]


def test_a_cut_span_grounds_on_the_run_with_its_next_sentence_and_keeps_its_own_span(cut):
    out = cut.kg_ground(CUT, "grounded", note="the next sentence completes it: «In summary, heat training…»",
                        support_span=RUN)
    assert out["ok"] and out["from"] == "unverified", out
    edge = _edge(cut, CUT)
    assert edge.epistemic_state == EpistemicState.GROUNDED and edge.span == FINDING
    assert f'support: {{"span": "{RUN}"' in edge.notes      # the run is recorded beside the span (0.22.0)


def test_the_grounder_judges_the_passage_not_where_the_span_was_cut():
    assert "**A relation the next sentence completes (0.29.5).**" in GROUNDER
    assert ("When the span and the sentence right before or after it, read together, state THIS relation, in this "
            "direction, between what the two nodes name, ground the edge with that run as `support_span`, copied "
            "verbatim from `context` from the first of the two sentences through the second, placeholders "
            "included.") in GROUNDER
    assert ("When the sentence next to the span states another claim, such as what the authors conclude should be "
            "done («In summary, coaches should plan heat blocks before summer races»), it completes nothing, and "
            "the span is judged alone.") in GROUNDER
    assert ("Only the sentence next to the span, in its paragraph, completes it. Joining passages further apart "
            "builds a claim the source does not make in one place.") in GROUNDER
    # step 1b sends the grounder there before it rejects a span that names one end only
    assert ("A span that states one end, while the sentence right next to it states the rest, is judged on the two "
            "together (**A relation the next sentence completes**).") in GROUNDER


def test_kg_ground_briefs_its_grounders_on_the_completed_relation():
    assert ("When the span states one end and the sentence right next to it in the excerpt states the rest, the two "
            "together do: ground it with that run, copied verbatim, as support_span, unless that sentence states "
            "another claim.") in GROUND_CMD
    assert "Name too every edge grounded on its span together with the sentence next to it, with that sentence." \
        in GROUND_CMD


# ------------------------------------------------------------------------- what an outside text reports

REPORT = "Lee et al. (2021) found that jurors who take notes recall more of the evidence"
OWN = "In our juries, members who took notes recalled more of the evidence a week after the trial"
PAGE = ("<html><head><title>Juries and notes</title></head><body><main>"
        "<h2>Results</h2><p>" + OWN + ".</p>"
        "<h2>Related Work</h2><p>" + REPORT + ".</p>"
        "</main></body></html>")
NOTE_TAKING, RECALL = "note-taking", "evidence-recall"
REPORTED = edge_id(NOTE_TAKING, "increases", RECALL)
WORK = "Lee et al. (2021)"


@pytest.fixture
def report(tmp_path):
    """A reviewed paper registered and built, as in phase 3: its claim about note-taking is written from the
    related-work passage that reports another work's finding."""
    eng = _project(tmp_path, "## Notes\n\nA quiet room helps a jury think.\n")
    page = tmp_path / "juries.html"
    page.write_bytes(PAGE.encode("utf-8"))
    added = eng.kg_source_add(path=str(page), level=1, role="primary", build=True)
    assert added["ok"], added
    name = added["name"]
    text = (eng.project_dir / "evidence" / name).read_text(encoding="utf-8")
    _read_section(eng, name, text, "Related Work")
    out = eng.kg_write({"nodes": [{"id": NOTE_TAKING, "label": "note-taking", "node_type": "primitive",
                                   "body": "Jurors taking notes during a trial."},
                                  {"id": RECALL, "label": "evidence recall", "node_type": "primitive",
                                   "body": "How much of the evidence a juror recalls."}],
                        "edges": [{"source": NOTE_TAKING, "target": RECALL, "relation": "increases",
                                   "span": REPORT, "source_file": name}]})
    assert out["dispositions"]["ACCEPTED"] == 3, out
    return eng, name


def test_reported_work_reads_the_mark_case_blind_and_needs_a_work():
    from kg_engine.groundplan import REPORTED_MARK, reported_work   # new in 0.29.5: imported here, so on an
                                                                    # older engine only this test fails
    assert REPORTED_MARK == "reported:"
    assert reported_work("reported: Lee et al. (2021)") == "Lee et al. (2021)"
    assert reported_work("  Reported:   Lee  et al. ") == "Lee et al."
    assert reported_work("reported:") == "" and reported_work("no passage states it") == ""


def test_a_report_comes_labeled_external_under_its_section_title_with_no_other_passage(report):
    eng, name = report
    item = eng.kg_ground_item(REPORTED, "edge")
    ctx = item["context"]
    assert ctx["title"] == "Related Work" and REPORT in ctx["excerpt"] and OWN not in ctx["excerpt"]
    assert ctx["source"]["class"] == "external" and ctx["source"]["usable"] is True
    assert item["support_context"] is None            # step e finds nothing else: the grounder records it


def test_a_report_is_recorded_for_its_work_waits_and_find_shows_the_scouts_the_work(report):
    eng, _ = report
    assert REPORTED in _queued(eng.kg_ground_plan())
    out = eng.kg_record_unsupported(REPORTED, "edge", note=f"reported: {WORK}")
    assert out["ok"] and out["reported"] == WORK, out
    plan = eng.kg_ground_plan()
    assert REPORTED not in _queued(plan) and plan["queue"]["unsupported_waiting"] == 1
    assert _edge(eng, REPORTED).epistemic_state == EpistemicState.UNVERIFIED     # no verdict, no rejection
    found = eng.kg_source_find()
    assert [(i["id"], i["looked_for"]) for i in found["items"]] == [(REPORTED, f"reported: {WORK}")]


def test_a_usable_edge_still_gets_a_verdict_unless_the_note_names_the_reported_work(report):
    eng, _ = report
    out = eng.kg_record_unsupported(REPORTED, "edge", note="no passage states it")
    assert not out["ok"] and "reported: <the cited work>" in out["error"]
    assert not eng.kg_record_unsupported(REPORTED, "edge", note="reported:")["ok"]        # names no work
    assert REPORTED in _queued(eng.kg_ground_plan())


def test_a_span_in_the_notes_is_never_recorded_as_a_report(cut):
    # The notes are the text the graph is built from: what they state is what the graph records.
    out = cut.kg_record_unsupported(CUT, "edge", note=f"reported: {WORK}")
    assert not out["ok"] and CUT in _queued(cut.kg_ground_plan())


def test_the_grounder_holds_that_a_report_supports_nothing_and_is_recorded_not_rejected():
    assert "**What an outside text shows, and what it reports (0.29.5).**" in GROUNDER
    assert ("A source accredits what it was in a position to know (`/burgess:kg-sources`): its own data, results, "
            "analysis and argument.") in GROUNDER
    assert ("Such a passage supports nothing, whatever the text's level and role: the finding is the cited work's, "
            "and so is its level. A reviewed paper that cites a preprint does not make the preprint reviewed.") \
        in GROUNDER
    assert ('`kg_record_unsupported(target_id=<id>, kind=<edge|node>, note="reported: <the cited work, as the '
            'passage names it>")`') in GROUNDER
    assert ("A rejection would say that no source states the claim, and the cited work does.") in GROUNDER
    assert ("An ordinary proposal keeps its own rule: with no other support it is `rejected` `no-support`, and the "
            "note names the work.") in GROUNDER
    assert ("Ask who asserts the relation the item claims: the text, in its own voice, or the cited work, "
            "reported.") in GROUNDER
    assert "**The section title is a hint, not the test.**" in GROUNDER
    assert ("**The notes are not concerned.** The user's notes (`own`) are the text the graph is built from") \
        in GROUNDER


def test_the_procedure_sends_a_report_to_step_e_and_never_rejects_it():
    assert ("**When the span is a report** (0.29.5: an outside text attributing the claim to another work, **What "
            "an outside text shows, and what it reports**), it cannot ground it either: go to e.") in GROUNDER
    assert "for a report, the note is `reported: <the cited work>`." in GROUNDER
    assert ("Never reject a claim because its only support is below the required level. Nor reject one because "
            "its only statement is a report.") in GROUNDER
    assert "**A source accredits what it was in a position to know** (0.29.5)." in GROUNDER


def test_one_rule_for_every_support_a_confirmation_included():
    # Through 0.29.4 the confirm paragraph alone said it, «by the same rules as any support», which said nothing.
    assert "not a sentence the source reports someone else saying" not in GROUNDER
    assert ("by the same rules as any support: not a finding an outside text reports from another work (**What an "
            "outside text shows, and what it reports**), not a hypothesis it then sets aside, not a weaker or "
            "neighbouring claim.") in GROUNDER
    assert ("A passage that only limits the idea, refutes a neighbouring claim, or reports what another work found "
            "(0.29.5), does not.") in GROUNDER


def test_a_report_refutes_nothing_either():
    assert ("A passage of a registered outside text that attributes its finding to another work («Lee et al. "
            "(2021) found…») is that work's, not the text's (0.29.5, **What an outside text shows, and what it "
            "reports** in `agents/grounder.md`): it refutes nothing, so never stamp `failed` on it") in ADVERSARY
    assert ("- a passage that reports what another work found (0.29.5): the finding is that work's, not the "
            "source's.") in ADVERSARY


def test_kg_ground_briefs_reports_and_reports_them_to_the_user():
    assert ('When it is the only passage that states an item, leave the item unverified and record it with '
            'kg_record_unsupported, the note "reported: <the cited work>", never rejected for that (an ordinary '
            'proposal, without the [diverge] mark, is rejected no-support instead, the note naming the work).') \
        in GROUND_CMD
    assert ("and since 0.29.5 one whose only statement is an outside text's report of another work.") in GROUND_CMD
    assert ("List apart every item a grounder recorded as a report (0.29.5), with the work its passage names") \
        in GROUND_CMD
    assert "Tell the user that `/burgess:kg-sources find` can look for those works" in GROUND_CMD


def test_the_scout_looks_for_the_reported_work_first():
    assert ("When it begins `reported:` (0.29.5), the only passage that stated the claim was an outside text "
            "reporting what another work found, and a report supports nothing: the work it names after the colon "
            "is the first candidate.") in SCOUT


def test_the_sources_command_and_the_references_say_it():
    assert ("A passage that reports what another work found («Lee et al. (2021) found…», as related work does) "
            "accredits only that the work says so (0.29.5)") in SOURCES_CMD
    assert "Since 0.29.5 a third: an unverified edge whose span lies in a registered outside text" in TOOLS
    assert "A passage of a registered copy that reports what another work found supports and refutes nothing" \
        in CONTRACT
    assert "Two rules on the passage itself live in the grounders' contract, since the engine cannot tell them" \
        in ARCH


def test_the_contract_examples_are_made_up():
    # A pending field claim used as an example primed a grounder's verdict once (0.18.1): these come from no graph
    # a run judged, and the demo every fresh install measures holds none of them.
    demo = (REPO / "examples" / "source.md").read_text(encoding="utf-8").lower()
    for word in ("heat", "sweat", "riders", "coaches", "lee et al", "jurors", "recall", "winter"):
        assert word not in demo, word
