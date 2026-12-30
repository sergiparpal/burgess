"""0.38.28: a search for sources tells the work a claim waits for from the works near it, and what earlier runs found.

Review of the phase-3 project's second `/burgess:kg-sources find 4` on 2026-12-30 (0.38.27). Its four items wait each
for one work an outside text only reported (`reported: <work>`, 0.29.5). The run proposed 12 other works, called three
of them support, and advised the user to register two experiments for a claim about another experiment's figure: a
grounder would have left it waiting. And the log held where the cited works are, from the runs before, in proposals
and notes: two of them had been proposed on 2026-12-28, the notes were never read again, and the user was not told.

The texts here are made up, from no graph a run judged (a pending field claim used as an example primed a grounder's
verdict once, 0.18.1).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from kg_engine import evidence as ev
from kg_engine.canon import SOURCE_SEARCHES
from kg_engine.model import EpistemicState, Node, Provenance, edge_id
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
_flat = lambda p: " ".join((REPO / p).read_text(encoding="utf-8").split())  # noqa: E731
COMMAND, SCOUT = _flat("commands/kg-sources.md"), _flat("agents/scout.md")
TOOLS, ARCH = _flat("skills/burgess/references/tools.md"), _flat("docs/ARCHITECTURE.md")

RUN = "Ortiz et al. (2023) proposed a signal lamp for the exchange zone, reducing false starts by a third."
REVIEW = f"## Aids for the exchange\n\n{RUN}\n\n## Weather\n\nCold wind slows the sprinters of every team.\n"
EID = edge_id("signal-lamp", "defends-against", "false-starts")
WORK = "Ortiz et al. (2023). The review only says what their lamp achieved."
PIN = "pin-tides"
PIN_BODY = "Tidal forces slow the rotation of the moon.\n\n[diverge] pinned candidate=c1 brief=sky"

ORTIZ = {"url": "https://doi.org/10.5/lamp", "title": "A signal lamp for the exchange zone", "doi": "10.5/lamp",
         "level": 4, "stance": "supports", "is_reported_work": True}
NEAR = {"url": "https://example.org/horn", "title": "A horn for the exchange zone of relay teams", "level": 1,
        "stance": "supports"}


@pytest.fixture
def eng(tmp_path):
    """A project with a claim that waits for the work a registered review reports, and an idea that waits for any."""
    project = tmp_path / "proj"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes.md"
    notes.write_text("## Notes\n\nHeat flows from hot to cold.\n", encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    e.tmp = tmp_path
    review = _add(e, "review.md", REVIEW, build=True)
    out = e.kg_write({"nodes": [{"id": "signal-lamp", "label": "signal lamp", "node_type": "operation",
                                 "body": "A lamp in the exchange zone."},
                                {"id": "false-starts", "label": "false starts", "node_type": "failure",
                                 "body": "A runner leaves before the baton arrives."}],
                      "edges": [{"source": "signal-lamp", "target": "false-starts", "relation": "defends_against",
                                 "span": "reducing false starts by a third", "source_file": review}]})
    assert out["dispositions"]["ACCEPTED"] == 3, out
    e.canon.write_nodes([Node(id=PIN, label="The moon slows", node_type="concept", provenance=Provenance.HYPOTHESIZED,
                              epistemic_state=EpistemicState.UNVERIFIED, body=PIN_BODY)], message="pin")
    assert e.kg_record_unsupported(EID, kind="edge", note=f"reported: {WORK}")["ok"]
    assert e.kg_record_unsupported(PIN, note="Looked for the moon's rotation. Closest: nothing.")["ok"]
    return e


def _add(e, name, text, **kw):
    path = e.tmp / name
    path.write_text(text, encoding="utf-8")
    out = e.kg_source_add(path=str(path), level=kw.pop("level", 1), role="primary", **kw)
    assert out["ok"], out
    return out["name"]


def _log(e, *records):
    with open(e.canon.root / SOURCE_SEARCHES, "a", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")


def _proposed(at, *candidates, note="", item=EID):
    return {"type": "proposed", "item": item, "kind": "edge", "candidates": list(candidates), "note": note, "at": at}


def _item(e, iid=EID):
    return next(i for i in e.kg_source_find()["items"] if i["id"] == iid)


# ------------------------------------------------------------------ the work an item waits for

def test_an_item_names_the_work_it_waits_for(eng):
    assert _item(eng)["reported_work"] == WORK and _item(eng)["looked_for"] == f"reported: {WORK}"
    assert _item(eng, PIN)["reported_work"] == ""


def test_a_long_reason_leaves_the_name_and_the_whole_stays_in_looked_for(eng):
    long = "Ortiz et al. (2023). " + "The review says what their lamp achieved and nothing else. " * 8
    assert eng.kg_record_unsupported(EID, kind="edge", note=f"reported: {long}")["ok"]
    item = _item(eng)
    assert item["reported_work"].startswith("Ortiz et al. (2023).") and item["reported_work"].endswith("…")
    assert len(item["reported_work"]) <= KGEngine.WORK_NAME_CHARS + 1
    assert item["looked_for"] == " ".join(f"reported: {long}".split())


# ------------------------------------------------------------------ what earlier runs found

def test_what_earlier_runs_found_comes_with_its_date_and_their_notes(eng):
    _log(eng, _proposed("2026-01-02T10:00:00+00:00", ORTIZ, note="A preprint, above the required level."),
         _proposed("2026-01-05T10:00:00+00:00", NEAR, note=""),
         _proposed("2026-01-06T10:00:00+00:00", note="No reviewed version yet."))
    item = _item(eng)
    assert [(c["title"], c["at"][:10], c["stance"]) for c in item["proposed"]] == \
        [(ORTIZ["title"], "2026-01-02", "supports"), (NEAR["title"], "2026-01-05", "supports")]
    assert [(n["at"][:10], n["note"]) for n in item["run_notes"]] == \
        [("2026-01-02", "A preprint, above the required level."), ("2026-01-06", "No reviewed version yet.")]
    assert "proposed_total" not in item
    other = _item(eng, PIN)
    assert other["proposed"] == [] and other["run_notes"] == []


@pytest.mark.parametrize("again", [
    {**ORTIZ, "url": "https://journal.example/lamp", "title": "Lamps"},                                  # its DOI
    {**ORTIZ, "doi": "", "url": "https://DOI.org/10.5/lamp/", "title": "Lamps"},                         # its address
    {**ORTIZ, "doi": "10.9/rev", "url": "https://journal.example/lamp"},                                 # its title
    {**ORTIZ, "doi": "10.9/rev", "url": "https://journal.example/lamp",
     "title": ORTIZ["title"] + " | Journal of Relay Studies"},                            # its title and the site's name
])
def test_a_work_proposed_twice_is_shown_once_as_it_was_last_read(eng, again):
    again = {**{k: v for k, v in again.items() if k != "is_reported_work"}, "level": 1, "stance": "related"}
    _log(eng, _proposed("2026-01-02T10:00:00+00:00", ORTIZ), _proposed("2026-01-03T10:00:00+00:00", NEAR),
         _proposed("2026-01-09T10:00:00+00:00", again))
    first, second = _item(eng)["proposed"]
    assert (first["level"], first["stance"], first["at"][:10], first["is_reported_work"]) == \
        (1, "related", "2026-01-09", True)
    assert second["title"] == NEAR["title"]


def test_the_work_waited_for_is_never_the_one_left_out(eng):
    others = [{"url": f"https://example.org/{i}", "title": f"Study number {i} of the exchange", "doi": f"10.7/{i}",
               "level": 1, "stance": "related"} for i in range(12)]
    _log(eng, _proposed("2026-01-02T10:00:00+00:00", ORTIZ),
         *(_proposed(f"2026-01-{i + 3:02d}T10:00:00+00:00", o) for i, o in enumerate(others)))
    item = _item(eng)
    assert item["proposed_total"] == 13 and len(item["proposed"]) == KGEngine.EARLIER_CANDIDATES
    assert item["proposed"][0]["title"] == ORTIZ["title"]
    assert [c["doi"] for c in item["proposed"][1:]] == [f"10.7/{i}" for i in range(5, 12)]


def test_a_proposal_registered_since_says_so(eng):
    """A registered work the item still waits after was read, or is not usable: it is not to be proposed again."""
    ortiz = {**ORTIZ, "doi": "10.5555/lamp", "url": "https://doi.org/10.5555/lamp"}
    _log(eng, _proposed("2026-01-02T10:00:00+00:00", ortiz, NEAR))
    page = (f"<html><head><title>{ORTIZ['title']}</title><meta name=\"citation_doi\" content=\"10.5555/lamp\"></head>"
            "<body><main><h2>Lamp</h2><p>The lamp was painted red and hung at head height.</p></main></body></html>")
    name = _add(eng, "lamp.html", page, level=5)                       # above the level the project accepts
    ours, near = _item(eng)["proposed"]
    assert ours["registered_as"] == [name] and "registered_as" not in near


def test_a_malformed_record_costs_nothing(eng):
    _log(eng, {**_proposed("2026-01-02T10:00:00+00:00"), "candidates": ["x", None, {"title": ""}], "note": None},
         {**_proposed("2026-01-03T10:00:00+00:00"), "candidates": None})
    assert _item(eng)["run_notes"] == [] and eng.kg_source_find()["ok"]


# ------------------------------------------------------------------ near the claim is not the claim

def test_a_near_work_logged_as_support_is_asked_about(eng):
    out = eng.kg_source_record_search(EID, proposed=[ORTIZ, NEAR, {**NEAR, "title": "Whistles", "url": "https://e.org/w",
                                                                  "stance": "related"}])
    assert out["ok"] and out["proposed"] == 3
    assert out["check_stance"] == [NEAR["title"]] and out["reported_work"] == WORK
    assert "run the missing searches" in out["hint"] and "is `related`" in out["hint"]


def test_the_corrected_stance_is_the_one_shown(eng):
    eng.kg_source_record_search(EID, proposed=[NEAR])
    out = eng.kg_source_record_search(EID, proposed=[{**NEAR, "stance": "related"}])
    assert "check_stance" not in out
    assert [(c["title"], c["stance"]) for c in _item(eng)["proposed"]] == [(NEAR["title"], "related")]


def test_the_work_itself_and_an_item_that_waits_for_none_are_not_asked_about(eng):
    assert "check_stance" not in eng.kg_source_record_search(EID, proposed=[ORTIZ])
    out = eng.kg_source_record_search(PIN, proposed=[NEAR])
    assert "check_stance" not in out and "reported_work" not in out
    assert "is_reported_work" not in _item(eng, PIN)["proposed"][0]          # nothing is made up for it


def test_a_mark_that_is_no_yes_or_no_is_not_kept(eng):
    eng.kg_source_record_search(EID, proposed=[{**NEAR, "is_reported_work": "yes"}])
    assert "is_reported_work" not in _item(eng)["proposed"][0]


# ------------------------------------------------------------------ what a probe did not show

PAGE = "\n\n".join(["## Lamps", *(f"The signal lamp cut false starts in heat {i} of the relay season." for i in range(4)),
                    "Coaches rank their drills by urgency.", "Umpires rarely read the rulebook."]) + "\n"
ASKED = ["lamp", "false", "starts", "urgency", "rulebook", "javelin"]


def test_the_words_the_best_passages_leave_out_come_in_others():
    got = ev.best_passages(PAGE, ASKED)
    assert len(got) == 3 and all("signal lamp" in p["text"] for p in got)
    assert ev.words_not_shown(PAGE, ASKED, got) == ["urgency", "rulebook"]              # «javelin» is not on the page
    others = ev.other_passages(PAGE, ASKED, got)
    assert {p["matched"][0]: p["text"].strip() for p in others} == \
        {"urgency": "Coaches rank their drills by urgency.", "rulebook": "Umpires rarely read the rulebook."}
    assert ev.words_not_shown(PAGE, ASKED, got + others) == []
    assert ev.other_passages(PAGE, ["lamp", "false"], got) == [] and ev.other_passages("", ASKED, []) == []


def test_there_are_only_so_many_others_and_the_words_left_are_named():
    got = ev.best_passages(PAGE, ASKED)
    others = ev.other_passages(PAGE, ASKED, got, k=1)
    assert len(others) == 1
    assert sorted(ev.words_not_shown(PAGE, ASKED, got + others) + others[0]["matched"]) == ["rulebook", "urgency"]


def test_one_paragraph_answers_for_the_words_it_holds():
    page = PAGE + "\nThe rulebook ranks appeals by urgency.\n"
    others = ev.other_passages(page, ASKED, ev.best_passages(PAGE, ASKED))
    assert [p["text"].strip() for p in others] == ["The rulebook ranks appeals by urgency."]


def test_a_word_cut_from_a_long_line_is_shown_by_the_part_that_holds_it():
    line = ("The signal lamp cut false starts. " + "Nothing else happened that day at the stadium. " * 80
            + "Coaches rank their drills by urgency.")
    terms = ["lamp", "false", "starts", "urgency"]
    got = ev.best_passages(line, terms)
    assert got[0]["not_shown"] == ["urgency"]
    (other,) = ev.other_passages(line, terms, got)
    assert "urgency" in other["text"] and len(other["text"]) <= ev.OTHER_SHOWN_CHARS and other["text"] in line
    assert other["cut"]["before"] > 0


def test_the_probe_gives_them(eng, monkeypatch):
    html = "<html><head><title>Lamps</title></head><body><main>" + "".join(
        f"<p>{x}</p>" for x in PAGE.split("\n\n")[1:]) + "</main></body></html>"
    monkeypatch.setattr(ev, "fetch", lambda url, **kw: SimpleNamespace(
        data=html.encode(), content_type="text/html", charset="utf-8", final_url=url))
    out = eng.kg_source_probe("https://example.org/lamps", item_id=EID, terms="lamp false starts urgency rulebook")
    assert out["ok"] and len(out["other_passages"]) == 2 and "words_not_shown" not in out
    plain = eng.kg_source_probe("https://example.org/lamps", item_id=EID, terms="lamp false starts")
    assert "other_passages" not in plain
    alone = eng.kg_source_probe("https://example.org/lamps", terms="urgency rulebook")
    assert alone["passages"] == [] and len(alone["other_passages"]) == 2


# ------------------------------------------------------------------ what the scout and the command are told

def test_the_scout_is_told_what_support_is_and_to_start_from_the_log():
    assert "`supports` needs a passage that states what the claim relates, and how, as that text's own finding." in SCOUT
    assert "only that study can state it: every other work is `related`, however close." in SCOUT
    assert "**Start from what earlier runs found (0.38.28).**" in SCOUT
    assert "`check_stance` names candidates you logged as `supports`" in SCOUT
    assert "When the engine cannot read a reviewed article's page, read its open copy, a preprint too" in SCOUT
    assert "**You are given a few paragraphs, never the whole page (0.38.28).**" in SCOUT
    assert "is always a candidate, proposed before or not, with what its text shows now." in SCOUT
    assert '"reported_work": "<one line on the work the item waits for' in SCOUT and '"is_reported_work": false' in SCOUT


def test_the_command_shows_the_work_waited_for_and_recommends_only_what_can_verify():
    assert "when it has a `reported_work`, the work it waits for and what is known of it (0.38.28)" in COMMAND
    assert "what earlier runs proposed for it (`proposed`, 0.38.28) that is not among this run's candidates" in COMMAND
    assert "Never recommend a `related` one to verify an item" in COMMAND
    assert "say so plainly and recommend «Ninguno»" in COMMAND


def test_the_references_say_it():
    assert "`reported_work` (0.38.28)" in TOOLS and "`check_stance` (0.38.28)" in TOOLS and "`run_notes`" in TOOLS
    assert "`other_passages` (0.38.28)" in TOOLS and "`words_not_shown`" in TOOLS
    assert "A search knows the work a claim waits for (0.38.28)." in ARCH
