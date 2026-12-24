"""Type a prefix into the JSP search box and verify the word is suggested.

The module first searches for a word and waits until the server suggests it.
On Fess 15.8 the word may come from the documents, as the Suggest Indexer it
runs first reads them too. Requires search/seed to have
indexed the sample site.
"""
import logging

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_contains, assert_true
from fess.test.ui import FessContext
from fess.test.ui.search._visitors import (prepare_suggest_index,
                                           search_as_new_visitor, suggest_words,
                                           wait_for_word)

logger = logging.getLogger(__name__)

WORD = "intro"
PREFIX = "int"


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def run(context: FessContext) -> None:
    logger.info("Starting search/suggest")
    page = context.get_wrapped_page() or context.get_admin_page()

    prepare_suggest_index(context, page)
    assert_true(search_as_new_visitor(context, WORD) > 0,
                f"{WORD!r} finds nothing, so it is never suggested")
    wait_for_word(lambda: suggest_words(context, PREFIX), WORD,
                  f"the suggestions for {PREFIX!r}")

    page.goto(context.url("/search/"))
    page.wait_for_load_state("networkidle")
    page.click("#contentQuery")
    page.type("#contentQuery", PREFIX, delay=100)

    page.wait_for_selector(".suggestorBox", state="visible")
    assert_contains(page.inner_text(".suggestorBox"), WORD,
                    f"{WORD!r} is not offered for {PREFIX!r}")

    logger.info("search/suggest completed")


def destroy(context: FessContext) -> None:
    context.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as p:
        ctx = setup(p)
        try: run(ctx)
        finally: destroy(ctx)
