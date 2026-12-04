"""0.34.1: `kg_section` sends a section's text once when every unit of it is new, as under `--again`.

Field case, 2026-12-03 (Windows, 0.34.0): the user's `/burgess:kg-build --again` on a note whose source-card section
holds 44 KB. Its `kg_section` answer came to 94,880 characters, past the tool's output limit, so the extractor got
an error instead of its section and had to read the answer back from the file the harness saved (`Read`, then
`Grep`). The same happened in 0.34.0's live check. The answer held the section twice: `text`, and `changed.new`,
which under `again=True` repeats every unit of the section (0.26.0).

Now a `changed` view in which every unit is new says `whole: true` in place of `new`: the new text is `text`
itself. A view with only some units new still lists them in `new`, as before. The extractor's contract, the
command's brief, the tool reference and the tool's description say the same.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
CMD = (REPO / "commands" / "kg-build.md").read_text(encoding="utf-8")
EXTRACTOR = (REPO / "agents" / "extractor.md").read_text(encoding="utf-8")
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")

FILE = "Fichas.md"
CLAIM = "La revisión por pares reduce los defectos que llegan a producción"
SECOND = "Los despliegues frecuentes bajan el tiempo de recuperación"
ADDED = "Los tests de mutación encuentran fallos que la cobertura no ve"
NODES = [{"id": "revision-por-pares", "label": "revisión por pares", "node_type": "operation",
          "body": "Revisar el trabajo entre pares."},
         {"id": "defectos-en-produccion", "label": "defectos en producción", "node_type": "metric",
          "body": "Defectos que llegan a producción."}]
EDGE = {"source": "revision-por-pares", "target": "defectos-en-produccion", "relation": "decreases",
        "span": CLAIM, "source_file": FILE}
# A long section, as the field's source cards: many paragraphs, none of them a claim the canon holds.
CARDS = [f"Ficha {i}: una medición del estudio número {i}, con su muestra, su método y sus matices propios."
         for i in range(1, 401)]


def _doc(cards: "list[str]") -> str:
    return ("# Notas\n\n## Fichas\n" + f"{CLAIM}.\n\n{SECOND}.\n\n" + "\n\n".join(cards) + "\n\n"
            "## Glosario\n- **Defecto:** un fallo que llega al usuario.\n")


@pytest.fixture
def src(tmp_path: Path) -> Path:
    path = tmp_path / FILE
    path.write_text(_doc(CARDS), encoding="utf-8")
    return path


@pytest.fixture
def eng(vault: Path, src: Path) -> KGEngine:
    return KGEngine(vault, source_path=src, pack_path=PACK)


def _built(e: KGEngine) -> None:
    """Section 1 built: its extractor read it and wrote one claim, which records the read (0.26.0)."""
    assert e.kg_build_plan("", "")["sections_uncovered"] == 2
    assert e.kg_section(FILE, 1)["ok"]
    out = e.kg_write({"nodes": NODES, "edges": [EDGE]})
    assert out["dispositions"]["ACCEPTED"] == 3, out


def _edit(src: Path, old: str, new: str) -> None:
    text = src.read_text(encoding="utf-8")
    assert old in text
    src.write_text(text.replace(old, new, 1), encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


# ---- the engine -----------------------------------------------------------------------------------------

def test_the_field_case_again_sends_the_section_once(eng):
    _built(eng)
    out = eng.kg_section(FILE, 1, again=True)
    assert out["ok"] and CARDS[-1] in out["text"]
    changed = out["changed"]
    assert changed["again"] is True and changed["whole"] is True
    assert "new" not in changed                                         # through 0.34.0: every unit again
    assert [w["id"] for w in changed["written"]] == ["e_revision-por-pares__decreases__defectos-en-produccion"]
    answer = json.dumps(out, ensure_ascii=False)
    assert answer.count(CARDS[200]) == 1 and answer.count(SECOND) == 1
    assert len(answer) < 1.2 * len(out["text"])                          # through 0.34.0: twice the text


def test_every_unit_new_without_again_says_whole_too(eng, src):
    _built(eng)
    _edit(src, f"{CLAIM}.\n", f"{CLAIM}, sobre todo en equipos grandes.\n")    # the claim's span still holds
    _edit(src, f"{SECOND}.\n", f"{SECOND} tras un fallo.\n")
    for card in CARDS:
        _edit(src, card, card.replace("matices propios", "matices revisados"))
    plan = eng.kg_build_plan("", "")
    fichas = {s["title"]: s for f in plan["files"] for s in f["sections"]}["Fichas"]
    assert fichas["covered"] is True and fichas["changed"]["new_units"] == fichas["changed"]["of"]
    changed = eng.kg_section(FILE, 1)["changed"]
    assert changed["again"] is False and changed["whole"] is True and "new" not in changed


def test_some_units_new_are_still_listed(eng, src):
    _built(eng)
    _edit(src, f"{SECOND}.\n", f"{SECOND}.\n\n{ADDED}.\n")
    changed = eng.kg_section(FILE, 1)["changed"]
    assert changed["new"] == [f"{ADDED}."] and "whole" not in changed


def test_the_tool_answer_says_whole(eng):
    pytest.importorskip("mcp.server.fastmcp")
    from mcp.server.fastmcp import FastMCP

    from kg_engine.server import _register

    _built(eng)
    mcp = FastMCP("burgess-test")
    _register(mcp, eng)
    out = asyncio.run(mcp.call_tool("kg_section", {"source_file": FILE, "section": 1, "again": True}))
    if isinstance(out, tuple):   # (content, structured) on mcp versions that return both
        out = out[0]
    got = json.loads(out[0].text)
    assert got["ok"] and got["changed"]["whole"] is True and "new" not in got["changed"]
    tools = {t.name: t.description for t in asyncio.run(mcp.list_tools())}
    described = _flat(tools["kg_section"])
    assert "`changed` says `whole: true` instead of `new`: the new text is `text` itself, not sent twice" in described


# ---- the texts that say it ----------------------------------------------------------------------------------

def test_the_extractor_reads_text_as_the_new_text_under_whole():
    rule = _flat(EXTRACTOR.split("## A section read again", 1)[1].split("\n## ", 1)[0])
    assert "`changed.whole: true`, in place of `changed.new`, when every one of them is new, as always under" in rule
    assert "the new text is `text` itself, which the engine does not send twice (0.34.1" in rule
    assert ("Write the claims the new text states, and nothing else: `changed.new`, or all of `text` under "
            "`changed.whole`.") in rule
    assert "when the new text states it, write it again with the new span" in rule
    procedure = _flat(EXTRACTOR.split("## Procedure", 1)[1].split("\n## ", 1)[0])
    assert "write only what `changed.new` states, or `text` under `changed.whole`" in procedure


def test_the_brief_and_the_reference_say_so():
    brief = _flat(CMD.split('subagent_type: "burgess:kg-extractor"', 1)[1].split('"""\n)', 1)[0])
    assert "write only the claims `changed.new` states (all of `text` when it says `changed.whole`)" in brief
    flat = _flat(CMD)
    assert "or `changed.whole` when that is all of it, as under `--again`: the section's text, not sent twice" in flat
    tools = _flat(TOOLS)
    assert "`whole: true` (0.34.1), in place of `new`, when every unit of the section is new" in tools
    assert "makes every unit new, so its view always says `whole`" in tools
