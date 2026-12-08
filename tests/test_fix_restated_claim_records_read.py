"""0.37.7: a section whose only claims re-state claims another section wrote has its read recorded.

When a /burgess:kg-build extractor writes a claim the canon already holds unverified, from another passage,
`_keep_first_passages` (0.23.1) gives the incoming edge the span it was first written with, in place, and keeps the
new passage beside it as `also stated:`, which coverage counts. The extraction's read record (0.26.0) then read the
edge after that swap, so its span named the section that wrote the claim first. A section whose only claims were
such re-statements never had its read recorded: it was covered, every unit of it unread, and every plan offered it
`changed` until its claims were judged. Its extractor was not told either: `kg_section`'s `changed.written` listed
a claim only by its own span.

Field case, the first test project, build of 2026-12-07 (0.37.3): the classical-AI report's §4.15 «Zonas frontera»
re-stated the one claim §2 «Delimitación» had written. Its extractor's write came back ACCEPTED `deduped` with the
passage kept, no read was recorded, the build launched a second extractor for §4.15 a minute later, with the same
result, and every later plan offered §4.15 `changed`. Now the read follows the passages the write sent, and
`changed.written` lists a claim the section re-states, with the words it states it in and `also_stated: true`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from kg_engine.canon import EDGELESS_SECTIONS, READ_SECTIONS
from kg_engine.evidence import also_passages
from kg_engine.model import edge_id
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
EXTRACTOR = (REPO / "agents" / "extractor.md").read_text(encoding="utf-8")
ARCH = (REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
SERVER = (REPO / "scripts" / "kg_engine" / "server.py").read_text(encoding="utf-8")

FILE = "Informe.md"
FIRST = "Los esquemas de clasificación sitúan la programación lógica inductiva en el aprendizaje automático"
AGAIN = "Los cuatro esquemas confirman que la programación lógica inductiva queda en la frontera"
ADDED = "Los árboles de decisión quedan en la frontera por la misma razón"
DOC = ("# Informe\n\n"
       f"## Delimitación\n{FIRST}.\n\n"
       f"## Zonas frontera\n{AGAIN}.\n\nLa tabla de decisiones caso a caso sigue a este párrafo.\n")
NODES = [{"id": "esquemas", "label": "esquemas de clasificación", "node_type": "claim",
          "body": "Los esquemas que clasifican las técnicas."},
         {"id": "ilp-fronteriza", "label": "la ILP es fronteriza", "node_type": "claim",
          "body": "La programación lógica inductiva está en la frontera."}]
EID = edge_id("esquemas", "grounds", "ilp-fronteriza")


def _edge(span: str) -> dict:
    return {"source": "esquemas", "target": "ilp-fronteriza", "relation": "grounds", "span": span,
            "source_file": FILE}


@pytest.fixture
def src(tmp_path: Path) -> Path:
    path = tmp_path / FILE
    path.write_text(DOC, encoding="utf-8")
    return path


@pytest.fixture
def eng(vault: Path, src: Path) -> KGEngine:
    return KGEngine(vault, source_path=src, pack_path=PACK)


def _reads(e: KGEngine) -> "list[tuple[int, str]]":
    path = e.canon.root / READ_SECTIONS
    if not path.exists():
        return []
    return [(r["section"], r["by"]) for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())]


def _pending(plan: dict) -> "dict[int, str]":
    return {s["section"]: ("changed" if "changed" in s else "uncovered") for f in plan["files"] for s in f["sections"]
            if "changed" in s or not (s["covered"] or "edgeless" in s or "skipped" in s)}


def _extract(e: KGEngine, section: int, payload: dict) -> dict:
    """What a /kg-build extractor does: read its section, then send one kg_write."""
    assert e.kg_section(FILE, section)["ok"]
    out = e.kg_write(json.loads(json.dumps(payload)))
    assert out["dispositions"]["REJECTED"] == 0 and not out["rolled_back"], out
    return out


def _both_built(e: KGEngine) -> dict:
    """§1 writes the claim; §2 writes it again, from its own passage (the field's two extractors)."""
    first = _extract(e, 1, {"nodes": NODES, "edges": [_edge(FIRST)]})
    assert first["dispositions"]["ACCEPTED"] == 3
    return _extract(e, 2, {"edges": [_edge(AGAIN)]})


def _edit(src: Path, old: str, new: str) -> None:
    text = src.read_text(encoding="utf-8")
    assert old in text
    src.write_text(text.replace(old, new, 1), encoding="utf-8")


# ---- the read record ------------------------------------------------------------------------------------

def test_the_field_case_a_section_that_restates_a_claim_is_recorded_as_read(eng):
    start = eng.kg_build_plan("", "")
    assert _pending(start) == {1: "uncovered", 2: "uncovered"}
    out = _both_built(eng)
    assert [(d["disposition"], d["reason"]) for d in out["details"]] == [("ACCEPTED", "deduped")]
    assert out["also_stated"] == [EID]
    assert _reads(eng) == [(1, "write"), (2, "write")]           # through 0.37.6: [(1, "write")] alone
    # the build's own plan between waves, and every later plan, leave §2 alone
    for plan in (eng.kg_build_plan("", "", since=start["planned_at"]), eng.kg_build_plan("", "")):
        assert _pending(plan) == {} and plan["sections_changed"] == 0 and plan["waves"] == 0


def test_the_claim_keeps_its_first_span_and_the_restated_passage_beside_it(eng):
    # 0.23.1 as it was: only the record changed
    _both_built(eng)
    (edge,) = [e for e in eng.canon.all_edges() if e.id == EID]
    assert edge.span == FIRST and edge.epistemic_state.value == "unverified"
    assert also_passages(edge.notes) == [(AGAIN, FILE)]


def test_an_extractor_that_restated_the_claim_again_changes_nothing(eng):
    _both_built(eng)
    assert _extract(eng, 2, {"edges": [_edge(AGAIN)]})["details"][0]["reason"] == "deduped"
    assert _reads(eng) == [(1, "write"), (2, "write")]
    assert _pending(eng.kg_build_plan("", "")) == {}


def test_a_restatement_of_a_judged_claim_is_still_quarantined_and_recorded(eng):
    # 0.14.1 as it was: the write is final, the read recorded, and the extractor records the section
    _extract(eng, 1, {"nodes": NODES, "edges": [_edge(FIRST)]})
    assert eng.kg_ground(EID, "grounded", by="agent", note="the passage states it")["ok"]
    out = _extract(eng, 2, {"edges": [_edge(AGAIN)]})
    assert [(d["disposition"], d["reason"]) for d in out["details"]] == [
        ("QUARANTINED", "collapses-into-known-verdict")]
    assert _reads(eng) == [(1, "write"), (2, "write")]
    assert _pending(eng.kg_build_plan("", "")) == {2: "uncovered"}
    rec = eng.kg_record_edgeless_section(FILE, 2, f"Its one relation collapsed into {EID}, already judged.")
    assert rec["ok"] and rec["recorded"] == "edgeless"
    assert _pending(eng.kg_build_plan("", "")) == {}
    assert (eng.canon.root / EDGELESS_SECTIONS).exists()


def test_a_write_records_the_section_its_passage_quotes_not_the_first_one(eng):
    # §1's claim was written with no read behind it. §2's extractor read §2 and sent §2's passage: §2 is recorded
    # by that write, and §1 only by the baseline a file's first record lays for its other covered sections (0.26.0)
    eng.kg_build_plan("", "")
    assert eng.kg_write({"nodes": NODES, "edges": [_edge(FIRST)]})["dispositions"]["ACCEPTED"] == 3   # no read
    assert _reads(eng) == []
    _extract(eng, 2, {"edges": [_edge(AGAIN)]})
    assert _reads(eng) == [(1, "baseline"), (2, "write")]          # through 0.37.6: [], nothing recorded


# ---- what a changed section's extractor is told ---------------------------------------------------------

def test_a_changed_section_lists_the_claim_it_restates_with_its_own_words(eng, src):
    _both_built(eng)
    _edit(src, f"{AGAIN}.\n", f"{AGAIN}.\n\n{ADDED}.\n")
    plan = eng.kg_build_plan("", "")
    assert _pending(plan) == {2: "changed"}
    changed = eng.kg_section(FILE, 2)["changed"]
    assert changed["new"] == [f"{ADDED}."]
    # through 0.37.6: [], so the extractor wrote the claim again
    assert changed["written"] == [{"id": EID, "source": "esquemas", "relation": "grounds",
                                   "target": "ilp-fronteriza", "epistemic_state": "unverified", "span": AGAIN,
                                   "also_stated": True}]
    assert changed["written_more"] == 0


def test_the_section_that_wrote_the_claim_first_lists_it_as_before(eng, src):
    _both_built(eng)
    _edit(src, f"{FIRST}.\n", f"{FIRST}.\n\n{ADDED}.\n")
    (written,) = eng.kg_section(FILE, 1)["changed"]["written"]
    assert written["span"] == FIRST and "also_stated" not in written


# ---- the same-wave twin check reads the same passages (0.30.0) -------------------------------------------

def test_the_twin_check_follows_the_section_the_write_read(eng):
    # §1 is read before a node is written and §2 after, so §2's extractor could see that node. Through 0.37.6 its
    # write, whose only edge re-stated §1's claim, was tied to §1's read, and the node was offered as a twin.
    start = eng.kg_build_plan("", "")["planned_at"]
    _extract(eng, 1, {"nodes": NODES, "edges": [_edge(FIRST)]})
    seen = {"id": "zona-frontera", "label": "Zona frontera", "node_type": "primitive", "body": "El límite."}
    assert eng.kg_write({"nodes": [seen]})["dispositions"]["ACCEPTED"] == 1
    assert eng.kg_section(FILE, 2)["ok"]
    twin = {"id": "zonas-frontera", "label": "Zonas frontera", "node_type": "primitive", "body": "Los límites."}
    out = eng.kg_write({"nodes": [twin], "edges": [_edge(AGAIN)]})
    assert out["dispositions"]["ACCEPTED"] == 2 and out["also_stated"] == [EID]
    assert "possible_duplicates" not in eng.kg_build_plan("", "", since=start)


def test_a_twin_the_write_could_not_see_is_still_offered(eng):
    start = eng.kg_build_plan("", "")["planned_at"]
    _extract(eng, 1, {"nodes": NODES, "edges": [_edge(FIRST)]})
    assert eng.kg_section(FILE, 2)["ok"]
    seen = {"id": "zona-frontera", "label": "Zona frontera", "node_type": "primitive", "body": "El límite."}
    assert eng.kg_write({"nodes": [seen]})["dispositions"]["ACCEPTED"] == 1           # after §2 was read
    twin = {"id": "zonas-frontera", "label": "Zonas frontera", "node_type": "primitive", "body": "Los límites."}
    eng.kg_write({"nodes": [twin], "edges": [_edge(AGAIN)]})
    pairs = [(p["first"]["id"], p["second"]["id"])
             for p in eng.kg_build_plan("", "", since=start).get("possible_duplicates", [])]
    assert pairs == [("zona-frontera", "zonas-frontera")]


# ---- the docs -----------------------------------------------------------------------------------------------

def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_docs_say_it():
    tools, extractor, arch = _flat(TOOLS), _flat(EXTRACTOR), _flat(ARCH)
    assert "by the passages the write sent (0.37.7)" in tools
    assert "`also_stated: true`" in tools and "`also_stated: true`" in extractor
    assert "records the read by the passages it sent (0.37.7)" in arch
    # the tool's own text tells the extractor too
    assert re.search(r"section \(one another section wrote first comes with the words this section states it in,"
                     r"\s+marked\s+`also_stated`\)", SERVER)
