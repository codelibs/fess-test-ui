import logging

from fess.test import assert_contains, assert_equal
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
    logger.info("Starting scheduler update test")
    page = context.get_admin_page()
    name: str = context.create_label_name()
    job_name = f"e2e-job-{name[:10]}"

    logger.info("Step 1: Open row")
    page.goto(context.url("/admin/scheduler/"))
    page.wait_for_load_state("domcontentloaded")
    page.locator(f"tr:has-text('{job_name}')").first.click()
    page.wait_for_load_state("domcontentloaded")
    assert_contains(page.url, "/admin/scheduler/details/",
                    f"expected details URL, got {page.url}")

    logger.info("Step 2: Enter edit mode")
    page.click(f"text={t(Labels.CRUD_BUTTON_EDIT)}")
    page.wait_for_load_state("domcontentloaded")

    logger.info("Step 3: Modify sortOrder")
    page.fill("input[name=\"sortOrder\"]", "998")

    logger.info("Step 4: Submit")
    page.click(f"button:has-text(\"{t(Labels.CRUD_BUTTON_UPDATE)}\")")
    page.wait_for_load_state("domcontentloaded")
    assert_equal(page.url, context.url("/admin/scheduler/"),
                 f"expected list URL after update, got {page.url}")

    logger.info("Reopening the record to check what was saved")
    page.locator(f"tr:has-text('{job_name}')").first.click()
    assert_persisted(page, {"sortOrder": "998"})

    logger.info("scheduler update test completed")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        context = setup(playwright)
        try:
            run(context)
        finally:
            destroy(context)
