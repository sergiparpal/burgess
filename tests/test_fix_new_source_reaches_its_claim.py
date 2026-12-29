"""0.38.25: a source registered for a claim reaches the grounder that judges it.

Field run of 2026-12-29 (the phase-3 project, on 0.38.24). A claim waited for the paper it cites. The user saved that
paper's page from the browser, registered it and ran `/burgess:kg-ground`. The claim stayed unverified, for three
reasons:

- **The match.** The search log held the paper's DOI and title, but the page's library declares its DOI in
  `publication_doi` and `dc.identifier`, and the engine read only `citation_doi`; the page's title went on with the
  journal's name, and had a curly apostrophe where the log had a straight one. So the page was linked to no claim.
- **The view.** Four claims came back for sharing words with the page, and no grounder was shown a line of it:
  `search_context` holds only the sources found for an item. Three were recorded again for the reason they had, and
  the fourth was grounded on a passage three earlier records had found to be a report of another work.
- **The late link.** The page could not be linked afterwards: adding it again was refused, and the claim's new record
  listed it among the files it had been judged against.

The texts here are made up, from no graph a run judged (a pending field claim used as an example primed a grounder's
verdict once, 0.18.1).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from kg_engine import evidence as ev
from kg_engine.model import EpistemicState, Node, Provenance, edge_id
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"


def _read(rel: str) -> str:
    return " ".join((REPO / rel).read_text(encoding="utf-8").split())


TITLE = "Don't Start Yet! Signal Lamps That Keep Relay Runners From Leaving Early"
JOURNAL = "Journal of Track Studies"
DOI = "10.5555/relay.2024.21"
REVIEW = ("## Aids for the exchange\n\nOrtiz et al. (2023) proposed a signal lamp for the exchange zone, reducing false "
          "starts by a third.\n\n## Weather\n\nCold wind slows the sprinters of every team.\n")
SPAN = "reducing false starts by a third"
EID = edge_id("signal-lamp", "defends-against", "false-starts")
MECHANISM = ("We propose a signal lamp that keeps the next runner from starting before the baton arrives, which removes "
             "most false starts in the exchange zone.")
FILLER = "The stadium was renovated twice and its seats were painted green."


def _page(*, doi_tags: str = "", title: str = f"{TITLE.replace(chr(39), chr(8217))} | {JOURNAL}", dc_title: str = "",
          body: str = MECHANISM) -> str:
    meta = f'<meta name="dc.Title" content="{dc_title}">' if dc_title else ""
    return (f"<html><head><title>{title}</title>{meta}{doi_tags}</head><body><main><h2>Abstract</h2><p>{body}</p>"
            f"<h2>Venue</h2><p>{FILLER}</p></main></body></html>")


LIBRARY_DOI = ('<meta name="dc.Identifier" scheme="manuscript" content="JTS-2023-0030">'
               f'<meta name="dc.Identifier" scheme="doi" content="{DOI}">'
               f'<meta name="publication_doi" content="{DOI}"/>')


@pytest.fixture
def eng(tmp_path):
    """A project whose one claim quotes a registered review's report of another work, recorded as such."""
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
                                 "span": SPAN, "source_file": review["name"]}]})
    assert out["dispositions"]["ACCEPTED"] == 3, out
    _record(e)
    return e


REASON = "reported: Ortiz et al. (2023). The review only says what their lamp achieved."


def _record(e, note: str = REASON) -> None:
    out = e.kg_record_unsupported(EID, "edge", note)
    assert out["ok"], out


def _add(e, name: str, text: str, **kw) -> dict:
    f = e.tmp / name
    f.write_bytes(text.encode("utf-8"))
    out = e.kg_source_add(path=str(f), level=kw.pop("level", 1), role="primary", **kw)
    assert out["ok"], out
    return out


def _log(e, **candidate) -> None:
    """The scout's proposal, as `find` logs it."""
    c = {"title": TITLE, "url": f"https://doi.org/{DOI}", "doi": DOI, "level": 1, "role": "primary",
         "stance": "supports", "passage": "", "why": "the cited work", **candidate}
    out = e.kg_source_record_search(EID, proposed=[c])
    assert out["ok"], out


def _queued(e) -> "list[str]":
    return [i["id"] for b in e.kg_ground_plan()["batches"] for i in b]


def _item(e, iid: str = EID, kind: str = "edge") -> dict:
    out = e.kg_ground_item(iid, kind)
    assert out["ok"], out
    return out


def _sidecar(e, name: str) -> Path:
    return e.project_dir / "evidence" / (Path(name).stem + ev.META_SUFFIX)


# ------------------------------------------------------------------------------------------ the page's DOI and title

@pytest.mark.parametrize("tags", [
    LIBRARY_DOI,
    f'<meta name="publication_doi" content="{DOI}">',
    f'<meta name="dc.Identifier" content="JTS-2023-0030"><meta name="dc.Identifier" content="doi:{DOI}">',
    f'<meta name="DCTERMS.identifier" content="https://doi.org/{DOI.upper()}">',
    f'<meta name="prism.doi" content="doi:{DOI}">',
    f'<meta name="DOI" content="{DOI}">',
])
def test_a_doi_is_read_from_the_tags_publishers_use(tags):
    _title, _text, meta = ev.html_text(_page(doi_tags=tags))
    assert ev.page_doi(meta) == DOI


def test_the_citation_doi_still_comes_first_and_leaves_the_metadata_as_it_was():
    own = '<meta name="citation_doi" content="10.7777/own.1">'
    _title, _text, meta = ev.html_text(_page(doi_tags=LIBRARY_DOI + own))
    assert ev.page_doi(meta) == "10.7777/own.1"
    assert not {"publication_doi", "dc.identifier"} & set(meta)


def test_an_identifier_that_is_no_doi_is_not_one():
    _title, _text, meta = ev.html_text(_page(doi_tags='<meta name="dc.Identifier" content="JTS-2023-0030">'))
    assert ev.page_doi(meta) == "" and "dc.identifier" not in meta


@pytest.mark.parametrize("page_title", [
    TITLE, TITLE.replace("'", "’"), TITLE.upper(), f"{TITLE}.", f"{TITLE} | {JOURNAL}", f"{TITLE} - {JOURNAL}",
    f"{TITLE} — {JOURNAL}", f"  {TITLE}  :: {JOURNAL}",
])
def test_a_title_matches_the_page_that_bears_it(page_title):
    assert ev.same_title(TITLE, [page_title])


@pytest.mark.parametrize("title,page_title", [
    (TITLE, "Signal Lamps That Keep Relay Runners From Leaving Early"),       # another work, or half of the title
    (TITLE, f"{TITLE} in the Rain"),                                          # goes on in words, not with a site's name
    (TITLE, f"A reply to: {TITLE}"),
    ("Relay lamps", "Relay lamps | Journal of Track Studies"),                # too short to be looked for in a longer one
    ("", ""), ("...", "..."),
])
def test_another_title_does_not_match(title, page_title):
    assert not ev.same_title(title, [page_title])


def test_a_short_title_still_matches_itself():
    assert ev.same_title("Relay Lamps", ["relay lamps"])


# ---------------------------------------------------------------------------------------- the page finds its claim

def test_a_page_saved_from_the_library_is_linked_by_its_doi(eng):
    _log(eng, title="A title the page does not have at all")
    out = _add(eng, "lamp.html", _page(doi_tags=LIBRARY_DOI))
    assert out["found_for"] == [EID]
    assert [(i["id"], i["why"]) for i in out["comes_back"]] == [(EID, "found_for")]
    assert json.loads(_sidecar(eng, out["name"]).read_text(encoding="utf-8"))["doi"] == DOI


def test_a_page_without_a_doi_is_linked_by_its_title(eng):
    _log(eng, doi="", url="https://example.org/elsewhere")
    assert _add(eng, "lamp.html", _page())["found_for"] == [EID]


def test_the_title_the_metadata_declares_counts(eng):
    _log(eng, doi="", url="https://example.org/elsewhere")
    assert _add(eng, "lamp.html", _page(title="Full text", dc_title=TITLE))["found_for"] == [EID]


def test_a_page_of_another_work_is_linked_to_nothing(eng):
    _log(eng)
    out = _add(eng, "other.html", _page(title=f"Another Work About Relay Runners And Lamps | {JOURNAL}"))
    assert "found_for" not in out


def test_the_preview_gives_the_doi(eng):
    f = eng.tmp / "lamp.html"
    f.write_text(_page(doi_tags=LIBRARY_DOI), encoding="utf-8")
    out = eng.kg_source_add(path=str(f), preview=True)
    assert out["doi"] == DOI and "registered_as" not in out


# ---------------------------------------------------------------- what the grounder of an item that comes back is shown

def test_a_source_that_brings_a_claim_back_by_its_words_is_shown(eng):
    """The field case: no search was logged for the claim, so the page woke it by its words alone."""
    out = _add(eng, "lamp.html", _page(title="Lamps"))
    assert [(i["id"], i["why"]) for i in out["comes_back"]] == [(EID, "words")]
    assert _queued(eng) == [EID]
    item = _item(eng)
    assert "search_context" not in item and item["support_context"] is None      # all a grounder had through 0.38.24
    waited = item["waited"]
    assert waited["reason"] == REASON and waited["since"]
    assert waited["new_files"] == [out["name"]]
    sections = waited["context"]["sections"]
    assert [s["title"] for s in sections] == ["Abstract"]                        # not the one about the seats
    assert MECHANISM in sections[0]["excerpt"]
    assert sections[0]["source"]["usable"] is True and sections[0]["source"]["level"] == 1
    assert waited["context"]["not_shown"] == [] and waited["context"]["repeated"] == 0


def test_the_passage_shown_grounds_the_claim(eng):
    _add(eng, "lamp.html", _page(title="Lamps"))
    _item(eng)
    out = eng.kg_ground(EID, "grounded", kind="edge", note="the paper states its own mechanism", support_span=MECHANISM)
    assert out["ok"] and out["to"] == "grounded", out
    assert "waited" not in _item(eng)


def test_an_item_never_recorded_or_rewritten_since_has_no_such_view(eng):
    eng.canon.write_nodes([Node(id="pin-wind", label="Cold wind slows sprinters", node_type="claim",
                                provenance=Provenance.HYPOTHESIZED, body="Cold wind slows sprinters.")], message="pin")
    assert "waited" not in _item(eng, "pin-wind", "node")
    owner = eng.canon.read_node("signal-lamp")
    owner.edges[0].notes = "rewritten by hand"
    eng.canon.write_nodes([owner], message="edit")
    assert "waited" not in _item(eng)


def test_a_waiting_item_asked_for_by_name_says_why_it_waited(eng):
    assert _queued(eng) == []
    plan = eng.kg_ground_plan(focus="signal lamp")
    assert [i["id"] for b in plan["batches"] for i in b] == [EID]
    waited = _item(eng)["waited"]
    assert waited["reason"] == REASON and waited["new_files"] == [] and waited["context"]["sections"] == []


def test_a_source_that_does_not_bear_on_the_claim_is_not_named(eng):
    _add(eng, "lamp.html", _page(title="Lamps"))
    other = _add(eng, "seats.md", f"## Seats\n\n{FILLER}\n")
    assert other["name"] not in _item(eng)["waited"]["new_files"]


def test_a_source_the_policy_does_not_accept_is_not_shown(eng):
    _add(eng, "advert.html", _page(title="Lamps"), level=5)
    assert _queued(eng) == []
    assert _item(eng)["waited"]["new_files"] == []


def test_every_new_source_gives_its_best_section_first(eng):
    """Eight sources wake the claim, one of them in many sections: six show one section each, the rest are named."""
    many = "\n\n".join(f"## Part {i}\n\n{MECHANISM} Trial {i}." for i in range(9))
    names = [_add(eng, "many.md", many)["name"]]
    names += [_add(eng, f"lamp{i}.md", f"## Study {i}\n\n{MECHANISM} Season {i}.\n")["name"] for i in range(7)]
    waited = _item(eng)["waited"]
    assert sorted(waited["new_files"]) == sorted(names)
    shown = [s["source_file"] for s in waited["context"]["sections"]]
    assert len(shown) == len(set(shown)) == KGEngine.WAITED_SECTIONS == 6
    assert sorted(shown + waited["context"]["not_shown"]) == sorted(names)
    assert waited["context"]["sections_total"] == 16


def test_only_the_paragraphs_that_would_wake_it_are_shown(eng):
    """The words of the claim: reducing, false, starts, third, signal, lamp. The first section has two of them, and in
    the second the paragraph that has them all is not the first."""
    text = (f"## Lamps\n\nA signal lamp costs little.\n\n## Study\n\n{FILLER * 60}\n\n{MECHANISM}\n")
    _add(eng, "lamp.md", text)
    sections = _item(eng)["waited"]["context"]["sections"]
    assert [s["title"] for s in sections] == ["Study"]
    assert MECHANISM in sections[0]["excerpt"] and len(sections[0]["excerpt"]) <= 3000


def test_a_section_another_view_gives_is_not_repeated(eng):
    """A node's `source_context` already ranks the new source by the node's words."""
    body = "A signal lamp keeps the next runner from starting before the baton arrives.\n\n[diverge] pinned candidate=c0"
    eng.canon.write_nodes([Node(id="pin-lamp", label="A signal lamp keeps the next runner waiting", node_type="claim",
                                provenance=Provenance.HYPOTHESIZED, body=body)], message="pin")
    assert eng.kg_record_unsupported("pin-lamp", "node", "nothing states it")["ok"]
    name = _add(eng, "lamp.html", _page(title="Lamps"))["name"]
    item = _item(eng, "pin-lamp", "node")
    assert MECHANISM in "".join(s["excerpt"] for s in item["source_context"]["sections"])
    waited = item["waited"]
    assert waited["new_files"] == [name] and waited["context"]["sections"] == []
    assert waited["context"]["repeated"] == 1 and waited["context"]["not_shown"] == []


def test_a_source_in_another_language_is_named_though_it_shares_no_words(eng):
    text = "## Resumen\n\nUna luz impide que el corredor salga antes de recibir el testigo.\n"
    name = _add(eng, "luz.md", text, for_items=EID)["name"]
    waited = _item(eng)["waited"]
    assert waited["new_files"] == [name]
    assert waited["context"]["sections"] == [] and waited["context"]["not_shown"] == [name]


@pytest.fixture
def notebook(tmp_path):
    """A project of the user's own notes, read by a build, with an idea recorded after the build."""
    project, notes = tmp_path / "proj", tmp_path / "notes.md"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    old = "The next runner sees a signal lamp near the baton."
    notes.write_text(f"## Lamps\n\n{old}\n\n## Weather\n\nCold wind slows the sprinters of every team.\n",
                     encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    for section, (src, tgt, span) in enumerate([("lamp-sight", "runner-sight", old),
                                                ("cold-wind", "slow-sprint", "Cold wind slows the sprinters")], 1):
        assert e.kg_section("notes.md", section)["ok"]
        out = e.kg_write({"nodes": [{"id": i, "label": i, "node_type": "primitive", "body": i} for i in (src, tgt)],
                          "edges": [{"source": src, "target": tgt, "relation": "grounds", "span": span,
                                     "source_file": "notes.md"}]})
        assert out["dispositions"]["REJECTED"] == 0, out
    e.canon.write_nodes([Node(id="pin-lamp", label="A signal lamp keeps the next runner waiting", node_type="claim",
                              provenance=Provenance.HYPOTHESIZED,
                              body="A signal lamp keeps the next runner from starting before the baton arrives.\n\n"
                                   "[diverge] pinned candidate=c0")], message="pin")
    assert e.kg_record_unsupported("pin-lamp", "node", "the notes only say that the lamp is seen")["ok"]
    assert "pin-lamp" not in _queued(e)
    return e, notes


def test_of_an_edited_note_only_the_paragraphs_it_gained_are_picked(notebook):
    """The old paragraph shares enough of the idea's words to wake it from a new file, and was there already."""
    e, notes = notebook
    text = notes.read_text(encoding="utf-8")
    notes.write_text(text.replace("## Weather\n", f"## Weather\n\n{MECHANISM}\n"), encoding="utf-8")
    assert "pin-lamp" in _queued(e)
    waited = _item(e, "pin-lamp", "node")["waited"]
    assert waited["new_files"] == waited["edited"] == ["notes.md"]
    assert "only paragraphs it gained since are picked" in waited["rule"]
    # its «Lamps» section, which `source_context` gives, is neither given here nor counted as given there
    context = waited["context"]
    assert context["sections_total"] == 1 and len(context["sections"]) + context["repeated"] == 1


def test_a_note_added_since_is_new_text_whole(notebook):
    e, notes = notebook
    folder = notes.parent / "folder"
    folder.mkdir()
    (folder / "notes.md").write_bytes(notes.read_bytes())
    (folder / "lamps.md").write_text(f"## Study\n\n{MECHANISM}\n", encoding="utf-8")
    e2 = KGEngine(e.project_dir, notes.parent / "data", source_path=folder, pack_path=PACK)
    waited = _item(e2, "pin-lamp", "node")["waited"]
    assert waited["new_files"] == ["lamps.md"] and "edited" not in waited


def test_a_secret_in_the_reason_does_not_leave(eng):
    secret = "ops.lead@relay-example.org"
    _record(eng, f"reported: Ortiz et al. (2023), whose data {secret} keeps")
    _add(eng, "lamp.html", _page(title="Lamps"))
    text = json.dumps(_item(eng)["waited"], ensure_ascii=False)
    assert secret not in text and "Ortiz" in text


def test_a_held_verdict_hides_it_from_the_second_grounder(eng):
    _add(eng, "lamp.html", _page(title="Lamps"))
    assert eng.kg_ground_item(EID, "edge", terms="signal lamp runner")["ok"]
    out = eng.kg_ground(EID, "grounded", kind="edge", note="the paper states it", support_span=MECHANISM)
    assert out.get("needs_confirmation"), out
    item = _item(eng)
    assert item["confirm"] and "waited" not in item


# --------------------------------------------------------------------- a source linked after it was registered

def _unlinked(eng) -> dict:
    """The page registered with no link and the claim judged and recorded again, as in the field."""
    out = _add(eng, "lamp.html", _page(doi_tags=LIBRARY_DOI))
    assert "found_for" not in out
    _record(eng)
    assert _queued(eng) == []
    return out


def test_the_same_page_added_again_is_linked_and_wakes_its_claim(eng):
    first = _unlinked(eng)
    _log(eng)
    path = str(eng.tmp / "lamp.html")
    seen = eng.kg_source_add(path=path, preview=True)
    assert seen["ok"] and seen["registered_as"] == first["name"]
    assert seen["links_for"] == [EID] and seen["links_against"] == []
    assert _queued(eng) == []                                                   # a preview writes nothing
    out = eng.kg_source_add(path=path)                                          # no level and no role needed
    assert out["ok"] and out["linked"] is True and out["name"] == first["name"]
    assert out["found_for"] == [EID] and out["source"]["level"] == 1
    assert [(i["id"], i["why"]) for i in out["comes_back"]] == [(EID, "found_for")] and out["still_waiting"] == 0
    assert _queued(eng) == [EID]
    waited = _item(eng)["waited"]
    assert waited["new_files"] == [first["name"]] and MECHANISM in waited["context"]["sections"][0]["excerpt"]
    assert len(eng.evidence_registry().records) == 2                            # nothing registered twice


def test_a_link_wakes_its_claim_once(eng):
    first = _unlinked(eng)
    assert eng.kg_source_set(first["name"], for_items=EID)["found_for"] == [EID]
    assert _queued(eng) == [EID]
    refused = eng.kg_record_unsupported(EID, "edge", REASON)
    assert refused["error"] == "terms-not-asked"                                # found for it, so it asks first (0.28.2)
    assert eng.kg_ground_item(EID, "edge", terms="signal lamp runner")["ok"]
    # the link and this record can fall in the same second here; the field's are minutes apart
    side = _sidecar(eng, first["name"])
    data = json.loads(side.read_text(encoding="utf-8"))
    data["linked_at"] = {EID: "2026-01-01T00:00:00+00:00"}
    side.write_text(json.dumps(data), encoding="utf-8")
    _record(eng)
    assert _queued(eng) == []


def test_a_link_by_name_needs_no_file(eng):
    first = _unlinked(eng)
    out = eng.kg_source_set(first["name"], for_items=EID)
    assert out["ok"] and out["changed"] == ["found_for"]
    assert [i["id"] for i in out["comes_back"]] == [EID]
    rec = eng.evidence_registry().get(first["name"])
    assert rec.found_for == [EID] and set(rec.linked_at) == {EID}


def test_with_nothing_to_link_the_same_page_is_refused_as_before(eng):
    first = _unlinked(eng)
    path = str(eng.tmp / "lamp.html")
    assert eng.kg_source_add(path=path, level=1, role="primary") == {
        "ok": False, "error": "already-registered", "name": first["name"]}
    eng.kg_source_set(first["name"], for_items=EID)
    assert eng.kg_source_add(path=path, for_items=EID)["error"] == "already-registered"


def test_an_unknown_id_is_refused_and_writes_nothing(eng):
    first = _unlinked(eng)
    before = _sidecar(eng, first["name"]).read_bytes()
    path = str(eng.tmp / "lamp.html")
    assert eng.kg_source_add(path=path, for_items="no-such-node")["error"] == "item-not-found"
    assert eng.kg_source_set(first["name"], level=2, for_items="no-such-node")["error"] == "item-not-found"
    assert eng.kg_source_set(first["name"], for_items=EID, against_items=EID)["error"] == "item-for-and-against"
    assert _sidecar(eng, first["name"]).read_bytes() == before
    assert eng.evidence_registry().get(first["name"]).level == 1


def test_a_change_that_fails_leaves_the_record_in_memory_as_it_is_on_disk(eng, monkeypatch):
    first = _unlinked(eng)
    assert eng.kg_source_set(first["name"], level=5, role="no-such-role")["error"] == "bad-role"
    assert eng.evidence_registry().get(first["name"]).level == 1

    def full(directory, rec):
        raise OSError("disk full")

    monkeypatch.setattr(ev, "write_record", full)
    path = str(eng.tmp / "lamp.html")
    assert "write failed" in eng.kg_source_add(path=path, for_items=EID)["error"]
    assert "write failed" in eng.kg_source_set(first["name"], for_items=EID)["error"]
    assert eng.evidence_registry().get(first["name"]).found_for == [] and _queued(eng) == []


def test_what_the_caller_names_moves_an_item_and_the_ledger_never_does(eng):
    first = _unlinked(eng)
    out = eng.kg_source_set(first["name"], against_items=EID)
    assert out["changed"] == ["found_against"] and out["to_attack"] == [EID]
    _log(eng)                                                                   # the ledger now says «supports»
    path = str(eng.tmp / "lamp.html")
    assert eng.kg_source_add(path=path)["error"] == "already-registered"
    assert eng.kg_source_add(path=path, for_items=EID)["found_for"] == [EID]
    rec = eng.evidence_registry().get(first["name"])
    assert rec.found_for == [EID] and rec.found_against == []
    eng.kg_source_set(first["name"], against_items=EID)
    rec = eng.evidence_registry().get(first["name"])
    assert rec.found_for == [] and rec.found_against == [EID] and rec.linked_at == {}


def test_a_link_to_a_source_the_policy_does_not_accept_wakes_nothing(eng):
    out = _add(eng, "advert.html", _page(title="Lamps"), level=5)
    linked = eng.kg_source_set(out["name"], for_items=EID)
    assert linked["comes_back"] == [] and linked["found_for_not_back"] == [
        {"id": EID, "kind": "edge", "why": "still-waiting"}]
    assert _queued(eng) == []


def test_a_link_changes_no_claim_and_no_verdict(eng):
    first = _unlinked(eng)
    canon = {p.name: p.read_bytes() for p in eng.canon.root.rglob("*.md")}
    eng.kg_source_set(first["name"], for_items=EID)
    assert {p.name: p.read_bytes() for p in eng.canon.root.rglob("*.md")} == canon
    assert next(e for e in eng.canon.all_edges() if e.id == EID).epistemic_state == EpistemicState.UNVERIFIED


def test_a_note_takes_no_link(eng):
    out = eng.kg_source_set("notes.md", for_items=EID)
    assert out["error"] == "not-for-notes" and out["fields"] == ["for_items"]


def test_a_record_from_before_reads_as_it_did(eng):
    first = _unlinked(eng)
    side = _sidecar(eng, first["name"])
    data = json.loads(side.read_text(encoding="utf-8"))
    del data["linked_at"]
    side.write_text(json.dumps(data), encoding="utf-8")
    assert eng.evidence_registry().get(first["name"]).linked_at == {}
    data["linked_at"] = ["not", "an", "object"]
    side.write_text(json.dumps(data), encoding="utf-8")
    assert [p["problem"] for p in eng.evidence_registry().problems] == ["sidecar-malformed"]


# ---------------------------------------------------------------------------------------------------- the texts

def test_the_contract_says_how_to_judge_an_item_that_waited():
    grounder = _read("agents/grounder.md")
    assert "**An item that waited for a source (0.38.25).**" in grounder
    assert "**Read the new sources first.**" in grounder
    assert ("You may still ground it on an old passage, but only when `reason` is wrong by this contract, and your "
            "`note` then says why it does not hold.") in grounder
    assert "**`reason` is not a verdict on the new text.**" in grounder
    assert "waited, the reason it waited, the new sources that bring it back and their sections" in _read(
        "commands/kg-ground.md")


def test_the_command_links_a_source_it_finds_registered():
    command = _read("commands/kg-sources.md")
    assert "When the preview has `registered_as` (0.38.25), the same text is a source already" in command
    assert "offer `/burgess:kg-sources set <name> for=<its id>` (0.38.25)" in command
    assert "`for=<ids>` goes in `for_items` and `against=<ids>` in `against_items` (0.38.25)" in command


def test_the_references_state_it():
    tools, arch = _read("skills/burgess/references/tools.md"), _read("docs/ARCHITECTURE.md")
    assert "- `waited` (0.38.25, `KGEngine._waited_view`), for either kind" in tools
    assert "**A text already registered (0.38.25)** is never registered twice." in tools
    assert "**A new source reaches the claim it is for (0.38.25).**" in arch
