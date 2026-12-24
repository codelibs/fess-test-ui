"""Type partial text into the home search box and verify the suggest wiring.

Since fess#3460, / and /search are the bootstrap theme SPA. /search
without q sends the visitor back to the home view, so the home box
(#contentQuery) is where a user first types. search.js debounces the input
and asks /api/v2/suggest-words for the prefix; the answer fills
#home-suggest-dropdown, which is shown only when there is something to show.

Suggestions are built from the search log, so the module first searches for a
word and waits until the server suggests it; only then is there a dropdown to
check. Requires search/seed to have indexed the sample site.
"""
import logging
from typing import List
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_contains, assert_equal, assert_true
from fess.test.ui import FessContext
from fess.test.ui.search import suggest_jsp
from fess.test.ui.search._visitors import (search_as_new_visitor, suggest_words,
                                           wait_for_word)
from fess.test.ui.version import run_jsp_variant

logger = logging.getLogger(__name__)

WORD = "intro"
PREFIX = "int"
DROPDOWN = "#home-suggest-dropdown"


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def run(context: FessContext) -> None:
    if run_jsp_variant(context, suggest_jsp):
        return
    logger.info("Starting search/suggest")
    page = context.get_wrapped_page() or context.get_admin_page()

    assert_true(search_as_new_visitor(context, WORD) > 0,
                f"{WORD!r} finds nothing, so it is never suggested")
    wait_for_word(lambda: suggest_words(context, PREFIX), WORD, f"the suggestions for {PREFIX!r}")

    page.goto(context.url("/search/"))
    page.wait_for_selector("#home-view:not([hidden])")
    assert_equal(urlparse(page.url).path, "/",
                 f"/search/ without q should return to the home view, "
                 f"got {page.url}")

    page.click("#contentQuery")
    page.fill("#contentQuery", "")
    with page.expect_response(
            lambda r: "/api/v2/suggest-words?" in r.url
            and parse_qs(urlparse(r.url).query).get("q") == [PREFIX]) as info:
        page.type("#contentQuery", PREFIX, delay=100)
    response = info.value
    assert_equal(response.status, 200,
                 f"suggest request {response.url} answered HTTP {response.status}")
    words = [w.get("text", "") for w in
             response.json()["response"]["suggest_words"]]
    logger.info(f"suggest words for {PREFIX!r}: {words}")

    assert_true(WORD in words, f"the page was answered {words}, without {WORD!r}")
    page.wait_for_selector(f"{DROPDOWN}:not(.d-none)")
    shown = page.inner_text(DROPDOWN)
    for word in words:
        assert_contains(shown, word,
                        f"suggest word {word!r} missing from {DROPDOWN}")

    assert_equal(page.input_value("#contentQuery"), PREFIX,
                 "the home search box lost the typed text")

    logger.info("search/suggest completed")


def destroy(context: FessContext) -> None:
    context.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as p:
        ctx = setup(p)
        try:
            run(ctx)
        finally:
            destroy(ctx)
