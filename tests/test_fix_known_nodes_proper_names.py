"""0.38.21: past the cap of known nodes, a node the section names by a proper name still shows.

`kg_section` lists the canon nodes whose name the section mentions, at most 60 (`KNOWN_NODES_LIMIT`), ranked by the
share of their name found, then its weight. A node named in part ranked after every node named in full. In the first
test project (1,295 nodes) 189 of 269 sections name more than 60 nodes, mostly through generic two-word names named
in full (`coste-por-familia`, `analisis-de-errores`).

Field build of 2026-12-09: a section that wrote «ATLANTIS» listed `atlantis-aixcc` («ATLANTIS (AIxCC)») 321st of 417,
and its extractor coined `atlantis`, which the user merged into it. Through 0.38.20 the systems a long section cites
(FunSearch, SATNet, MCTS, CoALA) often ranked past 60 the same way.

Now up to 20 more nodes follow the 60: those of at most two words whose name holds a word at most five names of the
canon use, which the section writes as a proper name (a capital after its first letter, or a symbol). Measured on
the first test project: median 0 more a section, 90th percentile 2, the most 15.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from kg_engine.buildplan import (KNOWN_NODES_LIMIT, PROPER_NAME_EXTRA, PROPER_NAME_RARE, PROPER_NAME_WORDS,
                                 _proper_words, related_nodes)
from kg_engine.model import Node
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
EXTRACTOR = " ".join((REPO / "agents" / "extractor.md").read_text(encoding="utf-8").split())
TOOLS = " ".join((REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8").split())

GENERIC = [f"Coste{i:02d} familia{i:02d}" for i in range(70)]   # 70 two-word names the section names in full


def _node(nid: str, label: str) -> Node:
    return Node(id=nid, label=label, node_type="primitive", body=label)


def _canon(*extra: Node) -> "list[Node]":
    return [_node(f"coste{i:02d}-familia{i:02d}", label) for i, label in enumerate(GENERIC)] + list(extra)


def _ids(text: str, nodes) -> "tuple[list[str], int]":
    shown, total = related_nodes(text, nodes)
    return [n.id for n in shown], total


TEXT = " ".join(GENERIC) + "."


def test_the_constants():
    assert (KNOWN_NODES_LIMIT, PROPER_NAME_WORDS, PROPER_NAME_RARE, PROPER_NAME_EXTRA) == (60, 2, 5, 20)


def test_a_system_the_section_names_in_capitals_shows_past_the_cap():
    """The field case: «ATLANTIS» names `atlantis-aixcc` in part, after 70 names named in full."""
    ids, total = _ids(TEXT + " El sistema ATLANTIS ganó la final.", _canon(_node("atlantis-aixcc", "ATLANTIS (AIxCC)")))
    assert total == 71
    assert len(ids) == 61 and ids[-1] == "atlantis-aixcc"


@pytest.mark.parametrize("written", ["SATNet", "AlphaEvolve", "MCTS", "A*", "C++"])
def test_a_proper_name_in_any_of_its_forms(written):
    label = {"A*": "A*", "C++": "C++"}.get(written, written)
    nid = {"A*": "a-estrella", "C++": "cpp"}.get(written, written.lower())
    ids, _ = _ids(TEXT + f" Se compara con {written} en la prueba.", _canon(_node(nid, f"{label} (variante)")))
    assert ids[-1] == nid


def test_a_word_capitalized_at_the_start_of_a_sentence_is_no_proper_name():
    ids, total = _ids(TEXT + " Atlantis ganó la final.", _canon(_node("atlantis-aixcc", "ATLANTIS (AIxCC)")))
    assert total == 71 and "atlantis-aixcc" not in ids


def test_a_word_many_names_use_is_not_enough():
    """`radar` in six names: written in capitals, it names none of them past the cap."""
    radars = [_node(f"radar-{k}", f"RADAR {k}") for k in ("norte", "oeste", "centro", "alto", "lejano", "cercano")]
    ids, total = _ids(TEXT + " El RADAR decide.", _canon(*radars))
    assert total == 76 and len(ids) == 60


def test_a_long_name_is_not_added():
    ids, _ = _ids(TEXT + " El sistema ATLANTIS ganó.", _canon(_node("atlantis-aixcc-ronda-final", "ATLANTIS AIxCC ronda final")))
    assert "atlantis-aixcc-ronda-final" not in ids


def test_at_most_twenty_more():
    systems = [_node(f"sistema{i:02d}-x", f"Sistema{i:02d} X") for i in range(30)]
    text = TEXT + " " + " ".join(f"SISTEMA{i:02d}" for i in range(30)) + "."
    ids, total = _ids(text, _canon(*systems))
    assert total == 100 and len(ids) == KNOWN_NODES_LIMIT + PROPER_NAME_EXTRA
    assert ids[60:] == [f"sistema{i:02d}-x" for i in range(20)]


def test_a_short_list_is_unchanged():
    nodes = [_node("atlantis-aixcc", "ATLANTIS (AIxCC)"), _node("coste00-familia00", "Coste00 familia00")]
    assert _ids("ATLANTIS y Coste00 familia00.", nodes) == (["coste00-familia00", "atlantis-aixcc"], 2)


def test_proper_words():
    assert {"atlantis", "satnet", "alphaevolve", "mcts", "a*"} <= _proper_words(
        "ATLANTIS, SATNet, AlphaEvolve, MCTS y A*.")
    assert "atlantis" not in _proper_words("Atlantis empieza la frase.")


# ---- kg_section ----------------------------------------------------------------------------------------------------

@pytest.fixture
def eng(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notas"
    notes.mkdir()
    (notes / "informe.md").write_text("## Debate\n\n" + TEXT + " El sistema ATLANTIS ganó la final.\n", encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    e.canon.write_nodes(_canon(_node("atlantis-aixcc", "ATLANTIS (AIxCC)")), message="canon")
    return e


def test_kg_section_lists_it_and_counts_the_rest(eng):
    got = eng.kg_section("informe.md", 1)
    assert got["ok"]
    ids = [n["id"] for n in got["known_nodes"]]
    assert len(ids) == 61 and ids[-1] == "atlantis-aixcc"
    assert got["known_nodes_more"] == 10


def test_the_extractor_and_the_reference_say_it():
    assert "then up to 20 more it names by a proper name (0.38.21)" in EXTRACTOR
    assert "then up to 20 more it names by a proper name (0.38.21" in TOOLS
