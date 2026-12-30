"""0.38.31: what a source search tells the user of a candidate's page, its authors and the budget is what the engine saw.

Review of the user's own `/burgess:kg-sources find` on 2026-12-30, the first on 0.38.30. Its advice was right, and three
facts beside it were not:

- **A page nobody tried.** A scout read an article's copy on arXiv and returned the article as readable. The site refuses
  the engine its page, so registering that candidate would have failed, and the report did not say so. Of the 33
  proposals in that project's log, 3 were of a page nobody had tried, and the 11 of a refused page were offered again
  by later runs without a word of it.
- **Three authors of nine.** The catalogue gives three names and how many there are, and the count was lost on the way.
- **An old figure.** The budget reported was the last one of the UTC day, and OpenAlex had renewed it since.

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

PIN, OTHER = "pin-lamps", "pin-horns"
TITLE = "Signal lamps for the exchange zone of relay teams"
DOI = "10.5555/lamp.2024.7"
URL = f"https://doi.org/{DOI}"
COPY = "https://arxiv.org/html/2401.00077"
TEXT = "A signal lamp keeps relay runners from leaving the exchange zone early."


@pytest.fixture
def eng(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes.md"
    notes.write_text("## Notes\n\nHeat flows from hot to cold.\n", encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    e.tmp = tmp_path
    for pin, body in ((PIN, "A signal lamp keeps relay runners from leaving early."),
                      (OTHER, "A horn keeps swimmers from starting early.")):
        e.canon.write_nodes([Node(id=pin, label=pin, node_type="concept", provenance=Provenance.HYPOTHESIZED,
                                  epistemic_state=EpistemicState.UNVERIFIED,
                                  body=f"{body}\n\n[diverge] pinned candidate=c1 brief=relay")], message="pin")
        assert e.kg_record_unsupported(pin, note="Looked for it. Closest: nothing.")["ok"]
    return e


@pytest.fixture
def web(monkeypatch):
    """What each address answers: a page's HTML, or a refusal (`fetch-failed`) for the ones not here."""
    pages: dict = {}

    def fetch(url, **_kw):
        if url not in pages:
            raise ev.EvidenceError("fetch-failed", "HTTP 403")
        return SimpleNamespace(data=pages[url].encode("utf-8"), content_type="text/html", charset="utf-8", final_url=url)

    def no_catalogue(_url):
        raise ev.EvidenceError("search-failed", "HTTP 404")

    monkeypatch.setattr(ev, "fetch", fetch)
    monkeypatch.setattr(ev, "_openalex_get", no_catalogue)
    return pages


def _page(title=TITLE, head=""):
    return f"<html><head><title>{title}</title>{head}</head><body><main><h2>T</h2><p>{TEXT}</p></main></body></html>"


def _candidate(**kw):
    return {"url": URL, "title": TITLE, "doi": DOI, "level": 1, "stance": "related", **kw}


def _record(e, *candidates, item=PIN):
    out = e.kg_source_record_search(item, proposed=list(candidates))
    assert out["ok"], out
    return out


def _proposed(e, item=PIN):
    return next(i for i in e.kg_source_find()["items"] if i["id"] == item)["proposed"]


# ------------------------------------------------------------------ the page of a candidate

def test_a_candidate_whose_page_nobody_tried_is_asked_about(eng, web):
    """The field case: the copy opens and declares the article's own DOI, and nobody tried the article's page."""
    web[COPY] = _page(head=f'<meta name="citation_doi" content="{DOI}">')
    assert eng.kg_source_probe(COPY, item_id=PIN, terms="signal lamp")["doi"] == DOI
    out = _record(eng, _candidate())
    assert out["check_page"] == [TITLE] and "`readable: false` when the engine refuses it" in out["hint"]
    assert "page_refused" not in _proposed(eng)[0]                         # nobody tried it, so nothing is said
    assert eng.kg_source_probe(URL, item_id=PIN)["error"] == "fetch-failed"
    assert "check_page" not in _record(eng, _candidate())


@pytest.mark.parametrize("tried", [URL, f"https://journal.example/doi/{DOI}?download=true", f"http://dx.doi.org/{DOI}"])
def test_a_page_tried_for_any_item_counts_whatever_its_address(eng, web, tried):
    eng.kg_source_probe(tried, item_id=OTHER)
    assert "check_page" not in _record(eng, _candidate())
    assert "check_page" not in _record(eng, _candidate(doi=""))


def test_a_source_the_project_has_is_not_asked_about(eng, web):
    path = eng.tmp / "saved.html"
    path.write_text(_page().replace(TEXT, "The bulb was painted red."), encoding="utf-8")
    assert eng.kg_source_add(path=str(path), level=1, role="primary")["ok"]
    out = _record(eng, _candidate())
    assert out["check_registered"] and "check_page" not in out


def test_an_earlier_proposal_says_when_its_page_was_refused(eng, web):
    eng.kg_source_probe(URL, item_id=OTHER)
    _record(eng, _candidate(), _candidate(url="https://example.org/horn", title="A horn for relay teams", doi=""))
    lamp, horn = _proposed(eng)
    assert lamp["page_refused"] == "fetch-failed" and "page_refused" not in horn
    web[URL] = _page()
    assert eng.kg_source_probe(URL, item_id=PIN, terms="signal lamp")["ok"]
    assert "page_refused" not in _proposed(eng)[0]                         # it opens now: the last try stands


def test_a_malformed_ledger_costs_nothing(eng, web):
    with open(eng.canon.root / SOURCE_SEARCHES, "a", encoding="utf-8") as f:
        for r in ({"type": "probe"}, {"type": "probe", "url": None, "final_url": 3, "ok": False}):
            f.write(json.dumps(r) + "\n")
    assert _record(eng, _candidate(), _candidate(url="", title=""))["check_page"] == [TITLE, DOI]


# ------------------------------------------------------------------ the budget

def _search(e, monkeypatch, budget):
    monkeypatch.setattr(ev, "openalex_search", lambda query, n: ([], budget))
    assert e.kg_source_search("signal lamps", item_id=PIN)["ok"]
    return e.kg_source_find()["openalex_budget_left_usd"]


def test_the_budget_is_told_until_it_is_renewed(eng, monkeypatch):
    assert _search(eng, monkeypatch, {"remaining_usd": 0.057, "limit_usd": 0.1, "reset_s": 3600}) == 0.057
    assert _search(eng, monkeypatch, {"remaining_usd": 0.0, "limit_usd": 0.1, "reset_s": 3600}) == 0.0
    assert _search(eng, monkeypatch, {"remaining_usd": 0.057, "limit_usd": 0.1, "reset_s": 0}) is None     # the same day


def test_a_budget_with_no_term_is_not_told(eng, monkeypatch):
    """A record of 0.38.30 or before does not say until when its figure held."""
    assert _search(eng, monkeypatch, {"remaining_usd": 0.05, "limit_usd": 0.1}) is None
    assert _search(eng, monkeypatch, {}) is None


# ------------------------------------------------------------------ what the scout and the command are told

def test_the_scout_and_the_command_keep_the_facts():
    scout, command = _flat("agents/scout.md"), _flat("commands/kg-sources.md")
    for text in ("**`check_page` names candidates whose own page nobody tried** (0.38.31)", '"authors_total": 0',
                 "`true` only when a probe of that address opened it"):
        assert text in scout, text
    for text in ("When one with a number has `page_refused` (0.38.31)",
                 "when `authors_total` is more than the names given, add «et al.»", "as what was left before this run"):
        assert text in command, text
