"""0.38.30: a search for sources knows the ones the project has, and every open copy of a work.

Review of the phase-3 project's third `/burgess:kg-sources find 4` on 2026-12-30 (0.38.28), two flaws:

- **A source proposed as new.** A scout proposed an article the project was built from. Its copy was saved from a
  browser, with neither DOI nor address, and a probe compared only bytes, DOI and address.
- **«No open preprint found».** An article could not be read at its publisher. OpenAlex lists four open copies of it, and
  the engine passed on one: the publisher's. The copy on arXiv has another title, and the engine reads it whole.

The texts here are made up, from no graph a run judged.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from kg_engine import evidence as ev
from kg_engine.canon import SOURCE_SEARCHES
from kg_engine.model import EpistemicState, Node, Provenance
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"
_flat = lambda p: " ".join((REPO / p).read_text(encoding="utf-8").split())  # noqa: E731

PIN = "pin-lamps"
PIN_BODY = "A signal lamp keeps relay runners from leaving early.\n\n[diverge] pinned candidate=c1 brief=relay"
TITLE = "Signal lamps for the exchange zone of relay teams"
DOI = "10.5555/lamp.2024.7"
JOURNAL_URL = f"https://doi.org/{DOI}"
ARXIV_TITLE = "Do lamps help relay runners?"
TEXT = "A signal lamp keeps relay runners from leaving the exchange zone early."
PAINT = "The bulb was painted red and hung at head height."


def _location(url, where, *, oa=True, version="submittedVersion", pdf=None, kind="repository"):
    return {"is_oa": oa, "landing_page_url": url, "pdf_url": pdf, "version": version,
            "source": {"display_name": where, "type": kind} if where else None}


JOURNAL = _location(JOURNAL_URL, "Journal of Track Studies", version="publishedVersion", kind="journal")
WORK = {"id": "https://openalex.org/W7", "doi": JOURNAL_URL, "display_name": TITLE, "publication_date": "2024-05-02",
        "type": "article", "primary_location": JOURNAL, "best_oa_location": JOURNAL, "is_retracted": False,
        "locations": [JOURNAL, _location("http://dx.doi.org/10.5555/ssrn.77", "SSRN Electronic Journal"),
                      _location("http://arxiv.org/abs/2401.00077", "arXiv", pdf="https://arxiv.org/pdf/2401.00077"),
                      _location("https://closed.example/lamp", "Closed Library", oa=False)],
        "cited_by_count": 3}
ARXIV = {"url": "https://arxiv.org/abs/2401.00077", "where": "arXiv", "version": "submittedVersion",
         "html_url": "https://arxiv.org/html/2401.00077"}
SSRN = {"url": "http://dx.doi.org/10.5555/ssrn.77", "where": "SSRN Electronic Journal", "version": "submittedVersion"}


@pytest.fixture
def eng(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes.md"
    notes.write_text("## Notes\n\nHeat flows from hot to cold.\n", encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    e.tmp = tmp_path
    e.canon.write_nodes([Node(id=PIN, label="Signal lamps", node_type="concept", provenance=Provenance.HYPOTHESIZED,
                              epistemic_state=EpistemicState.UNVERIFIED, body=PIN_BODY)], message="pin")
    assert e.kg_record_unsupported(PIN, note="Looked for lamps. Closest: nothing.")["ok"]
    return e


class _Pages(dict):
    def __init__(self):
        super().__init__()
        self.works: dict = {}
        self.asked: "list[str]" = []


@pytest.fixture
def web(monkeypatch):
    """`pages`: what each address answers, a page's HTML or the error code of its refusal. A search lists WORK, and the
    catalogue answers for the works in `pages.asked`'s `works` alone, keeping the DOIs it was asked for."""
    pages = _Pages()

    def openalex_get(url):
        assert url.startswith("https://api.openalex.org/works/doi:") and "@" not in url and "mailto" not in url, url
        doi = url.split("doi:")[1].split("?")[0]
        pages.asked.append(doi)
        if doi not in pages.works:
            raise ev.EvidenceError("search-failed", "HTTP 404")
        return SimpleNamespace(data=json.dumps(pages.works[doi]).encode(), charset="utf-8"), {}

    def fetch(url, **_kw):
        got = pages.get(url, "fetch-failed")
        if not got.startswith("<"):
            raise ev.EvidenceError(got, "refused")
        return SimpleNamespace(data=got.encode("utf-8"), content_type="text/html", charset="utf-8", final_url=url)

    monkeypatch.setattr(ev, "fetch", fetch)
    monkeypatch.setattr(ev, "_openalex_get", openalex_get)
    monkeypatch.setattr(ev, "openalex_search", lambda query, n: ([ev.openalex_work(WORK)], {}))
    return pages


def _html(title, *paragraphs, head=""):
    body = "".join(f"<p>{p}</p>" for p in paragraphs)
    return f"<html><head><title>{title}</title>{head}</head><body><main><h2>Text</h2>{body}</main></body></html>"


def _saved(e, name="saved.html", title=f"{TITLE} | Journal of Track Studies", level=1, head=""):
    """A page saved from a browser and registered: with no address, and no DOI unless `head` declares one. Its text
    shares no word with the idea, which goes on waiting."""
    path = e.tmp / name
    path.write_text(_html(title, PAINT, head=head), encoding="utf-8")
    out = e.kg_source_add(path=str(path), level=level, role="primary")
    assert out["ok"], out
    return out["name"]


def _candidate(**kw):
    return {"url": JOURNAL_URL, "title": TITLE, "doi": DOI, "level": 1, "stance": "supports", **kw}


# ------------------------------------------------------------------ a source the project has

def test_a_saved_page_is_known_by_its_title_wherever_a_scout_meets_the_work(eng, web):
    name = _saved(eng)
    assert eng.evidence_registry().get(name).doi == "" and eng.evidence_registry().get(name).url == ""
    web[JOURNAL_URL] = _html(f"{TITLE} | Track Studies Online", TEXT, "Another paragraph on the lamps of the teams.")
    row = {"name": name, "level": 1, "usable": True, "published": "", "doi": ""}
    result = eng.kg_source_search("signal lamps relay", item_id=PIN)["results"][0]
    probe = eng.kg_source_probe(JOURNAL_URL, item_id=PIN, terms="signal lamp")
    record = eng.kg_source_record_search(PIN, proposed=[_candidate()])
    again = next(i for i in eng.kg_source_find()["items"] if i["id"] == PIN)["proposed"][0]
    for seen in (result, probe, record["check_registered"][0], again):
        assert "registered_as" not in seen
        (found,) = seen["same_title_as"]
        assert found.pop("chars") >= len(PAINT) and found == row
    assert record["check_registered"][0]["title"] == TITLE and "already_source" in record["hint"]


def test_a_source_with_its_doi_or_its_address_is_the_same_page(eng, web):
    name = _saved(eng, title="Lamps", head=f'<meta name="citation_doi" content="{DOI}">')
    result = eng.kg_source_search("signal lamps relay", item_id=PIN)["results"][0]
    assert result["registered_as"] == [name] and "same_title_as" not in result
    record = eng.kg_source_record_search(PIN, proposed=[_candidate(doi="", url=f"http://dx.doi.org/{DOI}")])
    assert record["check_registered"] == [{"title": TITLE, "registered_as": [name]}]


def test_another_version_says_what_the_source_is_worth(eng, web):
    """The preprint is a source the project cannot use: the reviewed article is worth proposing, and the row shows it."""
    assert eng.kg_source_policy(required_level=1)["ok"]
    name = _saved(eng, level=4, head='<meta name="citation_doi" content="10.5555/preprint.9">')
    (row,) = eng.kg_source_search("signal lamps relay", item_id=PIN)["results"][0]["same_title_as"]
    assert (row["name"], row["level"], row["usable"], row["doi"]) == (name, 4, False, "10.5555/preprint.9")


def test_a_work_the_project_does_not_have_is_called_nothing(eng, web):
    _saved(eng, title="Signal lamps")                       # the start of the title is not the title
    web[JOURNAL_URL] = _html(TITLE, TEXT)
    seen = [eng.kg_source_search("signal lamps relay", item_id=PIN)["results"][0],
            eng.kg_source_probe(JOURNAL_URL, item_id=PIN, terms="signal lamp")]
    assert not any(k in s for s in seen for k in ("registered_as", "same_title_as"))
    record = eng.kg_source_record_search(PIN, proposed=[_candidate()])
    assert record["ok"] and "check_registered" not in record


# ------------------------------------------------------------------ every open copy of a work

def test_a_result_gives_the_open_copies_the_catalogue_lists():
    work = ev.openalex_work(WORK)
    assert work["url"] == work["oa_url"] == JOURNAL_URL                   # all a scout had: the page it could not read
    assert work["open_copies"] == [ARXIV, SSRN]                          # arXiv first; the closed one is left out


def test_the_copies_are_one_per_site_and_few():
    many = [_location(f"https://zenodo.org/record/{i}", "Zenodo") for i in range(5)]
    many += [_location(f"https://repo{i}.example/lamp", f"Repository {i}") for i in range(6)]
    got = ev.open_copies({**WORK, "locations": many + [None, {"is_oa": True}, "x"]}, JOURNAL_URL)
    assert [c["where"] for c in got] == ["Zenodo", "Repository 0", "Repository 1", "Repository 2"]
    assert len(got) == ev.OPEN_COPIES and got[0]["url"].endswith("/0")
    pdf_only = _location(None, "", pdf="https://files.example/lamp.pdf")
    assert ev.open_copies({"locations": [pdf_only]}) == [
        {"url": "https://files.example/lamp.pdf", "where": "files.example", "version": "submittedVersion"}]
    assert "open_copies" not in ev.openalex_work({**WORK, "locations": [JOURNAL]})
    assert "open_copies" not in ev.openalex_work({k: v for k, v in WORK.items() if k != "locations"})
    assert "locations" in ev.OPENALEX_SELECT.split(",")


@pytest.mark.parametrize("code", ["no-text", "fetch-failed", "pdf-not-supported"])
def test_a_page_that_cannot_be_read_comes_with_the_other_copies(eng, web, code):
    web[JOURNAL_URL] = code
    assert eng.kg_source_search("signal lamps relay", item_id=PIN)["ok"]
    out = eng.kg_source_probe(JOURNAL_URL, item_id=PIN)
    assert out["ok"] is False and out["error"] == code and out["open_copies"] == [ARXIV, SSRN]
    assert out["hint"].startswith("the work has other open copies") and web.asked == []      # the search had told it


def test_a_page_tried_before_any_search_asks_the_catalogue_for_its_work(eng, web):
    """The first live run: a scout tried the page of the work the item waits for before it searched."""
    web.works[DOI] = WORK
    for url in (JOURNAL_URL, f"https://journal.example/doi/{DOI}?download=true"):
        out = eng.kg_source_probe(url, item_id=PIN)
        assert out["error"] == "fetch-failed" and out["open_copies"] == [ARXIV, SSRN]
    assert web.asked == [DOI]                                              # the second time the log had them
    web[ARXIV["html_url"]] = _html(ARXIV_TITLE, TEXT)
    assert eng.kg_source_probe(ARXIV["html_url"], item_id=PIN, terms="signal lamp")["open_copies"] == [SSRN]


def test_no_copies_and_not_known_are_told_apart(eng, web):
    web.works[DOI] = {**WORK, "locations": [JOURNAL]}
    none = eng.kg_source_probe(JOURNAL_URL, item_id=PIN)
    assert none["open_copies"] == [] and "hint" not in none                # the catalogue lists no other
    unknown = eng.kg_source_probe("https://doi.org/10.5555/other", item_id=PIN)
    nameless = eng.kg_source_probe("https://journal.example/lamp", item_id=PIN)
    assert "open_copies" not in unknown and "open_copies" not in nameless
    assert web.asked == [DOI, "10.5555/other"]


def test_a_bot_check_comes_with_them_and_keeps_its_hint(eng, web):
    web[JOURNAL_URL] = _html("Just a moment...", "Checking your browser before accessing the journal.")
    eng.kg_source_search("signal lamps relay", item_id=PIN)
    out = eng.kg_source_probe(JOURNAL_URL, item_id=PIN)
    assert out["error"] == "fetch-blocked" and out["open_copies"] == [ARXIV, SSRN]
    assert "read those in `open_copies`" in out["hint"] and "save it as an .html file" in out["hint"]


def test_a_copy_with_another_title_is_read_and_the_ones_left_are_told(eng, web):
    web[ARXIV["url"]] = _html(ARXIV_TITLE, "We study lamps.")
    web[ARXIV["html_url"]] = _html(ARXIV_TITLE, TEXT)
    eng.kg_source_search("signal lamps relay", item_id=PIN)
    whole = eng.kg_source_probe(ARXIV["html_url"], item_id=PIN, terms="signal lamp")
    assert whole["ok"] and whole["passages"][0]["text"].strip() == TEXT and whole["open_copies"] == [SSRN]
    abstract = eng.kg_source_probe(ARXIV["url"], item_id=PIN, terms="lamps study")
    assert abstract["open_copies"] == [ARXIV, SSRN]                       # its page with the article is still to read


def test_an_older_ledger_and_a_malformed_one_cost_nothing(eng, web):
    rows = [{"type": "search", "item": PIN, "found": [{"title": TITLE, "doi": DOI, "url": JOURNAL_URL}]},
            {"type": "search", "item": PIN, "found": ["x", {"doi": DOI, "open_copies": "x"},
                                                      {"doi": DOI, "url": None, "open_copies": [None, {"where": "y"}]}]}]
    with open(eng.canon.root / SOURCE_SEARCHES, "a", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    out = eng.kg_source_probe(JOURNAL_URL, item_id=PIN)
    assert out["error"] == "fetch-failed" and "open_copies" not in out


def test_two_sites_names_after_a_title_do_not_hide_the_work():
    assert ev.same_work_title(f"{TITLE} | Journal of Track Studies | Library", f"{TITLE} | Track Studies Online")
    assert ev.same_work_title(TITLE.upper(), f"{TITLE} - Relay Anthology")
    assert not ev.same_work_title("Signal lamps | Track", "Signal lamps | Rail")     # too short to be a title alone
    assert not ev.same_work_title(TITLE, "Signal lamps for the exchange zone") and not ev.same_work_title("", TITLE)


def test_an_address_is_compared_whatever_its_spelling():
    assert ev.address(f"http://dx.doi.org/{DOI.upper()}") == ev.address(JOURNAL_URL) == f"doi:{DOI}"
    assert ev.address("HTTPS://www.Example.org/Lamp/") == ev.address("http://example.org/lamp")
    assert ev.address(ARXIV["url"]) != ev.address(ARXIV["html_url"])
    assert ev.address(None) == ev.address("") == ""


# ------------------------------------------------------------------ what the scout and the command are told

def test_the_scout_and_the_command_use_both():
    scout, command = _flat("agents/scout.md"), _flat("commands/kg-sources.md")
    for text in ("`same_title_as` is a source already too, perhaps in another version (0.38.30)",
                 "**Never write that a work has no open copy while `open_copies` names one**",
                 "**`check_registered` names candidates the project has as sources already**", '"already_source": ""'):
        assert text in scout, text
    for text in ("with the addresses of its `open_copies`, if any", "When it has an `already_source` (0.38.30)",
                 "One with `same_title_as` (0.38.30) is a source already"):
        assert text in command, text
