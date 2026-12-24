"""JS console error / page error detector across key pages.

Listens for console.error() and pageerror events while navigating a
fixed page set and one cached document. Filters known noise (favicon 404 etc.)
and fails on any remaining error, and on a theme view that is not rendered.

Requires search/seed to have indexed the sample site.

Detects bug categories:
  3. Functional failure (locale-dependent JS breakage)
"""
import logging
from typing import List

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_true
from fess.test.ui import FessContext
from fess.test.ui.version import serves_theme

logger = logging.getLogger(__name__)


# page -> what shows that a theme view has been rendered (admin pages are JSPs)
PAGES_TO_VISIT = {
    "/": "#home-view:not([hidden])",
    "/search/?q=page": "#results h3.title a.link",
    "/search/advance/?q=page": "#advance-view:not([hidden])",
    "/help/": "#help-view .help-section",
    "/profile/": "#profile-view:not([hidden])",
    "/admin/": None,
    "/admin/dashboard/": None,
    "/admin/badword/": None,
}
CACHE_LINK = "#results a.cache"
# the same pages where Fess 15.8 and earlier render them as JSPs
JSP_PAGES_TO_VISIT = {
    "/": "#contentQuery",
    "/search/?q=page": "#result h3.title a.link",
    "/search/advance?q=page": "input[name=\"as.q\"]",
    "/help/": "main h2",
    "/profile/": "input[name=\"oldPassword\"]",
    "/admin/": None,
    "/admin/dashboard/": None,
    "/admin/badword/": None,
}
JSP_CACHE_LINK = '#result a[href*="/cache/"]'


_NOISE_PATTERNS = [
    "favicon",
    "ResizeObserver loop limit exceeded",
    # Fess UI emits a Content-Security-Policy header containing a directive
    # the latest Chromium doesn't recognize (logged at console.error level).
    # Treat as known noise so this test stays focused on real JS regressions.
    # TODO: file upstream Fess issue to refresh the CSP directive set.
    "Unrecognized Content-Security-Policy directive",
]


def _is_noise(message: str) -> bool:
    return any(p in message for p in _NOISE_PATTERNS)


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def run(context: FessContext) -> None:
    logger.info(f"Starting search/console_errors (lang={context.lang})")

    errors: List[str] = []

    page = context.get_wrapped_page() or context.get_admin_page()
    raw_page = page._page  # PageWrapper exposes the wrapped Playwright Page

    raw_page.on(
        "console",
        lambda msg: errors.append(f"console.{msg.type}: {msg.text}")
        if msg.type == "error" else None,
    )
    raw_page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))

    def visit(url: str, ready) -> None:
        raw_page.goto(url)
        if ready:
            raw_page.wait_for_selector(ready)
        try:
            raw_page.wait_for_load_state("networkidle", timeout=10000)
        except Exception as e:
            logger.warning(f"networkidle wait timed out on {url}: {e}")

    theme = serves_theme(context)
    pages = PAGES_TO_VISIT if theme else JSP_PAGES_TO_VISIT
    cache_url = None
    for path, ready in pages.items():
        visit(context.url(path), ready)
        if path.startswith("/search/?"):
            cache_url = raw_page.eval_on_selector(
                CACHE_LINK if theme else JSP_CACHE_LINK, "a => a.href")
    visit(cache_url, "#cache-view:not([hidden])" if theme else None)

    significant = [e for e in errors if not _is_noise(e)]
    assert_true(
        len(significant) == 0,
        f"JS errors detected: {[e[:120] for e in significant[:5]]}")

    logger.info("search/console_errors completed")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as p:
        ctx = setup(p)
        try:
            run(ctx)
        finally:
            destroy(ctx)
