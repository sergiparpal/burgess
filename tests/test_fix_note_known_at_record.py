"""0.37.5: a note a build read only after an item was judged is a note added since, never the edited one.

Field project `prueba-burgess`, 2026-12-07. A 200 KB report was copied into the notes and built, the day after a note
had been edited (the 0.37.1 field case). The next `/burgess:kg-ground` sent 20 waiting ideas to grounders where a plan
made before the build sends 4, and all 20 were recorded unsupported again. 16 of them woke on paragraphs of the edited
note that had been there when they were judged.

Since 0.37.1 an edited note wakes an idea by its new text when each note new to the idea's record that the ledger of
sections read knows can stand for an old hash the record lists and no usable file has now. Before the build the
ledger knew one new note, the edited one, against one old hash. The build read the report: the ledger knew two notes
for that one hash, and the engine, unable to tell which was edited, tested both whole, as through 0.37.0.

Now a note counts only if the ledger held some of its text when the idea was recorded (`KGEngine._ledger_knew`): a
unit a baseline took, or one a build read first by then, the measure `_edited_note_forms` reads new text by. A note
a build read only after the record was added since and is tested whole. On a copy of the project the plan wakes the
4 ideas the report itself bears on, as it did before the build.
"""
from __future__ import annotations

import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from kg_engine import projector as projector_mod
from kg_engine import server as server_mod
from kg_engine.buildplan import read_record, read_units
from kg_engine.canon import READ_SECTIONS
from kg_engine.model import Node, Provenance
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
ARCH = (REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")

FILE = "notas.md"
REPORT = "informe.md"
POLICY = "otra.md"
FABRICA = "La fábrica de software verifica cada cambio con pruebas automáticas."
REPARTO = "Los agentes se reparten las tareas con un token que pasa de mano en mano."
COSTES = "El coste por ejecución baja cuando se cachean los resultados."
NOTE = f"# Notas\n\n## Fábrica\n{FABRICA}\n\n## Reparto\n{REPARTO}\n\n## Costes\n{COSTES}\n"
# an edit with none of the idea's words, a paragraph that states the idea, and two that share nothing with it
UNRELATED = "El coste por ejecución baja cuando se cachean los resultados y se agrupan las llamadas."
BEARING = "Sin coordinador central, los agentes se reparten el trabajo pasando un token de mano en mano."
SEARCH = "La búsqueda heurística ordena los nodos por su coste estimado hasta la meta."
COMPILER = "La caché del compilador acelera las compilaciones repetidas."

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


def _edit(notes: Path, old: str, new: str) -> None:
    path = notes / FILE
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def _write_claim(e: KGEngine, name: str, section: int, source: str, target: str, span: str) -> None:
    """One extractor: it reads its section and writes a claim quoting it, which records the section in the ledger of
    sections read."""
    assert e.kg_section(name, section)["ok"]
    out = e.kg_write({"nodes": [{"id": source, "label": source, "node_type": "primitive", "body": source},
                                {"id": target, "label": target, "node_type": "primitive", "body": target}],
                      "edges": [{"source": source, "target": target, "relation": "grounds",
                                 "span": span.rstrip("."), "source_file": name}]})
    assert out["dispositions"]["REJECTED"] == 0, out


def _build(e: KGEngine) -> None:
    """A /burgess:kg-build of the note, one extractor per section."""
    for section, (source, target, span) in enumerate([("fabrica", "verificacion", FABRICA),
                                                       ("agentes", "reparto-de-tareas", REPARTO),
                                                       ("cache", "coste-por-ejecucion", COSTES)], start=1):
        _write_claim(e, FILE, section, source, target, span)
    assert sorted({ln["title"] for ln in _ledger(e)}) == ["Costes", "Fábrica", "Reparto"]


def _add_report(notes: Path, text: str) -> None:
    (notes / REPORT).write_text(f"## Informe\n{text}\n", encoding="utf-8")


def _build_report(e: KGEngine, span: str) -> None:
    _write_claim(e, REPORT, 1, "informe-origen", "informe-destino", span)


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


# ---- an edited note and a note added since ------------------------------------------------------------------------

def test_the_old_paragraph_wakes_the_idea_when_the_note_is_read_whole(rig):
    """What the rule spares the idea: tested whole, as 0.37.0 tested every edited note, the note's Reparto paragraph,
    there when the idea was judged, wakes it."""
    e, notes = rig
    _build(e)
    _pin(e)
    (e.canon.root / READ_SECTIONS).unlink()
    _edit(notes, COSTES, UNRELATED)
    assert _queued(e) == [PIN]


def test_building_a_note_added_since_leaves_the_edited_note_read_by_its_new_text(rig):
    """The field case. Neither the edit nor the report bears on the idea, and it waits before the report's build and
    after it. Through 0.37.4 the build made the ledger know two notes new to the record for one old hash, both were
    tested whole, and the edited note's old Reparto paragraph woke the idea."""
    e, notes = rig
    _build(e)
    _pin(e)
    _edit(notes, COSTES, UNRELATED)
    _add_report(notes, SEARCH)
    assert _queued(e) == [] and _waiting(e) == 1
    _build_report(e, SEARCH)
    assert {ln["file"] for ln in _ledger(e)} == {FILE, REPORT}
    assert _queued(e) == [] and _waiting(e) == 1


def test_a_note_added_since_that_states_the_idea_wakes_it(rig):
    """The added note is tested whole, before its build and after it."""
    e, notes = rig
    _build(e)
    _pin(e)
    _edit(notes, COSTES, UNRELATED)
    _add_report(notes, BEARING)
    assert _queued(e) == [PIN]
    _build_report(e, BEARING)
    assert _queued(e) == [PIN]


def test_the_edited_notes_new_text_still_wakes_it_beside_an_added_note(rig):
    e, notes = rig
    _build(e)
    _pin(e)
    _edit(notes, COSTES, f"{COSTES}\n\n{BEARING}")
    _add_report(notes, SEARCH)
    _build_report(e, SEARCH)
    assert _queued(e) == [PIN]


def test_two_notes_the_ledger_held_for_one_old_text_are_still_read_whole(rig):
    """0.37.1's doubt stands where the ledger held both notes when the idea was judged: one edited, the other made
    usable since by a looser policy. A note added and built since does not settle it."""
    e, notes = rig
    (notes / POLICY).write_text(f"## Otra\n{COMPILER}\n", encoding="utf-8")
    assert e.kg_source_set(POLICY, level=5)["ok"]
    _build(e)
    _write_claim(e, POLICY, 1, "cache-del-compilador", "compilaciones", COMPILER)
    _pin(e)
    _edit(notes, COSTES, UNRELATED)
    _add_report(notes, SEARCH)
    _build_report(e, SEARCH)
    assert _queued(e) == []
    assert e.kg_source_set(POLICY, level=4)["ok"]
    assert _queued(e) == [PIN]


def test_text_a_baseline_took_counts_as_text_the_ledger_held(rig):
    """A note built before the ledger began gets a baseline at the next build plan. The baseline stands for what a
    build had read, here as for the note's new text (`read_after`), even when it was taken after the idea was
    recorded: the note pairs with its old hash, and the added note's build changes nothing."""
    e, notes = rig
    _build(e)
    _pin(e)
    (e.canon.root / READ_SECTIONS).unlink()
    assert e.kg_build_plan("", "")["baseline"] == {"sections": 3, "files": [FILE]}
    assert {ln["by"] for ln in _ledger(e)} == {"baseline"}
    _edit(notes, COSTES, UNRELATED)
    _add_report(notes, SEARCH)
    _build_report(e, SEARCH)
    assert _queued(e) == [] and _waiting(e) == 1


def test_the_ledger_knew_a_note_by_its_earliest_reads(rig):
    """`_ledger_knew` reads the ledger's earliest record of each unit: a unit a build read by the record's time, or one
    a baseline took at any time, was held then. A unit an extraction read first after it was not: a write, or a
    section recorded as holding no edge. A read in the record's own second came first, as `read_after` has it."""
    e, _ = rig
    since = "2026-12-05T17:05:00+00:00"
    after = "2026-12-07T11:00:00+00:00"
    lines = [read_record("vieja.md", 1, "A", "a" * 64, ["Uno."], "2026-12-04T10:00:00+00:00", "write"),
             read_record("vieja.md", 1, "A", "b" * 64, ["Uno.", "Dos."], after, "write"),
             read_record("base.md", 1, "B", "c" * 64, ["Tres."], after, "baseline"),
             read_record("nueva.md", 1, "C", "d" * 64, ["Cuatro."], after, "write"),
             read_record("sin-aristas.md", 1, "D", "e" * 64, ["Cinco."], after, "record"),
             read_record("mismo-segundo.md", 1, "E", "f" * 64, ["Seis."], since, "write")]
    ctx = {"reads": read_units(lines)}
    names = ["vieja.md", "base.md", "nueva.md", "sin-aristas.md", "mismo-segundo.md", "ausente.md"]
    assert {n: e._ledger_knew(n, since, ctx) for n in names} == {
        "vieja.md": True, "base.md": True, "nueva.md": False, "sin-aristas.md": False, "mismo-segundo.md": True,
        "ausente.md": False}


# ---- the reference -------------------------------------------------------------------------------------------

def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_reference_and_the_architecture_state_the_rule():
    assert "A note a build read only after the record was added since: it is tested whole and stands for no old hash." \
        in _flat(TOOLS)
    assert "A note a build read only after the record is one added since (0.37.5, `KGEngine._ledger_knew`)" in _flat(ARCH)
