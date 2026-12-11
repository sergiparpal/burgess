"""0.38.7: a covered section no build drew a claim from is offered as never built, not as «changed since it was built».

A covered section is one a span-present edge quotes. Since 0.26.0 the plan offers such a section again once it holds a
paragraph, list item or table row that no record of the read ledger holds (`changed`). The build's line, the command and
the extractor's contract all said that its text had changed since it was built. That holds for a section an extraction
wrote from. It does not for a section that counts as covered only because a claim written elsewhere quotes it, such as
a grounder's counter-edge, or a passage another section states too. No read of such a section is on record, so every
unit of it looks new.

Two field cases in the first test project:
- 2026-12-10, 20:03Z. §19 «Fuentes › Datos de las propias empresas» of one note is a list of sources that every build
  had left out as a reference list. At 13:04Z a hub attack's counter-edge quoted it. The next build offered it
  `changed`, with 6 of its 6 units new since the file's newest read (12-04), and its orchestrator told the user that
  the section had gone unread since 12-04.
- 2026-12-11, 13:08Z. §15 «Lagunas» of another note had been read by two extractions, which recorded it as holding no
  edge (11-13 and 12-04, the same text). A hub attack's counter-edge had quoted it the day before, at 22:42Z.
  - The build's line said «1 of them changed since it was built».
  - Its orchestrator told the user that the section's text had changed since its last reading and that only the new
    text was read, and the extractor's contract told the extractor the same.
  - Not a word had changed.
  - Its extractor wrote a claim the earlier extractions had not, and the next ground grounded it.

Now a covered section is `changed.never_built` when the read ledger holds none of its units and no record of its file
bears its title, nor the title of the section it was cut from (0.37.1's rule, `buildplan.section_was_read`). It is still
read whole, as before, but it is called what it is: never built, though a claim cites it. `sections_never_built` counts
how many of `sections_changed` are such sections, and `kg_section` gives the extractor `changed.never_built`, with
`whole` and no `since`.
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from kg_engine.buildplan import section_was_read
from kg_engine.canon import READ_SECTIONS
from kg_engine.server import KGEngine
from kg_engine.sources import plan_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
CMD = (REPO / "commands" / "kg-build.md").read_text(encoding="utf-8")
EXTRACTOR = (REPO / "agents" / "extractor.md").read_text(encoding="utf-8")
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
ARCH = (REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")

FILE = "Fábricas de software.md"
CLAIM = "La fábrica funciona cuando verifica cada cambio"
SECOND = "El oráculo decide si una salida es correcta"
LIMIT = "Solo un equipo lo ha probado durante dos semanas"
OWN = "La autora del informe es también autora del compilador que cita"
REF = "Ashby, An Introduction to Cybernetics, 1956"
ADDED = "El arnés aproxima el entorno de producción"
DOC = ("# Fábricas\n\nNov 5 · @Sergi\n\n"
       f"## Argumento\n{CLAIM}.\n\n{SECOND}.\n\n"
       f"## Lagunas\n- {LIMIT}.\n- {OWN}.\n\n"
       f"## Referencias\n- {REF}.\n")
NODES = [{"id": "fabrica", "label": "fábrica", "node_type": "claim", "body": "La fábrica de software."},
         {"id": "verificacion", "label": "verificación", "node_type": "operation", "body": "Verificar cada cambio."}]
EDGE = {"source": "fabrica", "target": "verificacion", "relation": "grounds", "span": CLAIM, "source_file": FILE}
# a hub attack's counter-edge on «Lagunas», as the field's quoted its limits
ATTACK = {"nodes": [{"id": "un-solo-equipo", "label": "un solo equipo", "node_type": "failure",
                     "body": "Lo probó un solo equipo, dos semanas."}],
          "edges": [{"source": "fabrica", "target": "un-solo-equipo", "relation": "attacked_by", "span": LIMIT,
                     "source_file": FILE}]}
# one on the reference list, as the field's quoted its sources
CITED_LIST = {"nodes": [{"id": "cibernetica", "label": "cibernética", "node_type": "primitive",
                         "body": "La ciencia del control."}],
              "edges": [{"source": "verificacion", "target": "cibernetica", "relation": "grounds", "span": REF,
                         "source_file": FILE}]}
# the claim the field's extractor of «Lagunas» wrote, which no earlier extraction had
OWN_WRITE = {"nodes": [{"id": "informe", "label": "informe", "node_type": "claim", "body": "El informe."},
                       {"id": "conflicto-de-autoria", "label": "conflicto de autoría", "node_type": "failure",
                        "body": "La autora cita su propio trabajo."}],
             "edges": [{"source": "informe", "target": "conflicto-de-autoria", "relation": "attacked_by",
                        "span": OWN, "source_file": FILE}]}
COUNTS = ("sections_covered", "sections_uncovered", "sections_changed", "sections_edgeless", "sections_skipped")


@pytest.fixture
def src(tmp_path: Path) -> Path:
    path = tmp_path / FILE
    path.write_text(DOC, encoding="utf-8")
    return path


@pytest.fixture
def eng(vault: Path, src: Path) -> KGEngine:
    return KGEngine(vault, source_path=src, pack_path=PACK)


def _session(vault: Path, src: Path) -> KGEngine:
    """Another session's engine. The sections a session's extractors read with kg_section are its own, and a grounder
    reads none."""
    return KGEngine(vault, source_path=src, pack_path=PACK)


def _rows(plan: dict) -> "dict[str, dict]":
    return {s["title"]: s for f in plan["files"] for s in f["sections"]}


def _covered(plan: dict) -> "list[str]":
    titles = {s.index: s.title for s in plan_sections(DOC)[1]}
    return [titles[n] for f in plan["files"] for n in f["covered_sections"]]


def _reads(e: KGEngine) -> "list[dict]":
    path = e.canon.root / READ_SECTIONS
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def _edit(src: Path, old: str, new: str) -> None:
    text = src.read_text(encoding="utf-8")
    assert old in text
    src.write_text(text.replace(old, new, 1), encoding="utf-8")


def _built(e: KGEngine) -> None:
    """The first build: «Argumento» is extracted, «Lagunas» recorded as holding no edge, «Referencias» left out."""
    plan = e.kg_build_plan("", "")
    assert (plan["sections_uncovered"], plan["sections_skipped"]) == (2, 1)
    assert e.kg_section(FILE, 1)["ok"]
    assert e.kg_write({"nodes": NODES, "edges": [EDGE]})["dispositions"]["REJECTED"] == 0
    assert e.kg_section(FILE, 2)["ok"]
    out = e.kg_record_edgeless_section(FILE, 2, "Una lista de límites de la evidencia: ninguna relación entre conceptos.")
    assert out["recorded"] == "edgeless", out
    plan = e.kg_build_plan("", "")
    assert (plan["sections_covered"], plan["sections_edgeless"], plan["sections_skipped"], plan["waves"]) == (1, 1, 1, 0)
    assert [r["title"] for r in _reads(e)] == ["Argumento"]


def _attack(vault: Path, src: Path, payload: dict = ATTACK) -> None:
    """A grounder's counter-edge, written in another session: it quotes the section, and records no read of it."""
    out = _session(vault, src).kg_write(payload)
    assert out["dispositions"]["REJECTED"] == 0, out


# ---- the plan --------------------------------------------------------------------------------------------------------

def test_the_field_case_a_section_recorded_edgeless_then_quoted_by_an_attack(eng, vault, src):
    _built(eng)
    _attack(vault, src)
    assert [r["title"] for r in _reads(eng)] == ["Argumento"]                 # the attack recorded no read
    plan = eng.kg_build_plan("", "")
    row = _rows(plan)["Lagunas"]
    assert row["covered"] is True and "edgeless" not in row
    assert row["changed"] == {"never_built": True, "units": 2}            # through 0.38.6: {new_units: 2, of: 2, since}
    assert (plan["sections_changed"], plan["sections_never_built"], plan["waves"]) == (1, 1, 1)
    assert plan["announce"] == ("Burgess is building Fábricas de software.md: 1 section to extract (cited by a claim "
                                "but never built), in 1 wave of 6 (the default wave size).")


def test_the_field_case_a_reference_list_quoted_by_an_attack(eng, vault, src):
    _built(eng)
    _attack(vault, src, CITED_LIST)
    plan = eng.kg_build_plan("", "")
    row = _rows(plan)["Referencias"]
    assert row["covered"] is True and "skipped" not in row                    # a quoted list is read, as before
    assert row["changed"] == {"never_built": True, "units": 1}
    assert (plan["sections_never_built"], plan["sections_skipped"], plan["sections_edgeless"]) == (1, 0, 1)


def test_the_five_counts_still_add_up(eng, vault, src):
    _built(eng)
    _attack(vault, src)
    _attack(vault, src, CITED_LIST)
    plan = eng.kg_build_plan("", "")
    assert sum(plan[k] for k in COUNTS) == plan["sections_total"] == 3
    assert (plan["sections_changed"], plan["sections_never_built"], plan["waves"]) == (2, 2, 1)
    assert plan["announce"] == ("Burgess is building Fábricas de software.md: 2 sections to extract (all of them cited "
                                "by claims but never built), in 1 wave of 6 (the default wave size).")


def test_a_built_section_rewritten_whole_is_still_changed(eng, src):
    _built(eng)
    _edit(src, f"{CLAIM}.\n\n{SECOND}.\n", f"{CLAIM}, dice el informe.\n\n{ADDED}.\n")
    plan = eng.kg_build_plan("", "")
    assert _rows(plan)["Argumento"]["changed"] == {"new_units": 2, "of": 2, "since": _reads(eng)[0]["at"]}
    assert plan["sections_never_built"] == 0
    assert "changed since it was built" in plan["announce"]
    changed = eng.kg_section(FILE, 1)["changed"]
    assert changed["whole"] is True and "never_built" not in changed and changed["since"] == _reads(eng)[0]["at"]


def test_a_renamed_section_with_a_new_paragraph_is_still_changed(eng, src):
    _built(eng)
    _edit(src, "## Argumento\n", "## El argumento\n")
    _edit(src, f"{SECOND}.\n", f"{SECOND}.\n\n{ADDED}.\n")
    row = _rows(eng.kg_build_plan("", ""))["El argumento"]
    assert row["changed"] == {"new_units": 1, "of": 3, "since": _reads(eng)[0]["at"]}


def test_again_reads_it_as_it_reads_every_covered_section(eng, vault, src):
    _built(eng)
    _attack(vault, src)
    plan = eng.kg_build_plan(f"--again {FILE}", "")
    assert _rows(plan)["Lagunas"]["changed"] == {"again": True, "units": 2}
    assert plan["sections_never_built"] == 0
    changed = eng.kg_section(FILE, 2, again=True)["changed"]
    assert changed["again"] is True and "never_built" not in changed


def test_a_project_built_before_the_ledger_gets_its_baseline_and_no_flag(eng):
    # edges written with no kg_section read: a build before 0.26.0, or the headless backend
    assert eng.kg_write({"nodes": NODES + ATTACK["nodes"], "edges": [EDGE] + ATTACK["edges"]})["dispositions"][
        "REJECTED"] == 0
    plan = eng.kg_build_plan("", "")
    assert plan["baseline"]["sections"] == 2 and plan["sections_never_built"] == 0 and plan["sections_changed"] == 0


# ---- the section -----------------------------------------------------------------------------------------------------

def test_its_extractor_reads_it_whole_and_is_told_it_was_never_built(eng, vault, src):
    _built(eng)
    _attack(vault, src)
    build = _session(vault, src)                                             # the next build's session
    changed = build.kg_section(FILE, 2)["changed"]
    assert changed["never_built"] is True and changed["whole"] is True and "new" not in changed
    assert changed["since"] is None and changed["again"] is False             # through 0.38.6: the file's newest read
    assert [(w["id"], w["span"]) for w in changed["written"]] == [("e_fabrica__attacked-by__un-solo-equipo", LIMIT)]
    assert build.kg_write(OWN_WRITE)["dispositions"]["REJECTED"] == 0
    plan = build.kg_build_plan("", "")
    assert _covered(plan) == ["Argumento", "Lagunas"]
    assert (plan["sections_changed"], plan["sections_never_built"], plan["waves"]) == (0, 0, 0)


def test_one_that_holds_nothing_new_is_recorded_as_read_and_leaves_the_plan(eng, vault, src):
    _built(eng)
    _attack(vault, src)
    build = _session(vault, src)
    assert build.kg_section(FILE, 2)["changed"]["never_built"] is True
    out = build.kg_record_edgeless_section(FILE, 2, "Solo afirma la limitación que la contra-arista ya cita.")
    assert out["ok"] and out["recorded"] == "read", out
    plan = build.kg_build_plan("", "")
    assert _covered(plan) == ["Argumento", "Lagunas"] and plan["sections_never_built"] == 0


# ---- the rule --------------------------------------------------------------------------------------------------------

def test_a_section_was_read_when_a_record_bears_its_title_or_the_one_it_was_cut_from():
    read = {"titles": {"Argumento", "Mecanismos", "(whole file)"}}
    assert section_was_read(read, SimpleNamespace(title="Argumento", parent=""))
    assert section_was_read(read, SimpleNamespace(title="Mecanismos › Uno", parent="Mecanismos"))
    assert section_was_read(read, SimpleNamespace(title="", parent=""))         # a file with no heading to split at
    assert not section_was_read(read, SimpleNamespace(title="Lagunas", parent=""))
    assert not section_was_read(None, SimpleNamespace(title="Argumento", parent=""))
    assert not section_was_read({"units": set()}, SimpleNamespace(title="Argumento", parent=""))


# ---- the line --------------------------------------------------------------------------------------------------------

def _row(i: int, **extra) -> dict:
    return {"section": i, "title": f"{i}. T", "chars": 10, "covered": False, **extra}


@pytest.mark.parametrize("uncovered,changed,never,head", [
    (0, 0, 1, "1 section to extract (cited by a claim but never built)"),
    (2, 0, 1, "3 sections to extract (1 of them cited by a claim but never built)"),
    (0, 0, 3, "3 sections to extract (all of them cited by claims but never built)"),
    (1, 0, 2, "3 sections to extract (2 of them cited by claims but never built)"),
    (1, 1, 1, "3 sections to extract (1 of them changed since it was built, 1 cited by a claim but never built)"),
    (0, 1, 1, "2 sections to extract (1 of them changed since it was built, 1 cited by a claim but never built)"),
    (1, 2, 2, "5 sections to extract (2 of them changed since they were built, 2 cited by claims but never built)"),
    (2, 1, 0, "3 sections to extract (1 of them changed since it was built)"),
    (0, 2, 0, "2 sections to extract (all of them changed since they were built)"),
])
def test_the_line_says_never_built_not_changed(uncovered, changed, never, head):
    rows = ([_row(i) for i in range(1, uncovered + 1)]
            + [_row(uncovered + i, covered=True, changed={"new_units": 1, "of": 3, "since": "t"})
               for i in range(1, changed + 1)]
            + [_row(uncovered + changed + i, covered=True, changed={"never_built": True, "units": 2})
               for i in range(1, never + 1)])
    plan = {"ok": True, "sections_uncovered": uncovered, "sections_changed": changed + never,
            "sections_never_built": never, "waves": 1, "wave_size": 6, "wave_size_from": "default",
            "files": [{"file": "a.md", "sections": rows}]}
    assert KGEngine._announce(plan) == f"Burgess is building a.md: {head}, in 1 wave of 6 (the default wave size)."


# ---- the texts -------------------------------------------------------------------------------------------------------

def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_command_says_what_a_never_built_section_is():
    cmd = _flat(CMD)
    assert "`sections_never_built` (0.38.7), how many of those are never built" in cmd
    assert ("`changed.never_built` (0.38.7) instead was never built: no build drew a claim from it, and it counts as "
            "covered only because a claim written elsewhere quotes it") in cmd
    # the extractor's brief no longer tells it, whatever it is handed, that the text changed
    assert ("If kg_section returns `changed`, the section was extracted before and its text changed since, unless it "
            "says `changed.never_built`") in cmd
    assert "never that its text changed" in cmd


def test_the_extractor_contract_reads_never_built():
    ext = _flat(EXTRACTOR)
    assert "`changed.never_built: true` (0.38.7)" in ext
    assert "its text did not change: no build drew a claim from it" in ext


def test_the_references_document_the_flag_and_the_count():
    tools, arch = _flat(TOOLS), _flat(ARCH)
    assert "`changed.never_built` (0.38.7, `{never_built: true, units}`)" in tools
    assert "`sections_never_built` (0.38.7) counts the rows of `sections_changed` that carry `changed.never_built`" in tools
    assert "`never_built: true` (0.38.7)" in tools                       # kg_section's view, §1.20
    assert "never built though a claim quotes it (0.38.7: `changed.never_built`" in arch
