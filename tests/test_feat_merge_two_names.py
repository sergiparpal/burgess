"""0.40.0: the answer to «these two are one concept» lasts, whatever the two are called and typed.

An extractor names a concept as its section writes it, in that section's language, so a Spanish note and an English one
give two nodes for one concept, and so do an acronym and its expansion. The end-to-end test of 2027-01-01 found it
(`rl` beside `aprendizaje-por-refuerzo`). Two blind readers then found 70 such pairs in the 2,179 nodes of seven test
graphs, and no rule by name was right often enough to offer pairs by itself, so the user asks for the review in plain
words and says which pairs to merge. Two things undid that answer:

- `kg_merge` refused two different declared types, and no tool changes a node's type: 24 of the 70 pairs.
- It kept the survivor's id and label alone. Of the 66 sections that had written a retired name, 17 no longer named the
  node that stayed, so a new sentence there would have brought the retired node back.

Now `kg_merge(node_type=…)` joins two types when the user says which one stays, and the survivor keeps the retired names
as `also_called`, which every reader that finds a node by its name reads.
"""
from __future__ import annotations

import asyncio
import json
import shutil
import sqlite3
import subprocess
from pathlib import Path

import pytest

from kg_engine.buildplan import (_name_words, _short_name, names_found, other_names, related_nodes, twin_names,
                                 writes_short_name)
from kg_engine.canonmerge import merge_nodes
from kg_engine.groundplan import claim_names, focus_matches, naming_index
from kg_engine.model import (Edge, EpistemicState, Node, Provenance, edge_id, node_content_hash, node_from_markdown,
                             node_to_markdown)
from kg_engine.projector import Projector, _names_by_id
from kg_engine.reconciler import Reconciler
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
MANUAL = (REPO / "docs" / "COMMANDS.md").read_text(encoding="utf-8")

ES, EN = "historia.md", "quality-diversity.md"
SPAN_ES = "La optimización de la calidad y la diversidad mantiene un archivo diverso de soluciones"
SPAN_EN = "Quality-diversity search keeps a diverse archive of solutions"
SPAN_RL = "El aprendizaje por refuerzo ajusta una política con recompensas"
SPAN_RL2 = "RL necesita muchas interacciones"
DOC_ES = (f"# Historia\n\n## La diversidad\n{SPAN_ES}.\n\n## El refuerzo\n{SPAN_RL}.\n\n"
          f"## Las siglas\n{SPAN_RL2} con el entorno.\n\n## Otra cosa\nLa poda reduce un árbol.\n")
DOC_EN = f"# Notes\n\n## Archives\n{SPAN_EN}, one per niche.\n"


def _node(nid: str, label: str, node_type: str = "primitive", *edges: Edge, **kw) -> Node:
    return Node(id=nid, label=label, node_type=node_type, edges=list(edges), **kw)


def _edge(source: str, target: str, span: str, source_file: str, relation: str = "enables") -> Edge:
    return Edge(source=source, target=target, relation=relation, span=span, source_file=source_file,
                provenance=Provenance.SPAN_PRESENT)


@pytest.fixture
def eng(vault: Path, tmp_path_factory) -> KGEngine:
    src = tmp_path_factory.mktemp("notes")
    (src / ES).write_text(DOC_ES, encoding="utf-8")
    (src / EN).write_text(DOC_EN, encoding="utf-8")
    e = KGEngine(vault, source_path=src, pack_path=PACK)
    e.canon.write_nodes([
        _node("archivo-diverso", "Archivo diverso", "primitive",
              _edge("archivo-diverso", "optimizacion-de-calidad-y-diversidad", SPAN_ES, ES)),
        _node("optimizacion-de-calidad-y-diversidad", "Optimización de calidad y diversidad"),
        _node("diverse-archive", "Diverse archive", "operation",
              _edge("diverse-archive", "niche-search", SPAN_EN, EN)),
        _node("niche-search", "Niche search"),
        _node("aprendizaje-por-refuerzo", "Aprendizaje por refuerzo", "operation",
              _edge("aprendizaje-por-refuerzo", "politica", SPAN_RL, ES)),
        _node("politica", "Política"),
        _node("rl", "RL", "primitive", _edge("rl", "interacciones", SPAN_RL2, ES)),
        _node("interacciones", "Interacciones con el entorno"),
    ], message="seed")
    return e


def _merge(e: KGEngine, frm: str, into: str, node_type: str = "") -> dict:
    out = e.kg_merge(frm, into, node_type)
    assert out["ok"], out
    return out


def _section(e: KGEngine, file: str, title: str) -> dict:
    from kg_engine.sources import plan_sections
    text = DOC_ES if file == ES else DOC_EN
    s = next(s for s in plan_sections(text)[1] if s.title == title)
    out = e.kg_section(file, s.index)
    assert out["ok"], out
    return {n["id"]: n for n in out["known_nodes"]}


# ---- two types: the user says which one stays -----------------------------------------------------------

def test_two_types_are_refused_until_one_is_chosen(eng):
    out = eng.kg_merge("rl", "aprendizaje-por-refuerzo")
    assert not out["ok"] and out["error"] == "node_type conflict — refusing to merge"
    assert (out["from_type"], out["into_type"]) == ("primitive", "operation")
    assert "ask the user" in out["hint"] and "node_type" in out["hint"]
    assert eng.canon.exists("rl") and eng.canon.read_node("aprendizaje-por-refuerzo").also_called == []


@pytest.mark.parametrize("kept", ["operation", "primitive"])
def test_the_chosen_type_is_the_one_node_s(eng, kept):
    out = _merge(eng, "rl", "aprendizaje-por-refuerzo", kept)
    node = eng.canon.read_node("aprendizaje-por-refuerzo")
    assert node.node_type == kept == out["node_type"] and not eng.canon.exists("rl")
    assert {e.id for e in node.edges} == {edge_id("aprendizaje-por-refuerzo", "enables", "politica"),
                                          edge_id("aprendizaje-por-refuerzo", "enables", "interacciones")}


@pytest.mark.parametrize("wrong", ["claim", "undeclared-type", "Operation"])
def test_a_type_of_neither_node_is_refused(eng, wrong):
    out = eng.kg_merge("rl", "aprendizaje-por-refuerzo", wrong)
    assert not out["ok"] and "one of the two nodes" in out["error"] and eng.canon.exists("rl")


def test_a_type_is_not_asked_for_where_none_is_in_doubt(eng):
    assert _merge(eng, "politica", "interacciones")["node_type"] == "primitive"


def test_a_merge_of_two_types_keeps_every_verdict(eng):
    held = edge_id("rl", "enables", "interacciones")
    assert eng.kg_ground(held, "grounded", by="agent", note="it says so")["ok"]
    sweep = Reconciler(eng.canon)
    sweep.scan(full_sweep=True)
    _merge(eng, "rl", "aprendizaje-por-refuerzo", "operation")
    sweep.scan(full_sweep=True)
    edge = next(e for e in eng.canon.all_edges() if e.target == "interacciones")
    assert edge.epistemic_state == EpistemicState.GROUNDED and edge.span == SPAN_RL2


@pytest.mark.parametrize("way, kept", [("canon and the sweep's file", True), ("canon alone", False), ("git revert", False)])
def test_what_an_undone_merge_gives_back(eng, tmp_path_factory, way, kept):
    """Why the manual says to copy the whole folder. The sweep drops the baseline of a claim whose id is gone, so that one
    deleted and written again cannot carry a forged verdict, and it cannot tell an undone merge from that. And a verdict is
    not committed when it is given, so reverting the merge's commit drops it, whatever that file says."""
    held, root, state = edge_id("rl", "enables", "interacciones"), eng.canon.root, ".kg-reconcile-state.json"

    def sweep():
        Reconciler(eng.canon).scan(full_sweep=True)

    assert eng.kg_ground(held, "grounded", by="agent", note="it says so")["ok"]
    sweep()
    copy = tmp_path_factory.mktemp("copy")
    shutil.copytree(root / "canon", copy / "canon")
    shutil.copy2(root / state, copy / state)
    _merge(eng, "rl", "aprendizaje-por-refuerzo", "operation")
    sweep()
    if way == "git revert":
        subprocess.run(["git", "revert", "--no-edit", "HEAD"], cwd=root, check=True, capture_output=True)
    else:
        shutil.copytree(copy / "canon", root / "canon", dirs_exist_ok=True)
    if way != "canon alone":
        shutil.copy2(copy / state, root / state)
    sweep()
    edge = next(e for e in eng.canon.all_edges() if e.id == held)
    assert edge.epistemic_state == (EpistemicState.GROUNDED if kept else EpistemicState.UNVERIFIED)


def test_the_tool_says_the_type_is_the_user_s_choice(eng):
    pytest.importorskip("mcp.server.fastmcp")
    from mcp.server.fastmcp import FastMCP

    from kg_engine.server import _register
    mcp = FastMCP("t")
    _register(mcp, eng)
    tool = next(t for t in asyncio.run(mcp.list_tools()) if t.name == "kg_merge")
    assert "node_type" in tool.inputSchema["properties"] and "node_type" not in tool.inputSchema["required"]
    text = " ".join(tool.description.split())
    assert "Merge only the pairs the user named" in text and "never choose it yourself" in text


# ---- the retired names stay -----------------------------------------------------------------------------

def test_the_survivor_keeps_the_retired_names(eng):
    out = _merge(eng, "diverse-archive", "archivo-diverso", "operation")
    assert out["also_called"] == ["Diverse archive"] == eng.canon.read_node("archivo-diverso").also_called
    raw = eng.canon.node_path("archivo-diverso").read_text(encoding="utf-8")
    assert "label: Archivo diverso\nalso_called:\n- Diverse archive\nnode_type: operation\n" in raw


@pytest.mark.parametrize("into,retired,names", [
    (Node(id="a", label="A"), Node(id="tasa-de-x", label="Tasa de x"), ["Tasa de x"]),
    # an id that says a word its label does not is a name of its own
    (Node(id="a", label="A"), Node(id="a-estrella", label="A*"), ["A*", "a-estrella"]),
    # a chain keeps every name, each once
    (Node(id="a", label="A", also_called=["Uno"]), Node(id="dos", label="Dos", also_called=["Tres", "uno"]),
     ["Uno", "Dos", "Tres"]),
    # the same words under other accents, capitals or hyphens are no other name
    (Node(id="span-present", label="Span-present"), Node(id="span-present-2", label="span présent"), []),
    (Node(id="k-nn", label="k-NN"), Node(id="knn", label="K-nn"), ["knn"]),
    (Node(id="cpp", label="C++"), Node(id="c-sharp", label="C#"), ["C#", "c-sharp"]),
])
def test_which_names_are_kept(into, retired, names):
    assert other_names(into, retired) == names


def test_a_second_merge_carries_the_names_on(eng):
    _merge(eng, "diverse-archive", "archivo-diverso", "operation")
    _merge(eng, "archivo-diverso", "niche-search", "primitive")
    assert eng.canon.read_node("niche-search").also_called == ["Archivo diverso", "Diverse archive"]


def test_a_note_without_other_names_keeps_its_bytes_and_its_hash():
    node = Node(id="a", label="A", created_at="2026-01-01T00:00:00Z", updated_at="2026-01-01T00:00:00Z")
    text = node_to_markdown(node)
    assert "also_called" not in text and node_to_markdown(node_from_markdown(text)) == text
    named = node_from_markdown(text)
    named.also_called = ["B"]
    assert node_content_hash(named) != node_content_hash(node)
    assert node_from_markdown(node_to_markdown(named)).also_called == ["B"]


@pytest.mark.parametrize("written,read", [
    ("also_called: RL", ["RL"]), ("also_called:", []), ("also_called: []", []),
    ("also_called: [RL, RL, '', 4, null]", ["RL", "4"]),
    ("also_called:\n- \"dos\\nlíneas\"\n- {a: b}", ["dos líneas"]),
])
def test_a_list_edited_by_hand_never_loses_the_note(written, read):
    node = node_from_markdown(f"---\nid: a\nlabel: A\n{written}\nnode_type: claim\n---\nBody.\n")
    assert node.also_called == read and node.node_type == "claim"


def test_a_later_write_of_the_node_keeps_them(eng):
    _merge(eng, "diverse-archive", "archivo-diverso", "operation")
    out = eng.kg_write({"nodes": [{"id": "archivo-diverso", "label": "Archivo diverso", "node_type": "operation",
                                   "body": "Lo que guarda una búsqueda."}], "edges": []})
    assert out["dispositions"]["REJECTED"] == 0
    assert eng.canon.read_node("archivo-diverso").also_called == ["Diverse archive"]


def test_an_extraction_cannot_write_them(eng):
    out = eng.kg_write({"nodes": [{"id": "politica", "label": "Política", "node_type": "primitive",
                                   "also_called": ["RL"]}], "edges": []})
    assert out["dispositions"]["REJECTED"] and not out["dispositions"]["ACCEPTED"]
    assert eng.canon.read_node("politica").also_called == []


def test_the_git_merge_driver_joins_both_sides():
    def side(*names):
        return Node(id="a", label="A", node_type="claim", also_called=list(names))

    def merged(base, ours, theirs):
        node, conflicts = merge_nodes(base, ours, theirs)
        assert not conflicts
        return node.also_called

    assert merged(side(), side("RL"), side("RLHF")) == ["RL", "RLHF"]
    assert merged(side("RL"), side(), side("RL", "X")) == ["X"]      # taken out by hand on our side
    assert merged(side("RL"), side("RL", "X"), side()) == ["X"]      # and on theirs
    assert merged(None, side("RL"), side("X", "RL")) == ["RL", "X"]


# ---- a build finds the node by them -------------------------------------------------------------------

def test_a_section_in_the_other_language_lists_the_survivor(eng):
    assert "archivo-diverso" not in _section(eng, EN, "Archives")
    _merge(eng, "diverse-archive", "archivo-diverso", "operation")
    known = _section(eng, EN, "Archives")["archivo-diverso"]
    assert known == {"id": "archivo-diverso", "label": "Archivo diverso", "node_type": "operation",
                     "also_called": ["Diverse archive"]}


def test_a_section_that_writes_the_acronym_lists_the_survivor(eng):
    _merge(eng, "rl", "aprendizaje-por-refuerzo", "operation")
    assert "aprendizaje-por-refuerzo" in _section(eng, ES, "Las siglas")
    assert "also_called" not in _section(eng, ES, "El refuerzo")["politica"]


def test_an_acronym_s_own_node_is_listed_where_it_is_written(eng):
    """The survivor may be the node called «RL», and it was never listed: its name has no word to match by."""
    assert "rl" in _section(eng, ES, "Las siglas")
    assert "rl" not in _section(eng, ES, "El refuerzo") and "rl" not in _section(eng, ES, "Otra cosa")


@pytest.mark.parametrize("name,short", [
    ("RL", "RL"), ("o1", "o1"), ("k-NN", "k-NN"), ("NS-CL", "NS-CL"), ("IA", "IA"), ("o1/o3", "o1/o3"),
    ("Go", ""), ("rl", ""), ("A*", ""), ("C++", ""), ("MCTS", ""), ("", ""), ("42", ""), ("R", ""), ("RL hoy", ""),
    ("la IA", "la IA"),
])
def test_what_a_short_name_is(name, short):
    assert _short_name(name) == short
    assert not (short and _name_words(name))


@pytest.mark.parametrize("text,written", [
    ("El RL aprende.", True), ("(RL)", True), ("**RL**", True), ("RL-Zero", True), ("rl", False), ("RLHF", False),
    ("URL", False), ("RL2", False), ("", False),
])
def test_a_short_name_is_read_whole_and_in_its_capitals(text, written):
    assert writes_short_name(text, "RL") is written


def test_the_other_sections_see_the_list_they_saw():
    nodes = [Node(id="aprendizaje-por-refuerzo", label="Aprendizaje por refuerzo"), Node(id="rl", label="RL"),
             Node(id="ia-simbolica", label="IA simbólica")]
    assert [n.id for n in related_nodes("El aprendizaje por refuerzo y la IA simbólica", nodes)[0]] == [
        "aprendizaje-por-refuerzo", "ia-simbolica"]


def test_twins_and_passages_read_them():
    kept = Node(id="archivo-diverso", label="Archivo diverso", also_called=["Diverse archive"])
    assert twin_names(Node(id="diverse-archives", label="Diverse archives"), kept)
    nodes = {"archivo-diverso": kept, "b": Node(id="b", label="B")}
    assert claim_names(("archivo-diverso", "b"), nodes) == ["archivo-diverso", "Archivo diverso", "Diverse archive",
                                                             "b", "B"]
    texts = ["## Trees\nIt fails often.\n", "## Diverse archive\nIt fails often.\n"]
    assert naming_index(texts, "It fails often", claim_names(("archivo-diverso", "b"), nodes)) == 1
    assert names_found(texts[1], ["RL"]) == names_found(texts[0], ["RL"])


def test_a_focus_names_it_by_them(eng):
    assert focus_matches("diverse archive", "archivo-diverso", "Archivo diverso", ["Diverse archive"])
    assert not focus_matches("diverse archive", "archivo-diverso", "Archivo diverso")
    _merge(eng, "diverse-archive", "archivo-diverso", "operation")
    plan = eng.kg_ground_plan("diverse archive")
    ids = {i["id"] for b in plan["batches"] for i in (b["items"] if isinstance(b, dict) else b)}
    assert edge_id("archivo-diverso", "enables", "niche-search") in ids and len(ids) == 2


def test_the_grounder_of_a_claim_it_brought_sees_them(eng):
    _merge(eng, "diverse-archive", "archivo-diverso", "operation")
    item = eng.kg_ground_item(edge_id("archivo-diverso", "enables", "niche-search"))
    dumped = json.dumps(item, ensure_ascii=False)
    assert '"also_called": ["Diverse archive"]' in dumped and item["span_in_source"]
    assert dumped.count("also_called") == 1   # the other end has none


# ---- a search finds the node by them ------------------------------------------------------------------

def _found(e: KGEngine, text: str) -> "set[str]":
    return {n["id"] for n in e.query_graph(text=text)["nodes"]}


def test_a_search_by_the_retired_name_finds_the_node(eng):
    _merge(eng, "diverse-archive", "archivo-diverso", "operation")
    assert "archivo-diverso" in _found(eng, "diverse archive")
    row = next(n for n in eng.query_graph(text="diverse archive")["nodes"] if n["id"] == "archivo-diverso")
    assert row["also_called"] == ["Diverse archive"] == eng.get_node("archivo-diverso")["also_called"]
    assert "also_called" not in eng.get_node("politica")
    edges = {e["id"] for e in eng.query_graph(text="diverse archive")["edges"]}
    assert edge_id("archivo-diverso", "enables", "optimizacion-de-calidad-y-diversidad") in edges


def test_a_search_by_an_acronym_finds_the_node(eng):
    before = eng.query_graph(text="¿De dónde viene el RL?")
    assert [n["id"] for n in before["nodes"]] == ["rl"] and "RL" in before["query_terms"]
    _merge(eng, "rl", "aprendizaje-por-refuerzo", "operation")
    assert _found(eng, "¿De dónde viene el RL?") == {"aprendizaje-por-refuerzo"}
    ctx = eng.kg_context("¿Qué necesita el RL?")
    assert edge_id("aprendizaje-por-refuerzo", "enables", "politica") in json.dumps(ctx)
    assert "RL" not in eng.query_graph(text="la poda del árbol")["query_terms"]


def test_the_index_keeps_them_across_an_incremental_projection(eng):
    _merge(eng, "diverse-archive", "archivo-diverso", "operation")
    assert "archivo-diverso" in _found(eng, "diverse archive")
    path = eng.canon.node_path("politica")      # another note changes: the survivor's row is carried, not reparsed
    path.write_text(path.read_text(encoding="utf-8") + "\nMás texto.\n", encoding="utf-8")
    assert "archivo-diverso" in _found(eng, "diverse archive")
    graph = json.loads((eng.projector.db_path.parent / "graph.json").read_text(encoding="utf-8"))
    named = [n for n in graph["nodes"] if "also_called" in n]
    assert [(n["id"], n["also_called"]) for n in named] == [("archivo-diverso", ["Diverse archive"])]


def test_an_index_from_before_is_rebuilt_and_read_meanwhile(eng):
    eng.query_graph()
    con = sqlite3.connect(eng.projector.db_path)
    try:
        con.execute("ALTER TABLE nodes DROP COLUMN also_called")
        con.commit()
        assert _names_by_id(con)["rl"] == ["RL"]      # a reader that does not heal it still has the labels
    finally:
        con.close()
    fresh = Projector(eng.canon, eng.projector.derived)
    assert fresh.is_stale()
    fresh.project()
    row = next(n for n in fresh.query_graph(text="RL")["nodes"])
    assert row["id"] == "rl" and "also_called" not in row
    con = sqlite3.connect(eng.projector.db_path)
    try:
        assert "also_called" in {r[1] for r in con.execute("PRAGMA table_info(nodes)")}
    finally:
        con.close()


# ---- what the user and the agents are told -------------------------------------------------------------

def test_the_manual_says_how_to_ask_and_how_to_answer():
    part = MANUAL.split("## One concept under two names", 1)[1].split("\n## ", 1)[0]
    for said in ("Busca conceptos repetidos en el grafo de Burgess de este proyecto.",
                 "Find repeated concepts in this project's Burgess graph.", "«Fusiona 7 y deja el tipo operation»",
                 "`also_called`", "**`/burgess:kg-build` looks for these pairs and asks you** (since 0.41.0)", "copy the project's whole folder first",
                 "**Do not bring back `canon/` alone.**", "**A project under git needs the copy too.**"):
        assert said in part, said
    assert "[More about these pairs](#one-concept-under-two-names)" in " ".join(MANUAL.split())


def test_the_contracts_and_the_commands_say_it():
    def text(path):
        return " ".join((REPO / path).read_text(encoding="utf-8").split())

    assert "under any name in its `also_called` too" in text("agents/extractor.md")
    assert "a span that uses one of them names that node" in text("agents/grounder.md")
    assert "ask which of the two types stays" in text("commands/kg-build.md")
    assert "give both and ask which one stays" in text("commands/kg-ground.md")
