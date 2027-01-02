"""0.42.5: one unclosed tag in a menu no longer costs the whole page.

`_Extractor` drops the subtrees of `_SKIP` (script, style, nav, footer, form, button…) by counting each open one
in `self.skip` and decrementing at its end tag, and only `<body>` puts the counter back to 0. HTML asks for
`</button>`, and every browser recovers from a missing one; this parser kept skipping to the end of the document,
so the page's text came out empty and `copy_from_bytes` refused it as `no-text` — whose reason, that the page may
need JavaScript, was not the cause, and whose advice (save the text as a .md file by hand) hid the bug.

Found in the sixth end-to-end test (2027-01-02): three NHLBI (NIH) pages read as 0 characters. The first opens
four `<button>`s and closes two — both of them the search form's submit, before the `<main>` — and its
`<main>` reads as 3,119 characters. So the page's own text now starts at its `<main>` whatever the markup left
open before it, as it already did at `<body>`, and the rule's version is `html-text/4`.
"""
from __future__ import annotations

from kg_engine import evidence as ev

ARTICLE = "Sleep deprivation and deficiency is a condition that happens when you do not get enough good quality sleep."
MENU = ("<header><form><input name='q'>"
        "<button type='submit' class='submit-button' aria-label='Global Search'>Search"   # never closed
        "</form></header>")


def _page(body: str) -> bytes:
    return f"<!DOCTYPE html><html><head><title>Sleep Deprivation</title></head><body>{body}</body></html>".encode()


def test_an_unclosed_button_before_main_no_longer_empties_the_page():
    title, text, _meta = ev.html_text(_page(f"{MENU}<main><h1>Sleep deprivation</h1><p>{ARTICLE}</p></main>").decode())
    assert ARTICLE in text and title == "Sleep Deprivation"
    # the menu itself is still out: only the <main> is the page's own text
    assert "Search" not in text


def test_a_page_of_nothing_but_a_menu_is_still_refused():
    # the fix must not turn furniture into text: a page whose <main> says nothing is still `no-text`
    try:
        ev.copy_from_bytes(_page(f"{MENU}<main><div></div></main>"), "text/html")
    except ev.EvidenceError as err:
        assert err.code == "no-text"
    else:
        raise AssertionError("a page with no text of its own must be refused")


def test_the_skip_counter_is_clear_inside_the_main_part():
    # a button inside <main> still hides its own label, and the text after it is kept
    page = _page(f"{MENU}<main><p>{ARTICLE}</p><button>Print this page</button><p>Second paragraph.</p></main>")
    text = ev.html_text(page.decode())[1]
    assert ARTICLE in text and "Second paragraph." in text and "Print this page" not in text


def test_a_role_main_part_is_reached_the_same_way():
    page = _page(f"{MENU}<div role='main'><p>{ARTICLE}</p></div>")
    assert ARTICLE in ev.html_text(page.decode())[1]


def test_a_page_without_a_main_part_keeps_the_old_rule():
    # nothing marks where such a page's own text starts, so an unclosed tag still hides what follows it: the
    # copy is refused rather than silently short (documented limit of `html-text/4`).
    page = _page(f"<header><button>Menu</header><p>{ARTICLE}</p>")
    assert ARTICLE not in ev.html_text(page.decode())[1]


def test_the_rule_version_says_the_text_was_read_this_way():
    assert ev.HTML_EXTRACTOR == "html-text/4"
