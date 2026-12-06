"""0.37.2: an edit of a note flags a rejected claim quoting it only where the edit bears on the claim.

Field project `prueba-burgess`, 2026-12-06. Two sentences of a 59 KB note were rewritten (a paragraph of one of its
phases, an item of a numbered list), and every rejected or failed claim quoting the note was flagged for
re-examination: 12, by the rule of 0.14.4 (the context a verdict read may have changed, so any change to the file a
claim quotes flags it). A grounder confirmed all 12 rejections. Ten of them quote sections the edit did not touch,
and its new text shares no three words of what they claim with any of them.

Now a change to that file flags such a claim (`Projector._span_file_bears`) when
- its span is no longer in the file;
- new text lies in the section that holds its span, the context its verdict read and the one its grounder is shown;
- or new text anywhere in the file shares three of the words of what it claims (`BEARING_WORDS`, the bar a node or a
  span-less edge is flagged at).
On a copy of the project, the edit flags 2 of the 12: the claim whose span it removed, and the one whose span lies in
the list item it rewrote.

New text is told by units, as the ledger of sections read tells it: a paragraph, a list item, a table row. 0.37.1
told it by paragraphs, and the numbered list, with no blank line between its items, was one: rewriting one item made
the whole list new, and its old items met two other claims' bar with «puede», «ejemplos» and «modelo». A projection
stores its files' units (`source_units`); an index holding 0.37.1's paragraphs (`source_file_units`) reads the ledger
once, as an index from before 0.37.1 does.
"""
from __future__ import annotations

import json
import sqlite3
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from kg_engine import projector as projector_mod
from kg_engine import server as server_mod
from kg_engine.buildplan import file_units, unit_digest
from kg_engine.canon import READ_SECTIONS
from kg_engine.groundplan import text_units
from kg_engine.model import edge_id
from kg_engine.projector import Projector
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
ARCH = (REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")

FILE = "notas.md"
FABRICA = "La fábrica de software verifica cada cambio con pruebas automáticas."
PASOS = ("1. Los agentes se pasan un token de mano en mano.\n"
         "2. Cada agente anota lo que hizo.\n"
         "3. El informe se revisa cada semana.")
COSTES = "El coste por ejecución baja cuando se cachean los resultados."
LOTES = "Las llamadas se agrupan por lotes."
NOTE = f"# Notas\n\n## Fábrica\n{FABRICA}\n\n## Pasos\n{PASOS}\n\n## Costes\n{COSTES}\n\n{LOTES}\n"

# the rejected claim, quoting the Costes section, and a rejected idea with no span
CLAIM = edge_id("cache", "grounds", "coste-por-ejecucion")
IDEA = edge_id("agentes-sin-coordinador", "bridges", "token-de-mano-en-mano")
SPAN_FILE = "span-file-changed-since-judged"
SOURCE_SET = "source-set-changed-since-judged"


class Clock:
    """`utcnow` for the engine and the projector, one minute apart on each call: a read and a projection each get a
    time of their own, as they do in a session, and never share a second."""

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
    _build(e)
    return e, notes


def _build(e: KGEngine) -> None:
    """A /burgess:kg-build of the note, one extractor per section, each writing one claim quoting its section, then the
    claim of the Costes section and a span-less idea rejected, and the index projected: the next change of the note
    is a change."""
    claims = [("fabrica", "verificacion", FABRICA, 1),
              ("agentes", "token", "Los agentes se pasan un token de mano en mano", 2),
              ("cache", "coste-por-ejecucion", COSTES, 3)]
    for source, target, span, section in claims:
        assert e.kg_section(FILE, section)["ok"]
        out = e.kg_write({"nodes": [{"id": source, "label": source, "node_type": "primitive", "body": source},
                                    {"id": target, "label": target, "node_type": "primitive", "body": target}],
                          "edges": [{"source": source, "target": target, "relation": "grounds",
                                     "span": span.rstrip("."), "source_file": FILE}]})
        assert out["dispositions"]["REJECTED"] == 0, out
    assert e.kg_ground(CLAIM, "rejected", note="wrong-relation: caching lowers the cost, it does not ground it")["ok"]
    e.kg_propose({"edges": [{"source": "agentes-sin-coordinador", "target": "token-de-mano-en-mano",
                             "relation": "bridges"}]})
    assert e.kg_ground(IDEA, "rejected", note="no-support: the notes never join them")["ok"]
    e.kg_context(query="")


def _edit(notes: Path, old: str, new: str) -> None:
    path = notes / FILE
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def _flagged(e: KGEngine) -> "dict[str, str]":
    e.kg_context(query="")
    return {f["item_id"]: f["reason"] for f in e.kg_context()["advisory"]["reexaminable_verdicts"]}


# ---- the rule -----------------------------------------------------------------------------------------------------

def test_an_edit_of_another_section_flags_no_claim_of_the_note(rig):
    """Through 0.37.1 any edit of the note flagged it: here, a word added to the Fábrica section."""
    e, notes = rig
    _edit(notes, FABRICA, FABRICA.replace("automáticas", "automáticas y revisión"))
    assert CLAIM not in _flagged(e)


def test_new_text_in_its_spans_section_flags_it(rig):
    """The section its verdict read, whatever the new text says."""
    e, notes = rig
    _edit(notes, LOTES, f"{LOTES}\n\nEl informe mensual lo firma el equipo.")
    assert _flagged(e).get(CLAIM) == SPAN_FILE


def test_a_claim_whose_span_left_the_file_is_flagged(rig):
    """The Costes section deleted: no new text anywhere, but the text the verdict judged is gone."""
    e, notes = rig
    _edit(notes, f"\n\n## Costes\n{COSTES}\n\n{LOTES}\n", "\n")
    assert _flagged(e).get(CLAIM) == SPAN_FILE


def test_new_text_elsewhere_that_states_the_claim_flags_it(rig):
    """Three of the words of what it claims, in a paragraph added to another section: text that may state it."""
    e, notes = rig
    _edit(notes, FABRICA, f"{FABRICA}\n\nCachear los resultados baja el coste por ejecución de las pruebas.")
    assert _flagged(e).get(CLAIM) == SPAN_FILE


def test_text_removed_from_its_section_flags_nothing(rig):
    """What is left of the section is what its verdict read, its span as it was: the rule's accepted gap."""
    e, notes = rig
    _edit(notes, f"\n\n{LOTES}\n", "\n")
    assert CLAIM not in _flagged(e)


def test_without_new_text_to_tell_any_edit_flags_it(rig):
    """An index that stored no units, and a ledger that holds nothing of the note: as through 0.37.1."""
    e, notes = rig
    _set_meta(e, drop=["source_units"])
    (e.canon.root / READ_SECTIONS).unlink()
    _edit(notes, FABRICA, FABRICA.replace("automáticas", "automáticas y revisión"))
    assert _flagged(e).get(CLAIM) == SPAN_FILE


# ---- units, not paragraphs ----------------------------------------------------------------------------------------

def test_rewriting_one_item_of_a_list_leaves_its_other_items_old(rig):
    """The list has no blank line between its items, so 0.37.1 read it as one paragraph, and a rewritten third item
    made the first new too: the idea shares three of its words (agentes, token, mano)."""
    e, notes = rig
    assert len(text_units(PASOS)) == 1
    _edit(notes, "El informe se revisa cada semana.", "El informe se revisa cada mes.")
    flagged = _flagged(e)
    assert IDEA not in flagged and CLAIM not in flagged


def test_a_new_item_that_states_the_idea_flags_it(rig):
    e, notes = rig
    _edit(notes, "3. El informe", "3. Sin coordinador, los agentes se pasan el token de mano en mano.\n4. El informe")
    assert _flagged(e).get(IDEA) == SOURCE_SET


def test_the_index_keeps_the_units_of_the_ledger(rig):
    e, _ = rig
    meta = e.projector._read_meta()
    assert meta["source_units"][FILE] == sorted({d for _s, _u, d in file_units(NOTE)})
    assert len(meta["source_units"][FILE]) == 6   # Fábrica, three items, Costes, Lotes


def test_a_section_not_found_verbatim_spans_the_whole_file():
    """A form feed is a line break to `str.splitlines`, so the planned section's text does not hold it: the section,
    and its units, count as lying anywhere in the file."""
    text = "## A\nuno\x0cdos\n\n## B\ntres\n"
    ranges = Projector._section_ranges(text)
    assert [(a, b, s.title) for a, b, s in ranges] == [(0, len(text), "A"), (text.index("## B"), len(text) - 1, "B")]
    assert Projector._units_of(text)[0] == (0, len(text), "uno\ndos")


# ---- the upgrade --------------------------------------------------------------------------------------------------

def _set_meta(e: KGEngine, drop: "list[str]" = (), put: "dict | None" = None) -> None:
    con = sqlite3.connect(e.projector.db_path)
    for key in drop:
        con.execute("DELETE FROM meta WHERE key=?", (key,))
    for key, value in (put or {}).items():
        con.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, json.dumps(value, sort_keys=True)))
    con.commit()
    con.close()


def _meta_keys(e: KGEngine) -> "set[str]":
    con = sqlite3.connect(e.projector.db_path)
    try:
        return {k for (k,) in con.execute("SELECT key FROM meta")}
    finally:
        con.close()


def _as_0_37_1_wrote_it(e: KGEngine) -> None:
    """The index as 0.37.1 wrote it: the note's paragraphs by digest, no units."""
    paragraphs = sorted({unit_digest(NOTE[a:b]) for a, b in text_units(NOTE)})
    _set_meta(e, drop=["source_units"], put={"source_file_units": {FILE: paragraphs}})
    assert "source_units" not in e.projector._read_meta()


def test_an_index_from_0_37_1_reads_the_ledger_once(rig):
    """Its paragraphs are another cut, so the new text is the ledger's: the Fábrica section's rewritten sentence."""
    e, notes = rig
    _as_0_37_1_wrote_it(e)
    _edit(notes, FABRICA, FABRICA.replace("automáticas", "automáticas y revisión"))
    assert CLAIM not in _flagged(e)
    edited = (notes / FILE).read_text(encoding="utf-8")
    assert e.projector._read_meta()["source_units"][FILE] == sorted({d for _s, _u, d in file_units(edited)})
    assert "source_file_units" not in _meta_keys(e)


def test_an_index_from_0_37_1_with_unmoved_sources_stores_the_units(rig):
    """The next projection that writes the index (a canon change: one with nothing to write leaves it as it is)."""
    e, _ = rig
    _as_0_37_1_wrote_it(e)
    assert e.kg_write({"nodes": [{"id": "informe", "label": "informe", "node_type": "primitive",
                                  "body": "informe"}]})["dispositions"]["REJECTED"] == 0
    e.kg_context(query="")
    assert e.projector._read_meta()["source_units"][FILE] == sorted({d for _s, _u, d in file_units(NOTE)})
    assert "source_file_units" not in _meta_keys(e)


# ---- the reference ------------------------------------------------------------------------------------------------

def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_reference_and_the_architecture_state_the_rule():
    assert "flagged only where the change bears on it (0.37.2" in _flat(TOOLS)
    assert "Since 0.37.2 a claim quoting a changed file is flagged only where the change bears on it" in _flat(ARCH)
