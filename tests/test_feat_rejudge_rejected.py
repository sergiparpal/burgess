"""0.32.0: a rejected claim named by the user is judged again on request, under the grounders' rules as they read now.

0.31.0 judged grounded claims again and left rejected ones out (its alternative (f)): a rejection is negative memory,
judged again only when its own file changes (0.14.4) or a new source bears on it (0.22.4). But a rejection is given
under the contract of its day too, and the contract moved under some: since 0.29.7 the reason a text gives for its own
hypothesis grounds it, and since 0.31.1 an attack need not refute. Such a rejection stood for good.

Now:
- `kg_rejudge` takes a rejected claim when it is named, never by a date; it also needs both ends live and its span in
  a source the project accepts, and a refuted (`failed`) claim is not taken;
- its grounder sees it without the reasons of its earlier verdict and without the lead it gave;
- `rejected` re-confirms it (its state and time stay), with the re-judge's own lead or none;
- `grounded` is held for a second grounder, whose `grounded` applies it and whose `rejected` declines it;
- a rejection is never lifted to unverified (§1.7: the reconciler restores a rejection reset to unverified).

The examples are made up, from no graph a run judged (0.18.1).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from kg_engine.canon import GROUND_AUDIT, GROUND_REQUESTS
from kg_engine.groundaudit import read_audit_index
from kg_engine.groundplan import item_signature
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


GROUNDER_RAW = (REPO / "agents" / "grounder.md").read_text(encoding="utf-8")
GROUNDER = _flat(GROUNDER_RAW)
GROUND_CMD = _read("commands/kg-ground.md")
TOOLS = _read("skills/burgess/references/tools.md")

NOTES = ("## Panadería\n\nLa masa madre fermenta la harina durante la noche.\n\n"
         "El horno de leña da a la corteza su color.\n\n"
         "El panadero amasa antes del alba.\n\n"
         "## Otra\n\nLa marea sube con la luna.\n")
CLAIM_SPAN = "La masa madre fermenta la harina durante la noche"
NODES = [{"id": "masa-madre", "label": "masa madre", "node_type": "primitive", "body": "Un fermento de harina y agua."},
         {"id": "fermentacion", "label": "fermentación de la harina", "node_type": "claim",
          "body": "La harina fermenta."},
         {"id": "horno", "label": "horno de leña", "node_type": "primitive", "body": "Un horno que arde con leña."},
         {"id": "corteza", "label": "color de la corteza", "node_type": "claim", "body": "La corteza toma color."},
         {"id": "panadero", "label": "panadero", "node_type": "primitive", "body": "Quien hace el pan."},
         {"id": "amasado", "label": "amasado al alba", "node_type": "claim", "body": "Se amasa temprano."},
         {"id": "luna", "label": "luna", "node_type": "primitive", "body": "La luna."},
         {"id": "marea", "label": "subida de la marea", "node_type": "claim", "body": "La marea sube."}]
CLAIM = edge_id("masa-madre", "grounds", "fermentacion")     # rejected, with a lead
OVEN = edge_id("horno", "grounds", "corteza")                # rejected, without one
BAKER = edge_id("panadero", "grounds", "amasado")            # grounded
TIDE = edge_id("luna", "grounds", "marea")                   # unverified
OLD_LEAD = "masa-madre enables fermentacion"
NEW_LEAD = "masa-madre increases fermentacion"
LATER = "2030-01-01T00:00:00+00:00"


def _read_section(eng: KGEngine, name: str, text: str, title: str) -> None:
    """Read a section as a /kg-build extractor does (kg_section)."""
    index = next(s.index for s in plan_sections(text)[1] if s.title == title)
    assert eng.kg_section(name, index)["ok"]


@pytest.fixture
def rig(tmp_path):
    """Two rejected claims of the notes (one with a lead), a grounded one, and an unverified one."""
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes.md"
    notes.write_text(NOTES, encoding="utf-8")
    eng = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    _read_section(eng, "notes.md", NOTES, "Panadería")
    _read_section(eng, "notes.md", NOTES, "Otra")
    edges = [{"source": s, "target": t, "relation": "grounds", "span": span, "source_file": "notes.md"}
             for s, t, span in (("masa-madre", "fermentacion", CLAIM_SPAN),
                                ("horno", "corteza", "El horno de leña da a la corteza su color"),
                                ("panadero", "amasado", "El panadero amasa antes del alba"),
                                ("luna", "marea", "La marea sube con la luna"))]
    out = eng.kg_write({"nodes": NODES, "edges": edges})
    assert out["dispositions"]["ACCEPTED"] == 12, out
    assert eng.kg_ground(CLAIM, "rejected", note="wrong-relation: the first grounder's reasons", lead=OLD_LEAD)["ok"]
    assert eng.kg_ground(OVEN, "rejected", note="no-support: the first grounder's reasons")["ok"]
    assert eng.kg_ground(BAKER, "grounded", note="the first grounder's reasons")["ok"]
    return eng


def _edge(eng: KGEngine, eid: str):
    return next(e for e in eng.canon.all_edges() if e.id == eid)


def _rows(plan: dict) -> "list[dict]":
    return [item for batch in plan["batches"] for item in batch]


def _ledger(eng: KGEngine) -> "list[dict]":
    path = eng.canon.root / GROUND_REQUESTS
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.exists() else []


def _audit(eng: KGEngine) -> "list[dict]":
    path = eng.canon.root / GROUND_AUDIT
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


# ------------------------------------------------------------------------------------------------ the request


def test_a_named_rejected_claim_is_queued_marked_rejudge_until_a_verdict_answers_it(rig):
    out = rig.kg_rejudge([CLAIM])
    assert out["ok"] and out["requested"] == [CLAIM] and out["skipped"] == []
    assert "the grounding of a rejected one" in out["hint"]
    rec = [r for r in _ledger(rig) if r.get("type") == "rejudge"]
    assert len(rec) == 1 and rec[0]["item"] == CLAIM and rec[0]["state"] == "rejected"
    plan = rig.kg_ground_plan()
    rows = _rows(plan)
    assert {"id": CLAIM, "kind": "edge", "rejudge": True} in rows
    assert OVEN not in [r["id"] for r in rows]                          # a rejection no one asked about stays
    assert plan["queue"]["rejudge"] == 1
    assert rig.kg_rejudge(CLAIM)["already_open"] == [CLAIM]


def test_a_date_never_takes_a_rejected_claim(rig):
    out = rig.kg_rejudge(before="2999-01-01")
    assert out["requested"] == [BAKER] and out["candidates"] == 1 and out["not_eligible"] == {}


def test_what_is_not_judged_again(rig):
    assert rig.kg_ground(TIDE, "failed", note="the notes refute it")["ok"]         # refuted: its counter stands
    out = rig.kg_rejudge([TIDE])
    assert out["skipped"] == [{"id": TIDE, "reason": "refuted", "state": "failed"}]
    assert rig.kg_ground(OVEN, "grounded", note="its span states it")["ok"]       # a person rejects it again:
    assert rig.kg_ground(OVEN, "rejected", by="human", note="the user read it")["ok"]
    assert _edge(rig, OVEN).verdict_by == "human"
    assert rig.kg_rejudge([OVEN])["skipped"] == [{"id": OVEN, "reason": "human-verdict", "state": "rejected"}]


def test_a_rejected_claim_into_a_node_judged_not_to_stand_stays_with_it(rig):
    assert rig.kg_ground("fermentacion", "rejected", kind="node", note="vague")["ok"]
    assert rig.kg_rejudge([CLAIM])["skipped"] == [{"id": CLAIM, "reason": "end-not-live", "state": "rejected"}]


def test_a_rejected_claim_whose_span_no_usable_source_holds_is_not_taken(rig):
    assert rig.kg_source_policy(required_level=1, notes_level=4)["ok"]
    assert rig.kg_rejudge([CLAIM])["skipped"] == [{"id": CLAIM, "reason": "support-not-usable", "state": "rejected"}]
    assert rig.kg_rejudge([BAKER])["requested"] == [BAKER]                 # a grounded one may still be withdrawn


# ------------------------------------------------------------------------------------------------ the item


def test_its_grounder_judges_it_without_its_earlier_reasons_or_its_lead(rig):
    rig.kg_rejudge([CLAIM])
    item = rig.kg_ground_item(CLAIM, "edge")
    assert item["edge"]["notes"] is None and item["edge"]["epistemic_state"] == "rejected"
    view = item["rejudge"]
    assert view["was"] == "rejected" and view["notes_hidden"] is True
    assert view["rejected_at"] == _edge(rig, CLAIM).verdict_at
    assert "held for a second grounder" in view["rule"] and "never lifted to unverified" in view["rule"]
    assert "enables" not in json.dumps(item)                            # the old lead stays out
    assert CLAIM_SPAN in item["context"]["excerpt"]
    assert rig.kg_ground_item(CLAIM, "edge", terms="masa madre harina")["error"] == "terms-not-allowed"
    other = rig.kg_ground_item(OVEN, "edge")
    assert other["rejudge"] is None and "the first grounder's reasons" in other["edge"]["notes"]


# ------------------------------------------------------------------------------------------------ the verdicts


def test_rejecting_it_again_keeps_its_state_and_time_and_withdraws_a_lead_it_does_not_give(rig):
    at = _edge(rig, CLAIM).verdict_at
    assert rig.kg_ground_plan()["queue"]["leads_pending"] == 1
    rig.kg_rejudge([CLAIM])
    out = rig.kg_ground(CLAIM, "rejected", note="vague: it names no amount")
    assert out["ok"] and out["from"] == out["to"] == "rejected" and out["rejudge"] == "rejected-again"
    assert out["lead_withdrawn"] == OLD_LEAD and "lead" not in out
    edge = _edge(rig, CLAIM)
    assert edge.verdict_at == at and edge.epistemic_state == EpistemicState.REJECTED
    assert edge.notes.endswith("vague: it names no amount | judged again on request (0.32.0): rejected again"
                               " | lead: none")
    plan = rig.kg_ground_plan()
    assert plan["queue"]["rejudge"] == 0 and plan["queue"]["leads_pending"] == 0
    assert rig.kg_ground_item(CLAIM, "edge")["rejudge"] is None             # answered: its notes show again


def test_rejecting_it_again_with_a_lead_replaces_the_old_one(rig):
    rig.kg_rejudge([CLAIM])
    out = rig.kg_ground(CLAIM, "rejected", note="wrong-relation: it raises it", lead=NEW_LEAD)
    assert out["ok"] and out["rejudge"] == "rejected-again" and out["lead"] == NEW_LEAD
    assert _edge(rig, CLAIM).notes.endswith(f"lead: {NEW_LEAD}")
    assert rig.kg_ground_plan()["queue"]["leads_pending"] == 1


def test_grounding_it_is_held_then_confirmed_by_a_second_grounder(rig, monkeypatch):
    recon = Reconciler(rig.canon)
    recon.scan(full_sweep=True)                                         # baseline: the claim is rejected
    rig.kg_rejudge([CLAIM])
    held = rig.kg_ground(CLAIM, "grounded", note="its span states it: the first grounder's reading")
    assert held["ok"] and held["held"] and held["needs_confirmation"] and held["verdict"] == "grounded"
    assert held["rejudge"] == "held" and "this claim was rejected" in held["hint"]
    assert _edge(rig, CLAIM).epistemic_state == EpistemicState.REJECTED   # nothing changed but the hold
    plan = rig.kg_ground_plan()
    assert {"id": CLAIM, "kind": "edge", "confirm": True} in _rows(plan)
    assert plan["queue"]["rejudge"] == 0 and plan["queue"]["confirm"] == 1
    item = rig.kg_ground_item(CLAIM, "edge")
    confirm = item["confirm"]
    assert confirm["rejudge"] is True and confirm["was"] == "rejected" and confirm["verdict"] == "grounded"
    assert confirm["span"] == CLAIM_SPAN and "the rejection is overturned" in confirm["rule"]
    assert "first grounder's reading" not in json.dumps(confirm)        # the first grounder's reason stays out
    assert item["edge"]["notes"] is None and item["rejudge"] is None
    monkeypatch.setattr("kg_engine.server.utcnow", lambda: LATER)
    done = rig.kg_ground(CLAIM, "grounded", note="the span states the fermentation")
    assert done["ok"] and done["from"] == "rejected" and done["to"] == "grounded"
    assert done["confirmed"] is True and done["rejudge"] == "grounded" and done["lead_withdrawn"] == OLD_LEAD
    edge = _edge(rig, CLAIM)
    assert edge.epistemic_state == EpistemicState.GROUNDED and edge.verdict_at == LATER and edge.verdict_by == "agent"
    assert "wrong-relation: the first grounder's reasons" in edge.notes   # the earlier reasons stay, as history
    assert edge.notes.endswith("judged again on request (0.32.0): grounded, confirmed by a second grounder: the "
                               "rejection is overturned | lead: none")
    plan = rig.kg_ground_plan()
    assert plan["queue"]["confirm"] == 0 and plan["queue"]["rejudge"] == 0 and plan["queue"]["leads_pending"] == 0
    assert {"key": CLAIM, "from": "rejected", "to": "grounded"}.items() <= _audit(rig)[-1].items()
    recon.scan(full_sweep=True)                                         # an audited verdict: the reconciler keeps it
    assert _edge(rig, CLAIM).epistemic_state == EpistemicState.GROUNDED


def test_a_second_grounder_s_rejection_declines_the_held_grounding(rig):
    at = _edge(rig, CLAIM).verdict_at
    rig.kg_rejudge([CLAIM])
    assert rig.kg_ground(CLAIM, "grounded", note="its span states it")["held"]
    out = rig.kg_ground(CLAIM, "rejected", note="wrong-relation: it raises it", lead=NEW_LEAD)
    assert out["ok"] and out["to"] == "rejected" and out["rejudge"] == "declined" and out["lead"] == NEW_LEAD
    edge = _edge(rig, CLAIM)
    assert edge.verdict_at == at and edge.epistemic_state == EpistemicState.REJECTED
    assert "rejected again by a second grounder, who declined the held grounding" in edge.notes
    plan = rig.kg_ground_plan()
    assert plan["queue"]["confirm"] == 0 and plan["queue"]["rejudge"] == 0 and plan["queue"]["leads_pending"] == 1


def test_a_rejection_is_never_lifted_to_unverified(rig):
    recon = Reconciler(rig.canon)
    recon.scan(full_sweep=True)
    assert rig.kg_ground(OVEN, "unverified", note="reported: Ruiz (2020)")["error"] == "withdraw-not-allowed"
    rig.kg_rejudge([CLAIM])
    out = rig.kg_ground(CLAIM, "unverified", note="reported: Ruiz (2020)")
    assert out["error"] == "withdraw-not-allowed" and out["state"] == "rejected"
    assert "never lifted to unverified" in out["hint"]
    assert rig.kg_ground(CLAIM, "grounded", note="its span states it")["held"]
    assert rig.kg_ground(CLAIM, "unverified", note="reported: Ruiz (2020)")["error"] == "withdraw-not-allowed"
    assert _edge(rig, CLAIM).epistemic_state == EpistemicState.REJECTED
    recon.scan(full_sweep=True)
    assert _edge(rig, CLAIM).epistemic_state == EpistemicState.REJECTED


def test_a_held_claim_is_not_asked_for_again_and_a_confirmed_one_is_a_grounded_claim(rig):
    rig.kg_rejudge([CLAIM])
    assert rig.kg_ground(CLAIM, "grounded", note="its span states it")["held"]
    assert rig.kg_rejudge([CLAIM])["skipped"] == [{"id": CLAIM, "reason": "held", "state": "rejected"}]
    assert rig.kg_ground(CLAIM, "grounded", note="it does")["confirmed"]
    assert rig.kg_rejudge([CLAIM])["requested"] == [CLAIM]                 # grounded now: asked for as such
    assert [r["state"] for r in _ledger(rig) if r.get("type") == "rejudge"] == ["rejected", "grounded"]
    assert rig.kg_ground_item(CLAIM, "edge")["rejudge"]["was"] == "grounded"


def test_with_nothing_usable_a_rejected_claim_judged_again_and_its_held_grounding_are_left_out(rig):
    assert rig.kg_rejudge([CLAIM, OVEN])["requested"] == [CLAIM, OVEN]
    assert rig.kg_ground(OVEN, "grounded", note="its span states it")["held"]
    assert rig.kg_source_policy(required_level=1, notes_level=4)["ok"]
    plan = rig.kg_ground_plan()
    assert plan["blocked"] is not None and plan["blocked"]["items"] >= 2
    assert not {CLAIM, OVEN} & {r["id"] for r in _rows(plan)}


def test_a_request_made_before_0_32_0_was_made_for_a_grounded_claim(rig):
    """A 0.31.0 request names no state: it was made for a grounded claim, so it stays open on one and never on a
    rejected claim, which 0.31.0 did not take."""
    mark = read_audit_index(rig.canon.root / GROUND_AUDIT).size
    with (rig.canon.root / GROUND_REQUESTS).open("a", encoding="utf-8") as f:
        for iid in (CLAIM, BAKER):
            f.write(json.dumps({"type": "rejudge", "kind": "edge", "item": iid, "at": "2026-12-01T00:00:00+00:00",
                                "item_sig": item_signature("edge", _edge(rig, iid)), "basis": "named",
                                "mark": mark, "unsupported_mark": rig._unsupported_marks()[0]}) + "\n")
    assert set(rig._open_rejudges()) == {BAKER}
    rows = _rows(rig.kg_ground_plan())
    assert {"id": BAKER, "kind": "edge", "rejudge": True} in rows and CLAIM not in {r["id"] for r in rows}


# ------------------------------------------------------------------------------------------------ the surface


def test_the_command_takes_a_rejected_claim_by_id():
    assert "or, since 0.32.0, rejected claims named by their ids" in GROUND_CMD
    assert "a rejected one is negative memory" not in GROUND_CMD
    for reason in ("`no-verdict`", "`refuted`", "`end-not-live`", "`support-not-usable`"):
        assert reason in GROUND_CMD
    assert "List every rejected claim judged again on request (0.32.0)" in GROUND_CMD


def test_the_grounder_has_the_rules():
    assert "## A rejected claim judged again on request (0.32.0)" in GROUNDER_RAW
    assert "A rejection is never lifted to `unverified`" in GROUNDER
    assert "**A `confirm` with `rejudge: true` on a rejected claim (0.32.0)**" in GROUNDER


def test_the_references_name_the_path():
    assert "`kg_rejudge(edges, before, limit)` (0.31.0)" in TOOLS
    assert "a rejected claim named by id (0.32.0)" in TOOLS


def test_the_contract_names_no_field_item():
    """A contract example that names a pending field claim primes its verdict (0.18.1): the new rule stays neutral."""
    section = GROUNDER_RAW.split("## A rejected claim judged again on request (0.32.0)")[1].split("\n## ")[0]
    for name in ("juez", "LLM", "escenarios", "holdout", "StrongDM", "strongdm", "novice", "frustration",
                 "help request", "suggestion", "Copilot"):
        assert name not in section
