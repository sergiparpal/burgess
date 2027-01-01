"""0.41.0: a build looks for one concept written under two names, and the user says which to merge.

Each extractor names a concept as its section writes it, so «RL» and «Aprendizaje por refuerzo» are two nodes. Since
0.40.0 the user could ask for a review in plain words and merge the pairs; nothing asked for it by itself, and the
user asked why (2027-01-01). On seven test graphs no rule by name was right often enough, and a reader was: replayed on
real builds, a Sonnet reader of the new concepts against the rest, and then of each pair's passages, offered 75 pairs,
66 of them one concept to both of two blind judges, and one it was the only one to see.

The reader is a subagent (`agents/matcher.md`). The engine gives it the concepts (`kg_concept_list`), the passages of
the pairs it has in mind and a place to offer them (`kg_same_concepts`), and the build's next plan lists its offer as
`possible_duplicates`. Nothing merges by itself.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml

from kg_engine import sameconcept
from kg_engine.model import Edge, EpistemicState, Node, Provenance
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
CMD = (REPO / "commands" / "kg-build.md").read_text(encoding="utf-8")
MATCHER = (REPO / "agents" / "matcher.md").read_text(encoding="utf-8")
TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"   # GitHub-token SHAPED, not a real one

BEFORE, BUILD, LATER = "2027-01-01T08:00:00+00:00", "2027-01-01T10:00:00+00:00", "2027-01-01T10:05:00+00:00"
RL, LEARNING = "rl", "aprendizaje-por-refuerzo"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _edge(a: str, relation: str, b: str, span: str, state=EpistemicState.UNVERIFIED) -> Edge:
    return Edge(source=a, target=b, relation=relation, span=span, source_file="notas.md", epistemic_state=state)


@pytest.fixture
def eng(tmp_path):
    notes = tmp_path / "notas.md"
    notes.write_text("## A\n\nEl RL entrena los modelos de razonamiento.\n", encoding="utf-8")
    (tmp_path / "project").mkdir()
    eng = KGEngine(tmp_path / "project", tmp_path / "data", source_path=notes, pack_path=PACK)
    for node in (
        Node(id=LEARNING, label="Aprendizaje por refuerzo", node_type="primitive", body="Aprende por recompensa.",
             created_at=BEFORE),
        Node(id="modelos", label="Modelos de razonamiento", node_type="primitive", body="Modelos que razonan.",
             created_at=BEFORE),
        Node(id=RL, label="RL", node_type="operation", body="Con lo que se entrenan los modelos.", created_at=LATER,
             edges=[_edge(RL, "enables", "modelos", "El RL entrena los modelos de razonamiento"),
                    _edge(RL, "grounds", "modelos", "una cita rechazada", EpistemicState.REJECTED)]),
        Node(id="razonadores", label="Razonadores", node_type="primitive", body="Modelos que razonan.",
             created_at=LATER),
    ):
        eng.canon.write_one(node)
    return eng


def _offer(eng, since=BUILD, **over):
    eng.kg_same_concepts([{"a": RL, "b": LEARNING}], since)
    row = {"a": RL, "b": LEARNING, "keep": LEARNING, "node_type": "primitive", "why": "siglas", **over}
    return eng.kg_same_concepts([row], since, offer_to_user=True)


# ---- the list ---------------------------------------------------------------------------------------------

def test_the_list_splits_the_build_s_concepts_from_the_others(eng):
    got = eng.kg_concept_list(BUILD)
    assert got["ok"] and (got["new_concepts"], got["known_concepts"], got["parts"]) == (2, 2, 1)
    assert got["new"].splitlines() == ["razonadores | Razonadores | primitive | Modelos que razonan.",
                                       "rl | RL | operation | Con lo que se entrenan los modelos."]
    assert got["known"].splitlines()[0] == ("aprendizaje-por-refuerzo | Aprendizaje por refuerzo | primitive | "
                                            "Aprende por recompensa.")


def test_without_a_time_every_concept_is_new(eng):
    got = eng.kg_concept_list()
    assert (got["new_concepts"], got["known_concepts"], got["known"]) == (4, 0, "")


def test_a_concept_created_at_the_plan_s_second_is_new(eng):
    assert eng.kg_concept_list(LATER)["new_concepts"] == 2


def test_a_proposal_or_a_concept_judged_not_to_stand_is_left_out(eng):
    eng.canon.write_one(Node(id="idea", label="Idea", provenance=Provenance.HYPOTHESIZED, created_at=LATER))
    eng.canon.write_one(Node(id="caida", label="Caída", epistemic_state=EpistemicState.REJECTED, created_at=LATER))
    got = eng.kg_concept_list(BUILD)
    assert got["new_concepts"] == 2 and "idea" not in got["new"] and "caida" not in got["new"]
    for dead in ("idea", "caida"):
        told = eng.kg_same_concepts([{"a": dead, "b": RL}], BUILD)
        assert not told["pairs"] and "a proposal, or was judged not to stand" in told["problems"][0]["problem"]


def test_a_line_shows_the_other_names_and_stays_one_line():
    node = Node(id="x", label="Un\nnombre", body="Una\n\ndefinición " + "larga " * 60, also_called=["EX", "Equis"])
    line = sameconcept.concept_line(node)
    assert line.startswith("x | Un nombre (also called: EX; Equis) | untyped | Una definición larga")
    assert "\n" not in line and line.endswith("…") and len(line) < 260
    assert sameconcept.concept_line(Node(id="y", label="Y", node_type="claim")) == "y | Y | claim | (none)"


def test_a_long_list_comes_in_parts_that_lose_no_line(eng, monkeypatch):
    nodes = [Node(id=f"n{i:03}", label=f"N{i}", body="palabra " * 20, created_at=LATER) for i in range(40)]
    cut = sameconcept.parts(nodes[:25], nodes[25:], limit=1000)
    assert len(cut) > 1 and all(len("\n".join(p["new"] + p["known"])) <= 1000 for p in cut)
    assert [ln for p in cut for ln in p["new"]] == [sameconcept.concept_line(n) for n in nodes[:25]]
    assert [ln for p in cut for ln in p["known"]] == [sameconcept.concept_line(n) for n in nodes[25:]]
    assert sameconcept.parts([], []) == [{"new": [], "known": []}]
    monkeypatch.setattr(sameconcept, "parts", lambda new, known, clean: cut)
    assert eng.kg_concept_list(BUILD, 2)["part"] == 2
    for wrong in (0, len(cut) + 1, "dos"):
        assert eng.kg_concept_list(BUILD, wrong)["ok"] is False


def test_a_part_reaches_the_reader_whole():
    # A tool that declares 100,000 characters shows them whole; JSON and the scrub's placeholders add to the text.
    from kg_engine import server
    assert sameconcept.PART_CHARS * 1.15 < server._WHOLE_ANSWER["anthropic/maxResultSizeChars"]


def test_a_time_that_is_not_one_is_refused(eng):
    assert "planned_at" in eng.kg_concept_list("ayer")["error"]
    assert eng.kg_same_concepts([{"a": RL, "b": LEARNING}], "ayer")["ok"] is False


def test_the_near_identical_names_of_the_wave_are_handed_to_the_reader(eng):
    eng._twins.append({"first": "modelos", "second": "razonadores", "found_at": LATER})
    assert eng.kg_concept_list(BUILD)["near_names"] == [["modelos", "razonadores"]]
    assert "near_names" not in eng.kg_concept_list("2027-01-01T11:00:00+00:00")


# ---- the second look --------------------------------------------------------------------------------------

def test_a_pair_comes_back_with_its_live_passages(eng):
    got = eng.kg_same_concepts([{"a": RL, "b": LEARNING}], BUILD)
    a, b = got["pairs"][0]["a"], got["pairs"][0]["b"]
    assert (a["id"], a["node_type"], b["label"]) == (RL, "operation", "Aprendizaje por refuerzo")
    assert a["claims"] == [{"claim": "rl enables modelos", "span": "El RL entrena los modelos de razonamiento"}]
    assert b["claims"] == []


def test_the_claim_that_joins_the_two_comes_first():
    a = Node(id="a", edges=[_edge("a", "enables", f"x{i}", f"cita {i}", EpistemicState.GROUNDED) for i in range(5)]
             + [_edge("a", "grounds", "b", "a sostiene b")])
    quoted = sameconcept.passages([a, Node(id="b")])
    claims = sameconcept.concept_view(a, quoted, "b")["claims"]
    assert len(claims) == sameconcept.MAX_PASSAGES and claims[0] == {"claim": "a grounds b", "span": "a sostiene b"}
    assert sameconcept.concept_view(a, quoted, "x9")["claims"][0]["span"] == "cita 0"     # grounded ones first


def test_each_pair_not_taken_says_why(eng):
    told = eng.kg_same_concepts([{"a": RL, "b": "nadie"}, {"a": RL, "b": RL}, {"a": LEARNING, "b": "modelos"},
                                 {"a": RL, "b": LEARNING}, {"a": LEARNING, "b": RL}, "rl"], BUILD)
    assert len(told["pairs"]) == 1
    why = {p["pair"]: p["problem"] for p in told["problems"]}
    assert why[1] == "no such concept: nadie" and why[2] == "the same concept twice"
    assert why[3].startswith("neither is new") and why[5] == "the same pair twice"
    assert why[6].startswith("no such concept")
    assert eng.kg_same_concepts([], BUILD)["ok"] is False


def test_a_call_reads_at_most_forty_pairs(eng, monkeypatch):
    monkeypatch.setattr(sameconcept, "MAX_PAIRS", 1)
    told = eng.kg_same_concepts([{"a": RL, "b": LEARNING}, {"a": RL, "b": "modelos"}], BUILD)
    assert len(told["pairs"]) == 1 and "send it in another call" in told["problems"][0]["problem"]


def test_an_answer_too_long_for_one_call_leaves_pairs_for_the_next(eng, monkeypatch):
    monkeypatch.setattr(sameconcept, "PART_CHARS", 300)
    told = eng.kg_same_concepts([{"a": RL, "b": LEARNING}, {"a": RL, "b": "modelos"}], BUILD)
    assert len(told["pairs"]) == 1
    assert told["problems"] == [{"a": RL, "b": "modelos", "problem": "past one answer: send it in another call"}]
    late = eng.kg_same_concepts([{"a": RL, "b": "modelos", "keep": "modelos", "node_type": "primitive"}], BUILD,
                                offer_to_user=True)
    assert late["problems"][0]["problem"].startswith("not-read")          # what it was not shown, it cannot offer


# ---- the offer --------------------------------------------------------------------------------------------

def test_a_pair_is_offered_only_after_its_passages_were_read(eng):
    row = {"a": RL, "b": LEARNING, "keep": LEARNING, "node_type": "primitive", "why": "siglas"}
    told = eng.kg_same_concepts([row], BUILD, offer_to_user=True)
    assert told["offered"] == [] and told["problems"][0]["problem"].startswith("not-read")
    plan = eng.kg_build_plan("", "", BUILD)
    assert "concepts_compared" not in plan and "possible_duplicates" not in plan    # nothing right in it: not done
    assert len(_offer(eng)["offered"]) == 1


def test_the_build_s_next_plan_lists_the_offer_with_the_type_and_the_reason(eng):
    before = eng.kg_build_plan("", "", BUILD)
    assert before["new_concepts"] == 2 and "concepts_compared" not in before
    offered = _offer(eng)["offered"]
    plan = eng.kg_build_plan("", "", BUILD)
    assert plan["concepts_compared"] is True and plan["possible_duplicates"] == offered
    pair = offered[0]
    assert (pair["first"]["id"], pair["second"]["id"]) == (LEARNING, RL)      # the one whose name stays first
    assert (pair["node_type"], pair["why"]) == ("primitive", "siglas")
    assert pair["second"]["edges"] == 2
    assert "new_concepts" not in eng.kg_build_plan()                          # a build's first plan asks nothing


def test_the_offer_says_which_name_and_which_type_stay(eng):
    assert "keep is the id" in _offer(eng, keep="modelos")["problems"][0]["problem"]
    assert "operation or primitive" in _offer(eng, node_type="claim")["problems"][0]["problem"]
    assert "operation or primitive" in _offer(eng, node_type=None)["problems"][0]["problem"]


def test_a_pair_of_one_type_proposes_none(eng):
    eng.kg_same_concepts([{"a": "razonadores", "b": "modelos"}], BUILD)
    offered = eng.kg_same_concepts([{"a": "razonadores", "b": "modelos", "keep": "modelos", "node_type": "claim",
                                     "why": "sinónimo"}], BUILD, offer_to_user=True)["offered"]
    assert "node_type" not in offered[0]


def test_the_reader_s_offer_replaces_the_pairs_by_name_even_when_it_is_empty(eng):
    eng._twins.append({"first": "modelos", "second": "razonadores", "found_at": LATER})
    assert len(eng.kg_build_plan("", "", BUILD)["possible_duplicates"]) == 1
    assert eng.kg_same_concepts([], BUILD, offer_to_user=True) == {"ok": True, "offered": []}
    plan = eng.kg_build_plan("", "", BUILD)
    assert plan["concepts_compared"] is True and "possible_duplicates" not in plan


def test_another_build_does_not_offer_the_pair_again(eng):
    _offer(eng)
    later = "2099-01-01T00:00:00+00:00"
    assert "neither is new" in eng.kg_same_concepts([{"a": RL, "b": LEARNING}], later)["problems"][0]["problem"]
    plan = eng.kg_build_plan("", "", later)
    assert plan["new_concepts"] == 0 and "possible_duplicates" not in plan


def test_the_answer_merges_with_the_type_shown_and_the_pair_leaves_the_list(eng):
    pair = _offer(eng)["offered"][0]
    done = eng.kg_merge(pair["second"]["id"], pair["first"]["id"], pair["node_type"])
    assert done["ok"] and eng.canon.read_node(LEARNING).also_called == ["RL"]
    assert "possible_duplicates" not in eng.kg_build_plan("", "", BUILD)


def test_a_type_changed_since_the_offer_takes_the_pair_off_the_list(eng):
    _offer(eng)
    for nid, kind in ((RL, "claim"), (LEARNING, "operation")):
        node = eng.canon.read_node(nid)
        node.node_type = kind
        eng.canon.write_one(node)
    assert "possible_duplicates" not in eng.kg_build_plan("", "", BUILD)


def test_a_review_of_the_whole_graph_is_reported_not_offered(eng):
    assert len(eng.kg_same_concepts([{"a": LEARNING, "b": RL}])["pairs"]) == 1       # its passages are read all the same
    told = eng.kg_same_concepts([{"a": LEARNING, "b": RL, "keep": LEARNING}], offer_to_user=True)
    assert told["ok"] is False and "report them instead" in told["error"]
    assert "concepts_compared" not in eng.kg_build_plan("", "", BUILD)               # that build's own is still to do


def test_the_offer_says_in_its_own_name_that_the_user_decides():
    # Claude Code's auto mode judges a call by its name and its arguments. `final: true` read as the merge itself, and
    # two of three live runs had the offer refused as an unwanted action (2027-01-01).
    import inspect
    assert list(inspect.signature(KGEngine.kg_same_concepts).parameters) == ["self", "pairs", "since", "offer_to_user"]


def test_nothing_the_reader_does_writes_to_the_canon(eng):
    files = {p: p.read_bytes() for p in eng.canon.notes_dir.rglob("*.md")}
    eng.kg_concept_list(BUILD)
    _offer(eng)
    assert {p: p.read_bytes() for p in eng.canon.notes_dir.rglob("*.md")} == files


def test_a_secret_leaves_scrubbed_from_every_answer(eng):
    node = eng.canon.read_node(RL)
    node.body = f"La clave {TOKEN}"
    node.edges[0].span = f"cita {TOKEN}"
    eng.canon.write_one(node)
    answers = [eng.kg_concept_list(BUILD), eng.kg_same_concepts([{"a": RL, "b": LEARNING}], BUILD),
               _offer(eng, why=f"por {TOKEN}"), eng.kg_build_plan("", "", BUILD)]
    assert all(TOKEN not in json.dumps(a) for a in answers)
    # the scrub reads the text before it is cut: half a secret no longer looks like one
    for cut in (sameconcept.DEFINITION_CHARS, sameconcept.VIEW_DEFINITION_CHARS, 240):
        node.body = "x " * ((cut - 20) // 2) + TOKEN
        node.edges[0].span = "y " * ((sameconcept.PASSAGE_CHARS - 20) // 2) + TOKEN
        eng.canon.node_path(RL).unlink()
        eng.canon.write_one(node)
        answers = [eng.kg_concept_list(BUILD), eng.kg_same_concepts([{"a": RL, "b": LEARNING}], BUILD),
                   eng.kg_build_plan("", "", BUILD)]
        assert answers[2]["possible_duplicates"] and all(TOKEN[:12] not in json.dumps(a) for a in answers), cut


def test_the_leads_plan_counts_and_lists_them_too(eng):
    _offer(eng)
    plan = eng.kg_build_plan("--leads", "", BUILD)
    assert plan["mode"] == "leads" and plan["new_concepts"] == 2 and len(plan["possible_duplicates"]) == 1


# ---- the texts that wire it together ----------------------------------------------------------------------

def test_the_reader_has_its_two_tools_and_no_other_and_starts_without_memory():
    head = yaml.safe_load(MATCHER.split("---", 2)[1])
    assert head["name"] == "kg-matcher" and head["omitClaudeMd"] is True and head["model"] == "sonnet"
    assert [t.strip() for t in head["tools"].split(",")] == [
        "mcp__plugin_burgess_burgess__kg_concept_list", "mcp__plugin_burgess_burgess__kg_same_concepts"]
    flat = _flat(MATCHER)
    assert "with nothing lost and nothing false?" in flat and "You merge nothing" in flat
    assert "a general concept and a particular case, kind or version of it" in flat
    assert "Make this call even when you keep none, with `pairs: []`" in flat
    assert "Without a `since` there is no build to hand them to" in flat
    assert "merge only the ones the answer names" in flat


def test_the_build_launches_one_reader_after_the_last_wave_and_probes_once_more():
    flat = _flat(CMD)
    step = flat.split("### 2b. Look for one concept under two names (0.41.0)")[1].split("### 3. Report")[0]
    assert 'subagent_type: "burgess:kg-matcher"' in step and "launch **one** reader" in step
    assert "after every extractor has returned" in step and "A launch is not a return here either" in step
    assert "call `kg_build_plan` once more with the same arguments and `since`" in step
    assert "a pair the user left apart is not offered again by the next build" in step
    leads = flat.split("## Leads mode")[1]
    assert "have them compared as a build's step 2b does" in leads


def test_the_reader_s_report_has_the_user_told_that_a_merge_cannot_be_undone():
    """0.41.2. The first real review of a whole graph asked which pairs to merge and did not say it.

    That session had launched the reader with words of its own, without the skill, which does say it. The reader's
    report reaches every session that launches it, so the warning travels there; the two other places keep theirs.
    """
    last = _flat(MATCHER).split("## 5. Report")[1]
    warn, ask = last.index("a merge cannot be undone"), last.index("Then ask which to merge, with the exact reply to type")
    assert warn < ask and "a copy of the project's whole folder made before it" in last
    for text in (CMD, (REPO / "skills/burgess/SKILL.md").read_text(encoding="utf-8")):
        assert "a merge has no undo" in _flat(text)


def test_a_build_with_nothing_new_says_how_to_review_the_whole_graph():
    """0.41.1. The first real build on 0.41.0 had nothing to read, and its report said only that nothing was compared.

    The sentence it gives is the manual's, in both languages, and the skill answers it.
    """
    report = _flat(CMD).split("### 3. Report")[1].split("### 4. Merge")[0]
    line = report.split("**When the build wrote no new concept**")[1]
    manual = (REPO / "docs" / "COMMANDS.md").read_text(encoding="utf-8")
    for sentence in ("Busca conceptos repetidos en el grafo de Burgess de este proyecto",
                     "Find repeated concepts in this project's Burgess graph"):
        assert sentence in line and f"\n{sentence}.\n" in manual
    assert "`new_concepts: 0`" in line and "Do not launch that review yourself" in line
    assert "«busca conceptos repetidos en el grafo»" in (REPO / "skills/burgess/SKILL.md").read_text(encoding="utf-8")


def test_the_build_shows_the_type_and_merges_with_it_only_what_the_answer_names():
    flat = _flat(CMD)
    assert "give its `why` and, when the pair has a `node_type`, the type it proposes" in flat
    step = flat.split("### 4. Merge what the user calls one concept")[1].split("## Leads mode")[0]
    assert "pass it as `node_type`: the user accepted the pair with the type you showed beside it" in step
    assert "Merge nothing without that answer, and only the pairs it names" in step
    assert re.search(r"Never pick pairs yourself", flat)
