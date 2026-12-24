"""Multibyte search query smoke test.

Submits a fixed set of queries covering CJK, Cyrillic, Hindi, Turkish-cased,
RTL, emoji, SQL-injection-like, XSS-like, and very long input. For each:
  - Navigates to /search/?q=<encoded>
  - On the JSPs of Fess 15.8 and earlier, asserts HTTP 200, the query echoed
    in the search box, and hits or the empty state. On the theme (15.9+):
  - Waits for the search request the page sends, and asserts it carried the
    query unchanged and was answered with HTTP 200. The page itself is a static
    document, so its status and markup say nothing about the search.
  - Asserts the page shows what was answered: hits or the empty state, no error
    banner, and no dialog opened by the query.

Detects bug categories:
  3. Functional failure on multibyte input
  4. Fess-side server error / stack trace bleed-through
  5. Multibyte input handling errors
"""
import logging
import urllib.parse

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_equal, assert_true
from fess.test.ui import FessContext
from fess.test.ui.version import serves_theme

logger = logging.getLogger(__name__)


SAMPLE_QUERIES = {
    "ja_kana": "テスト",
    "ja_kanji": "検索",
    "ko": "테스트",
    "zh_cn": "测试",
    "zh_tw": "測試",
    "ru": "тест",
    "hi": "परीक्षण",
    "tr_dotted_i": "İğüş",
    "ar_rtl": "اختبار",
    "emoji": "🔍 search",
    "sqli_like": "test' OR '1'='1",
    "xss_like": "<script>alert(1)</script>",
    "long": "a" * 500,
    "mixed": "tést café αβγ 测试",
}


HITS = "#results h3.title a.link"
EMPTY_STATE = "#empty-state:not(.d-none)"
ERROR_BANNER = "#search-error"
JSP_HITS = "#result h3.title a.link"
JSP_EMPTY_STATE = "#result i.fa-search.fa-3x"


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def _is_search(query: str):
    def matches(response) -> bool:
        url = urllib.parse.urlparse(response.url)
        return url.path == "/api/v2/search" \
            and urllib.parse.parse_qs(url.query).get("q") == [query]
    return matches


def _search_theme(page, url: str, label: str, q: str) -> int:
    """Search on the SPA and return the hit count the page was answered."""
    with page.expect_response(_is_search(q)) as info:
        page.goto(url)
    response = info.value
    assert_equal(response.status, 200,
                 f"{label}: the search for {q!r} answered HTTP {response.status}")
    count = response.json()["response"]["record_count"]
    page.wait_for_selector(f"{HITS}, {EMPTY_STATE}")
    assert_equal(page.locator(HITS).count() > 0, count > 0,
                 f"{label}: {count} hits answered, but the page shows otherwise")
    assert_true(page.is_hidden(ERROR_BANNER),
                f"{label}: the error banner is shown for {q!r}")
    return count


def _search_jsp(page, url: str, label: str, q: str) -> int:
    """Search on the JSP page, which the server renders, and return its hits."""
    response = page.goto(url)
    assert_equal(response.status, 200,
                 f"{label}: the search for {q!r} answered HTTP {response.status}")
    assert_equal(page.input_value('input[name="q"]'), q,
                 f"{label}: the query did not arrive unchanged")
    hits = page.locator(JSP_HITS).count()
    empty = page.locator(JSP_EMPTY_STATE).count()
    assert_true((hits > 0) != (empty > 0),
                f"{label}: neither hits nor the empty state for {q!r}: {hits}, {empty}")
    return hits


def run(context: FessContext) -> None:
    logger.info(f"Starting search/multibyte_query (lang={context.lang})")
    theme = serves_theme(context)
    context.get_wrapped_page() or context.get_admin_page()

    dialogs = []
    total = 0
    with context.guest_page() as page:
        page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
        for label, q in SAMPLE_QUERIES.items():
            encoded = urllib.parse.quote(q, safe="")
            url = context.url(f"/search/?browser_lang={context.lang}&q={encoded}")
            check = _search_theme if theme else _search_jsp
            total += check(page, url, label, q)
    assert_equal(dialogs, [], "a query opened a dialog")
    assert_true(total > 0, "no sample query found anything, so no result was rendered")

    logger.info("search/multibyte_query completed")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as p:
        ctx = setup(p)
        try:
            run(ctx)
        finally:
            destroy(ctx)
