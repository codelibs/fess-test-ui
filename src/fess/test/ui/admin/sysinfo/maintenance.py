"""Verify /admin/maintenance/ renders its own controls."""
import logging

from playwright.sync_api import Playwright, sync_playwright

from fess.test.ui import FessContext
from fess.test.ui.admin._screen import assert_admin_screen

logger = logging.getLogger(__name__)

PAGE_URL = "/admin/maintenance/"
SELECTORS = (
    'button[name="reindexOnly"]',
    'button[name="reloadDocIndex"]',
    'button[name="clearCrawlerIndex"]',
    'button[name="reindexConfigIndices"]',
)


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def run(context: FessContext) -> None:
    logger.info("Starting maintenance")
    assert_admin_screen(context, context.get_admin_page(), PAGE_URL, *SELECTORS)
    logger.info("maintenance completed")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as playwright:
        context = setup(playwright)
        try:
            run(context)
        finally:
            destroy(context)
