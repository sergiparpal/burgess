"""0.34.0: `/kg-build --again <file>` reads again the file's sections recorded as holding no edge.

Field build of 2026-12-03 (the ledger project, 0.33.0). A new note's synthesis section, a list of evidence against
and limits of the notes' claims, got one edge, which `kg_write` quarantined (the canon held it with a verdict), and
its extractor recorded the section as holding no edge, as its contract says. Its report called the rest «figures
and caveats with no pack relation»: the extractor's contract lacked the rule the annotators (0.29.1) and the
grounders (0.31.1) read an attack by, that a limit the source sets against a claim is an attack. 0.34.0 gives the
extractor that rule (test_fix_extractor_attack_rule.py), but an edgeless record is keyed on the section's text and
the pack's types alone, so no build would have read that section again, and `--again` read covered sections only.

Now `--again` marks a recorded section of the named files `changed` too (`{again, units, was_edgeless}`), unless the
plan leaves it out (`skip_reason`, which `--all` lifts). `kg_section` gives it no `changed` view, since no claim was
written from it, so its extractor reads it whole. A read that finds nothing again records it again; one that writes
an edge from it makes it covered.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from kg_engine.buildplan import section_units
from kg_engine.server import KGEngine
from kg_engine.sources import plan_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
CMD = (REPO / "commands" / "kg-build.md").read_text(encoding="utf-8")
EXTRACTOR = (REPO / "agents" / "extractor.md").read_text(encoding="utf-8")
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")

FILE = "notas.md"
OTHER = "otras.md"
ARGUMENT = "La fábrica funciona cuando verifica cada cambio"
LIMIT = "Solo un equipo lo ha probado, durante dos semanas"
DOC = ("# Notas\n\n"
       f"## Argumento\n{ARGUMENT}.\n\n"
       "## Matices\n"
       f"- {LIMIT}.\n"
       "- Nadie midió lo que cuesta verificar.\n\n"
       "## Fuentes\n- Ashby, *An Introduction to Cybernetics*, 1956.\n")
OTHER_DOC = "# Otras\n\n## Glosario\n- **Oráculo:** lo que decide si una salida es correcta.\n"
NOTE = "Una lista de matices sin ninguna relación entre conceptos."
NODES = [{"id": "fabrica", "label": "fábrica", "node_type": "claim", "body": "La fábrica de software."},
         {"id": "verificacion", "label": "verificación", "node_type": "operation", "body": "Verificar cada cambio."}]


@pytest.fixture
def notes(tmp_path: Path) -> Path:
    folder = tmp_path / "notas"
    folder.mkdir()
    (folder / FILE).write_text(DOC, encoding="utf-8")
    (folder / OTHER).write_text(OTHER_DOC, encoding="utf-8")
    return folder


@pytest.fixture
def eng(vault: Path, notes: Path) -> KGEngine:
    e = KGEngine(vault, source_path=notes, pack_path=PACK)
    # The argued section is built; the limits section and the other file's glossary were read and recorded as
    # holding no edge, the way the field's synthesis section was.
    assert e.kg_section(FILE, 1)["ok"]
    edge = {"source": "fabrica", "target": "verificacion", "relation": "grounds", "span": ARGUMENT,
            "source_file": FILE}
    assert e.kg_write({"nodes": NODES, "edges": [edge]})["dispositions"]["ACCEPTED"] == 3
    _record(e, FILE, 2)
    _record(e, OTHER, 1, "Un glosario: define un término y no relaciona ninguno.")
    return e


def _record(e: KGEngine, name: str, section: int, note: str = NOTE) -> dict:
    assert e.kg_section(name, section)["ok"]          # 0.14.1: a record needs the extractor's read
    out = e.kg_record_edgeless_section(name, section, note)
    assert out["ok"] and out["recorded"] == "edgeless", out
    return out


def _rows(plan: dict, name: str = FILE) -> "dict[str, dict]":
    return {s["title"]: s for f in plan["files"] if f["file"] == name for s in f["sections"]}


def _covered(plan: dict) -> "list[str]":
    """The covered sections with nothing new to read, which the plan lists by number only (0.38.3), by title."""
    titles = {s.index: s.title for s in plan_sections(DOC)[1]}
    return [titles[n] for f in plan["files"] if f["file"] == FILE for n in f["covered_sections"]]


def _units(section: int, doc: str = DOC) -> int:
    return len(section_units(plan_sections(doc)[1][section - 1].text))


def _recorded_at(e: KGEngine, name: str, title: str) -> str:
    return _rows(e.kg_build_plan("", ""), name)[title]["edgeless"]["at"]


# ---- the plan ----------------------------------------------------------------------------------------

def test_a_plain_build_still_skips_a_recorded_section(eng):
    plan = eng.kg_build_plan("", "")
    assert (plan["sections_uncovered"], plan["sections_edgeless"], plan["sections_skipped"],
            plan["sections_changed"], plan["waves"]) == (0, 2, 1, 0, 0)
    assert _rows(plan)["Matices"]["edgeless"]["note"] == NOTE and "changed" not in _rows(plan)["Matices"]


def test_the_field_case_again_reads_the_recorded_section(eng):
    at = _recorded_at(eng, FILE, "Matices")
    plan = eng.kg_build_plan(f"--again {FILE}", "")
    assert plan["ok"] and plan["again"] is True
    matices = _rows(plan)["Matices"]
    assert matices["covered"] is False and "edgeless" not in matices
    assert matices["changed"] == {"again": True, "units": _units(2), "was_edgeless": at}
    # It counts once, as a section to read again: the covered one and it, not as uncovered or edgeless.
    assert _rows(plan)["Argumento"]["changed"] == {"again": True, "units": _units(1)}
    assert (plan["sections_changed"], plan["sections_uncovered"], plan["sections_edgeless"],
            plan["waves"]) == (2, 0, 0, 1)


def test_the_records_note_stays_out_of_the_plan(eng):
    # The note is the earlier extractor's reason; the new read must not inherit it, so only its time comes back.
    matices = _rows(eng.kg_build_plan(f"--again {FILE}", ""))["Matices"]
    assert set(matices["changed"]) == {"again", "units", "was_edgeless"}
    assert NOTE not in str(matices)


def test_again_reads_only_the_named_file(eng):
    plan = eng.kg_build_plan(f"--again {FILE}", "")
    assert [f["file"] for f in plan["files"]] == [FILE]
    # The other file keeps its record, and a plain plan of the whole source still skips it.
    assert "edgeless" in _rows(eng.kg_build_plan("", ""), OTHER)["Glosario"]
    glosario = _rows(eng.kg_build_plan(f"--again {OTHER}", ""), OTHER)["Glosario"]
    assert glosario["changed"]["was_edgeless"] and "edgeless" not in glosario


def test_a_section_the_plan_leaves_out_stays_out_unless_all_asks(eng):
    # A reference list read and recorded before 0.23.1 left the plan for its record; `--again` does not bring it
    # back, since the plan would leave it out anyway, and `--all --again` does.
    _record(eng, FILE, 3, "Una lista de fuentes.")
    fuentes = _rows(eng.kg_build_plan(f"--again {FILE}", ""))["Fuentes"]
    assert "edgeless" in fuentes and "changed" not in fuentes
    plan = eng.kg_build_plan(f"--all --again {FILE}", "")
    fuentes = _rows(plan)["Fuentes"]
    assert "edgeless" not in fuentes and fuentes["changed"]["was_edgeless"]
    assert plan["sections_changed"] == 3


def test_a_section_never_recorded_is_extracted_as_ever(eng, notes):
    (notes / FILE).write_text(DOC + "\n## Nueva\nEl oráculo decide si una salida es correcta.\n", encoding="utf-8")
    nueva = _rows(eng.kg_build_plan(f"--again {FILE}", ""))["Nueva"]
    assert nueva["covered"] is False and "changed" not in nueva and "edgeless" not in nueva


def test_a_changed_text_still_brings_it_back_without_again(eng, notes):
    (notes / FILE).write_text(DOC.replace("dos semanas", "tres semanas"), encoding="utf-8")
    matices = _rows(eng.kg_build_plan("", ""))["Matices"]
    assert "edgeless" not in matices and "changed" not in matices      # uncovered, to extract: as before 0.34.0


# ---- the read ----------------------------------------------------------------------------------------

def test_its_extractor_reads_it_whole(eng):
    out = eng.kg_section(FILE, 2, again=True)
    assert out["ok"] and LIMIT in out["text"] and "changed" not in out


def test_a_read_that_finds_nothing_again_records_it_again(eng):
    before = _recorded_at(eng, FILE, "Matices")
    out = _record(eng, FILE, 2, "Ninguno de los matices limita una afirmación de las notas.")
    plan = eng.kg_build_plan("", "")
    matices = _rows(plan)["Matices"]
    assert matices["edgeless"] == {"at": out["at"], "note": "Ninguno de los matices limita una afirmación de las notas."}
    assert out["at"] >= before
    assert _rows(eng.kg_build_plan(f"--again {FILE}", ""))["Matices"]["changed"]["was_edgeless"] == out["at"]


def test_an_edge_written_from_it_makes_it_covered(eng):
    assert eng.kg_section(FILE, 2, again=True)["ok"]
    attack = {"source": "fabrica", "target": "un-solo-equipo", "relation": "attacked_by", "span": LIMIT,
              "source_file": FILE}
    node = {"id": "un-solo-equipo", "label": "un solo equipo", "node_type": "claim",
            "body": "Solo un equipo lo ha probado."}
    assert eng.kg_write({"nodes": [node], "edges": [attack]})["dispositions"]["ACCEPTED"] == 2
    plan = eng.kg_build_plan("", "")
    # covered, with nothing new to read: no row, only its number (0.38.3), as the built Argumento
    assert _covered(plan) == ["Argumento", "Matices"] and "Matices" not in _rows(plan)
    assert plan["sections_edgeless"] == 1                                # the other file's glossary
    # A covered section under `--again` is read again as 0.26.0 reads one: no `was_edgeless`.
    assert _rows(eng.kg_build_plan(f"--again {FILE}", ""))["Matices"]["changed"] == {"again": True,
                                                                                     "units": _units(2)}


# ---- the texts that wire it together -----------------------------------------------------------------

def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_build_launches_and_reports_the_sections_again_brings_back():
    flat = _flat(CMD)
    assert "Since 0.34.0 it also reads again the file's sections an extractor recorded as holding no edge" in flat
    assert "carries `changed.was_edgeless` instead of `edgeless`" in flat
    assert ("Under `--again` (0.34.0) such a section of the named files comes back as `changed` with "
            "`changed.was_edgeless`") in flat
    assert "its extractor reads it whole, as a section never built" in flat
    assert "and so does every section recorded as holding no edge, so probe with the plan without `--again`" in flat
    report = _flat(CMD.split("### 3. Report", 1)[1].split("\n## ", 1)[0])
    assert "or `--again` names their file (0.34.0)" in report
    assert "how many of them were sections recorded as holding no edge (`changed.was_edgeless`)" in report
    # The brief is the one every section gets: the plan's note never goes into it.
    brief = _flat(CMD.split('subagent_type: "burgess:kg-extractor"', 1)[1].split('"""\n)', 1)[0])
    assert "edgeless.note" not in brief and "was_edgeless" not in brief


def test_the_extractor_reads_such_a_section_whole():
    rule = _flat(EXTRACTOR.split("## A section read again", 1)[1].split("\n## ", 1)[0])
    assert ("Under `--again` a section an earlier extraction recorded as holding no edge comes back too "
            "(0.34.0)") in rule
    assert "extract it whole, as a section never built, under the contract you hold now" in rule


def test_the_reference_documents_the_field():
    flat = _flat(TOOLS)
    assert "`{again: true, units, was_edgeless}`" in flat
    assert "a section recorded as holding no edge that `--again` brings back (0.34.0)" in flat
