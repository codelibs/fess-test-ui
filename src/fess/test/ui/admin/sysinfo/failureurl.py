"""Verify /admin/failureurl/ renders its own controls."""
import logging

from playwright.sync_api import Playwright, sync_playwright

from fess.test.ui import FessContext
from fess.test.ui.admin._screen import assert_admin_screen
from fess.test.ui.version import fess_version

logger = logging.getLogger(__name__)

PAGE_URL = "/admin/failureurl/"
SELECTORS = (
    'input[name="errorCountMin"]',
    'section.content button[name="search"]',
)
# added to the screen in Fess 15.10
NEWER_SELECTORS = (
    'button[name="download"]',
)


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def run(context: FessContext) -> None:
    logger.info("Starting failureurl")
    selectors = SELECTORS
    if fess_version(context) >= (15, 10):
        selectors += NEWER_SELECTORS
    assert_admin_screen(context, context.get_admin_page(), PAGE_URL, *selectors)
    logger.info("failureurl completed")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as playwright:
        context = setup(playwright)
        try:
            run(context)
        finally:
            destroy(context)
