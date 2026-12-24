"""Open /search/ (front page) and assert the search form is shown.

Without a query the theme (15.9+) sends the visitor to its home view. Its hidden
views hold search inputs of their own, so visibility is what tells the form apart.
"""
import logging

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_true
from fess.test.ui import FessContext
from fess.test.ui.version import serves_theme

logger = logging.getLogger(__name__)


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def run(context: FessContext) -> None:
    logger.info("Starting search/top")
    page = context.get_wrapped_page() or context.get_admin_page()

    page.goto(context.url("/search/"))
    if serves_theme(context):
        page.wait_for_selector("#home-view:not([hidden])")
        box, button = "#contentQuery", "#home-search-submit"
    else:
        box, button = 'input[name="q"]', 'button[name="search"]'

    assert_true(page.is_visible(box),
                "the search box is not shown on /search/")
    assert_true(page.is_visible(button),
                "the search button is not shown on /search/")

    logger.info("search/top completed")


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
