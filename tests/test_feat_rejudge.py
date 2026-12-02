"""0.31.0: a grounded claim is judged again on request, under the grounders' rules as they read now.

A verdict is given under the contract of its day, and the rules keep changing. Through 0.30.0 nothing judged a
grounded claim again unless its passage left its file (0.27.0): `--reexamine` brought back nodes only, and for a
claim that today's rules leave waiting for a source the only verdict on offer was `rejected`, permanent negative
memory for a claim no source contradicts. In the reviewed-papers project of the field test, seven groundings were
known to rest on rules since replaced, and one node carried opposite verdicts for the same relation.

Now:
- `kg_rejudge` records a request for each claim named (or grounded before a date, sampled), and the plan queues it
  marked `rejudge` until a verdict answers it;
- its grounder sees it without the reasons of its earlier verdict, and may not search with `terms`;
- `grounded` re-confirms it (its state and time stay); `rejected`, and the withdrawal of its grounding
  (`unverified`, only when today's rules leave it waiting for a source), are held for a second grounder;
- the second grounder's same verdict applies it, `grounded` declines it, and a rejection and a withdrawal together
  apply the withdrawal;
- a withdrawn claim is unverified again, audited, and recorded unsupported, so it waits for a source.

The examples are made up, from no graph a run judged (0.18.1).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from kg_engine.canon import GROUND_AUDIT, GROUND_REQUESTS
from kg_engine.model import EpistemicState, edge_id
from kg_engine.reconciler import Reconciler
from kg_engine.server import KGEngine
from kg_engine.sources import plan_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _read(rel: str) -> str:
    return _flat((REPO / rel).read_text(encoding="utf-8"))


GROUNDER = _read("agents/grounder.md")
GROUND_CMD = _read("commands/kg-ground.md")
GROUND_CMD_RAW = (REPO / "commands" / "kg-ground.md").read_text(encoding="utf-8")
TOOLS = _read("skills/burgess/references/tools.md")

# ------------------------------------------------------------------------------------------------ the notes rig

NOTES = ("## Argumento\n\nEl arnés registra cada llamada del agente para poder repetirla.\n\n"
         "El oráculo decide si una salida es correcta.\n\n"
         "## Otra\n\nLa entropía fija la flecha del tiempo.\n")
CLAIM_SPAN = "El arnés registra cada llamada del agente para poder repetirla"
ORACLE_SPAN = "El oráculo decide si una salida es correcta"
NODES = [{"id": "arnes", "label": "arnés", "node_type": "primitive", "body": "El entorno que ejecuta al agente."},
         {"id": "repeticion", "label": "repetición de llamadas", "node_type": "claim",
          "body": "Una llamada del agente se puede repetir."},
         {"id": "oraculo", "label": "oráculo", "node_type": "primitive", "body": "Lo que decide."},
         {"id": "salida-correcta", "label": "salida correcta", "node_type": "claim", "body": "Una salida válida."},
         {"id": "entropia", "label": "entropía", "node_type": "primitive", "body": "La entropía."},
         {"id": "flecha-del-tiempo", "label": "flecha del tiempo", "node_type": "claim",
          "body": "El tiempo tiene una dirección."}]
CLAIM = edge_id("arnes", "grounds", "repeticion")
ORACLE = edge_id("oraculo", "grounds", "salida-correcta")
ARROW = edge_id("entropia", "grounds", "flecha-del-tiempo")
LEAD = "arnes enables repeticion"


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


@pytest.fixture
def rig(tmp_path):
    """Two claims of the notes, grounded, and a third one still unverified."""
    eng = _project(tmp_path, NOTES)
    _read_section(eng, "notes.md", NOTES, "Argumento")
    _read_section(eng, "notes.md", NOTES, "Otra")
    out = eng.kg_write({"nodes": NODES, "edges": [
        {"source": "arnes", "target": "repeticion", "relation": "grounds", "span": CLAIM_SPAN,
         "source_file": "notes.md"},
        {"source": "oraculo", "target": "salida-correcta", "relation": "grounds", "span": ORACLE_SPAN,
         "source_file": "notes.md"},
        {"source": "entropia", "target": "flecha-del-tiempo", "relation": "grounds",
         "span": "La entropía fija la flecha del tiempo", "source_file": "notes.md"}]})
    assert out["dispositions"]["ACCEPTED"] == 9, out
    for eid in (CLAIM, ORACLE):
        assert eng.kg_ground(eid, "grounded", note="the first grounder's reasons")["ok"]
    return eng


def _edge(eng: KGEngine, eid: str):
    return next(e for e in eng.canon.all_edges() if e.id == eid)


def _rows(plan: dict) -> "list[dict]":
    return [item for batch in plan["batches"] for item in batch]


def _ledger(eng: KGEngine) -> "list[dict]":
    path = eng.canon.root / GROUND_REQUESTS
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.exists() else []


# ------------------------------------------------------------------------------------------------ the request


def test_a_named_claim_is_queued_marked_rejudge_until_a_verdict_answers_it(rig):
    out = rig.kg_rejudge([CLAIM])
    assert out["ok"] and out["requested"] == [CLAIM] and out["already_open"] == [] and out["skipped"] == []
    plan = rig.kg_ground_plan()
    assert {"id": CLAIM, "kind": "edge", "rejudge": True} in _rows(plan)
    assert ORACLE not in [r["id"] for r in _rows(plan)]                 # a grounding no one asked about stays
    assert plan["queue"]["rejudge"] == 1
    rec = [r for r in _ledger(rig) if r.get("type") == "rejudge"]
    assert len(rec) == 1 and rec[0]["item"] == CLAIM and rec[0]["basis"] == "named"
    assert rec[0]["verdict_at"] == _edge(rig, CLAIM).verdict_at
    assert rig.kg_rejudge(f"{CLAIM}, {CLAIM}")["already_open"] == [CLAIM]     # a string, split; asked once


def test_what_is_not_judged_again(rig, tmp_path):
    assert rig.kg_ground(ORACLE, "rejected", note="vague")["ok"]                # a person grounds it again:
    assert rig.kg_ground(ORACLE, "grounded", by="human", note="the user read it")["ok"]
    assert _edge(rig, ORACLE).verdict_by == "human"
    out = rig.kg_rejudge([ARROW, "e_none__grounds__nothing", ORACLE])
    assert out["requested"] == []
    # an unverified claim has no verdict to judge again: `no-verdict` since 0.32.0, which judges a rejected claim too
    # and so no longer calls every other state `not-grounded`
    assert {(s["id"], s["reason"]) for s in out["skipped"]} == {
        (ARROW, "no-verdict"), ("e_none__grounds__nothing", "not-found"), (ORACLE, "human-verdict")}


def test_a_claim_whose_passage_left_its_file_is_judged_as_such(rig, tmp_path):
    notes = tmp_path / "notes.md"
    notes.write_text(NOTES.replace(CLAIM_SPAN, "El arnés guarda las llamadas"), encoding="utf-8")
    assert rig.kg_rejudge([CLAIM])["skipped"] == [{"id": CLAIM, "reason": "span-gone", "state": "grounded"}]


def test_a_request_made_before_the_passage_left_gives_way_to_span_gone(rig, tmp_path):
    assert rig.kg_rejudge([CLAIM])["requested"] == [CLAIM]
    notes = tmp_path / "notes.md"
    notes.write_text(NOTES.replace(CLAIM_SPAN, "El arnés guarda las llamadas"), encoding="utf-8")
    rows = _rows(rig.kg_ground_plan())
    assert {"id": CLAIM, "kind": "edge", "span_gone": True} in rows
    assert not any(r.get("rejudge") for r in rows)


def test_names_or_a_date_and_a_count(rig):
    assert rig.kg_rejudge([CLAIM], before="2026-01-01")["error"] == "name the claims or give `before`, not both"
    assert rig.kg_rejudge()["error"] == "nothing to judge again"
    assert rig.kg_rejudge(before="last week")["error"] == "before-not-a-date"
    assert rig.kg_rejudge(before="2999-01-01", limit="some")["error"] == "limit-not-a-count"
    assert rig.kg_rejudge(before="2999-01-01", limit=-1)["error"] == "limit-not-a-count"


def test_before_a_date_takes_every_claim_grounded_before_it(rig):
    out = rig.kg_rejudge(before="2000-01-01")
    assert out["ok"] and out["requested"] == [] and out["candidates"] == 0 and out["sampled"] is False
    out = rig.kg_rejudge(before="2999-01-01")
    assert sorted(out["requested"]) == sorted([CLAIM, ORACLE]) and out["candidates"] == 2
    assert out["sampled"] is False and out["not_eligible"] == {}
    assert {r["basis"] for r in _ledger(rig) if r.get("type") == "rejudge"} == {"before 2999-01-01"}


def test_more_than_the_limit_are_sampled_the_same_way_each_time(rig):
    out = rig.kg_rejudge(before="2999-01-01", limit=1)
    assert out["sampled"] is True and out["candidates"] == 2 and len(out["requested"]) == 1
    first = min((CLAIM, ORACLE), key=lambda i: hashlib.sha256(f"2999-01-01\n{i}".encode("utf-8")).hexdigest())
    assert out["requested"] == [first]
    again = rig.kg_rejudge(before="2999-01-01", limit="all")
    assert again["already_open"] == [first] and again["requested"] == [i for i in (CLAIM, ORACLE) if i != first]


def test_a_date_counts_what_does_not_qualify(rig):
    assert rig.kg_ground(ORACLE, "rejected", note="vague")["ok"]                # a person grounds it again:
    assert rig.kg_ground(ORACLE, "grounded", by="human", note="the user read it")["ok"]
    assert _edge(rig, ORACLE).verdict_by == "human"
    out = rig.kg_rejudge(before="2999-01-01")
    assert out["requested"] == [CLAIM] and out["not_eligible"] == {"human-verdict": 1}


# ------------------------------------------------------------------------------------------------ the item


def test_its_grounder_judges_it_without_its_earlier_reasons_and_without_terms(rig):
    rig.kg_rejudge([CLAIM])
    item = rig.kg_ground_item(CLAIM, "edge")
    assert item["edge"]["notes"] is None and item["edge"]["epistemic_state"] == "grounded"
    view = item["rejudge"]
    assert view["notes_hidden"] is True and view["grounded_at"] == _edge(rig, CLAIM).verdict_at
    assert "withdraw its grounding with verdict unverified" in view["rule"]
    assert CLAIM_SPAN in item["context"]["excerpt"]
    assert rig.kg_ground_item(CLAIM, "edge", terms="arnés llamadas")["error"] == "terms-not-allowed"
    other = rig.kg_ground_item(ORACLE, "edge")
    assert other["rejudge"] is None and "the first grounder's reasons" in other["edge"]["notes"]


# ------------------------------------------------------------------------------------------------ the verdicts


def test_grounding_it_again_keeps_its_state_and_time(rig):
    at = _edge(rig, CLAIM).verdict_at
    rig.kg_rejudge([CLAIM])
    out = rig.kg_ground(CLAIM, "grounded", note="its span states it")
    assert out["ok"] and out["from"] == out["to"] == "grounded" and out["rejudge"] == "grounded-again"
    edge = _edge(rig, CLAIM)
    assert edge.verdict_at == at and edge.epistemic_state == EpistemicState.GROUNDED
    assert edge.notes.endswith("its span states it | judged again on request (0.31.0): grounded again")
    plan = rig.kg_ground_plan()
    assert plan["queue"]["rejudge"] == 0 and [r["id"] for r in _rows(plan)] == [ARROW]   # the unverified one only
    assert rig.kg_ground_item(CLAIM, "edge")["rejudge"] is None             # answered: its notes show again


def test_a_rejection_is_held_then_confirmed_by_a_second_grounder(rig):
    rig.kg_rejudge([CLAIM])
    held = rig.kg_ground(CLAIM, "rejected", note="wrong-relation: a means, not evidence", lead=LEAD)
    assert held["ok"] and held["held"] and held["needs_confirmation"] and held["verdict"] == "rejected"
    assert _edge(rig, CLAIM).epistemic_state == EpistemicState.GROUNDED   # nothing changed but the hold
    plan = rig.kg_ground_plan()
    assert {"id": CLAIM, "kind": "edge", "confirm": True} in _rows(plan)
    assert plan["queue"]["rejudge"] == 0 and plan["queue"]["confirm"] == 1
    item = rig.kg_ground_item(CLAIM, "edge")
    confirm = item["confirm"]
    assert confirm["rejudge"] is True and confirm["verdict"] == "rejected" and confirm["span"] == CLAIM_SPAN
    assert "means" not in json.dumps(confirm)                             # the first grounder's reason stays out
    assert item["edge"]["notes"] is None and item["rejudge"] is None
    done = rig.kg_ground(CLAIM, "rejected", note="wrong-relation: it states what the log makes possible")
    assert done["ok"] and done["to"] == "rejected" and done["confirmed"] is True and done["rejudge"] == "rejected"
    assert done["lead"] == LEAD                                           # the held lead stands
    notes = _edge(rig, CLAIM).notes
    assert "judged again on request (0.31.0): rejected, confirmed by a second grounder" in notes
    assert notes.endswith(f"lead: {LEAD}")
    plan = rig.kg_ground_plan()
    assert plan["queue"]["confirm"] == 0 and plan["queue"]["leads_pending"] == 1


def test_grounding_it_again_declines_a_held_rejection(rig):
    at = _edge(rig, CLAIM).verdict_at
    rig.kg_rejudge([CLAIM])
    assert rig.kg_ground(CLAIM, "rejected", note="vague", lead="")["held"]
    out = rig.kg_ground(CLAIM, "grounded", note="its span states it")
    assert out["ok"] and out["to"] == "grounded" and out["rejudge"] == "declined"
    edge = _edge(rig, CLAIM)
    assert edge.verdict_at == at
    assert "grounded again by a second grounder, who declined the held rejection" in edge.notes
    plan = rig.kg_ground_plan()
    assert plan["queue"]["confirm"] == 0 and plan["queue"]["rejudge"] == 0


def test_a_withdrawal_needs_a_request_a_note_and_a_reason_to_wait(rig):
    assert rig.kg_ground(CLAIM, "unverified", note="reported: Ruiz (2020)")["error"] == "withdraw-not-allowed"
    assert rig.kg_ground(ARROW, "unverified", note="reported: Ruiz (2020)")["error"] == "withdraw-not-allowed"
    assert rig.kg_ground("e_none__grounds__nothing", "unverified", note="x")["error"] == "edge not found"
    rig.kg_rejudge([CLAIM])
    assert rig.kg_ground(CLAIM, "unverified", note="")["error"] == "withdraw-needs-note"
    # a span in the notes is never a report, and a usable one has its verdict: it does not wait
    assert rig.kg_ground(CLAIM, "unverified", note="reported: Ruiz (2020)")["error"] == "withdraw-not-waiting"
    assert rig.kg_ground(CLAIM, "unverified", note="no passage states it")["error"] == "withdraw-not-waiting"
    assert _edge(rig, CLAIM).epistemic_state == EpistemicState.GROUNDED


# ------------------------------------------------------------------------------------------------ the report rig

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
    """A reviewed paper registered and built: its claim about note-taking was written from the related-work passage
    that reports another work's finding, and grounded on it, as verdicts were before 0.29.5."""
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
    assert eng.kg_ground(REPORTED, "grounded", note="the paper says it")["ok"]
    return eng


def test_a_claim_today_s_rules_leave_waiting_is_withdrawn_not_rejected(report):
    recon = Reconciler(report.canon)
    recon.scan(full_sweep=True)                                          # baseline: the claim is grounded
    provenance = _edge(report, REPORTED).provenance
    assert report.kg_rejudge([REPORTED])["requested"] == [REPORTED]
    held = report.kg_ground(REPORTED, "unverified", note=f"reported: {WORK}")
    assert held["ok"] and held["held"] and held["verdict"] == "unverified"
    assert _edge(report, REPORTED).epistemic_state == EpistemicState.GROUNDED
    assert report.kg_ground_item(REPORTED, "edge")["confirm"]["verdict"] == "unverified"
    out = report.kg_ground(REPORTED, "unverified", note=f"reported: {WORK}")
    assert out["ok"] and out["withdrawn"] and out["confirmed"] and out["to"] == "unverified"
    assert out["recorded_unsupported"] is True and out["reported"] == WORK and out["rejudge"] == "withdrawn"
    edge = _edge(report, REPORTED)
    assert edge.epistemic_state == EpistemicState.UNVERIFIED and edge.provenance == provenance   # its lane stays
    assert edge.verdict_by is None and edge.verdict_at is None
    assert "the paper says it" in edge.notes                              # the earlier reasons stay, as history
    assert edge.notes.endswith("judged again on request (0.31.0): grounding withdrawn, confirmed by a second "
                               "grounder; it waits for a source")
    plan = report.kg_ground_plan()
    assert plan["batches"] == [] and plan["queue"]["unsupported_waiting"] == 1
    found = report.kg_source_find()
    assert [(i["id"], i["looked_for"]) for i in found["items"]] == [(REPORTED, f"reported: {WORK}")]
    audit = [json.loads(x) for x in (report.canon.root / GROUND_AUDIT).read_text(encoding="utf-8").splitlines()
             if x.strip()]
    assert {"key": REPORTED, "from": "grounded", "to": "unverified"}.items() <= audit[-1].items()
    recon.scan(full_sweep=True)
    assert _edge(report, REPORTED).epistemic_state == EpistemicState.UNVERIFIED


def test_a_rejection_of_a_held_withdrawal_applies_the_withdrawal(report):
    report.kg_rejudge([REPORTED])
    assert report.kg_ground(REPORTED, "unverified", note=f"reported: {WORK}")["held"]
    out = report.kg_ground(REPORTED, "rejected", note="no-support: the paper only cites it")
    assert out["ok"] and out["withdrawn"] and out["to"] == "unverified" and out["reported"] == WORK
    notes = _edge(report, REPORTED).notes
    assert "no-support: the paper only cites it" in notes
    assert "one grounder would reject it and the other withdraw it" in notes
    assert report.kg_ground_plan()["queue"]["unsupported_waiting"] == 1


def test_a_withdrawal_of_a_held_rejection_applies_the_withdrawal(report):
    report.kg_rejudge([REPORTED])
    assert report.kg_ground(REPORTED, "rejected", note="no-support")["held"]
    out = report.kg_ground(REPORTED, "unverified", note=f"reported: {WORK}")
    assert out["ok"] and out["withdrawn"] and out["to"] == "unverified"
    assert "one grounder would reject it and the other withdraw it" in _edge(report, REPORTED).notes


def test_a_held_withdrawal_can_be_declined(report):
    report.kg_rejudge([REPORTED])
    assert report.kg_ground(REPORTED, "unverified", note=f"reported: {WORK}")["held"]
    out = report.kg_ground(REPORTED, "grounded", note="the paper states it")
    assert out["ok"] and out["to"] == "grounded" and out["rejudge"] == "declined"
    assert "who declined the held withdrawal" in _edge(report, REPORTED).notes
    assert report.kg_ground_plan()["batches"] == []


def test_a_held_claim_is_not_asked_for_again(report):
    report.kg_rejudge([REPORTED])
    assert report.kg_ground(REPORTED, "rejected", note="no-support")["held"]
    assert report.kg_rejudge([REPORTED])["skipped"] == [{"id": REPORTED, "reason": "held", "state": "grounded"}]


def test_with_nothing_usable_the_claim_judged_again_stays_queued(report):
    assert report.kg_rejudge([REPORTED])["requested"] == [REPORTED]
    report.kg_source_policy(required_level=1, notes_level=4, build_from_notes=False)
    name = next(iter(report.evidence_registry().records))
    report.kg_source_set(name, marks="interest,retracted")
    plan = report.kg_ground_plan()
    assert plan["blocked"] is not None
    assert {"id": REPORTED, "kind": "edge", "rejudge": True} in _rows(plan)


# ------------------------------------------------------------------------------------------------ the surface


def test_the_command_takes_rejudge_and_its_tool():
    head = GROUND_CMD_RAW.split("---")[1]
    assert "mcp__plugin_burgess_burgess__kg_rejudge" in head and "--rejudge" in head
    assert "If the line starts with the word `--rejudge` (0.31.0)" in GROUND_CMD
    assert "List every claim judged again on request (0.31.0)" in GROUND_CMD
    assert "Never offer `--reexamine` to have a grounded edge judged again (0.29.7)" in GROUND_CMD
    assert "/burgess:kg-ground --rejudge <its id>" in GROUND_CMD


def test_the_grounder_has_the_rules():
    assert "## A grounded claim judged again on request (0.31.0)" in (REPO / "agents" / "grounder.md").read_text(
        encoding="utf-8")
    assert "**A `confirm` with `rejudge: true` (0.31.0)**" in GROUNDER
    assert "Never record it with kg_record_unsupported: it is grounded." in GROUNDER


def test_the_references_name_the_tool():
    assert "`kg_rejudge(edges, before, limit)` (0.31.0)" in TOOLS


def test_the_contract_names_no_field_item():
    """A contract example that names a pending field claim primes its verdict (0.18.1): the new rule stays neutral."""
    text = (REPO / "agents" / "grounder.md").read_text(encoding="utf-8")
    section = text.split("## A grounded claim judged again on request (0.31.0)")[1].split("\n## ")[0]
    for name in ("METR", "stochastic", "harness", "measured-system", "SWE-agent", "Pearce", "novice", "expert"):
        assert name not in section
