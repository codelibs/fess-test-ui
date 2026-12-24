import logging

from fess.test import assert_equal, assert_startswith
from fess.test.i18n import t
from fess.test.i18n.keys import Labels
from fess.test.ui import FessContext
from fess.test.ui.admin._persisted import assert_persisted
from playwright.sync_api import Playwright, sync_playwright

logger = logging.getLogger(__name__)


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def run(context: FessContext) -> None:
    logger.info("Starting webauth update test")
    page = context.get_admin_page()
    name: str = context.create_label_name()
    hostname = f"host-{name[:8]}"

    logger.info("Step 1: Navigate and open row")
    page.goto(context.url("/admin/webauth/"))
    page.wait_for_load_state("domcontentloaded")
    assert_equal(page.url, context.url("/admin/webauth/"))
    page.locator(f"tr:has-text('{hostname}')").first.click()
    page.wait_for_load_state("domcontentloaded")
    assert_startswith(page.url, context.url("/admin/webauth/details/"),
                      f"expected details URL, got {page.url}")

    logger.info("Step 2: Enter edit mode")
    page.click(f"text={t(Labels.CRUD_BUTTON_EDIT)}")
    page.wait_for_load_state("domcontentloaded")

    logger.info("Step 3: Modify authRealm")
    page.fill("input[name=\"authRealm\"]", f"updated-{name[:10]}")

    logger.info("Step 4: Submit update")
    page.click(f'button:has-text("{t(Labels.CRUD_BUTTON_UPDATE)}")')
    page.wait_for_load_state("domcontentloaded")
    assert_equal(page.url, context.url("/admin/webauth/"))

    logger.info("Reopening the record to check what was saved")
    page.locator(f"tr:has-text('{hostname}')").first.click()
    assert_persisted(page, {"authRealm": f"updated-{name[:10]}"})

    logger.info("webauth update test completed")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        context = setup(playwright)
        try:
            run(context)
        finally:
            destroy(context)
