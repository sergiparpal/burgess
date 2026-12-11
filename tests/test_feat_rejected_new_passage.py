"""0.33.0: a rejected claim is grounded on a passage of its file other than the one it was rejected on, its span moves
there, and a second grounder confirms it first.

The case came from the field (2026-12-03). An adversarial grounder wrote a counter-edge whose span, a caveat in a section
of its own («the figures I mark as second-hand in Datos are unchecked»), named the figure it attacked only through a mark
made in another section, and a grounder rejected it as wrong-node: the span does not state it in one place. The user
then wrote the caveat next to the figure, as the grounder's report said to, and nothing could pick it up:
- a rejected claim judged again because its file changed saw only the section of its own span (`reexamine.context` is
  null for such a flag), so its grounder never saw the new sentence, and rejected it again on the old span;
- an extractor could not write the claim again from the new sentence: a re-emit of a judged triple is quarantined
  (`collapses-into-known-verdict`);
- and grounding it with the new sentence as `support_span` would have left its span on a passage that does not state it.

Now:
- `kg_ground_item` gives a rejected claim whose span is still in its file `since_rejection`: the paragraphs of that file
  written or rewritten since the claim was rejected, whatever their words. "Since" is the record that put it in that
  state, not a later re-confirmation, which a grounder gave without seeing them;
- `grounded` with a `support_span` that lies elsewhere in its own file (a passage that does not hold its span) moves its
  span there, the old one kept as `span was:`, and is held for a second grounder: it overturns another grounder's
  rejection on a passage that grounder never judged. On request (`--rejudge`, 0.32.0) the hold carries the passage too;
- the second grounder confirms it by citing the held passage, or declines it with `rejected`, and the rejection stands;
- a passage that holds the claim's span (the span and the sentence next to it), a passage of another file, a claim that
  is not rejected, and a rejected claim whose span left its file (0.27.0) keep the rules they had.

The examples are made up, from no graph a run judged (0.18.1).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from kg_engine.canon import GROUND_AUDIT, GROUND_REQUESTS
from kg_engine.groundaudit import read_audit_index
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


FILE = "notas.md"
OTHER = "otras.md"
FIGURE = "En la encuesta de Ruiz, 30 de 40 respuestas eran tardías"
WINTER = "Las demoras crecen en invierno"
CAVEAT = "Sin comprobar por mí: las cifras que en Datos marco como de segunda mano"
DOC = (f"## Datos\n\n{FIGURE}.\n\n{WINTER}.\n\n"
       f"## Pendiente\n\n{CAVEAT}.\n\nLa muestra de Ruiz es pequeña.\n")
# the caveat written next to the figure it is about: the edit the user makes
NEXT_TO = "Esa cifra es de segunda mano y no la he comprobado"
# the caveat completed where it stands: the sentence next to its span
COMPLETION = "Entre ellas está la de la encuesta de Ruiz"
OTHER_PASSAGE = "La encuesta de Ruiz se apoya en cifras de segunda mano que nadie comprobó"
OTHER_DOC = f"## Fuentes\n\n{OTHER_PASSAGE}.\n"

NODES = [{"id": "encuesta-ruiz", "label": "Encuesta de Ruiz: 30 de 40 respuestas tardías", "node_type": "claim",
          "body": "La encuesta de Ruiz."},
         {"id": "tardanza-frecuente", "label": "La tardanza es frecuente", "node_type": "claim",
          "body": "Lo frecuente es responder tarde."},
         {"id": "cifras-sin-comprobar", "label": "Cifras de segunda mano sin comprobar", "node_type": "claim",
          "body": "Cifras que el autor no comprobó."},
         {"id": "invierno", "label": "invierno", "node_type": "primitive", "body": "La estación fría."},
         {"id": "demoras", "label": "demoras", "node_type": "claim", "body": "Las demoras."}]
FIG = edge_id("encuesta-ruiz", "grounds", "tardanza-frecuente")             # grounded
CLAIM = edge_id("encuesta-ruiz", "attacked_by", "cifras-sin-comprobar")    # rejected wrong-node, with a lead
COLD = edge_id("invierno", "increases", "demoras")                          # unverified
EDGES = [{"source": "encuesta-ruiz", "target": "tardanza-frecuente", "relation": "grounds", "span": FIGURE,
          "source_file": FILE, "provenance": "span-present"},
         {"source": "encuesta-ruiz", "target": "cifras-sin-comprobar", "relation": "attacked_by", "span": CAVEAT,
          "source_file": FILE, "provenance": "span-present"},
         {"source": "invierno", "target": "demoras", "relation": "increases", "span": WINTER, "source_file": FILE,
          "provenance": "span-present"}]
LEAD = "cifras-de-datos attacked_by cifras-sin-comprobar"


def _section(eng: KGEngine, title: str, name: str = FILE) -> int:
    """Read a section as a /kg-build extractor does (kg_section), and return its number."""
    text = (Path(eng.source_path) / name).read_text(encoding="utf-8")
    index = next(s.index for s in plan_sections(text)[1] if s.title == title)
    assert eng.kg_section(name, index)["ok"]
    return index


def _edit(notes: Path, old: str, new: str, name: str = FILE) -> None:
    path = notes / name
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


@pytest.fixture
def rig(tmp_path: Path):
    """The figure grounded, the caveat's counter-edge rejected as wrong-node with a lead, an effect unverified."""
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notas"
    notes.mkdir()
    (notes / FILE).write_text(DOC, encoding="utf-8")
    (notes / OTHER).write_text(OTHER_DOC, encoding="utf-8")
    eng = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    _section(eng, "Datos")
    _section(eng, "Pendiente")
    out = eng.kg_write({"nodes": NODES, "edges": EDGES})
    assert out["dispositions"]["ACCEPTED"] == 8, out
    assert eng.kg_ground(FIG, "grounded", note="§Datos: the survey's figure is offered for it")["ok"]
    eng.kg_ground_item(CLAIM, known_nodes=True)         # 0.35.2: a lead to a node the canon lacks needs the list
    assert eng.kg_ground(CLAIM, "rejected", lead=LEAD,
                         note="wrong-node: the caveat names the figures of Datos, never Ruiz's survey")["ok"]
    eng.kg_context()                                    # the projection that sees the notes once
    return eng, notes


def _edge(eng: KGEngine, eid: str):
    return next(e for e in eng.canon.all_edges() if e.id == eid)


def _rows(plan: dict) -> "list[dict]":
    return [item for batch in plan["batches"] for item in batch]


def _holds(eng: KGEngine) -> "list[dict]":
    path = eng.canon.root / GROUND_REQUESTS
    return [r for r in (json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip())
            if r.get("type") == "hold"] if path.exists() else []


def _audit(eng: KGEngine) -> "list[dict]":
    path = eng.canon.root / GROUND_AUDIT
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _new(item: dict) -> "list[str]":
    return [x["excerpt"] for x in (item["since_rejection"] or {}).get("new_text") or []]


def _write_caveat_next_to_the_figure(notes: Path) -> None:
    _edit(notes, f"{FIGURE}.", f"{FIGURE}. {NEXT_TO}.")


# ---- the audit index knows when a claim entered its state -----------------------------------------------------------

def test_the_audit_index_knows_when_a_claim_entered_its_state(rig):
    eng, _notes = rig
    first = read_audit_index(eng.canon.root / GROUND_AUDIT)
    entered = first.entered[CLAIM]
    assert entered == first.last[CLAIM] and first.entered_at[CLAIM] == first.last_at[CLAIM]
    assert eng.kg_ground(CLAIM, "rejected", note="re-read: still the figures of Datos", lead=LEAD)["ok"]
    again = read_audit_index(eng.canon.root / GROUND_AUDIT)
    assert again.last[CLAIM] > entered                  # the re-confirmation is the latest record
    assert again.entered[CLAIM] == entered              # the rejection is still the one that put it there


# ---- the view shows the text written since the rejection --------------------------------------------------------

def test_a_rejected_claim_sees_the_text_its_file_gained_since_its_rejection(rig):
    eng, notes = rig
    assert eng.kg_ground_item(CLAIM)["since_rejection"] is None            # nothing new yet
    _write_caveat_next_to_the_figure(notes)
    item = eng.kg_ground_item(CLAIM)
    since = item["since_rejection"]
    assert _new(item) == [f"{FIGURE}. {NEXT_TO}."] and since["new_text_total"] == 1, since
    assert since["source_file"] == FILE and since["rejected_at"] == _edge(eng, CLAIM).verdict_at
    assert since["new_text"][0]["title"] == "Datos" and since["new_text"][0]["source"]["class"] == "own"
    assert "moves its span there" in since["rule"] and "second grounder" in since["rule"]
    assert item["span_in_source"] is True and item["span_gone"] is None    # its own passage is still there


def test_text_read_since_the_rejection_stays_new_after_a_re_confirmation(rig):
    """The field case: the build read the new sentence, then a grounder that never saw it confirmed the rejection.
    Measured from the claim's last verdict, as for a gone claim (0.28.3), the sentence would no longer be new to it."""
    eng, notes = rig
    _write_caveat_next_to_the_figure(notes)
    index = _section(eng, "Datos")                                         # /kg-build reads the changed section
    assert eng.kg_record_edgeless_section(FILE, index, "the claims it states are written")["recorded"] == "read"
    assert eng.kg_ground(CLAIM, "rejected", note="re-read: the caveat in Pendiente still names the set",
                         lead=LEAD)["ok"]                                  # a re-confirmation: its state and time stay
    assert _new(eng.kg_ground_item(CLAIM)) == [f"{FIGURE}. {NEXT_TO}."]


def test_only_a_rejected_claim_with_its_span_in_place_gets_the_view(rig):
    eng, notes = rig
    _write_caveat_next_to_the_figure(notes)
    assert eng.kg_ground_item(FIG)["since_rejection"] is None              # grounded
    assert eng.kg_ground_item(COLD)["since_rejection"] is None             # unverified
    _edit(notes, f"{CAVEAT}.", "Sin comprobar por mí: lo que marco como de segunda mano.")
    gone = eng.kg_ground_item(CLAIM)
    assert gone["since_rejection"] is None and gone["span_gone"] is not None   # its own passage left: 0.27.0 decides


def test_the_re_examined_claim_is_queued_with_the_new_text(rig):
    eng, notes = rig
    _write_caveat_next_to_the_figure(notes)
    flags = {f["item_id"]: f for f in eng.kg_context()["advisory"]["reexaminable_verdicts"]}
    assert flags[CLAIM]["reason"] == "span-file-changed-since-judged"
    assert {"id": CLAIM, "kind": "edge", "reexamine": True} in _rows(eng.kg_ground_plan("", ""))
    item = eng.kg_ground_item(CLAIM)
    assert item["reexamine"]["context"] is None                            # its own section is its context, as before
    assert _new(item) == [f"{FIGURE}. {NEXT_TO}."]


# ---- a grounding on the new passage is held, then confirmed or declined ------------------------------------------

def test_grounding_it_on_a_passage_elsewhere_in_its_file_is_held_and_changes_nothing(rig):
    eng, notes = rig
    _write_caveat_next_to_the_figure(notes)
    before = _edge(eng, CLAIM)
    out = eng.kg_ground(CLAIM, "grounded", support_span=NEXT_TO, note="§Datos: the caveat now stands next to the figure")
    assert out["ok"] and out["held"] and out["needs_confirmation"] and out["move"], out
    assert "second grounder" in out["hint"]
    after = _edge(eng, CLAIM)
    assert after.epistemic_state == EpistemicState.REJECTED and after.span == CAVEAT
    assert after.verdict_at == before.verdict_at and after.notes == before.notes
    hold = _holds(eng)[-1]
    assert hold["item"] == CLAIM and hold["move"] is True and hold["verdict"] == "grounded"
    assert hold["span"] == NEXT_TO and hold["support_file"] == FILE and hold["from_span"] == CAVEAT
    assert hold["state"] == "rejected" and not hold.get("rejudge")


def test_the_held_move_comes_to_a_second_grounder_and_not_again_as_a_re_examination(rig):
    eng, notes = rig
    _write_caveat_next_to_the_figure(notes)
    eng.kg_context()                                                       # the flag is raised
    assert eng.kg_ground(CLAIM, "grounded", support_span=NEXT_TO, note="the caveat next to the figure")["held"]
    plan = eng.kg_ground_plan("", "")
    rows = [r for r in _rows(plan) if r["id"] == CLAIM]
    assert rows == [{"id": CLAIM, "kind": "edge", "confirm": True}], rows
    assert plan["queue"]["confirm"] == 1 and plan["queue"]["reexaminable"] == 0
    item = eng.kg_ground_item(CLAIM)
    confirm = item["confirm"]
    assert confirm["move"] is True and confirm["span"] == NEXT_TO and confirm["was_span"] == CAVEAT
    assert NEXT_TO in confirm["context"]["excerpt"] and confirm["context"]["title"] == "Datos"
    assert "rejected" in confirm["rule"] and "span moves there" in confirm["rule"] and "cannot search" in confirm["rule"]
    assert item["since_rejection"] is None                                 # the second grounder judges the held passage


def test_the_second_grounder_confirms_it_and_its_span_moves(rig):
    eng, notes = rig
    recon = Reconciler(eng.canon)
    recon.scan(full_sweep=True)                                            # baseline: the claim is rejected
    _write_caveat_next_to_the_figure(notes)
    old_time = _edge(eng, CLAIM).verdict_at
    assert eng.kg_ground(CLAIM, "grounded", support_span=NEXT_TO, note="the first grounder's reading")["held"]
    out = eng.kg_ground(CLAIM, "grounded", support_span=NEXT_TO, note="the caveat names the survey's figure")
    assert out["ok"] and out["confirmed"] and out["from"] == "rejected" and out["to"] == "grounded", out
    assert out["reanchored"] == {"source_file": FILE, "from_file": FILE} and out["lead_withdrawn"] == LEAD
    edge = _edge(eng, CLAIM)
    assert edge.epistemic_state == EpistemicState.GROUNDED and edge.span == NEXT_TO and edge.source_file == FILE
    assert edge.verdict_at >= old_time
    assert "span was: " in edge.notes and CAVEAT in edge.notes and "lead: none" in edge.notes
    assert "confirmed by a second grounder (0.33.0)" in edge.notes
    assert _audit(eng)[-1] == {**_audit(eng)[-1], "key": CLAIM, "from": "rejected", "to": "grounded"}
    plan = eng.kg_ground_plan("", "")
    assert plan["queue"]["confirm"] == 0 and CLAIM not in {r["id"] for r in _rows(plan)}
    recon.scan(full_sweep=True)                                            # an audited verdict: the reconciler keeps it
    edge = _edge(eng, CLAIM)
    assert edge.epistemic_state == EpistemicState.GROUNDED and edge.span == NEXT_TO


def test_the_second_grounder_declines_it_and_the_rejection_stands(rig):
    eng, notes = rig
    _write_caveat_next_to_the_figure(notes)
    old_time = _edge(eng, CLAIM).verdict_at
    assert eng.kg_ground(CLAIM, "grounded", support_span=NEXT_TO, note="the first grounder's reading")["held"]
    out = eng.kg_ground(CLAIM, "rejected", lead=LEAD,
                        note="decline: «esa cifra» is the figure of Datos, and the edge's head is the survey")
    assert out["ok"] and out["from"] == "rejected" and out["to"] == "rejected", out
    edge = _edge(eng, CLAIM)
    assert edge.epistemic_state == EpistemicState.REJECTED and edge.span == CAVEAT and edge.verdict_at == old_time
    plan = eng.kg_ground_plan("", "")
    assert plan["queue"]["confirm"] == 0 and CLAIM not in {r["id"] for r in _rows(plan)}   # the hold is answered


def test_the_held_move_is_confirmed_only_on_its_own_passage(rig):
    eng, notes = rig
    _write_caveat_next_to_the_figure(notes)
    assert eng.kg_ground(CLAIM, "grounded", support_span=NEXT_TO, note="the first grounder's reading")["held"]
    bare = eng.kg_ground(CLAIM, "grounded", note="its span states it")
    assert bare["ok"] is False and bare["error"] == "move-held-needs-passage" and NEXT_TO in bare["held_span"]
    other = eng.kg_ground(CLAIM, "grounded", support_span=WINTER, note="another passage")
    assert other["error"] == "move-held-needs-passage"
    assert _edge(eng, CLAIM).epistemic_state == EpistemicState.REJECTED     # nothing changed
    assert eng.kg_ground(CLAIM, "grounded", support_span=NEXT_TO, note="the held passage states it")["confirmed"]


# ---- on request, the hold carries the passage -----------------------------------------------------------------------

def test_on_request_the_new_passage_is_shown_held_and_moved(rig):
    eng, notes = rig
    _write_caveat_next_to_the_figure(notes)
    assert eng.kg_rejudge([CLAIM])["ok"]
    item = eng.kg_ground_item(CLAIM)
    assert item["rejudge"]["was"] == "rejected" and item["edge"]["notes"] is None
    assert _new(item) == [f"{FIGURE}. {NEXT_TO}."]
    held = eng.kg_ground(CLAIM, "grounded", support_span=NEXT_TO, note="the caveat next to the figure states it")
    assert held["held"] and held["rejudge"] == "held" and held["move"], held
    hold = _holds(eng)[-1]
    assert hold["rejudge"] is True and hold["move"] is True and hold["span"] == NEXT_TO and hold["from_span"] == CAVEAT
    assert {"id": CLAIM, "kind": "edge", "confirm": True} in _rows(eng.kg_ground_plan("", ""))
    confirm = eng.kg_ground_item(CLAIM)["confirm"]
    assert confirm["rejudge"] is True and confirm["move"] is True and confirm["span"] == NEXT_TO
    assert "span moves there" in confirm["rule"]
    assert eng.kg_ground(CLAIM, "grounded", note="its old span states it")["error"] == "move-held-needs-passage"
    out = eng.kg_ground(CLAIM, "grounded", support_span=NEXT_TO, note="it states the attack on the survey's figure")
    assert out["ok"] and out["rejudge"] == "grounded" and out["reanchored"] and out["lead_withdrawn"] == LEAD, out
    edge = _edge(eng, CLAIM)
    assert edge.epistemic_state == EpistemicState.GROUNDED and edge.span == NEXT_TO
    assert "judged again on request (0.32.0): grounded, confirmed by a second grounder" in edge.notes


# ---- what keeps the rules it had ------------------------------------------------------------------------------------

def test_the_span_and_the_sentence_next_to_it_are_no_move(rig):
    """A passage that holds the claim's own span completes it where it stands (0.29.5): no move, and as before 0.33.0
    a rejected claim judged again because its file changed is grounded on it at once."""
    eng, notes = rig
    _edit(notes, f"{CAVEAT}.", f"{CAVEAT}. {COMPLETION}.")
    out = eng.kg_ground(CLAIM, "grounded", support_span=f"{CAVEAT}. {COMPLETION}",
                        note="the caveat and the sentence after it name the survey")
    assert out["ok"] and "held" not in out and "reanchored" not in out, out
    edge = _edge(eng, CLAIM)
    assert edge.epistemic_state == EpistemicState.GROUNDED and edge.span == CAVEAT and "support: " in edge.notes


def test_a_passage_of_another_file_is_no_move(rig):
    eng, _notes = rig
    out = eng.kg_ground(CLAIM, "grounded", support_span=OTHER_PASSAGE, note="another note of the user's says it")
    assert out["ok"] and "held" not in out and "reanchored" not in out, out
    edge = _edge(eng, CLAIM)
    assert edge.span == CAVEAT and edge.source_file == FILE and OTHER in edge.notes


def test_a_claim_that_is_not_rejected_does_not_move(rig):
    eng, _notes = rig
    out = eng.kg_ground(COLD, "grounded", support_span=FIGURE, note="a passage elsewhere in its file")
    assert out["ok"] and "held" not in out and "reanchored" not in out, out
    assert _edge(eng, COLD).span == WINTER


def test_a_rejected_claim_whose_span_left_its_file_still_moves_at_once(rig):
    """0.27.0: its own sentence was rewritten, so the passage that states it now is its statement moved, not another."""
    eng, notes = rig
    rewritten = "Sin comprobar por mí: lo que en Datos marco como de segunda mano, la cifra de Ruiz incluida"
    _edit(notes, f"{CAVEAT}.", f"{rewritten}.")
    out = eng.kg_ground(CLAIM, "grounded", support_span=rewritten, note="the rewritten caveat names the survey")
    assert out["ok"] and out["reanchored"] and "held" not in out, out
    assert _edge(eng, CLAIM).span == rewritten


# ---- the contract, the command and the docs say so ------------------------------------------------------------------

def test_the_contract_the_command_and_the_docs_say_so():
    grounder = _read("agents/grounder.md")
    assert "## A rejected claim stated elsewhere in its file (0.33.0)" in grounder
    assert "`held: true, needs_confirmation: true, move: true`" in grounder
    assert "**A `confirm` with `move: true` (0.33.0)** is a grounding another grounder gave a rejected claim" in grounder
    assert "(`move-held-needs-passage`)" in grounder
    assert "read `since_rejection` when it comes (0.33.0)" in grounder
    assert "A grounding of a rejected claim on another passage of its file waits for a second grounder too" in grounder
    command = _read("commands/kg-ground.md")
    assert "A rejected edge may also come with since_rejection, the paragraphs of its file written or rewritten" in command
    assert "An item marked confirm whose confirm.move is true is a grounding another grounder gave a rejected claim" in command
    assert "Since 0.33.0 it includes the grounding of a rejected claim on another passage of its file" in command
    assert "List apart every rejected claim a grounder grounded on a passage of its file other than its span" in command
    tools = _read("skills/burgess/references/tools.md")
    assert "**A rejected claim stated elsewhere in its file (0.33.0, `KGEngine._rejected_move`).**" in tools
    assert "`since_rejection` (0.33.0, `KGEngine._since_rejection_view`)" in tools
    assert "**A rejected claim stated elsewhere in its file (0.33.0).**" in _read("docs/ARCHITECTURE.md")
    assert "**A rejected claim stated elsewhere in its file (0.33.0)**" in _read(".claude/CLAUDE.md")
    server = _read("scripts/kg_engine/server.py")
    # 0.38.5: the tool descriptions name the case and the view; the grounder's contract holds the rule
    assert "a grounding that moves a rejected claim's span to another passage of its file" in server
    assert "`since_rejection`, the text a rejected claim's file gained since it was rejected" in server
