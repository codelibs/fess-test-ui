"""Searches made by separate visitors, and waiting for what is built from them.

Suggestions and popular words come from the search log: the Log Aggregator job
copies it into the suggest index every minute. Searches that carry no userCode
count as one visitor per word and minute, so each one here gets its own.
"""
import time
import uuid
from typing import Callable, List

import requests

from fess.test import assert_true
from fess.test.ui import FessContext
from fess.test.ui.integration import _crawl
from fess.test.ui.version import fess_version

# Fess 15.8 creates the suggest index with aliases that nothing can be written
# through (fess-suggest#103), so search words are dropped without a word in the
# log until the Suggest Indexer job has replaced the index.
SUGGEST_INDEX_WRITABLE_SINCE = (15, 9)
SUGGEST_INDEXER = "Suggest Indexer"

# one Log Aggregator period, plus slack
AGGREGATION_TIMEOUT = 180
POLL_INTERVAL = 5


def prepare_suggest_index(context: FessContext, page) -> None:
    """Make sure the words searched for from now on reach the suggest index."""
    if fess_version(context) >= SUGGEST_INDEX_WRITABLE_SINCE:
        return
    _crawl.start_job(page, context, SUGGEST_INDEXER)
    # Stop is offered while the job runs; wait for Start to come back
    deadline = time.monotonic() + AGGREGATION_TIMEOUT
    while True:
        time.sleep(POLL_INTERVAL)
        # starting a job lands on the list, so open its details page again
        page.goto(context.url("/admin/scheduler/"))
        page.click(f"text={SUGGEST_INDEXER}")
        page.wait_for_load_state("domcontentloaded")
        if page.locator('button[name="start"]').count() > 0:
            return
        assert_true(time.monotonic() < deadline,
                    f"{SUGGEST_INDEXER} is still running after {AGGREGATION_TIMEOUT}s")


def search_as_new_visitor(context: FessContext, query: str) -> int:
    """Search as a visitor nobody has seen yet, and return the hit count."""
    response = requests.get(context.url("/api/v2/search"),
                            params={"q": query, "userCode": uuid.uuid4().hex},
                            timeout=30)
    response.raise_for_status()
    return response.json()["response"]["record_count"]


def suggest_words(context: FessContext, prefix: str) -> List[str]:
    response = requests.get(context.url("/api/v2/suggest-words"),
                            params={"q": prefix}, timeout=30)
    response.raise_for_status()
    return [w.get("text", "") for w in response.json()["response"]["suggest_words"]]


def wait_for_word(fetch: Callable[[], List[str]], word: str, what: str) -> List[str]:
    """Poll `fetch` until `word` is among the words it returns."""
    deadline = time.monotonic() + AGGREGATION_TIMEOUT
    while True:
        words = fetch()
        if word in words or time.monotonic() > deadline:
            break
        time.sleep(POLL_INTERVAL)
    assert_true(word in words,
                f"{word!r} is still not among {what} after {AGGREGATION_TIMEOUT}s: {words}")
    return words
