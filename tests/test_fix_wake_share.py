"""0.37.4: a waiting item wakes by its words only where a paragraph shares a quarter of them too, and the report
splits its count of unverified nodes by provenance.

Field project `prueba-burgess`, 2026-12-07. The user copied a 200 KB report on classical AI into the notes folder.
Read on a copy of the project, the next `/burgess:kg-ground` would have woken 68 of the 120 ideas waiting for a
source. Each woke by a paragraph that shared three or four common words with it (agente, deja, tarea, aunque…),
9 to 19 % of the idea's words. The bar had been three words since 0.24.4, set when the items it decided were short.
An idea runs to 24 words (`groundplan.NODE_TERMS_MAX`), and a long note holds three of them in some paragraph by
chance. No wake by words had ever ended in a grounding on the field: the four earlier ones were all recorded
unsupported again, at 14 to 21 % of an idea's words.

Now a paragraph must share three of the item's words and a quarter of them, rounded up (`KGEngine.WAKE_SHARE`,
`groundplan.share_need`), in a new file and in an edited note's new text alike. The bar changes only for an item of
more than 12 words. On the copy 4 of the 68 wake. A support holds at least 44 % of the words of what it supports, and
the paragraph a build drew a concept from a median of 83 %. The re-examination flags keep three words alone: their
items are short (10 to 14 words on the copy).

The same project's report (0.37.3) printed «unverified 784» for its nodes, which reads as 784 items pending. 664 were
concepts a build wrote, which `/burgess:kg-ground` never queues (it judges their edges), and 120 were ideas waiting
for a source. The report now counts the unverified nodes by provenance and says what that means.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from kg_engine import export
from kg_engine.canon import READ_SECTIONS
from kg_engine.groundplan import rank_units, share_need, text_forms, word_groups
from kg_engine.model import Node, Provenance
from kg_engine.projector import BEARING_WORDS, Projector
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
SOURCES_CMD = (REPO / "commands" / "kg-sources.md").read_text(encoding="utf-8")
ARCH = (REPO / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
KG_VIEW = (REPO / "commands" / "kg-view.md").read_text(encoding="utf-8")

# An idea of 16 words, as long as the field's: a quarter of it is 4.
LONG = "idea-registro-sin-porque-c3x"
LONG_LABEL = "Un agente que deja una tarea a medias pierde el hilo"
LONG_TEXT = ("Un agente que deja una tarea a medias pierde el hilo al retomarla, aunque guarde cada paso en un "
             "registro, porque el registro no conserva por qué eligió un camino y descartó los demás.")
# a paragraph that shares three of its words (agente, deja, tarea), and one that shares four (and registro)
THREE = "El agente deja la tarea en la cola para el turno siguiente."
QUARTER = "Cuando un agente deja una tarea, el registro le basta para seguir."

# An idea of 7 words: three of them are more than a quarter.
SHORT = "idea-reparto-c2d"
SHORT_TEXT = "Los agentes se reparten las tareas con un token que pasa de mano en mano sin coordinador."
SHORT_THREE = "Los agentes se reparten la cola con un token."

NOTE = ("# Notas\n\n## Entropía\nLa entropía fija la flecha del tiempo.\n\n"
        "## Mareas\nLa luna mueve las mareas del puerto dos veces al día.\n")
FILE = "notas.md"


def _terms(text: str, label: str) -> "list[str]":
    """The words a wake tests an idea by (`Projector._claim_words`)."""
    node = Node(id="x", label=label, node_type="claim", provenance=Provenance.HYPOTHESIZED, body=text)
    return Projector._claim_words(node, "node", {})


def _words(text: str, label: str) -> int:
    return len(set(word_groups(_terms(text, label)).values()))


def _pin(e: KGEngine, pid: str, label: str, text: str) -> None:
    e.canon.write_nodes([Node(id=pid, label=label, node_type="claim", provenance=Provenance.HYPOTHESIZED,
                              body=text + f"\n\n[diverge] pinned candidate={pid[-3:]} brief=b")], message="pin")
    assert e.kg_record_unsupported(pid, "node", "no source states it")["ok"]


@pytest.fixture
def eng(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / FILE).write_text(NOTE, encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    return e, tmp_path, notes


def _add(e: KGEngine, tmp_path: Path, name: str, paragraphs: "list[str]", **kw) -> dict:
    body = "".join(f"<p>{p}</p>" for p in paragraphs)
    page = f"<html><head><title>{name}</title></head><body><main>{body}</main></body></html>"
    f = tmp_path / f"{name}.html"
    f.write_bytes(page.encode("utf-8"))
    out = e.kg_source_add(path=str(f), level=4, role="primary", **kw)
    assert out["ok"], out
    return out


def _queued(e: KGEngine) -> "list[str]":
    """The nodes the next pass judges (a build's claims are queued too, and are not what this is about)."""
    return [i["id"] for b in e.kg_ground_plan()["batches"] for i in b if i.get("kind") == "node"]


def _waiting(e: KGEngine) -> int:
    return e.kg_ground_plan()["queue"]["unsupported_waiting"]


def test_the_ideas_are_as_long_as_the_test_says():
    assert _words(LONG_TEXT, LONG_LABEL) == 16 and share_need(16, KGEngine.WAKE_SHARE) == 4
    assert _words(SHORT_TEXT, SHORT_TEXT[:60] + "...") <= 12


# ---- a source added -------------------------------------------------------------------------------------------

def test_three_common_words_no_longer_wake_a_long_idea(eng):
    """The field case: three words of 16 (19 %) woke the idea through 0.37.3."""
    e, tmp, _ = eng
    _pin(e, LONG, LONG_LABEL, LONG_TEXT)
    out = _add(e, tmp, "cola", [THREE])
    assert out["comes_back"] == [] and out["still_waiting"] == 1
    assert _queued(e) == [] and _waiting(e) == 1


def test_a_paragraph_with_a_quarter_of_its_words_wakes_it(eng):
    e, tmp, _ = eng
    _pin(e, LONG, LONG_LABEL, LONG_TEXT)
    out = _add(e, tmp, "registro", [QUARTER])
    assert out["comes_back"] == [{"id": LONG, "kind": "node", "why": "words",
                                  "words": ["agente", "deja", "tarea", "registro"]}]
    assert _queued(e) == [LONG]


def test_the_share_is_held_by_one_paragraph_not_the_file(eng):
    """Three words in one paragraph and a fourth in the next are not a quarter: a wake names a passage."""
    e, tmp, _ = eng
    _pin(e, LONG, LONG_LABEL, LONG_TEXT)
    _add(e, tmp, "partido", [THREE, "El registro civil abre a las nueve."])
    assert _queued(e) == []


def test_three_words_still_wake_a_short_idea(eng):
    e, tmp, _ = eng
    _pin(e, SHORT, SHORT_TEXT[:60] + "...", SHORT_TEXT)
    _add(e, tmp, "token", [SHORT_THREE])
    assert _queued(e) == [SHORT]


def test_a_source_found_for_a_long_idea_wakes_it_whatever_its_words(eng):
    e, tmp, _ = eng
    _pin(e, LONG, LONG_LABEL, LONG_TEXT)
    out = _add(e, tmp, "bitacora", ["A log that keeps the why of each step lets a worker resume."], for_items=LONG)
    assert [c["why"] for c in out["comes_back"]] == ["found_for"]
    assert _queued(e) == [LONG]


def test_the_words_a_registration_reports_are_those_of_the_paragraph_that_woke_it(eng):
    """`comes_back` names the paragraph that holds the share. Its first paragraph shares three of the idea's rarer
    words and ranks first by weight; through 0.37.3 the report listed those three, which wake nothing now."""
    e, tmp, _ = eng
    _pin(e, LONG, LONG_LABEL, LONG_TEXT)
    out = _add(e, tmp, "pasos", ["Nadie guarde medias ni descartó nada en el puerto.",
                                 "Un agente deja la tarea y pierde lo que sabía.",
                                 "Si el agente deja su tarea, pierde también la cola.",
                                 "La lluvia cayó toda la noche sobre los tejados."])
    assert out["comes_back"] == [{"id": LONG, "kind": "node", "why": "words",
                                  "words": ["agente", "deja", "tarea", "pierde"]}]


# ---- an edited note -------------------------------------------------------------------------------------------

def _build(e: KGEngine) -> None:
    """A /burgess:kg-build of the note, one extractor per section, each writing one claim quoting its section: the
    ledger of sections read then holds both."""
    for section, (src, tgt, span) in enumerate([("entropia", "flecha-del-tiempo",
                                                 "La entropía fija la flecha del tiempo"),
                                                ("luna", "mareas", "La luna mueve las mareas del puerto")], 1):
        assert e.kg_section(FILE, section)["ok"]
        out = e.kg_write({"nodes": [{"id": src, "label": src, "node_type": "primitive", "body": src},
                                    {"id": tgt, "label": tgt, "node_type": "primitive", "body": tgt}],
                          "edges": [{"source": src, "target": tgt, "relation": "grounds", "span": span,
                                     "source_file": FILE}]})
        assert out["dispositions"]["REJECTED"] == 0, out
    ledger = e.canon.root / READ_SECTIONS
    assert len([json.loads(ln) for ln in ledger.read_text(encoding="utf-8").splitlines()]) == 2


def _edit(notes: Path, add: str) -> None:
    path = notes / FILE
    old = "La luna mueve las mareas del puerto dos veces al día.\n"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, f"{old}\n{add}\n", 1), encoding="utf-8")


def test_an_edit_with_three_common_words_leaves_a_long_idea_waiting(eng):
    """The 0.37.1 path: an edited note is tested by its new text, at the same bar as a new file."""
    e, _, notes = eng
    _build(e)
    _pin(e, LONG, LONG_LABEL, LONG_TEXT)
    _edit(notes, THREE)
    assert _queued(e) == [] and _waiting(e) == 1


def test_an_edit_with_a_quarter_of_its_words_wakes_it(eng):
    e, _, notes = eng
    _build(e)
    _pin(e, LONG, LONG_LABEL, LONG_TEXT)
    _edit(notes, QUARTER)
    assert _queued(e) == [LONG]


# ---- the re-examination flags keep three words ----------------------------------------------------------------

def test_a_rejected_long_idea_is_still_flagged_on_three_words(eng):
    """A flag asks a grounder to look again at a rejection, and costs one look. Its items are short, and the field's
    flags held 23 to 40 % of their words: 0.37.4 leaves its bar at three words."""
    e, tmp, _ = eng
    e.canon.write_nodes([Node(id=LONG, label=LONG_LABEL, node_type="claim", provenance=Provenance.HYPOTHESIZED,
                              body=LONG_TEXT + "\n\n[diverge] pinned candidate=c3x brief=b")], message="pin")
    assert e.kg_ground(LONG, "rejected", kind="node", note="no-support: no passage states it")["ok"]
    e.kg_context(query="")                       # projected once, so the next source is a change
    _add(e, tmp, "cola", [THREE])
    e.kg_context(query="")
    flagged = [f["item_id"] for f in e.kg_context()["advisory"]["reexaminable_verdicts"]]
    assert flagged == [LONG]
    assert BEARING_WORDS == 3


# ---- the rule ---------------------------------------------------------------------------------------------------

def test_the_share_rounds_up_and_decides_only_above_twelve_words():
    assert KGEngine.WAKE_WORDS == 3 and KGEngine.WAKE_SHARE == 0.25
    assert [share_need(n, 0.25) for n in (1, 4, 12, 13, 16, 17, 22, 24)] == [1, 1, 3, 4, 4, 5, 6, 6]
    assert share_need(10, 0.3) == 3                  # not the 4 that 0.3 * 10 gives in floating point
    assert share_need(16, 0.0) == 0 and share_need(0, 0.25) == 0
    words = [f"palabra{chr(97 + i)}" for i in range(13)]
    three = [text_forms(" ".join(words[:3]))]
    assert rank_units(three, words[:12], need=3, share=0.25)          # 3 of 12 is a quarter
    assert not rank_units(three, words, need=3, share=0.25)           # 3 of 13 is not
    assert rank_units(three, words, need=3)                           # nor asked without a share


def test_the_share_changes_no_score():
    """A grounder's passages are ranked by `rank_units` too: a share filters units, it never reorders them."""
    words = _terms(LONG_TEXT, LONG_LABEL)
    units = [text_forms(QUARTER), text_forms(THREE), text_forms("Un agente deja la tarea y pierde lo que sabía.")]
    plain = rank_units(units, words, need=3)
    shared = rank_units(units, words, need=3, share=0.25)
    assert shared == [row for row in plain if row[1] != 1] and len(plain) == 3


# ---- the report ---------------------------------------------------------------------------------------------

def test_the_report_splits_the_unverified_nodes_by_provenance():
    metrics = {"nodes": 5, "edges": 0, "edges_by_epistemic_state": {}}
    nodes = [{"epistemic_state": s, "provenance": p} for s, p in (
        ("unverified", "span-present"), ("unverified", "span-present"), ("unverified", "hypothesized"),
        ("grounded", "hypothesized"), ("rejected", "hypothesized"))]
    summary = export._summary_lines(metrics, nodes)
    at = summary.index("- **Nodes by epistemic_state:** grounded 1, rejected 1, unverified 3 (hypothesized 1, "
                       "span-present 2)")
    note = summary[at + 1]
    assert note.startswith("  - Unverified is not pending.")
    assert "recorded unsupported waits for a source" in note
    assert "never queued" in note and "`/burgess:kg-ground` judges the claims about it, its edges" in note


def test_without_unverified_nodes_the_line_is_as_before():
    metrics = {"nodes": 2, "edges": 0, "edges_by_epistemic_state": {}}
    nodes = [{"epistemic_state": "grounded", "provenance": "hypothesized"},
             {"epistemic_state": "rejected", "provenance": "hypothesized"}]
    summary = export._summary_lines(metrics, nodes)
    assert "- **Nodes by epistemic_state:** grounded 1, rejected 1" in summary
    assert not any("Unverified is not pending" in ln for ln in summary)


def test_a_rendered_report_carries_the_split(engine):
    engine.kg_write({"edges": [
        {"source": "compression", "target": "claim", "relation": "grounds",
         "span": "A compression stands in for many observations and grounds the claims beneath it",
         "provenance": "span-present", "authored_by": "agent"}]})
    engine.kg_propose({"nodes": [{"id": "idea-x", "label": "Idea X", "node_type": "claim", "body": "An idea."}]})
    engine.kg_export("report")
    report = (engine.projector.derived / "GRAPH_REPORT.md").read_text(encoding="utf-8")
    line = next(ln for ln in report.splitlines() if ln.startswith("- **Nodes by epistemic_state:**"))
    assert line.endswith("unverified 2 (hypothesized 1, span-present 1)"), line   # an edge's end is no node
    assert "  - Unverified is not pending." in report


# ---- the docs ---------------------------------------------------------------------------------------------------

def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_docs_state_the_share():
    assert "and a quarter of them for an item of more than 12 (0.37.4" in _flat(TOOLS)
    assert "a quarter of them for an item of more than 12" in _flat(SOURCES_CMD)
    assert "`KGEngine.WAKE_SHARE`" in _flat(ARCH)


def test_kg_view_says_unverified_is_not_pending():
    assert "unverified is not pending" in _flat(KG_VIEW).lower()
