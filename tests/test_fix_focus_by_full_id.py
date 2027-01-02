"""0.42.3: an item asked for by its full id is asked for alone.

`/burgess:kg-ground` told the user to name one item by its full id to judge that one alone, but read the id as words,
and dropped the ones under three letters. In the end-to-end run of 2027-01-01 `cliche-placas-tectonicas-o2` named its
five siblings too. Worse, an id or a name with no longer word (`k-nn`, `o1-o3`, «IA») was read as no focus at all, and
named the whole graph. And an edge's id named nothing.

Now a focus made of full ids names those items alone, and any other focus keeps its short words.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from kg_engine.groundplan import focus_ids, focus_matches
from kg_engine.model import Edge, EpistemicState, Node, Provenance, edge_id
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
O1, O2, O6 = (f"cliche-placas-o{i}" for i in (1, 2, 6))
SPAN = "La tectónica de placas explica los terremotos."
WIDE = "La aceptación de la tectónica de placas explica los mapas."


def _flat(path: str) -> str:
    return " ".join((REPO / path).read_text(encoding="utf-8").split())


def _edge(source, relation, target, span) -> Edge:
    return Edge(source=source, target=target, relation=relation, span=span, source_file="notas.md",
                provenance=Provenance.SPAN_PRESENT)


def _idea(nid: str, text: str, state=EpistemicState.UNVERIFIED) -> Node:
    return Node(id=nid, label=text, node_type="claim", provenance=Provenance.HYPOTHESIZED, epistemic_state=state,
                body=f"{text}\n\n[diverge] pinned candidate={nid[-2:]} brief=placas")


PLACAS = edge_id("tectonica-de-placas", "enables", "terremotos")
ACEPTA = edge_id("aceptacion-de-la-tectonica-de-placas", "enables", "mapas")
VECINOS = edge_id("k-nn", "enables", "mapas")


@pytest.fixture
def eng(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notas.md"
    notes.write_text(f"## Uno\n\n{SPAN}\n\n{WIDE}\n\nEl k-NN explica los mapas.\n", encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    e.canon.write_nodes([
        _idea(O1, "Las placas flotan."), _idea(O2, "Las placas se hunden."), _idea(O6, "Las placas giran."),
        Node(id="tectonica-de-placas", label="Tectónica de placas", node_type="claim",
             edges=[_edge("tectonica-de-placas", "enables", "terremotos", SPAN)]),
        Node(id="aceptacion-de-la-tectonica-de-placas", label="Aceptación de la tectónica de placas", node_type="claim",
             edges=[_edge("aceptacion-de-la-tectonica-de-placas", "enables", "mapas", WIDE)]),
        Node(id="k-nn", label="k-NN", node_type="primitive",
             edges=[_edge("k-nn", "enables", "mapas", "El k-NN explica los mapas.")]),
        Node(id="terremotos", label="Terremotos", node_type="primitive"),
        Node(id="mapas", label="Mapas", node_type="primitive"),
    ], message="seed")
    return e


def _asked(e, focus: str, **kw) -> "list[str]":
    return sorted(i["id"] for b in e.kg_ground_plan(focus, "", **kw)["batches"] for i in b)


# ---- by id ----------------------------------------------------------------------------------------

def test_an_idea_asked_for_by_its_id_comes_without_its_siblings(eng):
    assert _asked(eng, O2) == [O2]
    assert _asked(eng, f"`{O2}`") == [O2] and _asked(eng, O2.upper()) == [O2]


def test_several_ids_name_those_items(eng):
    assert _asked(eng, f"{O1} {O6}") == _asked(eng, f"{O1}, {O6}") == [O1, O6]
    assert _asked(eng, f"{O1} {PLACAS}") == sorted([O1, PLACAS])


def test_a_concept_asked_for_by_its_id_brings_its_own_claims_alone(eng):
    """`aceptacion-de-la-tectonica-de-placas` holds every word of the other id."""
    assert _asked(eng, "tectonica-de-placas") == [PLACAS]
    assert _asked(eng, "tectónica de placas") == sorted([PLACAS, ACEPTA])              # words name the topic


def test_a_claim_is_asked_for_by_its_id(eng):
    assert _asked(eng, PLACAS) == [PLACAS]
    assert eng.kg_ground_plan(PLACAS, "")["hubs"] == []


def test_an_id_of_one_word_still_names_the_topic(eng):
    """`terremotos` is a node, and a word a user types to name a region of the graph."""
    eng.canon.write_nodes([Node(id="zona-de-terremotos", label="Zona de terremotos", node_type="claim",
                                edges=[_edge("zona-de-terremotos", "enables", "mapas", SPAN)])], message="more")
    assert _asked(eng, "terremotos") == sorted([PLACAS, edge_id("zona-de-terremotos", "enables", "mapas")])


def test_reexamine_by_id_brings_one_rejected_idea(eng):
    for nid in (O1, O2, O6):
        assert eng.kg_ground(nid, "rejected", kind="node", note="no source states it")["ok"]
    assert _asked(eng, O2, reexamine=True) == [O2]
    assert _asked(eng, "cliche placas", reexamine=True) == [O1, O2, O6]


def test_a_claim_judged_again_or_held_is_asked_for_by_its_id(eng):
    for eid in (PLACAS, ACEPTA):
        assert eng.kg_ground(eid, "grounded", note="it states it")["ok"]
    assert _asked(eng, PLACAS) == []                                                   # judged: nothing waits
    assert eng.kg_rejudge([PLACAS, ACEPTA])["ok"]
    assert _asked(eng, PLACAS) == [PLACAS]
    for eid in (PLACAS, ACEPTA):
        assert eng.kg_ground(eid, "rejected", note="it states something else").get("held")
    (row,), = eng.kg_ground_plan(PLACAS, "")["batches"]
    assert row == {"id": PLACAS, "kind": "edge", "confirm": True}


def test_a_rejected_claim_whose_file_changed_is_asked_for_by_its_id(eng):
    for eid in (PLACAS, ACEPTA):
        assert eng.kg_ground(eid, "rejected", note="it states something else")["ok"]
    eng.kg_context("")
    notes = Path(eng.source_path)
    notes.write_text(notes.read_text(encoding="utf-8") + "\nLa aceptación de la tectónica de placas explica los "
                     "terremotos y los mapas de hoy.\n", encoding="utf-8")
    eng.kg_context("")                                                                 # flags what the new text bears on
    assert _asked(eng, "") == sorted([O1, O2, O6, VECINOS, PLACAS, ACEPTA])
    assert _asked(eng, PLACAS) == [PLACAS]


def test_focus_ids_reads_ids_and_nothing_else(eng):
    nodes = eng.canon.all_nodes()
    assert focus_ids(O2, nodes) == ({O2}, set())
    assert focus_ids(PLACAS, nodes) == (set(), {PLACAS})
    for words in ("", "  ", None, "terremotos", "tectónica de placas", "cliche-placas-o9", f"{O2} terremotos"):
        assert focus_ids(words, nodes) is None


# ---- by words -------------------------------------------------------------------------------------

def test_short_words_count(eng):
    assert _asked(eng, "cliche o2") == [O2]
    assert focus_matches("o2", O2, "") and not focus_matches("o2", O1, "")
    assert focus_matches("fase 2", "fase-2", "") and not focus_matches("fase 2", "fase-3", "")


@pytest.mark.parametrize("focus", ["k-nn", "k-NN", "NN"])
def test_a_short_name_does_not_name_the_whole_graph(eng, focus):
    assert _asked(eng, focus) == [VECINOS]


def test_a_short_name_nobody_has_names_nothing(eng):
    assert _asked(eng, "IA") == []


def test_a_name_with_a_symbol_is_read_with_it():
    assert focus_matches("A*", "a-estrella", "A*") and focus_matches("búsqueda A*", "busqueda", "Búsqueda A*")
    assert not focus_matches("A*", "calidad", "Calidad a la primera")


def test_function_words_and_lone_letters_still_do_not_count():
    assert focus_matches("la calidad de los datos", "calidad-datos", "")
    assert focus_matches("Amdahl's", "ley-de-amdahl", "Ley de Amdahl")
    assert focus_matches("", "x", "y") and focus_matches("todo", "x", "y")


# ---- the search for sources -----------------------------------------------------------------------

def test_find_by_id_looks_for_that_item_alone(eng):
    for nid in (O1, O2, O6):
        assert eng.kg_record_unsupported(nid, "node", "no passage states it")["ok"]
    ids = lambda f: [i["id"] for i in eng.kg_source_find(focus=f)["items"]]  # noqa: E731
    assert ids(O2) == [O2] and ids(f"{O1} {O6}") == [O1, O6]
    assert ids("o2") == [O2] and ids("placas") == [O1, O2, O6]


# ---- the texts ------------------------------------------------------------------------------------

def test_the_texts_say_it():
    ground = _flat("commands/kg-ground.md")
    assert "One or more full ids, of ideas, concepts or relationships, name those items alone" in ground
    assert "An id of one word (`compression`) is read as a word" in ground
    assert "One or more full ids name those items alone" in _flat("skills/burgess/references/tools.md")
    assert "full ids" in _flat("commands/kg-sources.md") and "by its id" in _flat("docs/COMMANDS.md")
