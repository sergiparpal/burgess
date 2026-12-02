"""0.30.0: the build offers to merge one concept two extractors of a wave wrote under two ids.

`kg_section` lists the canon nodes a section names (`known_nodes`, 0.6.0), so an extractor reuses an id another
section wrote. The extractors of one wave read their sections before any of them writes, so none of them sees the
others' nodes, and two of them can write one concept under two ids. Both end-to-end runs did it (2026-11-25 and
-26, Windows): the demo's §2 and §6 extractors wrote `span-present` («Span-present») and
`span-present-provenance` («Span-present provenance») two seconds apart, and nothing ever offered to merge them; a
later `/burgess:kg-perturb` even wrote a duplicate claim under the second id. The field build of 2026-11-07 had
done the same with `recuperacion` and `recuperacion-hibrida`.

Now kg_section keeps the canon's node ids as it serves a section, and each text-claim kg_write pairs a node it
creates with a node another write added since its section was read, when their names are near-identical and a
merge could join them. `kg_build_plan(since=<the build's first planned_at>)` lists those pairs as
`possible_duplicates`, and /burgess:kg-build asks the user whether to merge each one. Nothing merges by itself.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from kg_engine.buildplan import twin_names
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
CMD = (REPO / "commands" / "kg-build.md").read_text(encoding="utf-8")
TOOLS = (REPO / "skills" / "burgess" / "references" / "tools.md").read_text(encoding="utf-8")
EXTRACTOR = (REPO / "agents" / "extractor.md").read_text(encoding="utf-8")

FILE = "source.md"
SPAN_2 = "Span-present provenance grounds a claim far more strongly than inference"
SPAN_6 = "Span-present provenance grounds the authority of the span check"
SPAN_7 = "The span check guards the canon"
DOC = ("# Theory of grounding\n\n"
       f"## Provenance\n{SPAN_2}, because the verifiable span is the check.\n\n"
       f"## The span check\n{SPAN_6}: the check is only as strong as the rule.\n\n"
       f"## The canon\n{SPAN_7}.\n")
TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"   # GitHub-token SHAPED, not a real one

SPAN_PRESENT = {"id": "span-present", "label": "Span-present", "node_type": "primitive",
                "body": "A claim is span-present when it cites a verbatim textual span that a reader can check."}
PROVENANCE = {"id": "span-present-provenance", "label": "Span-present provenance", "node_type": "primitive",
              "body": "The provenance of a claim that quotes its source verbatim."}
CLAIM = {"id": "claim", "label": "claim", "node_type": "primitive", "body": "An assertion the graph holds."}
AUTHORITY = {"id": "authority-of-the-span-check", "label": "authority of the span check", "node_type": "claim",
             "body": "The span check is authoritative."}
CANON = {"id": "canon", "label": "canon", "node_type": "primitive", "body": "The source of truth."}
CHECK = {"id": "span-check", "label": "span check", "node_type": "operation", "body": "The check of a span."}


def _edge(source: str, target: str, span: str, relation: str = "grounds") -> dict:
    return {"source": source, "target": target, "relation": relation, "span": span, "source_file": FILE}


SECTION_2 = {"nodes": [SPAN_PRESENT, CLAIM], "edges": [_edge("span-present", "claim", SPAN_2)]}
SECTION_6 = {"nodes": [PROVENANCE, AUTHORITY],
             "edges": [_edge("span-present-provenance", "authority-of-the-span-check", SPAN_6)]}


@pytest.fixture
def eng(vault: Path, tmp_path_factory) -> KGEngine:
    src = tmp_path_factory.mktemp("notes") / FILE
    src.write_text(DOC, encoding="utf-8")
    return KGEngine(vault, source_path=src, pack_path=PACK)


def _write(e: KGEngine, payload: dict) -> dict:
    out = e.kg_write(json.loads(json.dumps(payload)))
    assert out["dispositions"]["REJECTED"] == 0 and not out["rolled_back"], out
    return out


def _wave(e: KGEngine, *payloads: "tuple[int, dict]") -> None:
    """One wave: every extractor reads its section, then each writes, as parallel subagents do."""
    for section, _p in payloads:
        assert e.kg_section(FILE, section)["ok"]
    for _s, p in payloads:
        _write(e, p)


def _pairs(plan: dict) -> "list[tuple[str, str]]":
    return [(p["first"]["id"], p["second"]["id"]) for p in plan.get("possible_duplicates", [])]


# ---- the names ------------------------------------------------------------------------------------------

def _n(nid: str, label: str = "") -> SimpleNamespace:
    return SimpleNamespace(id=nid, label=label or nid)


@pytest.mark.parametrize("a,b", [
    (_n("span-present", "Span-present"), _n("span-present-provenance", "Span-present provenance")),   # e2e
    (_n("recuperacion", "Recuperación (híbrida + reranking)"),                                         # field
     _n("recuperacion-hibrida", "Recuperación híbrida")),
    (_n("revision-humana"), _n("revisiones-humanas")),            # a plural, accents and hyphens aside
    (_n("agente"), _n("agentes")),                                 # one word against one word
    (_n("frustracion-del-experto"), _n("experto-frustracion")),    # the same words in another order
])
def test_near_identical_names_are_twins(a, b):
    assert twin_names(a, b) and twin_names(b, a)


@pytest.mark.parametrize("a,b", [
    (_n("bridge"), _n("bridge-intuition")),                        # one added word to a one-word name
    (_n("specificity"), _n("specificity-weighted-betweenness")),   # two added words
    (_n("expert-satisfaction-lower-when-enabled"), _n("novice-satisfaction-higher-when-enabled")),   # n1
    (_n("idea-cita-fuera-de-contexto-c1c"), _n("idea-cita-fuera-de-contexto-c1f")),   # one word apart, no more
    (_n("stochastic-inference"), _n("unsupported-inference")),
])
def test_names_that_differ_are_not(a, b):
    assert not twin_names(a, b) and not twin_names(b, a)


# ---- the field case -------------------------------------------------------------------------------------

def test_two_extractors_of_one_wave_get_their_pair_offered(eng):
    start = eng.kg_build_plan("", "")
    assert start["ok"] and start["planned_at"] and "possible_duplicates" not in start
    _wave(eng, (1, SECTION_2), (2, SECTION_6))
    plan = eng.kg_build_plan("", "", since=start["planned_at"])
    assert plan["possible_duplicates"] == [{
        "first": {"id": "span-present", "label": "Span-present", "node_type": "primitive",
                  "body": SPAN_PRESENT["body"], "edges": 1},
        "second": {"id": "span-present-provenance", "label": "Span-present provenance", "node_type": "primitive",
                   "body": PROVENANCE["body"], "edges": 1},
    }]
    # and the two nodes are still apart: nothing merges by itself
    assert {"span-present", "span-present-provenance"} <= set(eng._canon_baseline())


def test_the_pair_is_offered_whichever_extractor_writes_first(eng):
    start = eng.kg_build_plan("", "")["planned_at"]
    for section in (1, 2):
        assert eng.kg_section(FILE, section)["ok"]
    _write(eng, SECTION_6)
    _write(eng, SECTION_2)
    assert _pairs(eng.kg_build_plan("", "", since=start)) == [("span-present-provenance", "span-present")]


def test_an_extractor_that_could_see_the_node_is_not_second_guessed(eng):
    # A later wave reads after the earlier one wrote: `known_nodes` showed the node, and the extractor chose.
    start = eng.kg_build_plan("", "")["planned_at"]
    _wave(eng, (1, SECTION_2))
    assert "span-present" in {n["id"] for n in eng.kg_section(FILE, 2)["known_nodes"]}
    _write(eng, SECTION_6)
    assert "possible_duplicates" not in eng.kg_build_plan("", "", since=start)


def test_a_section_read_again_sees_the_canon_of_that_moment(eng):
    start = eng.kg_build_plan("", "")["planned_at"]
    for section in (1, 2):
        assert eng.kg_section(FILE, section)["ok"]
    _write(eng, SECTION_2)
    assert eng.kg_section(FILE, 2)["ok"]          # the second extractor read again before writing
    _write(eng, SECTION_6)
    assert "possible_duplicates" not in eng.kg_build_plan("", "", since=start)


def test_one_extractor_that_writes_both_names_means_two_concepts(eng):
    start = eng.kg_build_plan("", "")["planned_at"]
    assert eng.kg_section(FILE, 1)["ok"]
    _write(eng, {"nodes": [SPAN_PRESENT, PROVENANCE, CLAIM],
                 "edges": [_edge("span-present", "claim", SPAN_2),
                           _edge("span-present-provenance", "claim", SPAN_2, "enables")]})
    assert "possible_duplicates" not in eng.kg_build_plan("", "", since=start)


def test_a_node_the_later_write_names_is_never_its_twin(eng):
    # The second extractor coined the first one's id by itself: one node, not two.
    start = eng.kg_build_plan("", "")["planned_at"]
    six = {"nodes": [PROVENANCE, AUTHORITY, SPAN_PRESENT],
           "edges": SECTION_6["edges"] + [_edge("span-present", "authority-of-the-span-check", SPAN_6, "enables")]}
    _wave(eng, (1, SECTION_2), (2, six))
    assert "possible_duplicates" not in eng.kg_build_plan("", "", since=start)


def test_a_write_no_read_stands_behind_compares_nothing(eng):
    start = eng.kg_build_plan("", "")["planned_at"]
    _write(eng, SECTION_2)
    _write(eng, SECTION_6)                          # no kg_section: not an extraction this engine served
    assert "possible_duplicates" not in eng.kg_build_plan("", "", since=start)


def test_types_a_merge_refuses_are_not_offered_but_a_placeholder_is(eng):
    start = eng.kg_build_plan("", "")["planned_at"]
    operation = {**PROVENANCE, "node_type": "operation"}
    _wave(eng, (1, SECTION_2), (2, {**SECTION_6, "nodes": [operation, AUTHORITY]}))
    assert "possible_duplicates" not in eng.kg_build_plan("", "", since=start)
    # an end the payload names without declaring it lands untyped, and a merge takes a placeholder
    start = eng.kg_build_plan("", "")["planned_at"]
    seven = {"nodes": [CANON], "edges": [_edge("span-checks", "canon", SPAN_7, "defends_against")]}
    eight = {"nodes": [CHECK], "edges": [_edge("span-check", "canon", SPAN_7, "enables")]}
    assert eng.kg_section(FILE, 3)["ok"] and eng.kg_section(FILE, 3)["ok"]
    _write(eng, eight)
    out = _write(eng, seven)
    assert out["placeholders"] == ["span-checks"]
    pairs = eng.kg_build_plan("", "", since=start)["possible_duplicates"]
    assert [(p["first"]["id"], p["second"]["id"], p["second"]["node_type"]) for p in pairs] == [
        ("span-check", "span-checks", "undeclared-type")]


# ---- what the plan lists, and when ----------------------------------------------------------------------

def test_a_plan_without_since_lists_none(eng):
    eng.kg_build_plan("", "")
    _wave(eng, (1, SECTION_2), (2, SECTION_6))
    plan = eng.kg_build_plan("", "")
    assert plan["ok"] and "possible_duplicates" not in plan and "since_unread" not in plan


def test_a_later_build_does_not_offer_a_pair_again(eng):
    first = eng.kg_build_plan("", "")["planned_at"]
    _wave(eng, (1, SECTION_2), (2, SECTION_6))
    assert _pairs(eng.kg_build_plan("", "", since=first))
    later = "2999-01-01T00:00:00+00:00"            # the first plan of a build that starts after the answer
    assert "possible_duplicates" not in eng.kg_build_plan("", "", since=later)


def test_a_pair_noted_twice_is_listed_once(eng):
    # Two writes never overlap today (FastMCP runs a sync tool in its event loop), so a pair is noted once. Were
    # they ever to run side by side, both could note it, in either order: the user is still asked once.
    start = eng.kg_build_plan("", "")["planned_at"]
    _wave(eng, (1, SECTION_2), (2, SECTION_6))
    t = eng._twins[0]
    eng._twins += [dict(t), {"first": t["second"], "second": t["first"], "found_at": t["found_at"]}]
    assert _pairs(eng.kg_build_plan("", "", since=start)) == [("span-present", "span-present-provenance")]


def test_a_merged_pair_leaves_the_list(eng):
    start = eng.kg_build_plan("", "")["planned_at"]
    _wave(eng, (1, SECTION_2), (2, SECTION_6))
    assert eng.kg_merge("span-present-provenance", "span-present")["ok"]
    assert "possible_duplicates" not in eng.kg_build_plan("", "", since=start)


def test_a_since_that_is_not_a_time_lists_none_and_the_build_goes_on(eng):
    eng.kg_build_plan("", "")
    _wave(eng, (1, SECTION_2), (2, SECTION_6))
    plan = eng.kg_build_plan("", "", since="the start of the build")
    assert plan["ok"] and plan["files"] and "possible_duplicates" not in plan
    assert "planned_at" in plan["since_unread"]


def test_a_refused_plan_carries_no_time(eng):
    plan = eng.kg_build_plan("../elsewhere.md", "", since="2020-01-01T00:00:00+00:00")
    assert not plan["ok"] and "planned_at" not in plan and "possible_duplicates" not in plan


def test_the_leads_plan_lists_them_too(eng):
    start = eng.kg_build_plan("--leads", "")
    assert start["ok"] and start["mode"] == "leads" and start["planned_at"]
    _wave(eng, (1, SECTION_2), (2, SECTION_6))
    assert _pairs(eng.kg_build_plan("--leads", "", since=start["planned_at"])) == [
        ("span-present", "span-present-provenance")]


def test_a_leads_read_counts_as_a_read(eng):
    start = eng.kg_build_plan("", "")["planned_at"]
    assert eng.kg_section(FILE, 1, leads=True)["ok"] and eng.kg_section(FILE, 2, leads=True)["ok"]
    _write(eng, SECTION_2)
    _write(eng, SECTION_6)
    assert _pairs(eng.kg_build_plan("", "", since=start)) == [("span-present", "span-present-provenance")]


def test_a_long_body_is_cut_and_a_secret_in_it_leaves_scrubbed(eng):
    start = eng.kg_build_plan("", "")["planned_at"]
    long_body = f"Token {TOKEN} pasted by mistake. " + "Words that go on. " * 30
    _wave(eng, (1, SECTION_2), (2, {**SECTION_6, "nodes": [{**PROVENANCE, "body": long_body}, AUTHORITY]}))
    plan = eng.kg_build_plan("", "", since=start)
    body = plan["possible_duplicates"][0]["second"]["body"]
    assert TOKEN not in json.dumps(plan) and body.endswith("…") and len(body) <= 250


def test_a_write_never_fails_for_its_comparison(eng, monkeypatch):
    eng.kg_build_plan("", "")
    for section in (1, 2):
        assert eng.kg_section(FILE, section)["ok"]
    _write(eng, SECTION_2)
    monkeypatch.setattr("kg_engine.server.twin_names", lambda a, b: 1 / 0)
    assert _write(eng, SECTION_6)["dispositions"]["ACCEPTED"] == 3


def test_the_tool_takes_since(eng):
    pytest.importorskip("mcp.server.fastmcp")
    import asyncio

    from mcp.server.fastmcp import FastMCP

    from kg_engine.server import _register

    def call(name: str, args: dict) -> dict:
        out = asyncio.run(mcp.call_tool(name, args))
        if isinstance(out, tuple):
            out = out[0]
        return json.loads(out[0].text)

    mcp = FastMCP("burgess-test")
    _register(mcp, eng)
    start = call("kg_build_plan", {"arguments": "", "configured_wave_size": ""})["planned_at"]
    _wave(eng, (1, SECTION_2), (2, SECTION_6))
    plan = call("kg_build_plan", {"arguments": "", "configured_wave_size": "", "since": start})
    assert _pairs(plan) == [("span-present", "span-present-provenance")]
    assert "possible_duplicates" not in call("kg_build_plan", {"arguments": "", "configured_wave_size": ""})


# ---- the texts that wire it together --------------------------------------------------------------------

def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_build_keeps_its_first_plan_time_and_passes_it_on_every_probe():
    flat = _flat(CMD)
    assert "`planned_at` (0.30.0), the time of this plan. Keep the first plan's as it came" in flat
    assert ('call `kg_build_plan` again with the same two arguments, plus `since: "<the first plan\'s '
            'planned_at>"`, and once more after the last wave') in flat
    assert "call `kg_build_plan` again with the same arguments and `since`" in flat          # leads mode
    assert "`since_unread` in a plan" in flat


def test_the_build_asks_the_user_and_merges_only_what_the_answer_names():
    flat = _flat(CMD)
    step = flat.split("### 4. Merge what the user calls one concept (`kg_merge`, 0.30.0)")[1].split("## Leads mode")[0]
    assert step.startswith(" Only when the last plan lists `possible_duplicates`.")
    assert "with the exact reply to type, for example «Fusiona 1 y 3» or «Ninguna», and **stop until the user answers**" in step
    assert "Merge nothing without that answer, and only the pairs it names" in step
    assert 'kg_merge(from_id: "<second\'s id>", into_id: "<first\'s id>")' in step
    assert "A merge is no verdict" in step
    assert "nothing merges by itself" in flat
    # the report shows each pair so the user can judge, and says the engine only matched names
    assert "Say that the engine matched the names only" in flat
    assert re.search(r"show them and ask as a build's step 3 and step 4 do, and merge only what the user names",
                     flat)


def test_the_extractor_contract_is_unchanged_it_still_creates_a_node_when_in_doubt():
    # The comparison is the engine's, after the write: the extractor neither sees nor answers it.
    assert "**When in doubt, create a new node.** A duplicate can be merged later with `kg_merge`" in EXTRACTOR
    assert "possible_duplicates" not in EXTRACTOR


def test_the_tools_reference_documents_it():
    flat = _flat(TOOLS)
    assert "kg_build_plan(arguments=\"\", configured_wave_size=\"\", since=\"\")" in flat
    for field in ("`planned_at` (0.30.0)", "`since` (0.30.0)", "`possible_duplicates` (0.30.0",
                  "`buildplan.twin_names`", "`since_unread`"):
        assert field in flat, field
