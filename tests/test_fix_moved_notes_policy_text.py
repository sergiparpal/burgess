"""0.38.33: `/burgess:kg-sources policy notes_path=…` says what the next build will read, as the engine works.

The user moved a project's folder and named its notes at the new place (2026-12-31). The command answered that the next
build would read the 13 notes, «some 939,000 characters», and advised a narrower path to anyone who did not want that.
Neither was true: every section was already covered, and a narrower path leaves the claims of the notes it leaves out
without their file. The command's text said that «the next build reads the new notes», whatever the graph held, and the
result's `built` read as «already in the graph». The first tests pin what the engine does; the last, what the texts say.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"

SOIL = "El compost aumenta la humedad del suelo"
SHADE = "La sombra reduce la evaporación del bancal"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _edge(source: str, relation: str, target: str, span: str, name: str) -> dict:
    return {"source": source, "relation": relation, "target": target, "span": span, "provenance": "span-present",
            "source_file": name}


@pytest.fixture
def moved(tmp_path: Path) -> KGEngine:
    """A project with two notes, built and grounded, whose folder was then moved; the plugin's option still names
    the old place."""
    old, new = tmp_path / "antes" / "huerto", tmp_path / "ahora" / "huerto"
    old.mkdir(parents=True)
    (old / "suelo.md").write_text(f"## Suelo\n\n{SOIL}.\n", encoding="utf-8")
    (old / "sombra.md").write_text(f"## Sombra\n\n{SHADE}.\n", encoding="utf-8")
    eng = KGEngine(old, tmp_path / "datos-antes", source_path=old, pack_path=PACK)
    for name in ("suelo.md", "sombra.md"):
        assert eng.kg_section(name, 1)["ok"]
    nodes = [{"id": i, "label": i, "node_type": "primitive", "body": f"Qué es {i}."}
             for i in ("compost", "humedad", "sombra", "evaporacion")]
    out = eng.kg_write({"nodes": nodes, "edges": [_edge("compost", "increases", "humedad", SOIL, "suelo.md"),
                                                  _edge("sombra", "decreases", "evaporacion", SHADE, "sombra.md")]})
    assert out["dispositions"]["ACCEPTED"] == 6
    for edge in list(eng.canon.all_edges()):
        assert eng.kg_ground(edge.id, "grounded", note="grounds: the text states it")["ok"]
    new.parent.mkdir()
    shutil.move(str(old), str(new))
    return KGEngine(new, tmp_path / "datos-ahora", source_path=old, pack_path=PACK)


def test_a_moved_project_has_nothing_left_to_read(moved):
    assert not moved.kg_build_plan()["ok"]                                  # the option names a folder that is gone
    out = moved.kg_source_policy(notes_path=".")
    assert out["ok"] and out["policy"]["notes_from"] == "project"
    assert sorted(n["name"] for n in out["notes"]) == ["sombra.md", "suelo.md"]
    plan = moved.kg_build_plan()
    assert (plan["sections_total"], plan["sections_covered"], plan["sections_uncovered"]) == (2, 2, 0)
    assert moved.kg_ground_plan()["files_missing"] is None


def test_a_narrower_path_leaves_claims_without_their_file(moved):
    out = moved.kg_source_policy(notes_path="suelo.md")
    assert out["ok"] and out["on_unusable_total"] == 0                      # and the answer does not count them
    missing = moved.kg_ground_plan()["files_missing"]
    assert missing["grounded"] == 1 and [f["file"] for f in missing["files"]] == ["sombra.md"]


def test_built_says_a_build_takes_the_note_and_not_that_one_has(tmp_path):
    notes = tmp_path / "proyecto" / "notas"
    notes.mkdir(parents=True)
    (notes / "suelo.md").write_text(f"## Suelo\n\n{SOIL}.\n", encoding="utf-8")
    eng = KGEngine(notes.parent, tmp_path / "datos", source_path=None, pack_path=PACK)
    note = eng.kg_source_policy(notes_path="notas")["notes"][0]
    assert note["built"] is True and eng.kg_build_plan()["sections_covered"] == 0


def test_the_command_says_what_the_next_build_reads():
    text = _flat((REPO / "commands" / "kg-sources.md").read_text(encoding="utf-8"))
    assert "reads the new notes" not in text
    for rule in ("reads only the sections the graph was not built from yet",
                 "never tell the user that a build will read them all, nor how much it will read",
                 "Never advise a narrower path to read less",
                 "A note's `built` says that a build extracts it, never that the graph already holds it",
                 "`notes_path` (where this project's notes are: a path inside it, `none` or `default`)"):
        assert rule in text, rule
    assert "usable and built into the graph" not in text
    manual = _flat((REPO / "docs" / "COMMANDS.md").read_text(encoding="utf-8"))
    assert "If you move or rename the project's folder" in manual
