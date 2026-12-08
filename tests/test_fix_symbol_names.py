"""0.38.1: a name written with a symbol («A*», «C++», «C#») names a node.

Field case, the first test project. Its canon holds `a-estrella` («A*») and, since the classical-AI report's build of
2026-12-07, `optimalidad-de-a-estrella` («Optimalidad de A*»): A* returns an optimal solution when its heuristic is
admissible. Two minutes after that node was written, the extractor of the report's comparison table, whose cell reads
«Óptima con heurística admisible (A\\*)», wrote the claim again as `a-estrella-optimo`, merged by hand later that day.
On 2026-12-08 the section on A* of the mechanisms file wrote it as `solucion-optima-de-a-estrella`. Neither section had
either node among its known nodes. `kg_section` names a node by the content words of its id or label
(`buildplan.related_nodes`), and those drop every word under three letters, so the label «A*» had no word left, and
«Optimalidad de A*» only `optimalidad`, which neither section writes.

Now a word of one or two letters or digits with `*`, `#`, `+` or `++` right after it is a name word, symbol included,
in a name and in a text alike (`_name_words`), and so is one whose symbol carries Markdown's escape (`A\\*`, the
report's own spelling). Markdown emphasis and arithmetic are not. Only naming reads it: `related_nodes`, and
`twin_names`, which compares the same two names. Every other reader of words keeps `_words`.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from kg_engine.buildplan import _name_words, _symbol_words, _words, related_nodes, twin_names
from kg_engine.model import Node
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")

A_STAR_SECTION = (
    "### 4.16. Algoritmo A*\n\n"
    "**Descripción breve**\n\n"
    "A* busca en grafos combinando el coste acumulado desde el inicio con una heurística que estima el coste hasta el "
    "objetivo. Si la heurística es admisible, es decir, nunca sobrestima el coste real, la solución que devuelve es "
    "óptima.\n")

# the report's comparison table, as its file writes it (Markdown escapes the asterisk)
COMPARISON_ROW = ("| 1. Búsqueda | Grafo de estados | A\\*, búsqueda local | Óptima con heurística admisible (A\\*) | Alta | "
                  "Experto (la heurística) | Exponencial en el peor caso | Consolidada; núcleo de los planificadores |\n")


def _ids(text: str, nodes) -> "list[str]":
    return [n.id for n in related_nodes(text, nodes)[0]]


# ---- the field case ---------------------------------------------------------------------------------

def test_the_a_star_section_names_a_star_and_its_optimality():
    nodes = [Node(id="a-estrella", label="A*"),
             Node(id="optimalidad-de-a-estrella", label="Optimalidad de A*"),
             Node(id="heuristica-admisible", label="Heurística admisible")]
    assert sorted(_ids(A_STAR_SECTION, nodes)) == ["a-estrella", "heuristica-admisible", "optimalidad-de-a-estrella"]
    assert sorted(_ids(COMPARISON_ROW, nodes)) == ["a-estrella", "heuristica-admisible", "optimalidad-de-a-estrella"]


# ---- what counts as a symbol word ---------------------------------------------------------------------

@pytest.mark.parametrize("text,node", [
    ("A* es óptima con una heurística admisible", Node(id="a-estrella", label="A*")),
    ("el programa está escrito en C++", Node(id="cpp", label="C++")),
    ("los servicios en C# y en F#", Node(id="c-sharp", label="C#")),
    ("D* replanifica al cambiar el mapa", Node(id="d-estrella", label="D*")),
    ("«A*», con su heurística, gana", Node(id="a-estrella", label="A*")),          # quoted, then punctuation
    (r"| A\*, búsqueda local | Óptima con heurística admisible (A\*) |",            # escaped for Markdown
     Node(id="a-estrella", label="A*")),
    ("A* es óptima", Node(id="a-estrella", label=r"A\*")),                          # a label copied with its escape
])
def test_a_name_written_with_a_symbol_is_named_by_a_text_that_writes_it(text, node):
    assert _ids(text, [node]) == [node.id]


@pytest.mark.parametrize("text,node", [
    ("la variante A del método", Node(id="a-estrella", label="A*")),               # the letter alone
    ("el lenguaje C y sus punteros", Node(id="cpp", label="C++")),
    ("el programa está escrito en C++", Node(id="c-sharp", label="C#")),           # another symbol
    ("un producto a*b de dos factores", Node(id="a-estrella", label="A*")),        # arithmetic
])
def test_the_letter_or_another_symbol_does_not_name_it(text, node):
    assert _ids(text, [node]) == []


def test_markdown_emphasis_and_arithmetic_are_not_symbol_words():
    assert _symbol_words("**IA** y *A* y a*b y 1+1 y lp** y +33,7 % y #5") == []


def test_a_symbol_escaped_for_markdown_is_the_same_word():
    assert _symbol_words(r"(A\*), **Algoritmo A\***, C\+\+ y C\#") == ["a*", "a*", "c++", "c#"]
    assert _symbol_words(r"a\*b y A\*\*") == []


def test_symbol_words_are_folded_and_keep_their_symbol():
    assert _symbol_words("A*, C++; C# y Á*") == ["a*", "c++", "c#", "a*"]


def test_a_longer_word_with_a_symbol_stays_a_plain_word():
    assert _name_words("IDA* explora en profundidad") == ["ida", "explora", "profundidad"]


def test_only_naming_reads_them():
    # node terms, wakes, searches and the bearing words keep `_words`, which drops «A*» as before
    assert _words("A* y C++") == []
    assert _name_words("A* y C++") == ["a*", "c++"]


def test_two_nodes_both_labelled_with_one_symbol_name_are_twins():
    # one name of each holds the same one word, «A*»: the twin check reads the names related_nodes reads
    assert twin_names(Node(id="a-estrella", label="A*"), Node(id="algoritmo-a-estrella", label="A*"))
    assert not twin_names(Node(id="a-estrella", label="A*"), Node(id="c-sharp", label="C#"))


# ---- through kg_section -----------------------------------------------------------------------------

@pytest.fixture
def eng(vault: Path, tmp_path: Path) -> KGEngine:
    src = tmp_path / "doc.md"
    src.write_text("## Uno\nDijkstra calcula caminos mínimos.\n\n## Dos\n" + A_STAR_SECTION.split("\n", 1)[1],
                   encoding="utf-8")
    return KGEngine(vault, source_path=src, pack_path=REPO / "pack" / "pack.yaml")


def test_kg_section_lists_the_nodes_named_with_a_symbol(eng):
    eng.canon.write_nodes([Node(id="a-estrella", label="A*"),
                           Node(id="optimalidad-de-a-estrella", label="Optimalidad de A*")], message="seed")
    got = eng.kg_section("doc.md", 2)
    assert {k["id"] for k in got["known_nodes"]} >= {"a-estrella", "optimalidad-de-a-estrella"}
    assert {k["id"] for k in eng.kg_section("doc.md", 1)["known_nodes"]} == set()


def test_the_tools_reference_says_so():
    flat = " ".join(TOOLS.split())
    assert "«A*», «C++» or «C#»" in flat and "0.38.1" in flat
