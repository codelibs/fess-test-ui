"""Popular words: what visitors search for is offered back to them.

The word travels search -> search log -> Log Aggregator job -> suggest index ->
/api/v2/popular-words -> home page. It counts as popular once 10 visitors have
searched for it (suggest.popular.word.query.freq).

Requires search/seed to have indexed the sample site.
"""
import logging
import time
import uuid
from typing import List

import requests
from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_true
from fess.test.i18n import t
from fess.test.i18n.keys import Labels
from fess.test.ui import FessContext
from fess.test.ui.search._visitors import (POLL_INTERVAL, prepare_suggest_index,
                                           search_as_new_visitor, wait_for_word)
from fess.test.ui.version import serves_theme

logger = logging.getLogger(__name__)

# words the sample site holds; the run takes one that is not popular yet
CANDIDATES = ("guide", "label", "page", "sample", "document", "thumbnail")
VISITORS = 12
# the home page asks with the default seed, whose answer is cached for a minute
HOME_TIMEOUT = 90


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def _popular_words(context: FessContext) -> List[str]:
    # a new seed every time, so that no cached list is answered
    response = requests.get(context.url("/api/v2/popular-words"),
                            params={"seed": uuid.uuid4().hex}, timeout=30)
    response.raise_for_status()
    return response.json()["response"]["popular_words"]


def run(context: FessContext) -> None:
    logger.info("Starting popularWord")
    prepare_suggest_index(context, context.get_admin_page())
    already = _popular_words(context)
    word = next((w for w in CANDIDATES if w not in already), CANDIDATES[0])
    logger.info(f"popular before: {already}; searching for {word!r}")

    for _ in range(VISITORS):
        hits = search_as_new_visitor(context, word)
        assert_true(hits > 0, f"{word!r} finds nothing, so it can never become popular")
    wait_for_word(lambda: _popular_words(context), word, "the popular words")

    theme = serves_theme(context)
    links = "#home-popular-words a" if theme else \
        f'p:has-text("{t(Labels.SEARCH_POPULAR_WORD)}") a'
    with context.guest_page() as page:
        deadline = time.monotonic() + HOME_TIMEOUT
        while True:
            url = context.url(f"/?browser_lang={context.lang}")
            if theme:
                with page.expect_response(lambda r: "/api/v2/popular-words" in r.url):
                    page.goto(url)
            else:
                page.goto(url)
            page.wait_for_load_state("networkidle")
            shown = page.locator(links).all_inner_texts()
            if word in shown or time.monotonic() > deadline:
                break
            time.sleep(POLL_INTERVAL)
        assert_true(word in shown,
                    f"{word!r} is popular but the home page offers {shown}")

    logger.info("popularWord completed")


def destroy(context: FessContext) -> None:
    context.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as playwright:
        context: FessContext = setup(playwright)
        try:
            run(context)
        finally:
            destroy(context)
