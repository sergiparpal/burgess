"""0.37.1: an edited note wakes a waiting item, and flags a rejected one, by the text it gained, not its whole text.

Field project `prueba-burgess`, 2026-12-06. Two sentences of a 59 KB note were rewritten to fix a contradiction (the
hidden test set was "checked every few iterations" in one place and "looked at only at the end" in another). Read on a
copy of the project, the next `/burgess:kg-ground` would have sent 197 items to grounders:
- 112 of the 120 ideas waiting for a source woke. An edited note was a usable file the ideas had not been judged
  against, and `KGEngine._new_source_wakes` tested the whole note: any idea sharing three words with any of its
  paragraphs woke, each by a paragraph that had been there when it was judged. An earlier pass on the field had
  re-judged 76 ideas woken that way, and all 76 were recorded unsupported again.
- 78 rejected items were flagged for re-examination. 66 were nodes and span-less edges, flagged by the same whole-file
  test in the projector (`_reexaminable_verdicts`). 12 were claims quoting the note, which an edit of their own file
  flags by design (0.14.4).

Now the wake reads an edited note's new text: the paragraphs no build has read and those a build read first after the
idea was recorded (`buildplan.unread_units`, the ledger of sections read). A note counts as edited when the idea's
record lists an old hash of it. The projector stores each file's paragraphs by digest (`source_file_units`), and the
source-set flag reads only the paragraphs no file held at the previous projection. An index from before 0.37.1 reads
the ledger instead. On the copy: 3 ideas wake, 20 items are flagged (the 12 claims of the note and 8 others), and the
pass holds 30 items.

0.37.2 stores the ledger's own units instead of paragraphs (`source_units`), and holds the 12 claims of the note to
the text the edit bears on them: tests/test_fix_span_file_new_text.py.
"""
from __future__ import annotations

import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from kg_engine import projector as projector_mod
from kg_engine import server as server_mod
from kg_engine.buildplan import file_units, unit_digest
from kg_engine.canon import READ_SECTIONS
from kg_engine.model import Node, Provenance, edge_id
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
ARCH = (REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")

FILE = "notas.md"
OTHER = "otra.md"
FABRICA = "La fábrica de software verifica cada cambio con pruebas automáticas."
REPARTO = "Los agentes se reparten las tareas con un token que pasa de mano en mano."
COSTES = "El coste por ejecución baja cuando se cachean los resultados."
NOTE = f"# Notas\n\n## Fábrica\n{FABRICA}\n\n## Reparto\n{REPARTO}\n\n## Costes\n{COSTES}\n"
# an edit with none of the idea's words, and one that states it
UNRELATED = "El coste por ejecución baja cuando se cachean los resultados y se agrupan las llamadas."
BEARING = "Sin coordinador central, los agentes se reparten el trabajo pasando un token de mano en mano."
OTHER_TEXT = "## Otra\nLa caché del compilador acelera las compilaciones repetidas.\n"

PIN = "idea-reparto-sin-coordinador-c4l"
PIN_TEXT = "Los agentes se reparten las tareas pasando un token de mano en mano, sin coordinador central."


class Clock:
    """`utcnow` for the engine and the projector, one minute apart on each call: a record, a read and a projection
    each get a time of their own, as they do in a session, and never share a second."""

    def __init__(self) -> None:
        self.t = datetime(2026, 12, 6, 10, 0, 0, tzinfo=timezone.utc)

    def __call__(self) -> str:
        self.t += timedelta(minutes=1)
        return self.t.isoformat(timespec="seconds")


@pytest.fixture
def rig(tmp_path, monkeypatch):
    clock = Clock()
    monkeypatch.setattr(server_mod, "utcnow", clock)
    monkeypatch.setattr(projector_mod, "utcnow", clock)
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / FILE).write_text(NOTE, encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    return e, notes


def _edit(notes: Path, old: str, new: str, name: str = FILE) -> None:
    path = notes / name
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def _build(e: KGEngine) -> None:
    """A /burgess:kg-build of the note, one extractor per section: each reads its section and writes one claim
    quoting it, which records the section in the ledger of sections read."""
    claims = [("fabrica", "verificacion", FABRICA, 1), ("agentes", "reparto-de-tareas", REPARTO, 2),
              ("cache", "coste-por-ejecucion", COSTES, 3)]
    for source, target, span, section in claims:
        assert e.kg_section(FILE, section)["ok"]
        out = e.kg_write({"nodes": [{"id": source, "label": source, "node_type": "primitive", "body": source},
                                    {"id": target, "label": target, "node_type": "primitive", "body": target}],
                          "edges": [{"source": source, "target": target, "relation": "grounds",
                                     "span": span.rstrip("."), "source_file": FILE}]})
        assert out["dispositions"]["REJECTED"] == 0, out
    assert sorted({ln["title"] for ln in _ledger(e)}) == ["Costes", "Fábrica", "Reparto"]


def _rebuild_costes(e: KGEngine, span: str) -> None:
    """The extractor of the Costes section, after an edit: it reads the section and writes what is new there."""
    assert e.kg_section(FILE, 3)["ok"]
    out = e.kg_write({"nodes": [{"id": "agentes", "label": "agentes", "node_type": "primitive", "body": "agentes"},
                                {"id": "token", "label": "token", "node_type": "primitive", "body": "token"}],
                      "edges": [{"source": "agentes", "target": "token", "relation": "grounds",
                                 "span": span.rstrip("."), "source_file": FILE}]})
    assert out["dispositions"]["REJECTED"] == 0, out


def _ledger(e: KGEngine) -> "list[dict]":
    path = e.canon.root / READ_SECTIONS
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def _pin(e: KGEngine) -> None:
    """The idea a grounder judged and recorded as waiting for a source."""
    e.canon.write_nodes([Node(id=PIN, label=PIN_TEXT[:60] + "...", node_type="claim",
                              provenance=Provenance.HYPOTHESIZED,
                              body=PIN_TEXT + "\n\n[diverge] pinned candidate=c4l brief=reparto")], message="pin")
    assert e.kg_record_unsupported(PIN, "node", "no source states it without a coordinator")["ok"]


def _queued(e: KGEngine) -> "list[str]":
    """The nodes the next pass judges: the claims a build wrote are queued too, and are not what this is about."""
    return [i["id"] for b in e.kg_ground_plan()["batches"] for i in b if i.get("kind") == "node"]


def _waiting(e: KGEngine) -> int:
    return e.kg_ground_plan()["queue"]["unsupported_waiting"]


# ---- an idea waiting for a source ----------------------------------------------------------------------------

def test_the_idea_shares_words_with_an_old_paragraph_and_waits(rig):
    e, _ = rig
    _build(e)
    _pin(e)
    assert _queued(e) == [] and _waiting(e) == 1


def test_an_edit_elsewhere_in_the_note_leaves_the_idea_waiting(rig):
    """The field case: through 0.37.0 the edited note was tested whole, and the old Reparto paragraph woke it."""
    e, notes = rig
    _build(e)
    _pin(e)
    _edit(notes, COSTES, UNRELATED)
    assert _queued(e) == [] and _waiting(e) == 1


def test_an_edit_that_states_the_idea_wakes_it(rig):
    e, notes = rig
    _build(e)
    _pin(e)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    assert _queued(e) == [PIN]


def test_text_a_build_read_after_the_record_still_wakes_it(rig):
    """Once a build has read the new paragraph the ledger holds it, and it is new to the idea all the same: the
    build read it first after the idea was recorded."""
    e, notes = rig
    _build(e)
    _pin(e)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    _rebuild_costes(e, BEARING)
    assert unit_digest(BEARING) in {u for ln in _ledger(e) for u in ln["units"]}
    assert _queued(e) == [PIN]


def test_text_read_before_the_record_does_not_wake_it_again(rig):
    """The idea was judged with the paragraph in the note: an unrelated edit later does not bring it back."""
    e, notes = rig
    _build(e)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    _rebuild_costes(e, BEARING)
    _pin(e)
    _edit(notes, FABRICA, FABRICA.replace("automáticas", "automáticas y revisión"))
    assert _queued(e) == [] and _waiting(e) == 1


def test_a_note_added_since_the_record_is_read_whole(rig):
    e, notes = rig
    _build(e)
    _pin(e)
    (notes / OTHER).write_text(f"## Otra\n{BEARING}\n", encoding="utf-8")
    assert _queued(e) == [PIN]


def test_a_note_a_looser_policy_made_usable_is_read_whole(rig):
    """The note was in the folder all along, below the required level, and the idea was judged without it. A
    paragraph of it that was there then is new to the idea: nothing it was judged against is gone."""
    e, notes = rig
    (notes / OTHER).write_text(f"## Otra\n{BEARING}\n", encoding="utf-8")
    assert e.kg_source_set(OTHER, level=5)["ok"]
    _build(e)
    assert e.kg_section(OTHER, 1)["ok"]
    assert e.kg_write({"nodes": [{"id": "agentes", "label": "agentes", "node_type": "primitive", "body": "a"},
                                 {"id": "token", "label": "token", "node_type": "primitive", "body": "t"}],
                       "edges": [{"source": "agentes", "target": "token", "relation": "grounds",
                                  "span": BEARING.rstrip("."), "source_file": OTHER}]})["dispositions"]["REJECTED"] == 0
    _pin(e)
    assert _queued(e) == []
    assert e.kg_source_set(OTHER, level=4)["ok"]
    assert _queued(e) == [PIN]


def test_more_new_notes_than_old_texts_gone_are_all_read_whole(rig):
    """A note edited and a note made usable at once: one old text is gone for two notes new to the record, so the
    engine cannot tell which one was edited, and reads both whole, as through 0.37.0. The edit bears on nothing;
    the note's old Reparto paragraph wakes the idea."""
    e, notes = rig
    (notes / OTHER).write_text(OTHER_TEXT, encoding="utf-8")
    assert e.kg_source_set(OTHER, level=5)["ok"]
    _build(e)
    assert e.kg_section(OTHER, 1)["ok"]
    assert e.kg_write({"nodes": [{"id": "cache-del-compilador", "label": "caché", "node_type": "primitive", "body": "c"},
                                 {"id": "compilaciones", "label": "compilaciones", "node_type": "primitive", "body": "c"}],
                       "edges": [{"source": "cache-del-compilador", "target": "compilaciones", "relation": "grounds",
                                  "span": "La caché del compilador acelera las compilaciones repetidas",
                                  "source_file": OTHER}]})["dispositions"]["REJECTED"] == 0
    _pin(e)
    _edit(notes, COSTES, UNRELATED)
    assert _queued(e) == []
    assert e.kg_source_set(OTHER, level=4)["ok"]
    assert _queued(e) == [PIN]


def test_without_the_ledger_an_edited_note_is_read_whole(rig):
    e, notes = rig
    _build(e)
    _pin(e)
    (e.canon.root / READ_SECTIONS).unlink()
    _edit(notes, COSTES, UNRELATED)
    assert _queued(e) == [PIN]


def test_a_section_no_build_has_read_wakes_nothing_until_one_does(rig):
    """A new section is not in the ledger: a build leaves some sections out for good, so a section no build has
    read is not new text yet. Once the build reads it, it is."""
    e, notes = rig
    _build(e)
    _pin(e)
    _edit(notes, f"## Costes\n{COSTES}\n", f"## Costes\n{COSTES}\n\n## Coordinación\n{BEARING}\n")
    assert _queued(e) == []
    assert e.kg_section(FILE, 4)["ok"]
    assert e.kg_write({"nodes": [{"id": "agentes", "label": "agentes", "node_type": "primitive", "body": "a"},
                                 {"id": "token", "label": "token", "node_type": "primitive", "body": "t"}],
                       "edges": [{"source": "agentes", "target": "token", "relation": "grounds",
                                  "span": BEARING.rstrip("."), "source_file": FILE}]})["dispositions"]["REJECTED"] == 0
    assert _queued(e) == [PIN]


def test_find_and_the_registration_report_agree_with_the_plan(rig):
    """`kg_source_find` lists the items still waiting, and `kg_source_add`'s `comes_back` compares what waits before
    and after (`_waiting_items`): both read the same test as the plan."""
    e, notes = rig
    _build(e)
    _pin(e)
    _edit(notes, COSTES, UNRELATED)
    assert [w["id"] for w in e.kg_source_find()["items"]] == [PIN]
    assert e._waiting_items() == {("node", PIN)}


# ---- a rejected item and the re-examination flags -----------------------------------------------------------------

def _rejected_idea(e: KGEngine) -> str:
    """A rejected span-less edge whose two ends share the old Reparto paragraph's words, projected once, so the
    next change of the note is a change."""
    e.kg_propose({"edges": [{"source": "agentes-sin-coordinador", "target": "token-de-mano-en-mano",
                             "relation": "bridges"}]})
    eid = edge_id("agentes-sin-coordinador", "bridges", "token-de-mano-en-mano")
    assert e.kg_ground(eid, "rejected", note="no-support: the notes never join them")["ok"]
    e.kg_context(query="")
    return eid


def _flagged(e: KGEngine) -> "dict[str, str]":
    e.kg_context(query="")
    return {f["item_id"]: f["reason"] for f in e.kg_context()["advisory"]["reexaminable_verdicts"]}


def test_an_edit_elsewhere_flags_no_rejected_idea(rig):
    """Through 0.37.0 the changed note was tested whole, and its old Reparto paragraph flagged the idea."""
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _edit(notes, COSTES, UNRELATED)
    assert eid not in _flagged(e)


def test_a_new_paragraph_that_bears_on_it_flags_it(rig):
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    assert _flagged(e).get(eid) == "source-set-changed-since-judged"


def test_a_new_section_flags_it_before_any_build_reads_it(rig):
    """The projection knows the paragraphs the previous one saw, so a section no build has read is new text too."""
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _edit(notes, f"## Costes\n{COSTES}\n", f"## Costes\n{COSTES}\n\n## Coordinación\n{BEARING}\n")
    assert _flagged(e).get(eid) == "source-set-changed-since-judged"


def test_a_paragraph_moved_from_another_note_is_not_new(rig):
    """A paragraph is known by its text: cut from one note and pasted into another, it is no new text, as a renamed
    file is not (review-r8-12)."""
    e, notes = rig
    (notes / OTHER).write_text(f"## Otra\n\n{BEARING}\n", encoding="utf-8")
    _build(e)
    eid = _rejected_idea(e)
    _edit(notes, f"## Otra\n\n{BEARING}\n", "## Otra\n\nNada más.\n", name=OTHER)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    assert eid not in _flagged(e)


def test_a_rejected_claim_of_the_edited_note_keeps_its_own_rule(rig):
    """A claim quoting the note keeps its own rule (`_span_file_bears`): an edit of its own section flags it. Through
    0.37.1 an edit anywhere in its file did (0.14.4); 0.37.2 narrowed it (tests/test_fix_span_file_new_text.py)."""
    e, notes = rig
    _build(e)
    eid = edge_id("cache", "grounds", "coste-por-ejecucion")
    assert e.kg_ground(eid, "rejected", note="wrong-relation: caching lowers the cost, it does not ground it")["ok"]
    e.kg_context(query="")
    _edit(notes, COSTES, f"{COSTES}\n\nLas llamadas se agrupan por lotes.")
    assert _flagged(e).get(eid) == "span-file-changed-since-judged"


def test_the_index_keeps_each_files_units(rig):
    """The ledger's own units since 0.37.2 (a paragraph, a list item, a table row); 0.37.1 kept paragraphs."""
    e, _ = rig
    _build(e)
    e.kg_context(query="")
    stored = e.projector._read_meta()["source_units"]
    assert stored[FILE] == sorted({d for _s, _u, d in file_units(NOTE)})


def _forget_units(e: KGEngine) -> None:
    """The index as 0.37.0 wrote it: no units stored."""
    import sqlite3
    con = sqlite3.connect(e.projector.db_path)
    con.execute("DELETE FROM meta WHERE key='source_units'")
    con.commit()
    con.close()
    assert "source_units" not in e.projector._read_meta()


def test_an_index_from_before_reads_the_ledger(rig):
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _forget_units(e)
    _edit(notes, COSTES, UNRELATED)
    assert eid not in _flagged(e)


def test_an_index_from_before_still_flags_a_new_paragraph(rig):
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _forget_units(e)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    assert _flagged(e).get(eid) == "source-set-changed-since-judged"


def test_an_index_from_before_without_a_ledger_reads_the_whole_file(rig):
    e, notes = rig
    _build(e)
    eid = _rejected_idea(e)
    _forget_units(e)
    (e.canon.root / READ_SECTIONS).unlink()
    _edit(notes, COSTES, UNRELATED)
    assert _flagged(e).get(eid) == "source-set-changed-since-judged"


# ---- the reference -------------------------------------------------------------------------------------------

def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_reference_and_the_architecture_state_the_rule():
    assert "An edited note wakes an item only by the text it gained since the item was recorded (0.37.1" in _flat(TOOLS)
    assert "the text no file held at the previous projection (0.37.1" in _flat(ARCH)
