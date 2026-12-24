"""Verify /admin/searchlog/ renders its own controls."""
import logging

from playwright.sync_api import Playwright, sync_playwright

from fess.test.ui import FessContext
from fess.test.ui.admin._screen import assert_admin_screen
from fess.test.ui.version import fess_version

logger = logging.getLogger(__name__)

PAGE_URL = "/admin/searchlog/"
# 15.9 made this address the analytics overview; before it, the log list
SELECTORS = (
    '#searchlog-accesstype',
    'a[href^="/admin/searchlog/report/overview/"]',
)
LOG_LIST_SELECTORS = (
    'section.content button[name="search"]',
    'section.content button[name="reset"]',
)


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def run(context: FessContext) -> None:
    logger.info("Starting searchlog")
    selectors = SELECTORS if fess_version(context) >= (15, 9) else LOG_LIST_SELECTORS
    assert_admin_screen(context, context.get_admin_page(), PAGE_URL, *selectors)
    logger.info("searchlog completed")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as playwright:
        context = setup(playwright)
        try:
            run(context)
        finally:
            destroy(context)
