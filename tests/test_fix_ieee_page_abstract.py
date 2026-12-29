"""0.38.26: a saved IEEE Xplore page gives the article's abstract, and its bot check is known as one.

Field run of 2026-12-29 (the phase-3 project, on 0.38.25). A claim waited for the study it cites. The user saved the
study's page on IEEE Xplore from the browser and added it: the preview held 765 characters, the site's menu and
footer, with no DOI, no authors and no date. The page is served that way, and a script writes the article into it from
a record the page carries (`xplGlobal.document.metadata`), whose abstract states the claim. By its address, the site
answers the engine with a bot check with no text at all, which was refused as `no-text`: copy the text by hand.

`RECORD` has the fields of that page's record that the engine reads and some it does not, and `MENU` the shape of its
visible text. The article is made up, from no graph a run judged (a pending field claim used as an example primed a
grounder's verdict once, 0.18.1).
"""
from __future__ import annotations

import json
import subprocess
from email.message import Message
from pathlib import Path

import pytest

from kg_engine import evidence as ev
from kg_engine.canon import SOURCE_SEARCHES
from kg_engine.model import edge_id
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"

TITLE = "Early Out? Measuring the False Starts of Relay Runners Under a Signal Lamp’s Guidance"
DOI = "10.5555/TRACK.2024.7711"
RESULT = "Of these, we found approximately 12% to begin with a false start."
ABSTRACT = ("Signal lamps are sold to athletics clubs as an aid for the exchange zone. This raises concerns about the "
            "runners who learn to trust them. In this work, we time the exchanges of nine teams in dry and wet weather. "
            f"In total, we record 310 different exchanges. {RESULT}")
RECORD = {"userInfo": {"institute": False}, "title": TITLE, "displayDocTitle": TITLE, "doi": DOI, "publisher": "IEEE",
          "authors": [{"name": "Ada Ortiz", "affiliation": ["A club"]}, {"name": "Bo Lind"}, {"name": "Ada Ortiz"}],
          "publicationTitle": "2024 Symposium on Track Timing (STT)", "publicationDate": "May 2024",
          "publicationYear": "2024", "isConference": True, "isJournal": False, "abstract": ABSTRACT,
          "keywords": [{"type": "Index Terms", "kwd": ["Stopwatch", "Baton"]}]}
MENU = ("<h3>IEEE Account</h3><ul><li><a>Change Username/Password</a></li><li><a>Update Address</a></li></ul>"
        "<h3>Purchase Details</h3><ul><li>Order History</li></ul><p>A not-for-profit organization, IEEE is the world's "
        "largest technical professional organization dedicated to advancing technology.</p>")
ARTICLE = (f"<h1>{TITLE}</h1><div>Abstract:</div><div>{ABSTRACT}</div><h2>I. Introduction</h2>"
           "<p>Every exchange zone is thirty metres long.</p>")


def _page(record=RECORD, body: str = MENU, head: str = "", title: str | None = None) -> str:
    script = "" if record is None else record if isinstance(record, str) else json.dumps(record, ensure_ascii=False)
    title = f"{TITLE} | IEEE Conference Publication | IEEE Xplore" if title is None else title
    return (f'<html><head><title>{title}</title><meta property="og:title" content="{TITLE}">'
            f'<meta property="og:description" content="{ABSTRACT}">{head}</head><body>'
            '<script type="text/javascript">var recordId = "";\n'
            + (f"xplGlobal.document.metadata={script};\nvar more = {{}};" if record is not None else "")
            + f"</script>{body}</body></html>")


def _copy(markup: str) -> ev.Copy:
    return ev.copy_from_bytes(markup.encode("utf-8"), "text/html", "utf-8")


# ------------------------------------------------------------------------------------- the abstract, when the text lacks it

def test_a_page_saved_without_its_article_gives_the_title_and_the_abstract():
    copy = _copy(_page())
    assert copy.text == f"## {TITLE}\n\n### Abstract\n\n{ABSTRACT}\n"
    assert copy.extractor == ev.RECORD_EXTRACTOR == "page-record/1"


def test_the_preview_says_that_it_is_the_abstract_alone():
    out = ev.preview(_copy(_page()))
    assert out["abstract_only"] is True
    assert "can only support or refute what the abstract states" in out["hint"] and "Webpage, Complete" in out["hint"]
    assert RESULT in out["excerpt"]


def test_the_record_gives_the_doi_the_date_the_authors_and_the_venue():
    out = ev.preview(_copy(_page()))
    assert (out["doi"], out["published"], out["authors"]) == (DOI.lower(), "2024-05", ["Ada Ortiz", "Bo Lind"])
    assert out["meta"]["citation_conference_title"] == RECORD["publicationTitle"]
    assert out["meta"]["citation_publisher"] == "IEEE" and "citation_journal_title" not in out["meta"]


def test_a_page_with_no_text_at_all_still_gives_its_abstract():
    copy = _copy(_page(body="", title=""))
    assert RESULT in copy.text and copy.title == TITLE


def test_the_abstracts_markup_is_dropped_and_its_entities_are_read():
    marked = ABSTRACT.replace("nine teams", "<i>nine</i> teams (p&lt;0.05, <inline-formula><tex-math notation=\"LaTeX\">"
                                            "$n=9$</tex-math></inline-formula>)")
    assert "of nine teams (p<0.05, $n=9$) in dry" in _copy(_page({**RECORD, "abstract": marked})).text


def test_an_abstract_that_speaks_of_bot_checks_is_not_one():
    about = "We study how people answer a captcha and pages that ask to verify you are human. " + ABSTRACT
    copy = _copy(_page({**RECORD, "abstract": about}))
    assert "captcha" in copy.text and ev.blocked_page(copy) == ""


# -------------------------------------------------------------------------------------------- what stays as it was

def test_a_page_saved_with_its_article_keeps_its_own_text():
    markup = _page(body=MENU + ARTICLE)
    copy = _copy(markup)
    assert copy.text == ev.html_text(markup)[1] and "Every exchange zone is thirty metres long." in copy.text
    assert copy.extractor == ev.HTML_EXTRACTOR and not {"abstract_only", "hint"} & set(ev.preview(copy))
    assert ev.page_doi(copy.meta) == DOI.lower() and copy.authors == ["Ada Ortiz", "Bo Lind"]


def test_a_formula_drawn_in_another_way_does_not_hide_the_article():
    marked = ABSTRACT.replace("nine teams", "$n=9$ teams")
    copy = _copy(_page({**RECORD, "abstract": marked}, body=MENU + ARTICLE.replace("nine teams", "n = 9 teams")))
    assert "Every exchange zone is thirty metres long." in copy.text and copy.extractor == ev.HTML_EXTRACTOR


def test_what_the_pages_own_tags_declare_wins_over_the_record():
    head = ('<meta name="citation_doi" content="10.7777/own.1"><meta name="citation_author" content="Own Name">'
            '<meta name="citation_online_date" content="2024/03/02">')
    out = ev.preview(_copy(_page(head=head)))
    assert (out["doi"], out["authors"], out["published"]) == ("10.7777/own.1", ["Own Name"], "2024-03-02")


def test_a_description_is_not_read_as_the_pages_text():
    """`og:description` holds the abstract here; on most sites it is a teaser, so without the record nothing changes."""
    markup = _page(None)
    copy = _copy(markup)
    assert copy.text == ev.html_text(markup)[1] and RESULT not in copy.text and copy.extractor == ev.HTML_EXTRACTOR


@pytest.mark.parametrize("record", [
    {k: v for k, v in RECORD.items() if k != "abstract"},
    {**RECORD, "abstract": "First Page of the Article"},
    {**RECORD, "abstract": None},
    {**RECORD, "abstract": ["a list"]},
    {**RECORD, "abstract": "12 34 " * 20},
    '{"title": "cut in the mid',
    '{"a":' * 200_000,
    '["a list"]',
    "someFunction()",
])
def test_a_page_whose_record_has_no_abstract_reads_as_before(record):
    markup = _page(record)
    copy = _copy(markup)
    assert copy.text == ev.html_text(markup)[1] and copy.extractor == ev.HTML_EXTRACTOR


def test_a_book_names_no_journal():
    """A level 1 is proposed from a journal or a conference in the metadata, and a book's title is neither."""
    meta = _copy(_page({**RECORD, "isConference": False, "isBook": True})).meta
    assert not {"citation_conference_title", "citation_journal_title"} & set(meta)
    assert _copy(_page({**RECORD, "isConference": False, "isJournal": True})).meta["citation_journal_title"] \
        == RECORD["publicationTitle"]


@pytest.mark.parametrize("given,year,want", [
    ("May 2022", "2022", "2022-05"), ("6 May 2022", "2022", "2022-05-06"), ("Sept. 2019", "2019", "2019-09"),
    ("Jan.-Feb. 2019", "2019", "2019"), ("First Quarter 2020", "2020", "2020"),
    ("", "2021", "2021"), (None, 2021, "2021"), (None, None, ""), ("Foo 2022", "", ""),
])
def test_the_date_is_the_publications_and_else_its_year(given, year, want):
    assert ev._record_date({"publicationDate": given, "publicationYear": year}) == want


# ------------------------------------------------------------------------------------------------ in a project

REVIEW = ("## Aids for the exchange\n\nOrtiz and Lind (2024) report that the lamp does not remove false starts.\n\n"
          "## Weather\n\nCold wind slows the sprinters of every team.\n")
SPAN = "the lamp does not remove false starts"
EID = edge_id("lamp-study", "grounds", "false-starts-remain")


@pytest.fixture
def eng(tmp_path):
    """A project whose one claim quotes a registered review's report of the study, and waits for the study."""
    project = tmp_path / "proj"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    notes = tmp_path / "notes.md"
    notes.write_text("## Notes\n\nHeat flows from hot to cold.\n", encoding="utf-8")
    e = KGEngine(project, tmp_path / "data", source_path=notes, pack_path=PACK)
    e.tmp = tmp_path
    review = tmp_path / "review.md"
    review.write_text(REVIEW, encoding="utf-8")
    name = e.kg_source_add(path=str(review), level=1, role="primary", build=True)["name"]
    out = e.kg_write({"nodes": [{"id": "lamp-study", "label": "study of the lamp", "node_type": "metric",
                                 "body": "Exchanges timed under a lamp."},
                                {"id": "false-starts-remain", "label": "false starts remain", "node_type": "claim",
                                 "body": "Runners still begin early under a lamp."}],
                      "edges": [{"source": "lamp-study", "target": "false-starts-remain", "relation": "grounds",
                                 "span": SPAN, "source_file": name}]})
    assert out["dispositions"]["ACCEPTED"] == 3, out
    assert e.kg_record_unsupported(EID, "edge", "reported: Ortiz and Lind (2024).")["ok"]
    out = e.kg_source_record_search(EID, proposed=[{"title": "The lamp study", "url": f"https://doi.org/{DOI}",
                                                    "doi": DOI.lower(), "level": 1, "role": "primary",
                                                    "stance": "supports", "passage": "", "why": "the cited work"}])
    assert out["ok"], out
    return e


def _saved(e, markup: str) -> str:
    f = e.tmp / "saved.html"
    f.write_text(markup, encoding="utf-8")
    return str(f)


def test_the_saved_page_reaches_its_claim_and_can_ground_it(eng):
    path = _saved(eng, _page())
    preview = eng.kg_source_add(path=path, preview=True)
    assert preview["ok"] and preview["abstract_only"] is True and preview["doi"] == DOI.lower()
    out = eng.kg_source_add(path=path, level=1, role="primary")
    assert out["ok"] and out["found_for"] == [EID] and out["authors"] == ["Ada Ortiz", "Bo Lind"], out
    assert [(i["id"], i["why"]) for i in out["comes_back"]] == [(EID, "found_for")]
    rec = eng.evidence_registry().get(out["name"])
    assert (rec.doi, rec.published, rec.extractor) == (DOI.lower(), "2024-05", "page-record/1")
    stored = (eng.project_dir / "evidence" / out["name"]).read_text(encoding="utf-8")
    assert RESULT in stored and "Purchase Details" not in stored
    waited = eng.kg_ground_item(EID, "edge")["waited"]
    assert waited["new_files"] == [out["name"]]
    verdict = eng.kg_ground(EID, "grounded", kind="edge", note="its abstract states it", support_span=RESULT)
    assert verdict["ok"], verdict


def test_the_same_file_added_again_is_known(eng):
    path = _saved(eng, _page())
    name = eng.kg_source_add(path=path, level=1, role="primary")["name"]
    again = eng.kg_source_add(path=path, preview=True)
    assert again["registered_as"] == name and again["abstract_only"] is True


# ------------------------------------------------------------------------------------------------ the site's bot check

# What IEEE Xplore answered the engine for each of seven articles on 2026-12-29: no title and no text, an empty <div>
# and this script (its keys and the address of `challenge.js` left out).
WAF = ("<!DOCTYPE html><html lang=\"en\"><head><title></title><script>window.awsWafCookieDomainList = [];</script></head>"
       "<body><div id=\"challenge-container\"></div><script type=\"text/javascript\">AwsWafIntegration.saveReferrer();"
       "AwsWafIntegration.checkForceRefresh().then((forceRefresh) => {});</script><noscript><h1>JavaScript is disabled"
       "</h1>In order to continue, we need to verify that you're not a robot.</noscript></body></html>").encode("utf-8")
URL = "https://ieeexplore.ieee.org/document/1234567/"


class _Resp:
    def __init__(self, body: bytes, url: str):
        self._body, self._url = body, url
        self.headers = Message()
        self.headers["Content-Type"] = "text/html; charset=utf-8"

    def read(self, n: int = -1) -> bytes:
        return self._body if n < 0 else self._body[:n]

    def geturl(self) -> str:
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_a_bot_check_without_text_is_refused_as_one(eng, monkeypatch):
    monkeypatch.setattr(ev, "_urlopen", lambda req, timeout: _Resp(WAF, URL))
    out = eng.kg_source_add(url=URL, preview=True)
    assert not out["ok"] and out["error"] == "fetch-blocked" and "a site's bot check" in out["detail"]
    assert "save it as an .html file" in out["hint"]


def test_a_saved_copy_of_it_says_to_save_the_page_again(eng):
    f = eng.tmp / "check.html"
    f.write_bytes(WAF)
    out = eng.kg_source_add(path=str(f), preview=True)
    assert not out["ok"] and out["error"] == "fetch-blocked" and "save it again" in out["hint"]


def test_a_scouts_probe_refuses_it_and_logs_why(eng, monkeypatch):
    monkeypatch.setattr(ev, "_urlopen", lambda req, timeout: _Resp(WAF, URL + "?final"))
    out = eng.kg_source_probe(URL, item_id=EID)
    assert not out["ok"] and out["error"] == "fetch-blocked" and "open the page in a browser" in out["hint"]
    log = [json.loads(x) for x in (eng.canon.root / SOURCE_SEARCHES).read_text(encoding="utf-8").splitlines()]
    assert (log[-1]["type"], log[-1]["error"], log[-1]["final_url"]) == ("probe", "fetch-blocked", URL + "?final")


def test_another_page_without_text_is_still_that():
    with pytest.raises(ev.EvidenceError) as e:
        _copy("<html><body><div id='app'></div><noscript>Enable JavaScript to run this app.</noscript></body></html>")
    assert e.value.code == "no-text"


def test_an_article_that_names_the_script_is_read():
    copy = _copy("<html><body><p>AwsWafIntegration is the object that a page protected by the service calls.</p></body></html>")
    assert "AwsWafIntegration" in copy.text


# ------------------------------------------------------------------------------------------------ the texts

def _read(rel: str) -> str:
    return " ".join((REPO / rel).read_text(encoding="utf-8").split())


def test_the_texts_say_what_an_abstract_alone_is_worth():
    command = _read("commands/kg-sources.md")
    assert "When the preview has `abstract_only` (0.38.26), the page was saved without the article's text" in command
    assert "never say that the article is registered" in command
    tools = _read("skills/burgess/references/tools.md")
    assert "**A page that holds the record of its article and not its text (0.38.26).**" in tools
    assert "**An IEEE Xplore page gives its article's abstract (0.38.26).**" in _read("docs/ARCHITECTURE.md")
