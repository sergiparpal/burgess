"""0.38.27: a claim recorded as another work's finding rests on the work it was grounded on, not on the report.

Review of the phase-3 project on 2026-12-30 (0.38.26). A claim whose only sentence reports what another work found
waits for that work (`reported: <work>`, 0.29.5), and once the work is registered it is grounded on the work's own
passage. The edge keeps the span it was extracted from, and `_edge_support` still counted that span, and the passage of
a grounding withdrawn before, among its supports. So `kg_source_list` said the claim rested on the text that reports
the finding, and with the work marked retracted it named no claim as left without usable support. 4 of that project's
10 grounded claims with a cited passage were such.

The texts here are made up, from no graph a run judged (a pending field claim used as an example primed a grounder's
verdict once, 0.18.1).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from kg_engine import evidence as ev
from kg_engine.canon import UNSUPPORTED_PINS
from kg_engine.groundplan import item_signature, notes_since, unsupported_record, unsupported_records
from kg_engine.model import Confidence, Edge, EpistemicState, Provenance, edge_id
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"

SPAN = "reducing false starts by a third"
RUN = "Ortiz et al. (2023) proposed a signal lamp for the exchange zone, reducing false starts by a third."
REVIEW = f"## Aids for the exchange\n\n{RUN}\n\n## Weather\n\nCold wind slows the sprinters of every team.\n"
FOUND = "The signal lamp removed one false start in three over a season of relay races."
STUDY = f"## Results\n\n{FOUND}\n\n## Venue\n\nThe stadium was renovated twice.\n"
AGAIN = "In our trials the signal lamp cut false starts from nine to six."
REPLICA = f"## Trials\n\n{AGAIN}\n\n## Funding\n\nThe club paid for the lamps.\n"
AGAINST = "With a control group, the signal lamp changed nothing: teams made as many false starts with it as without."
REFUTATION = f"## Outcome\n\n{AGAINST}\n"
EID = edge_id("signal-lamp", "defends-against", "false-starts")
REASON = "reported: Ortiz et al. (2023). The review only says what their lamp achieved."


@pytest.fixture
def eng(tmp_path):
    """A project whose one claim quotes a registered review's report of another work. Nothing recorded yet."""
    project = tmp_path / "proj"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes.md"
    notes.write_text("## Notes\n\nHeat flows from hot to cold.\n", encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    e.tmp = tmp_path
    e.review = _add(e, "review.md", REVIEW, build=True)
    out = e.kg_write({"nodes": [{"id": "signal-lamp", "label": "signal lamp", "node_type": "operation",
                                 "body": "A lamp in the exchange zone."},
                                {"id": "false-starts", "label": "false starts", "node_type": "failure",
                                 "body": "A runner leaves before the baton arrives."}],
                      "edges": [{"source": "signal-lamp", "target": "false-starts", "relation": "defends_against",
                                 "span": SPAN, "source_file": e.review}]})
    assert out["dispositions"]["ACCEPTED"] == 3, out
    return e


def _add(e, name: str, text: str, level: int = 1, **kw) -> str:
    f = e.tmp / name
    f.write_bytes(text.encode("utf-8"))
    out = e.kg_source_add(path=str(f), level=level, role="primary", **kw)
    assert out["ok"], out
    return out["name"]


def _record(e, note: str = REASON) -> None:
    out = e.kg_record_unsupported(EID, "edge", note)
    assert out["ok"], out


def _ground(e, span: str = "", note: str = "the passage states it") -> dict:
    out = e.kg_ground(EID, "grounded", support_span=span, note=note)
    assert out["ok"] and not out.get("held"), out
    return out


def _withdraw(e, note: str) -> None:
    """Judge the grounded claim again, and withdraw its grounding with two grounders."""
    assert e.kg_rejudge([EID])["ok"]
    assert e.kg_ground(EID, "unverified", note=note)["held"]
    out = e.kg_ground(EID, "unverified", note=note)
    assert out["ok"] and out["withdrawn"] and out["recorded_unsupported"], out


def _retract(e, name: str) -> None:
    assert e.kg_source_set(name, marks="retracted")["ok"]


def _edge(e):
    return next(x for n in e._canon_baseline().values() for x in n.edges if x.id == EID)


def _rests_on(e) -> str:
    """The file every reader of a claim's support gives: the grounder's view and the report agree."""
    seen = e.kg_ground_item(EID)["support_source"]["file"]
    if _edge(e).epistemic_state == EpistemicState.GROUNDED:
        items = [i for i in e.kg_source_list()["support"]["external_items"] if i["kind"] == "edge"]
        assert [(i["id"], i["source"]) for i in items] == [(EID, seen)]
    return seen


def _unusable(e) -> "list[tuple[str, str]]":
    s = e.kg_source_list()["support"]
    assert s["on_unusable_total"] == len(s["on_unusable"])
    return [(i["source"], i["unusable"]) for i in s["on_unusable"] if i["kind"] == "edge"]


# ------------------------------------------------------------------------------------- what such a claim rests on

def test_it_rests_on_the_work_not_on_the_text_that_reports_it(eng):
    _record(eng)
    study = _add(eng, "study.md", STUDY)
    _ground(eng, FOUND)
    assert _rests_on(eng) == study
    e = _edge(eng)
    assert (e.span, e.source_file) == (SPAN, eng.review)            # the extraction is kept, and shown as such
    assert eng.kg_ground_item(EID)["span_source"]["file"] == eng.review


def test_marking_the_work_retracted_names_the_claim(eng):
    _record(eng)
    study = _add(eng, "study.md", STUDY)
    _ground(eng, FOUND)
    assert _unusable(eng) == []
    _retract(eng, study)
    assert _unusable(eng) == [(study, "retracted")]
    assert _edge(eng).epistemic_state == EpistemicState.GROUNDED    # a verdict never changes by itself


def test_marking_the_reporting_text_retracted_does_not(eng):
    _record(eng)
    study = _add(eng, "study.md", STUDY)
    _ground(eng, FOUND)
    _retract(eng, eng.review)
    assert _unusable(eng) == [] and _rests_on(eng) == study


def test_the_passage_of_a_withdrawn_grounding_does_not_count_either(eng):
    """Grounded first on the review's whole sentence, withdrawn as a report, then grounded on the work."""
    _ground(eng, RUN)
    _withdraw(eng, REASON)
    study = _add(eng, "study.md", STUDY)
    _ground(eng, FOUND)
    assert [name for _s, name in ev.supports_of(_edge(eng).notes)] == [eng.review, study]    # both stay as history
    assert _rests_on(eng) == study
    _retract(eng, study)
    assert _unusable(eng) == [(study, "retracted")]


def test_every_passage_cited_since_the_record_counts(eng):
    _record(eng)
    study, replica = _add(eng, "study.md", STUDY), _add(eng, "replica.md", REPLICA, level=2)
    _ground(eng, FOUND)
    _ground(eng, AGAIN, note="a second work states it too")
    assert _rests_on(eng) == study
    _retract(eng, study)
    assert _unusable(eng) == [] and _rests_on(eng) == replica


def test_a_later_record_for_another_reason_does_not_bring_the_report_back(eng):
    """The work is retracted, the claim withdrawn for that, and grounded on a second work: it rests on the second."""
    _record(eng)
    study = _add(eng, "study.md", STUDY)
    _ground(eng, FOUND)
    _retract(eng, study)
    _withdraw(eng, "no usable support: the study it rested on was retracted")
    replica = _add(eng, "replica.md", REPLICA)
    _ground(eng, AGAIN)
    assert _rests_on(eng) == replica
    _retract(eng, replica)
    assert _unusable(eng) == [(study, "retracted")]                 # neither is usable: the first one cited


def test_grounded_since_on_its_own_sentence_it_rests_on_that(eng):
    """A grounder who grounds the claim with no other passage read its sentence as the text's own finding after all."""
    other = _add(eng, "copy.md", REVIEW.replace("Aids for", "Lamps in").replace("proposed a", "built a"))
    _ground(eng, RUN.replace("proposed a", "built a"))
    _withdraw(eng, REASON)
    _retract(eng, other)
    _ground(eng, note="the review measured it itself")
    assert _rests_on(eng) == eng.review
    _retract(eng, eng.review)
    assert _unusable(eng) == [(eng.review, "retracted")]


# ------------------------------------------------------------------------------------------ who reads the support

def test_a_verdict_on_a_retracted_work_is_not_confirmed(eng):
    """Its grounder is given the usable sections, and cannot ground it again on nothing but the retracted work."""
    _record(eng)
    study = _add(eng, "study.md", STUDY)
    _ground(eng, FOUND)
    _retract(eng, study)
    item = eng.kg_ground_item(EID)
    assert item["support_source"]["usable"] is False and item["support_context"] is not None
    out = eng.kg_ground(EID, "grounded", note="still stated")
    assert not out["ok"] and (out["error"], out["source"], out["unusable"]) == ("support-not-usable", study, "retracted")


def test_the_level_that_guards_it_against_a_refutation_is_the_works(eng):
    """A lower level never fails a higher one (0.22.0). The claim has the level of the work it rests on, 3, and not
    that of the review that reports it, 1, so a level-2 study may refute it."""
    _record(eng)
    study = _add(eng, "study.md", STUDY, level=3)
    trial = _add(eng, "trial.md", REFUTATION, level=2, build=True)
    _ground(eng, FOUND)
    out = eng.kg_write({"nodes": [{"id": "control-group-trial", "label": "control group trial", "node_type": "claim",
                                   "body": "A trial of the lamp with a control group."}],
                        "edges": [{"source": "signal-lamp", "target": "control-group-trial", "relation": "attacked_by",
                                   "span": AGAINST, "source_file": trial}]})
    assert out["dispositions"]["ACCEPTED"] == 2, out
    counter = edge_id("signal-lamp", "attacked_by", "control-group-trial")
    assert _rests_on(eng) == study
    out = eng.kg_ground(EID, "failed", note="the trial finds no effect", refuted_by=counter)
    assert out["ok"] and _edge(eng).epistemic_state == EpistemicState.FAILED, out


# ------------------------------------------------------------------------------------------------ what does not change

def test_a_claim_never_recorded_as_a_report_keeps_both_supports(eng):
    study = _add(eng, "study.md", STUDY)
    _ground(eng, FOUND)
    assert _rests_on(eng) == eng.review
    _retract(eng, study)
    assert _unusable(eng) == []                                     # its own sentence still supports it
    _retract(eng, eng.review)
    assert len(_unusable(eng)) == 1


def test_a_claim_that_waits_still_reads_its_own_sentence(eng):
    _record(eng)
    assert _rests_on(eng) == eng.review


@pytest.mark.parametrize("lose", ["ledger", "notes"])
def test_without_its_record_a_claim_is_read_as_before(eng, lose):
    """The ledger is local state, and a hand edit of the notes breaks the record's signature. Then nothing says that
    the claim's sentence is a report, and it counts, as it did through 0.38.26."""
    _ground(eng, RUN)
    _withdraw(eng, REASON)
    _add(eng, "study.md", STUDY)
    _ground(eng, FOUND)
    if lose == "ledger":
        (eng.canon.root / UNSUPPORTED_PINS).unlink()
    else:
        node = next(n for n in eng._canon_baseline().values() if any(x.id == EID for x in n.edges))
        edge = next(x for x in node.edges if x.id == EID)
        edge.notes = "a line of mine | " + edge.notes
        eng.canon.write_one(node)
    assert _rests_on(eng) == eng.review


# --------------------------------------------------------------------------------------------- the notes since a record

def _claim(notes: str, span: str = SPAN) -> Edge:
    return Edge(source="signal-lamp", target="false-starts", relation="defends_against",
                provenance=Provenance.SPAN_PRESENT, confidence=Confidence.EXTRACTED, span=span,
                source_file="review.md", notes=notes)


def _rec(edge: Edge, note: str = REASON, at: str = "2026-01-01T00:00:00+00:00") -> dict:
    line = unsupported_record("edge", EID, at, "s", item_signature("edge", edge), note)
    return unsupported_records([line])[("edge", EID)]


@pytest.mark.parametrize("before, added", [
    ("", ""), ("", "note"), ("first", ""), ("first", " | second"), ("first | second", " | third | fourth"),
    (ev.support_segment("a | b | c", "table.md"), " | " + ev.support_segment("d | e", "table.md")),
])
def test_the_notes_since_a_record_are_the_ones_after_those_it_judged(before, added):
    assert notes_since(_rec(_claim(before)), _claim(before + added)) == added


def test_a_record_of_another_claim_or_none_gives_nothing():
    rec = _rec(_claim("first"))
    assert notes_since(None, _claim("first")) is None and notes_since({"item_sig": ""}, _claim("first")) is None
    assert notes_since(rec, _claim("first | second", span="another sentence")) is None     # its span moved since
    assert notes_since(rec, _claim("edited | second")) is None                             # its notes were edited


def test_only_the_records_of_a_report_are_read_when_asked():
    lines = [unsupported_record("edge", EID, "2026-01-01T00:00:00+00:00", "s", "one", REASON),
             unsupported_record("edge", EID, "2026-01-02T00:00:00+00:00", "s", "two", "no usable support"),
             unsupported_record("edge", "e_other", "2026-01-02T00:00:00+00:00", "s", "three", "reported:"), "{torn"]
    assert unsupported_records(lines)[("edge", EID)]["item_sig"] == "two"
    assert {k: r["item_sig"] for k, r in unsupported_records(lines, reported=True).items()} == {("edge", EID): "one"}


# --------------------------------------------------------------------------------------------------------- the texts

def _read(rel: str) -> str:
    return " ".join((REPO / rel).read_text(encoding="utf-8").split())


def test_the_references_say_what_such_a_claim_rests_on():
    tools = _read("skills/burgess/references/tools.md")
    assert "a claim recorded `reported: <work>` rests on the passages cited since that record alone (0.38.27)" in tools
    assert "rests on the passages cited since that record alone (0.38.27" in _read("docs/ARCHITECTURE.md")
