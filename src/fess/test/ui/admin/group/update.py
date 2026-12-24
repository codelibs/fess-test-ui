import logging

from fess.test import assert_equal, assert_startswith
from fess.test.i18n import t
from fess.test.i18n.keys import Labels
from fess.test.ui import FessContext
from playwright.sync_api import Playwright, sync_playwright

logger = logging.getLogger(__name__)


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def run(context: FessContext) -> None:
    logger.info("Starting group update test")

    page: "Page" = context.get_admin_page()
    label_name: str = context.create_label_name()
    logger.debug(f"Using test group: {label_name}")

    # Step 1: Navigate to group page
    logger.info("Step 1: Navigating to group page")
    page.click(f"text={t(Labels.MENU_USER)}")
    page.click(f"text={t(Labels.MENU_GROUP)}")
    assert_equal(page.url, context.url("/admin/group/"))

    # Step 2: Open group details
    logger.info("Step 2: Opening group details")
    page.click(f"text={label_name}")
    assert_startswith(
        page.url, context.url("/admin/group/details/4/"))

    # Step 3: Test edit and cancel
    logger.info("Step 3: Testing edit and cancel")
    page.click(f"text={t(Labels.CRUD_BUTTON_EDIT)}")
    assert_equal(page.url, context.url("/admin/group/"))
    page.click(f"text={t(Labels.CRUD_BUTTON_BACK)}")
    assert_equal(page.url, context.url("/admin/group/"))

    # Step 4: Open edit form
    logger.info("Step 4: Opening edit form")
    page.click(f"text={t(Labels.CRUD_BUTTON_EDIT)}")
    assert_equal(page.url, context.url("/admin/group/"))

    # Step 5: Update group attributes
    logger.info("Step 5: Updating group attributes")
    page.fill("input[name=\"attributes.gidNumber\"]", "300")

    # Step 6: Submit update
    logger.info("Step 6: Submitting update")
    page.click(f'button:has-text("{t(Labels.CRUD_BUTTON_UPDATE)}")')
    assert_equal(page.url, context.url("/admin/group/"))

    logger.info("Reopening the record to check what was saved")
    page.click(f"text={label_name}")
    # Read on the details page, not with assert_persisted: Fess never fills
    # gidNumber on the group edit form (admin_group_edit.jsp has a bare <input>
    # for it), so the form is blank whatever is stored.
    assert_equal(page.input_value("input[name=\"attributes.gidNumber\"]"), "300",
                 "the saved gidNumber is not what the details page shows")

    logger.info("Group update test completed successfully")

if __name__ == "__main__":
    with sync_playwright() as playwright:
        context: FessContext = setup(playwright)
        run(context)
        destroy(context)
