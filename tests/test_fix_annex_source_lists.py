"""0.37.4: a build leaves out a source register and a list of discarded sources, under an appendix's label too.

Field project `prueba-burgess`, 2026-12-07. The user's 200 KB report on classical AI keeps its sources in two
appendices: «Anexo A. Registro de fuentes», a table of the 155 sources it cites (their reference, DOI, type, level,
access and the sections that cite them), long enough to be planned in 4 pieces, and «Anexo C. Fuentes descartadas»,
the 96 sources its phases left out, each with the reason. A build leaves out a source list only by its whole title
(`buildplan._REFERENCE_TITLES`: «Fuentes», «Referencias»…), so both were planned. The report's first build
(2026-12-07, five extractors) recorded all 5 as holding no edge.

Now `registro de fuentes` and `fuentes descartadas` are names of a source list, and any such name may follow an
appendix's label («Anexo A.», «Appendix B:», «Apéndice 2 —»). The names stay whole. «Fuentes (fichas)», a section of
source cards in another field note, held edges in 17 of its 34 pieces, and «Fuentes de error» names a topic. The
other appendices of the report (a traceability matrix, a glossary, a history of corrections) are read as before:
nothing says what they hold.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from kg_engine.buildplan import skip_reason
from kg_engine.server import KGEngine
from kg_engine.sources import LONG_SECTION_CHARS, plan_sections

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
BUILD_CMD = " ".join((REPO / "commands" / "kg-build.md").read_text(encoding="utf-8").split())
TOOLS = " ".join((REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8").split())

ROW = "| F{n:03d} | Autor {n} (2021). «Obra {n}». *Revista* 19(3):113–126 | 10.1145/{n} | Artículo revisado | N1 | Fr |"


def _register(rows: int = 100) -> str:
    """«Anexo A» as the report writes it: a line under its heading, then three tables, long enough to be cut."""
    parts = ["## Anexo A. Registro de fuentes\n\nLas fuentes citadas, con su identificador estable.\n"]
    for k, part in enumerate(("A.1 Fuentes F001–F100 (Partes I y II)", "A.2 Fuentes F101–F200 (Partes III y IV)",
                              "A.3 Fuentes F201–F300 (quinta ronda)")):
        table = "\n".join(ROW.format(n=k * rows + i) for i in range(1, rows + 1))
        parts.append(f"### {part}\n\n| ID | Referencia | DOI | Tipo | Nivel | Acceso |\n| --- | --- | --- | --- | --- | --- |\n"
                     f"{table}\n")
    return "\n".join(parts)


DISCARDED = ("## Anexo C. Fuentes descartadas\n\nCada fase declaró sus descartes.\n\n### C.1 Fase 1\n\n"
             "| Fuente | Motivo |\n| --- | --- |\n| Copia del informe en Scribd | Plataforma de subida de usuarios |\n")
MATRIX = ("## Anexo B. Matriz de trazabilidad\n\n| Afirmación | Fuentes |\n| --- | --- |\n"
          "| La búsqueda heurística resuelve planes de cientos de pasos | F001, F002 |\n")
REPORT = ("# La IA clásica\n\n## 1. Resumen ejecutivo\nLa búsqueda heurística resuelve planes de cientos de pasos.\n\n"
          + _register() + "\n" + MATRIX + "\n" + DISCARDED)


@pytest.mark.parametrize("title", [
    "Anexo A. Registro de fuentes", "Anexo C. Fuentes descartadas", "Registro de fuentes", "Fuentes descartadas",
    "ANEXO A. REGISTRO DE FUENTES", "Anexo III – Fuentes", "Appendix B: References", "Apéndice 2 — Bibliografía",
    "Annex 1. Works cited"])
def test_a_source_register_or_a_discard_list_is_a_reference_list(title):
    assert skip_reason(title, f"## {title}\n| F01 | Newell, A. y Simon, H. A. (1976) |\n") == "reference-list"


@pytest.mark.parametrize("title", [
    "Anexo B. Matriz de trazabilidad", "Anexo D. Glosario", "Anexo E. Historial de correcciones", "Anexo A",
    "Appendix A. Proof of Theorem 1", "Fuentes (fichas)", "Fuentes de error", "Registro de consultas por ronda",
    "Anexo A. Registro de fuentes y notas", "A.1 Fuentes F01–F69 (Partes I y II)"])
def test_other_appendices_and_titles_that_name_sources_are_read(title):
    assert skip_reason(title, f"## {title}\nEl sesgo de selección infla la cifra de incidentes.\n") == ""


def test_each_piece_of_a_long_register_is_left_out_with_it():
    pieces = [s for s in plan_sections(REPORT)[1] if s.parent]      # the line under its heading, then 3 tables
    assert len(pieces) == 4 and sum(len(s.text) for s in pieces) >= LONG_SECTION_CHARS - 200
    assert {s.parent for s in pieces} == {"Anexo A. Registro de fuentes"}
    assert {skip_reason(s.heading_title, s.text, s.parent) for s in pieces} == {"reference-list"}


def test_the_plan_leaves_out_the_register_and_the_discards_and_reads_the_matrix(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "informe.md").write_text(REPORT, encoding="utf-8")
    eng = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    plan = eng.kg_build_plan("", "")
    rows = plan["files"][0]["sections"]
    skipped = sorted(r["title"] for r in rows if r.get("skipped") == "reference-list")
    planned = sorted(r["title"] for r in rows if "skipped" not in r)
    assert skipped == ["Anexo A. Registro de fuentes", "Anexo A. Registro de fuentes › A.1 Fuentes F001–F100 (Partes I y II)",
                       "Anexo A. Registro de fuentes › A.2 Fuentes F101–F200 (Partes III y IV)",
                       "Anexo A. Registro de fuentes › A.3 Fuentes F201–F300 (quinta ronda)",
                       "Anexo C. Fuentes descartadas"]
    assert planned == ["1. Resumen ejecutivo", "Anexo B. Matriz de trazabilidad"]
    assert (plan["sections_uncovered"], plan["sections_skipped"]) == (2, 5)
    every = eng.kg_build_plan("--all", "")
    assert (every["sections_uncovered"], every["sections_skipped"]) == (7, 0)


def test_the_texts_name_the_new_lists():
    assert "a source register or a list of discarded sources (0.37.4" in BUILD_CMD
    assert "Registro de fuentes, Fuentes descartadas, and any of them after an appendix's label (0.37.4" in TOOLS
