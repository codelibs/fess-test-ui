"""Open /help/ and assert every section of the theme's help content is shown.

The theme renders help/<locale>.json into its help view after loading, so the
sections it should show are read from that file.
"""
import logging

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_equal, assert_true
from fess.test.ui import FessContext
from fess.test.ui.search._theme import theme_locale
from fess.test.ui.version import bundled_theme, serves_theme

logger = logging.getLogger(__name__)

HELP_PATH = "/themes/{theme}/help/{locale}.json"
SECTIONS = "#help-view .help-section"


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def _check_jsp(context: FessContext, page) -> None:
    """Fess 15.8 and earlier render help.jsp, with the help text included."""
    page.goto(context.url(f"/help/?browser_lang={context.lang}"))
    assert_true("/help/" in page.url, f"expected /help/, got {page.url}")
    assert_true(page.locator("main.container h2").count() > 0,
                "no help section heading on /help/")
    assert_true(page.locator("main.container dt").count() > 0,
                "no help entry on /help/")


def run(context: FessContext) -> None:
    logger.info("Starting search/help")
    if not serves_theme(context):
        _check_jsp(context, page=context.get_wrapped_page() or context.get_admin_page())
        return
    page = context.get_wrapped_page() or context.get_admin_page()
    expected = context.api_get(HELP_PATH.format(theme=bundled_theme(context),
                                               locale=theme_locale()))["sections"]

    page.goto(context.url(f"/help/?browser_lang={context.lang}"))
    page.wait_for_selector(SECTIONS)

    ids = page.eval_on_selector_all(SECTIONS, "els => els.map(e => e.id)")
    assert_equal(ids, [f"help-{s['id']}" for s in expected],
                 f"help sections shown: {ids}")
    titles = page.locator(f"{SECTIONS} > h2").all_text_contents()
    assert_equal(titles, [s["title"] for s in expected],
                 f"help section titles shown: {titles}")

    logger.info("search/help completed")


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
