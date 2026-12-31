"""0.38.32: five defects the end-to-end run of 2026-12-31 found, on 0.38.31.

1. **A claim that names no file.** An extractor left `source_file` out of 18 edges, `kg_write` accepted them without a
   word, and once a sentence changed its claim stayed grounded on text that was gone: with several notes nothing says
   which one it left, and `/kg-ground` told the user to restore a file that had never been missing. Now the engine
   records the one file that holds the span (`placed`), and says what a claim with none needs.
2. **A read that deleted what it read.** `kg_generate(second_construction=…)` in an engine started after the second
   reading was written wiped that reading. Now a read opens it, and says when it was written.
3. **One claim twice.** A sentence rewritten in other words was extracted again under a new node, because nothing told
   its extractor the graph held the claim. Now `kg_section` lists the claims whose passage left the file.
4. **A rejection the notes now contradict, untold.** An extractor read a rejected claim stated in a new sentence, the
   boundary quarantined the edge, and nobody was told. Now the passage is kept and a grounder judges the claim on it.
5. **A stale text.** Two pages said a pinned idea comes back in every grounding pass; since 0.20.1 it waits.

The examples are made up, from no graph a run judged (0.18.1).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from kg_engine.canon import GROUND_REQUESTS
from kg_engine.model import EpistemicState, edge_id
from kg_engine.server import KGEngine
from kg_engine.sources import plan_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _read(rel: str) -> str:
    return _flat((REPO / rel).read_text(encoding="utf-8"))


FILE, OTHER = "huerto.md", "riego.md"
COMPOST = "El compost aumenta la retención de agua del suelo arenoso"
SHADE = "La sombra acompaña al calabacín en las tardes de julio"
DRIP = "El goteo reduce el agua que se pierde"
REPEATED = "El mantillo reduce las malas hierbas del bancal"
DOC = (f"## Suelo\n\n{COMPOST}.\n\n{REPEATED}.\n\n"
       f"## Verano\n\n{SHADE}.\n\n"
       "## Notas\n\nEl bancal mide cuatro metros.\n")
OTHER_DOC = f"## Goteo\n\n{DRIP}.\n\n{REPEATED}.\n"
# the compost sentence in other words, sharing only «compost» with the claim
REWRITTEN = "Con compost, la arena guarda la humedad más días"
# a new sentence, in another section, that states the rejected claim (sombra enables calabacín)
STATES_IT = "La sombra permite que cuaje el calabacín"
STATES_IT_TOO = "Sin algo de sombra no hay calabacín que prospere"
OTHER_STATES_IT = "Un toldo da la sombra que hace posible el calabacín"

NODES = [{"id": "compost", "label": "Compost", "node_type": "operation", "body": "Materia orgánica descompuesta."},
         {"id": "retencion-de-agua", "label": "Retención de agua", "node_type": "metric", "body": "Agua que guarda."},
         {"id": "sombra", "label": "Sombra", "node_type": "primitive", "body": "Falta de sol directo."},
         {"id": "calabacin", "label": "Calabacín", "node_type": "primitive", "body": "Una planta de verano."},
         {"id": "goteo", "label": "Goteo", "node_type": "operation", "body": "Riego gota a gota."},
         {"id": "agua-perdida", "label": "Agua perdida", "node_type": "metric", "body": "El agua que no llega."},
         {"id": "mantillo", "label": "Mantillo", "node_type": "operation", "body": "Cubierta del suelo."},
         {"id": "malas-hierbas", "label": "Malas hierbas", "node_type": "metric", "body": "Plantas no queridas."}]
WET = edge_id("compost", "increases", "retencion-de-agua")
FRUIT = edge_id("sombra", "enables", "calabacin")


def _e(source, relation, target, span, source_file=None, **extra):
    row = {"source": source, "relation": relation, "target": target, "span": span, "provenance": "span-present"}
    return {**row, **({"source_file": source_file} if source_file else {}), **extra}


def _engine(tmp_path: Path, notes) -> KGEngine:
    return KGEngine(tmp_path / "project", tmp_path / "data", source_path=notes, pack_path=PACK)


@pytest.fixture
def garden(tmp_path: Path):
    """Two notes, and the canon's nodes: no edge yet."""
    (tmp_path / "project").mkdir()
    subprocess.run(["git", "-C", str(tmp_path / "project"), "init", "-q"], check=True)
    notes = tmp_path / "notas"
    notes.mkdir()
    (notes / FILE).write_text(DOC, encoding="utf-8")
    (notes / OTHER).write_text(OTHER_DOC, encoding="utf-8")
    eng = _engine(tmp_path, notes)
    assert eng.kg_write({"nodes": NODES, "edges": []})["dispositions"]["ACCEPTED"] == len(NODES)
    return eng, notes, tmp_path


def _write(eng: KGEngine, *edges) -> dict:
    return eng.kg_write({"nodes": [], "edges": list(edges)})


def _edge(eng: KGEngine, eid: str):
    return next(e for e in eng.canon.all_edges() if e.id == eid)


def _edit(notes: Path, old: str, new: str, name: str = FILE) -> None:
    text = (notes / name).read_text(encoding="utf-8")
    assert old in text
    (notes / name).write_text(text.replace(old, new, 1), encoding="utf-8")


def _section(eng: KGEngine, title: str, name: str = FILE, **kw) -> dict:
    text = (Path(eng.source_path) / name).read_text(encoding="utf-8")
    out = eng.kg_section(name, next(s.index for s in plan_sections(text)[1] if s.title == title), **kw)
    assert out["ok"], out
    return out


def _rows(plan: dict) -> "dict[str, dict]":
    return {item["id"]: item for batch in plan["batches"] for item in batch}


def _restated(eng: KGEngine) -> "list[dict]":
    path = eng.canon.root / GROUND_REQUESTS
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.exists() else []
    return [r for r in rows if r.get("type") == "restated"]


# ---- 1. a claim that names no file ----------------------------------------------------------------------------------

def test_an_edge_without_a_file_gets_the_one_that_holds_its_span(garden):
    eng, _notes, _tmp = garden
    out = _write(eng, _e("compost", "increases", "retencion-de-agua", COMPOST),
                 _e("goteo", "decreases", "agua-perdida", DRIP, OTHER))
    assert out["dispositions"]["ACCEPTED"] == 2, out
    assert _edge(eng, WET).source_file == FILE
    assert out["placed"] == [{"id": WET, "source_file": FILE}]        # the edge that named its file is not in it


def test_a_span_several_files_hold_names_none(garden):
    """A guess would tie the claim to a note its extractor may not have read. Coverage counts it in both."""
    eng, _notes, _tmp = garden
    out = _write(eng, _e("mantillo", "decreases", "malas-hierbas", REPEATED))
    assert out["dispositions"]["ACCEPTED"] == 1 and "placed" not in out, out
    assert not _edge(eng, edge_id("mantillo", "decreases", "malas-hierbas")).source_file


def test_the_claim_whose_file_was_recorded_is_judged_again_once_its_sentence_changes(garden):
    eng, notes, _tmp = garden
    _write(eng, _e("compost", "increases", "retencion-de-agua", COMPOST))
    assert eng.kg_ground(WET, "grounded", note="stated")["ok"]
    _edit(notes, COMPOST, REWRITTEN)
    plan = eng.kg_ground_plan("", "")
    assert _rows(plan)[WET] == {"id": WET, "kind": "edge", "span_gone": True}
    assert plan["files_missing"] is None                             # through 0.38.31: {grounded: 1, file: null}


def _forget_file(eng: KGEngine, eid: str) -> None:
    """The edge as a write before 0.38.32 left it, with no file."""
    note = eng.canon.root / "canon" / f"{_edge(eng, eid).source}.md"
    text = note.read_text(encoding="utf-8")
    assert f"source_file: {FILE}" in text
    note.write_text(text.replace(f"source_file: {FILE}", "source_file: ''"), encoding="utf-8")


def test_a_claim_that_names_no_file_is_not_told_as_a_missing_file(garden):
    eng, notes, _tmp = garden
    _write(eng, _e("compost", "increases", "retencion-de-agua", COMPOST, FILE))
    assert eng.kg_ground(WET, "grounded", note="stated")["ok"]
    _forget_file(eng, WET)
    _edit(notes, COMPOST, REWRITTEN)
    missing = eng.kg_ground_plan("", "")["files_missing"]
    assert missing["files"] == [{"file": None, "claims": 1, "ids": [WET]}]
    assert "no file is missing" in missing["hint"] and "source_file" in missing["hint"]
    assert "Restore it" not in missing["hint"]
    # what the hint says to do, done by hand in the note, has the next pass judge the claim, its verdict unchanged
    note = eng.canon.root / "canon" / "compost.md"
    note.write_text(note.read_text(encoding="utf-8").replace("source_file: ''", f"source_file: {FILE}"), encoding="utf-8")
    eng.kg_context()
    plan = eng.kg_ground_plan("", "")
    assert _rows(plan)[WET] == {"id": WET, "kind": "edge", "span_gone": True} and plan["files_missing"] is None
    assert _edge(eng, WET).epistemic_state == EpistemicState.GROUNDED


def test_the_hint_for_a_file_that_is_missing_stays(garden):
    eng, notes, _tmp = garden
    _write(eng, _e("goteo", "decreases", "agua-perdida", DRIP, OTHER))
    (notes / OTHER).unlink()
    missing = eng.kg_ground_plan("", "")["files_missing"]
    assert missing["files"] == [{"file": OTHER, "claims": 1}]
    assert "Restore it" in missing["hint"] and "name no file" not in missing["hint"]


# ---- 2. a read never deletes a second reading --------------------------------------------------------------------------

def _second_reading(tmp: Path) -> Path:
    src = tmp / "segunda.md"
    src.write_text("## Riego\n\nEl goteo hace posible el calabacín en verano.\n", encoding="utf-8")
    return src


def _write_second(eng: KGEngine, src: Path) -> None:
    out = eng.kg_write({"nodes": [n for n in NODES if n["id"] in ("goteo", "calabacin")],
                        "edges": [_e("goteo", "enables", "calabacin", "El goteo hace posible el calabacín en verano",
                                     src.name)]}, construction="segunda", source=str(src))
    assert out["dispositions"]["ACCEPTED"] == 3, out


def _second_notes(tmp: Path) -> "list[str]":
    return sorted(p.stem for p in (tmp / "project" / ".kg" / "constructions" / "segunda" / "canon").glob("*.md"))


def test_crossing_the_two_graphs_in_a_new_engine_keeps_the_second_reading(garden):
    eng, notes, tmp = garden
    _write_second(eng, _second_reading(tmp))
    same = eng.kg_generate(mechanism="ensemble", second_construction="segunda", k=5)
    assert "not written in this session" not in same["note"]
    restarted = _engine(tmp, notes)                                    # a resumed session, or the server started again
    out = restarted.kg_generate(mechanism="ensemble", second_construction="segunda", k=5)
    assert _second_notes(tmp) == ["calabacin", "goteo"]              # through 0.38.31: []
    assert "could not be built" not in out["note"]
    assert "not written in this session" in out["note"] and "last written 20" in out["note"]
    assert {(c["source"], c["target"]) for c in out["candidates"]} == {("goteo", "calabacin")}


def test_a_new_reading_still_starts_clean(garden):
    """The rule of M1: a session's first section or write drops what an earlier session left, also after a read."""
    eng, notes, tmp = garden
    src = _second_reading(tmp)
    _write_second(eng, src)
    for reads_first in (False, True):
        again = _engine(tmp, notes)
        if reads_first:
            again.kg_generate(mechanism="ensemble", second_construction="segunda", k=5)
        assert again.kg_section(src.name, 1, construction="segunda", source=str(src))["ok"]
        assert _second_notes(tmp) == []
        _write_second(again, src)
        assert _second_notes(tmp) == ["calabacin", "goteo"]          # the wave after it keeps what it wrote
        note = again.kg_generate(mechanism="ensemble", second_construction="segunda", k=5)["note"]
        assert "not written in this session" not in note


def test_a_write_without_a_source_starts_clean_too(garden):
    eng, notes, tmp = garden
    _write_second(eng, _second_reading(tmp))
    _engine(tmp, notes).kg_write({"nodes": [NODES[0]]}, construction="segunda")
    assert _second_notes(tmp) == ["compost"]


# ---- 3. a claim whose sentence was rewritten --------------------------------------------------------------------------

@pytest.fixture
def rewritten(garden):
    """The compost claim grounded, a second one unverified, and both sentences written again in other words."""
    eng, notes, tmp = garden
    _section(eng, "Suelo")
    _write(eng, _e("compost", "increases", "retencion-de-agua", COMPOST, FILE),
           _e("mantillo", "decreases", "malas-hierbas", REPEATED, FILE))
    assert eng.kg_ground(WET, "grounded", note="stated")["ok"]
    _edit(notes, COMPOST, REWRITTEN)
    return eng, notes, tmp


def test_the_extractor_sees_the_claim_whose_sentence_is_gone(rewritten):
    eng, _notes, _tmp = rewritten
    out = _section(eng, "Suelo")
    assert out["changed"]["new"] == [f"{REWRITTEN}."]
    assert WET not in {w["id"] for w in out["changed"]["written"]}   # its passage is not in the section any more
    assert out["spans_gone"] == [{"id": WET, "source": "compost", "relation": "increases",
                                  "target": "retencion-de-agua", "epistemic_state": "grounded", "span": COMPOST}]
    assert out["spans_gone_more"] == 0


def test_every_section_of_that_file_shows_it_and_no_other(rewritten):
    """The sentence may have moved to another section, a new one included."""
    eng, notes, _tmp = rewritten
    (notes / FILE).write_text((notes / FILE).read_text(encoding="utf-8")
                              + "\n## Arena\n\nLa arena con compost no se seca.\n", encoding="utf-8")
    assert [c["id"] for c in _section(eng, "Arena")["spans_gone"]] == [WET]      # not covered: no `changed`
    assert "changed" not in _section(eng, "Arena")
    assert "spans_gone" not in _section(eng, "Goteo", OTHER)
    assert "spans_gone" not in _section(eng, "Suelo", leads=True)


def test_nothing_gone_nothing_shown(garden):
    eng, _notes, _tmp = garden
    _write(eng, _e("compost", "increases", "retencion-de-agua", COMPOST, FILE))
    assert not {"spans_gone", "spans_gone_more"} & set(_section(eng, "Suelo"))


def test_rejected_and_obsolete_claims_are_not_shown(rewritten):
    eng, notes, _tmp = rewritten
    _write(eng, _e("sombra", "enables", "calabacin", SHADE, FILE))
    assert eng.kg_ground(FRUIT, "rejected", note="wrong-relation: it goes with it")["ok"]
    _edit(notes, SHADE, "En julio hace calor")
    assert [c["id"] for c in _section(eng, "Verano")["spans_gone"]] == [WET]
    eng.kg_ground_item(WET, terms="compost arena humedad")
    assert eng.kg_ground(WET, "obsolete", note="the note says something else now")["ok"]
    assert "spans_gone" not in _section(eng, "Verano")


def test_the_claims_nearest_to_the_section_come_first_and_the_rest_are_counted(rewritten, monkeypatch):
    eng, notes, _tmp = rewritten
    _edit(notes, REPEATED, "Cubrir el bancal ahorra trabajo de escarda")
    assert [c["id"] for c in _section(eng, "Suelo")["spans_gone"]][0] == WET     # «compost» is in the section
    monkeypatch.setattr(KGEngine, "SPANS_GONE_MAX", 1)
    out = _section(eng, "Suelo")
    assert [c["id"] for c in out["spans_gone"]] == [WET] and out["spans_gone_more"] == 1


def test_writing_the_grounded_one_again_moves_it_at_the_next_grounding(rewritten):
    """What the extractor's contract asks for: the same triple with the passage that states it now."""
    eng, _notes, _tmp = rewritten
    _section(eng, "Suelo")
    out = _write(eng, _e("compost", "increases", "retencion-de-agua", REWRITTEN, FILE))
    assert out["details"][0]["reason"] == "collapses-into-known-verdict"
    assert out["restated"] == [{"id": WET, "epistemic_state": "grounded", "source_file": FILE}]
    plan = eng.kg_ground_plan("", "")
    assert _rows(plan)[WET] == {"id": WET, "kind": "edge", "span_gone": True} and plan["queue"]["restated"] == 1
    item = eng.kg_ground_item(WET)
    assert item["span_gone"] and [p["span"] for p in item["restated"]["passages"]] == [REWRITTEN]
    assert eng.kg_ground(WET, "grounded", support_span=REWRITTEN, note="the rewritten sentence states it")["reanchored"]
    assert _edge(eng, WET).span == REWRITTEN and len(eng.canon.all_edges()) == 2
    assert eng.kg_ground_item(WET)["restated"] is None


def test_writing_the_unverified_one_again_moves_it_at_once(rewritten):
    eng, notes, _tmp = rewritten
    new = "Cubrir el bancal con mantillo ahorra escardar"
    _edit(notes, REPEATED, new)
    out = _write(eng, _e("mantillo", "decreases", "malas-hierbas", new, FILE))
    assert out["dispositions"]["ACCEPTED"] == 1 and "restated" not in out, out
    assert _edge(eng, edge_id("mantillo", "decreases", "malas-hierbas")).span == new


# ---- 4. a rejected claim the notes now state ----------------------------------------------------------------------------

@pytest.fixture
def rejected(garden):
    """`sombra enables calabacin`, rejected on a sentence that only says one goes with the other."""
    eng, notes, tmp = garden
    _section(eng, "Verano")
    _write(eng, _e("sombra", "enables", "calabacin", SHADE, FILE))
    assert eng.kg_ground(FRUIT, "rejected", note="wrong-relation: it only goes with it")["ok"]
    eng.kg_context()                                                 # the projection that sees the notes once
    return eng, notes, tmp


def _state_it(eng, notes, span=STATES_IT, title="Notas", name=FILE) -> dict:
    """The user writes a sentence that states the claim in another section, and an extractor reads and writes it."""
    _edit(notes, "El bancal mide cuatro metros.", f"El bancal mide cuatro metros.\n\n{span}.", name)
    _section(eng, title, name)
    return _write(eng, _e("sombra", "enables", "calabacin", span, name))


def test_the_claim_is_not_reopened_by_the_write_and_the_write_says_who_judges_it(rejected):
    eng, notes, _tmp = rejected
    out = _state_it(eng, notes)
    assert out["dispositions"]["QUARANTINED"] == 1 and out["details"][0]["reason"] == "collapses-into-known-failure"
    assert out["restated"] == [{"id": FRUIT, "epistemic_state": "rejected", "source_file": FILE}]
    edge = _edge(eng, FRUIT)
    assert edge.epistemic_state == EpistemicState.REJECTED and edge.span == SHADE     # verdicts are kg_ground's alone
    rec, = _restated(eng)
    assert rec["item"] == FRUIT and rec["span"] == STATES_IT and rec["source_file"] == FILE and rec["state"] == "rejected"


def test_the_projection_alone_would_not_have_brought_it_back(rejected):
    """The new sentence shares two words with the claim, one short of `projector.BEARING_WORDS`: the case of the run."""
    eng, notes, _tmp = rejected
    _edit(notes, "El bancal mide cuatro metros.", f"El bancal mide cuatro metros.\n\n{STATES_IT}.")
    assert eng.kg_context()["advisory"]["reexaminable_verdicts"] == []
    assert FRUIT not in _rows(eng.kg_ground_plan("", ""))


def test_the_next_ground_judges_it_on_that_passage(rejected):
    eng, notes, _tmp = rejected
    _state_it(eng, notes)
    assert eng.kg_build_plan("", "")["restated"] == {"claims": 1, "ids": [FRUIT]}
    plan = eng.kg_ground_plan("", "")
    assert _rows(plan) == {FRUIT: {"id": FRUIT, "kind": "edge", "reexamine": True}}
    assert plan["queue"]["reexaminable"] == 1 and plan["queue"]["restated"] == 1
    item = eng.kg_ground_item(FRUIT)
    passage, = item["restated"]["passages"]
    assert passage["span"] == STATES_IT and passage["source_file"] == FILE and passage["title"] == "Notas"
    assert passage["source"]["class"] == "own" and "support_span" in item["restated"]["rule"]
    held = eng.kg_ground(FRUIT, "grounded", support_span=STATES_IT, note="«permite» states it")
    assert held["held"] and held["move"], held                      # 0.33.0: another passage of its file, a move
    assert _rows(eng.kg_ground_plan("", "")) == {FRUIT: {"id": FRUIT, "kind": "edge", "confirm": True}}
    assert eng.kg_ground_item(FRUIT)["restated"] is None             # the second grounder judges the held passage
    done = eng.kg_ground(FRUIT, "grounded", support_span=STATES_IT, note="it does")
    assert done["confirmed"] and _edge(eng, FRUIT).epistemic_state == EpistemicState.GROUNDED
    assert _edge(eng, FRUIT).span == STATES_IT
    assert "restated" not in eng.kg_build_plan("", "") and _rows(eng.kg_ground_plan("", "")) == {}


def test_a_rejection_again_answers_it_and_the_same_passage_does_not_bring_it_back(rejected):
    eng, notes, _tmp = rejected
    _state_it(eng, notes)
    assert eng.kg_ground(FRUIT, "rejected", note="it says when it sets, not that it can grow")["ok"]
    assert _rows(eng.kg_ground_plan("", "")) == {} and eng.kg_ground_item(FRUIT)["restated"] is None
    again = _write(eng, _e("sombra", "enables", "calabacin", f"{STATES_IT}.", FILE))      # `--again` reads it again
    assert "restated" not in again and len(_restated(eng)) == 1
    assert _rows(eng.kg_ground_plan("", "")) == {}
    # another sentence that states it is another passage
    _edit(notes, f"{SHADE}.", f"{SHADE}.\n\n{STATES_IT_TOO}.")
    out = _write(eng, _e("sombra", "enables", "calabacin", STATES_IT_TOO, FILE))
    assert [r["id"] for r in out["restated"]] == [FRUIT] and FRUIT in _rows(eng.kg_ground_plan("", ""))


def test_a_passage_kept_and_not_judged_yet_is_told_again(rejected):
    eng, notes, _tmp = rejected
    _state_it(eng, notes)
    again = _write(eng, _e("sombra", "enables", "calabacin", STATES_IT, FILE))
    assert [r["id"] for r in again["restated"]] == [FRUIT] and len(_restated(eng)) == 1


@pytest.mark.parametrize("span", [SHADE, "La sombra acompaña al calabacín"])
def test_the_passage_it_was_judged_on_brings_nothing_back(rejected, span):
    eng, _notes, _tmp = rejected
    out = _write(eng, _e("sombra", "enables", "calabacin", span, FILE))
    assert out["dispositions"]["QUARANTINED"] == 1 and "restated" not in out
    assert _restated(eng) == [] and _rows(eng.kg_ground_plan("", "")) == {}


def test_another_cut_of_the_paragraph_it_was_judged_on_brings_nothing_back(garden):
    """Its grounder judged the claim with its section in view, so the rest of that paragraph is no new passage."""
    eng, notes, _tmp = garden
    _edit(notes, f"{SHADE}.", f"{SHADE}. Las hojas del calabacín crecen con la sombra de la tarde.")
    _write(eng, _e("sombra", "enables", "calabacin", SHADE, FILE))
    assert eng.kg_ground(FRUIT, "rejected", note="wrong-relation")["ok"]
    out = _write(eng, _e("sombra", "enables", "calabacin",
                         "Las hojas del calabacín crecen con la sombra de la tarde", FILE))
    assert out["dispositions"]["QUARANTINED"] == 1 and "restated" not in out


def test_a_passage_that_leaves_the_notes_is_dropped(rejected):
    eng, notes, _tmp = rejected
    _state_it(eng, notes)
    _edit(notes, f"{STATES_IT}.", "Nada más.")
    assert eng.kg_ground_item(FRUIT)["restated"] is None and _rows(eng.kg_ground_plan("", "")) == {}


def test_a_passage_in_another_note_grounds_it_beside_its_own(rejected):
    eng, notes, _tmp = rejected
    _edit(notes, f"{DRIP}.", f"{DRIP}.\n\n{OTHER_STATES_IT}.", OTHER)
    _section(eng, "Goteo", OTHER)
    out = _write(eng, _e("sombra", "enables", "calabacin", OTHER_STATES_IT))       # names no file: the engine does
    assert out["restated"] == [{"id": FRUIT, "epistemic_state": "rejected", "source_file": OTHER}]
    assert FRUIT in _rows(eng.kg_ground_plan("", ""))
    done = eng.kg_ground(FRUIT, "grounded", support_span=OTHER_STATES_IT, note="«hace posible» states it")
    assert done["ok"] and not done.get("held"), done
    assert _edge(eng, FRUIT).epistemic_state == EpistemicState.GROUNDED and _edge(eng, FRUIT).span == SHADE


def test_a_failed_claim_and_a_grounded_one_with_its_passage_in_place_are_left_alone(garden):
    eng, notes, _tmp = garden
    _write(eng, _e("sombra", "enables", "calabacin", SHADE, FILE),
           _e("compost", "increases", "retencion-de-agua", COMPOST, FILE),
           _e("compost", "attacked_by", "sombra", REPEATED, FILE))
    assert eng.kg_ground(FRUIT, "failed", note="refuted")["ok"]
    assert eng.kg_ground(WET, "grounded", note="stated")["ok"]
    _edit(notes, "El bancal mide cuatro metros.", f"El bancal mide cuatro metros.\n\n{STATES_IT}.\n\n{REWRITTEN}.")
    out = _write(eng, _e("sombra", "enables", "calabacin", STATES_IT, FILE),
                 _e("compost", "increases", "retencion-de-agua", REWRITTEN, FILE))
    assert out["dispositions"]["QUARANTINED"] == 2 and "restated" not in out
    assert _restated(eng) == []


def test_an_obsolete_claim_comes_back_on_it(rewritten):
    eng, notes, _tmp = rewritten
    eng.kg_ground_item(WET, terms="compost arena humedad")
    assert eng.kg_ground(WET, "obsolete", note="nothing states it now")["ok"]
    assert WET not in _rows(eng.kg_ground_plan("", ""))
    new = "Echar compost hace que la arena no se seque"
    _edit(notes, "El bancal mide cuatro metros.", f"El bancal mide cuatro metros.\n\n{new}.")
    out = _write(eng, _e("compost", "increases", "retencion-de-agua", new, FILE))
    assert out["restated"] == [{"id": WET, "epistemic_state": "obsolete", "source_file": FILE}]
    plan = eng.kg_ground_plan("", "")
    assert _rows(plan)[WET] == {"id": WET, "kind": "edge", "reexamine": True}
    assert plan["queue"]["obsolete_returned"] == 1 and plan["queue"]["restated"] == 1
    assert eng.kg_ground(WET, "grounded", support_span=new, note="it does")["reanchored"]
    assert _edge(eng, WET).span == new


def test_a_flag_and_a_restatement_are_one_item(rejected):
    """New text that shares three of the claim's words flags it (0.37.2); the extractor's passage adds to that."""
    eng, notes, _tmp = rejected
    long = "En las tardes de julio la sombra permite que cuaje el calabacín"
    _state_it(eng, notes, long)
    flags = [f["item_id"] for f in eng.kg_context()["advisory"]["reexaminable_verdicts"]]
    plan = eng.kg_ground_plan("", "")
    assert flags == [FRUIT] and plan["queue"]["reexaminable"] == 1 and plan["queue"]["restated"] == 1
    item = eng.kg_ground_item(FRUIT)
    assert item["restated"]["passages"][0]["span"] == long and item["reexamine"]["reason"] == "span-file-changed-since-judged"


def test_the_records_are_read_with_no_projection_and_none_is_no_cost(rejected):
    eng, _notes, _tmp = rejected
    assert eng._open_restated() == {} and "restated" not in eng.kg_build_plan("", "")
    assert eng.kg_ground_item(FRUIT)["restated"] is None


# ---- 5. the texts ---------------------------------------------------------------------------------------------------------

def test_no_text_says_a_pinned_idea_comes_back_in_every_pass():
    for rel in ("commands/kg-diverge.md", "docs/COMMANDS.md"):
        text = _read(rel)
        assert "comes back in every `/burgess:kg-ground` pass" not in text, rel
        assert "every `/burgess:kg-ground` pass judges it again" not in text, rel
        assert "waits, out of later passes, until a source that bears on it is registered or changes" in text, rel


def test_the_contracts_state_the_new_rules():
    extractor = _read("agents/extractor.md")
    assert "Never write the claim under new node ids because the new sentence uses other words" in extractor
    assert "`source_file` is the basename you were given, on **every** edge" in extractor
    assert "lists the claim in `restated`" in extractor
    grounder = _read("agents/grounder.md")
    assert "## A judged claim an extraction read elsewhere (0.38.32)" in grounder
    assert "That it wrote the claim is no evidence for it" in grounder
    build = _read("commands/kg-build.md")
    assert "`restated` from the last plan" in build and "never new nodes for it" in build
    ground = _read("commands/kg-ground.md")
    assert "`queue.restated`" in ground and "Never tell the user to restore a file for those" in ground
