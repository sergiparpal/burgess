"""0.29.8: OpenReview's bot check is refused like the others.

On 2026-11-29, looking for a reviewed copy of a paper the reviewed-papers field project waited for, the paper's
OpenReview forum page answered the engine, from WSL and from Windows alike, with a redirect to OpenReview's
`/challenge` page: "Verifying your browser | OpenReview", 179 characters. `evidence.blocked_page` (0.23.1) knows a
bot check by its whole title or, on a page under 2000 characters, by its words. This title ends in the site's
name, and none of its words were listed, so `kg_source_add` would have previewed the check as the page and
`kg_source_probe` would have read it as a candidate. Now its words are listed.
"""
from __future__ import annotations

import json
import subprocess
from email.message import Message
from pathlib import Path

from kg_engine import evidence as ev
from kg_engine.canon import SOURCE_SEARCHES
from kg_engine.server import KGEngine

REPO = Path(__file__).resolve().parents[1]
PACK = REPO / "pack" / "pack.yaml"

FORUM = "https://openreview.net/forum?id=vAElhFcKW6"
CHALLENGE = "https://openreview.net/challenge?redirect=%2Fforum%3Fid%3DvAElhFcKW6"
# The visible part of the page OpenReview served on 2026-11-29 (its scripts, styles and widget left out), and the
# text the engine extracted from the real page that day.
OPENREVIEW_CHECK = ("<html><head><title>Verifying your browser | OpenReview</title></head><body>"
                    "<h1>Verifying your browser</h1>"
                    "<h2>Complete the check below to continue to OpenReview</h2>"
                    "<p id=\"status\" class=\"status\">Please complete the verification above.</p>"
                    "<p>Have an OpenReview account? <a href=\"/login\">Sign in</a> to skip this check.</p>"
                    "</body></html>").encode("utf-8")
FIELD_TEXT = ("## Verifying your browser\n\n## Complete the check below to continue to OpenReview\n\n"
              "Please complete the verification above.\n\nHave an OpenReview account? Sign in to skip this check.\n")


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


def _engine(tmp_path, monkeypatch) -> KGEngine:
    """An engine whose network answers every request as OpenReview did: the redirect to its bot check."""
    monkeypatch.setattr(ev, "_urlopen", lambda req, timeout: _Resp(OPENREVIEW_CHECK, CHALLENGE))
    project = tmp_path / "proj"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    return KGEngine(project, tmp_path / "data", source_path=None, pack_path=PACK)


def test_the_fixture_reads_as_the_field_page_did():
    copy = ev.copy_from_bytes(OPENREVIEW_CHECK, "text/html")
    assert (copy.text, copy.title, len(copy.text)) == (FIELD_TEXT, "Verifying your browser | OpenReview", 179)


def test_openreviews_bot_check_is_known_by_its_words():
    reason = ev.blocked_page(ev.copy_from_bytes(OPENREVIEW_CHECK, "text/html"))
    assert "'verifying your browser'" in reason and "179 characters" in reason


def test_a_preview_by_its_address_refuses_it(tmp_path, monkeypatch):
    eng = _engine(tmp_path, monkeypatch)
    out = eng.kg_source_add(url=FORUM, preview=True)
    assert not out["ok"] and out["error"] == "fetch-blocked" and "verifying your browser" in out["detail"]
    assert "save it as an .html file" in out["hint"]
    assert not (eng.canon.root / "evidence").exists()


def test_a_saved_copy_of_the_check_is_refused_too(tmp_path, monkeypatch):
    eng = _engine(tmp_path, monkeypatch)
    page = tmp_path / "saved.html"
    page.write_bytes(OPENREVIEW_CHECK)
    out = eng.kg_source_add(path=str(page), preview=True)
    assert not out["ok"] and out["error"] == "fetch-blocked" and "save it again" in out["hint"]
    assert not (eng.canon.root / "evidence").exists()


def test_a_scouts_probe_refuses_it_and_logs_why(tmp_path, monkeypatch):
    eng = _engine(tmp_path, monkeypatch)
    out = eng.kg_source_probe(FORUM)
    assert not out["ok"] and out["error"] == "fetch-blocked" and "save" in out["hint"]
    log = [json.loads(x) for x in (eng.canon.root / SOURCE_SEARCHES).read_text(encoding="utf-8").splitlines()]
    assert (log[-1]["type"], log[-1]["error"], log[-1]["final_url"]) == ("probe", "fetch-blocked", CHALLENGE)


def test_a_long_page_about_browser_checks_is_not_refused():
    page = ("<html><head><title>How sites check browsers</title></head><body><main><p>"
            + "Verifying your browser is what a challenge page says it does while it fingerprints the client. " * 30
            + "</p></main></body></html>").encode("utf-8")
    copy = ev.copy_from_bytes(page, "text/html")
    assert len(copy.text) > ev.CHALLENGE_MAX_CHARS and ev.blocked_page(copy) == ""


def test_every_title_and_phrase_is_written_in_lower_case():
    # blocked_page lowers the page's title and text before it compares, so an entry with a capital never matches.
    assert all(t == t.lower() for t in ev._CHALLENGE_TITLES)
    assert all(p == p.lower() for p in ev._CHALLENGE_PHRASES)
