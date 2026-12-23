"""0.38.17: a rejected item flagged for re-examination is shown the new paragraphs that raised its flag.

The projector flags a rejected node or span-less edge when a new paragraph of a changed source shares three of its
words (0.24.5; new text only since 0.37.1). Through 0.38.16 its grounder was shown `reexamine.context`, the three
sections of the whole file that share the most of its words: old text, which the rejection had judged, can outrank
the new paragraph, and the paragraph that raised the flag never reaches the grounder. The flag knew nothing of it, so
nothing else could show it.

Seen first in the field ground of 2026-12-06 on prueba-burgess: all 8 source-set flags were shown the rewritten MVP
passage, because it ranked high in its file. It did not have to.

Now the flag stores the digests of the units that raised it (`projector.REEX_UNITS`, at most six a file, never
shown in the advisory), and `kg_ground_item` gives `reexamine.new_text`: those paragraphs as the file reads now, with
`new_text_total`. A flag raised before this release, or by a file read whole, names none, and `context` stays.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from kg_engine.buildplan import unit_digest
from kg_engine.canon import READ_SECTIONS
from kg_engine.model import edge_id
from kg_engine.projector import REEX_MARK, REEX_UNITS, REEX_UNITS_MAX, Projector

from test_fix_edit_wakes_new_text import (BEARING, COSTES, FILE, OTHER, UNRELATED, _build, _edit, _forget_units,
                                          _rejected_idea, rig)  # noqa: F401 — rig is a fixture

REPO = Path(__file__).resolve().parents[1]
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
ARCH = (REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
GROUNDER = (REPO / "agents" / "grounder.md").read_text(encoding="utf-8")

SECOND = "Cada agente decide solo cuándo pasar el token de mano en mano, sin esperar a un coordinador."


def _reexamine(e, eid: str, kind: str = "edge") -> dict:
    e.kg_context(query="")
    return e.kg_ground_item(eid, kind)["reexamine"]


def _stored(e) -> "dict[str, dict]":
    return {f["item_id"]: f for f in e.projector._read_meta()["reexaminable_verdicts"]}


def test_the_grounder_is_shown_the_paragraph_that_raised_the_flag(rig):
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    reex = _reexamine(e, eid)
    assert reex["reason"] == "source-set-changed-since-judged"
    assert [(t["source_file"], t["section"], t["title"], t["excerpt"]) for t in reex["new_text"]] == [
        (FILE, 3, "Costes", BEARING)]
    assert reex["new_text_total"] == 1
    assert set(reex["new_text"][0]["matched"]) >= {"agentes", "token", "mano"}
    assert reex["new_text"][0]["source"]["usable"] is True
    assert reex["context"]["sections"]   # the file's sections that share its words stay


def test_a_new_section_is_shown_before_any_build_reads_it(rig):
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _edit(notes, f"## Costes\n{COSTES}\n", f"## Costes\n{COSTES}\n\n## Coordinación\n{BEARING}\n")
    reex = _reexamine(e, eid)
    assert [(t["section"], t["title"], t["excerpt"]) for t in reex["new_text"]] == [(4, "Coordinación", BEARING)]


def test_old_text_that_outranks_the_new_paragraph_no_longer_hides_it(rig):
    """The gap: three old sections share all four of the idea's words, the new paragraph three of them. The context
    shows three sections, all old; the flag was raised by the fourth."""
    e, notes = rig
    old = ("## Uno\nLos agentes sin coordinador pasan un token de mano en mano.\n\n"
           "## Dos\nUn token pasa de mano en mano entre agentes, y ningún coordinador lo asigna.\n\n"
           "## Tres\nSin coordinador, el token va de mano en mano y los agentes esperan su turno.\n\n"
           "## Cuatro\nLas pruebas se ejecutan cada noche.\n")
    (notes / FILE).write_text(old, encoding="utf-8")
    e.kg_context(query="")
    eid = _rejected_idea(e)
    new = "Las pruebas se ejecutan cada noche.\n\nLos agentes se pasan el token de mano en mano en las pruebas."
    _edit(notes, "Las pruebas se ejecutan cada noche.", new)
    reex = _reexamine(e, eid)
    assert [s["title"] for s in reex["context"]["sections"]] == ["Uno", "Dos", "Tres"]
    assert [(t["title"], t["excerpt"]) for t in reex["new_text"]] == [
        ("Cuatro", "Los agentes se pasan el token de mano en mano en las pruebas.")]


def test_the_paragraphs_are_stored_with_the_flag_and_never_shown(rig):
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    e.kg_context(query="")
    assert _stored(e)[eid][REEX_UNITS] == {FILE: [unit_digest(BEARING)]}
    shown = e.kg_context()["advisory"]["reexaminable_verdicts"]
    assert [f["item_id"] for f in shown] == [eid]
    assert all(REEX_UNITS not in f and REEX_MARK not in f for f in shown)


def test_an_edit_that_bears_again_adds_its_paragraph(rig):
    """A fresh flag for an item already flagged adds its files (0.22.4), and now its paragraphs, the newest first."""
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    e.kg_context(query="")
    (notes / OTHER).write_text(f"## Otra\n{SECOND}\n", encoding="utf-8")
    e.kg_context(query="")
    assert _stored(e)[eid]["files"] == sorted([FILE, OTHER])
    assert _stored(e)[eid][REEX_UNITS] == {FILE: [unit_digest(BEARING)], OTHER: [unit_digest(SECOND)]}
    reex = _reexamine(e, eid)
    assert sorted(t["excerpt"] for t in reex["new_text"]) == sorted([BEARING, SECOND])
    assert reex["new_text_total"] == 2


def test_a_paragraph_rewritten_since_leaves_the_view(rig):
    """The flag stands until a verdict answers it; a paragraph the user rewrote again is no longer in its file, and
    the view shows none rather than text the file no longer holds."""
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    e.kg_context(query="")
    _edit(notes, BEARING, UNRELATED.replace("El coste", "Al final, el coste"))
    reex = _reexamine(e, eid)
    assert reex["reason"] == "source-set-changed-since-judged"
    assert reex["new_text"] is None and reex["new_text_total"] == 0
    assert reex["context"] is not None


def test_a_flagged_node_is_shown_its_paragraph_too(rig):
    e, notes = rig
    _build(e)
    e.kg_propose({"nodes": [{"id": "reparto-sin-coordinador", "label": "Reparto sin coordinador",
                             "node_type": "claim",
                             "body": "Los agentes se reparten el trabajo pasando un token de mano en mano."}]})
    assert e.kg_ground("reparto-sin-coordinador", "rejected", kind="node",
                       note="no-support: no section says there is no coordinator")["ok"]
    e.kg_context(query="")
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    reex = _reexamine(e, "reparto-sin-coordinador", "node")
    assert [t["excerpt"] for t in reex["new_text"]] == [BEARING]


def _drop_units(e) -> None:
    """The stored flags as 0.38.16 wrote them: no units."""
    meta = e.projector._read_meta()
    flags = [{k: v for k, v in f.items() if k != REEX_UNITS} for f in meta["reexaminable_verdicts"]]
    con = sqlite3.connect(e.projector.db_path)
    con.execute("UPDATE meta SET value=? WHERE key='reexaminable_verdicts'", (json.dumps(flags),))
    con.commit()
    con.close()


def test_a_flag_from_before_names_no_paragraph_and_keeps_its_context(rig):
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    e.kg_context(query="")
    _drop_units(e)
    reex = e.kg_ground_item(eid, "edge")["reexamine"]
    assert reex["new_text"] is None and reex["new_text_total"] == 0
    assert reex["context"]["sections"]


def test_a_file_read_whole_names_no_paragraph(rig):
    """With no units stored and no ledger, the changed file is read whole: nothing tells its new text from its old."""
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _forget_units(e)
    (e.canon.root / READ_SECTIONS).unlink()
    _edit(notes, COSTES, UNRELATED)
    e.kg_context(query="")
    assert REEX_UNITS not in _stored(e)[eid]
    assert _reexamine(e, eid)["new_text"] is None


def test_a_claim_of_the_edited_note_keeps_its_own_view(rig):
    """A span-file flag names no paragraph: its grounder judges its span in its own context, and since_rejection."""
    e, notes = rig
    _build(e)
    eid = edge_id("cache", "grounds", "coste-por-ejecucion")
    assert e.kg_ground(eid, "rejected", note="wrong-relation: caching lowers the cost, it does not ground it")["ok"]
    e.kg_context(query="")
    _edit(notes, COSTES, f"{COSTES}\n\nLas llamadas se agrupan por lotes.")
    reex = _reexamine(e, eid)
    assert reex["reason"] == "span-file-changed-since-judged"
    assert reex["new_text"] is None and reex["context"] is None
    assert REEX_UNITS not in _stored(e)[eid]


def test_the_units_merge_keeps_each_digest_once_and_at_most_six_a_file():
    first = {FILE: ["a", "b"], OTHER: ["x"]}
    second = {FILE: ["b", "c", "d", "e", "f", "g", "h"]}
    merged = Projector.merge_flag_units(first, second)
    assert merged == {FILE: ["a", "b", "c", "d", "e", "f"], OTHER: ["x"]}
    assert len(merged[FILE]) == REEX_UNITS_MAX
    assert Projector.merge_flag_units(None, {}) == {}


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_grounder_and_the_reference_state_it():
    assert "`new_text`, the new paragraphs that raised the flag (0.38.17)" in _flat(GROUNDER)
    assert "`new_text` (0.38.17), the new paragraphs of those files that raised the flag" in _flat(TOOLS)
    assert "its grounder is shown the new paragraphs that raised it (0.38.17" in _flat(ARCH)
