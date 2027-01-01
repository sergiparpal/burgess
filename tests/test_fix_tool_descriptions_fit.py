"""0.38.5: every MCP tool description fits in what Claude Code sends the model.

Claude Code cuts an MCP tool's description at 4096 characters, and logs it: since about 2026-11-26 every Burgess
session logged `Tool "kg_ground" description truncated from 8103 to 4096 chars`, and the same for `kg_ground_item`
(5932). The model never saw the later half of `kg_ground`'s rules: how to report a held verdict, the confirming
grounder's rule, `obsolete` for a claim whose passage left its file, the withdrawal of a pin's grounding. Checked on
2026-12-07: no grounder acted on the cut, since only the two grounders hold these tools and their contracts state
every one of those rules, in more detail. The two descriptions now list what the engine checks and returns and leave
each case's rule to the contract, and this keeps every description under the cut.

A description is a docstring, and its length depends on the Python that runs the engine: from 3.13 the compiler
strips the indentation, before that each line goes out with its eight spaces. 0.38.32 passed here on 3.14 with 3846
characters for `kg_ground_plan` and was over the cut, with 4150, on 3.10 and 3.12. So the longest form is measured,
the one in the source, whatever Python runs the test.
"""
from __future__ import annotations

import ast
import asyncio
from pathlib import Path

import pytest

from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
LIMIT = 4096   # Claude Code's cut, in characters


def _tools(tmp_path: Path) -> dict:
    pytest.importorskip("mcp.server.fastmcp")
    from mcp.server.fastmcp import FastMCP

    from kg_engine.server import _register

    notes = tmp_path / "notas.md"
    notes.write_text("## A\n\nUn texto.\n", encoding="utf-8")
    (tmp_path / "project").mkdir()
    eng = KGEngine(tmp_path / "project", tmp_path / "data", source_path=notes, pack_path=PACK)
    mcp = FastMCP("burgess-test")
    _register(mcp, eng)
    return {t.name: t.description or "" for t in asyncio.run(mcp.list_tools())}


def test_every_tool_description_fits(tmp_path):
    tools = _tools(tmp_path)
    assert len(tools) == 50
    assert {name: len(text) for name, text in tools.items() if len(text) > LIMIT} == {}


def test_every_tool_description_fits_as_the_source_indents_it(tmp_path):
    tree = ast.parse((REPO / "scripts" / "kg_engine" / "server.py").read_text(encoding="utf-8"))
    register = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_register")
    sent = _tools(tmp_path)
    written = {n.name: n.body[0].value.value for n in register.body
               if isinstance(n, ast.FunctionDef) and n.name in sent}
    assert set(written) == set(sent)
    for name, text in sent.items():
        assert " ".join(written[name].split()) == " ".join(text.split()), name
    assert {name: len(text) for name, text in written.items() if len(text) > LIMIT} == {}


def test_the_grounding_tools_leave_each_rule_to_the_contract(tmp_path):
    tools = _tools(tmp_path)
    for name in ("kg_ground", "kg_ground_item"):
        assert "Your contract (the grounder's prompt)" in " ".join(tools[name].split()), name
    ground = " ".join(tools["kg_ground"].split())
    # what the engine checks stays named, so a refusal reads as the rule it is
    for code in ("hypothesis-needs-support", "nodes-not-asked", "support-not-usable", "failed-by-lower-level",
                 "span-gone-not-rejected", "terms-not-asked", "needs_confirmation", "move-held-needs-passage"):
        assert code in ground, code
    item = " ".join(tools["kg_ground_item"].split())
    for view in ("`reexamine`", "`span_gone`", "`rejudge`", "`since_rejection`", "`confirm`", "`known_nodes`",
                 "`context.also_in`"):
        assert view in item, view


def test_the_grounders_hold_the_rules_the_descriptions_left_out():
    contract = " ".join((REPO / "agents" / "grounder.md").read_text(encoding="utf-8").split())
    # the held verdict and its second grounder, the gone passage, the pin's withdrawal, the re-judge, the move
    for rule in ("needs_confirmation", "terms-not-asked", "obsolete", "--reexamine", "rejudge", "move"):
        assert rule in contract, rule
