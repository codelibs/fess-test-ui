import logging
from urllib.parse import urlparse

from fess.test import assert_equal, assert_startswith
from fess.test.i18n import t
from fess.test.i18n.keys import Labels
from fess.test.ui import FessContext
from playwright.sync_api import Playwright, sync_playwright

logger = logging.getLogger(__name__)

OLD_PASSWORD = "taro1234"  # what user/add.py set
NEW_PASSWORD = "jiro5678"


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def _login_landing(context: FessContext, username: str, password: str) -> str:
    """Path a visitor lands on after submitting the login form."""
    with context.guest_page() as page:
        page.goto(context.url(f"/login/?browser_lang={context.lang}"))
        page.fill(f'[placeholder="{t(Labels.LOGIN_PLACEHOLDER_USERNAME)}"]', username)
        page.fill(f'[placeholder="{t(Labels.LOGIN_PLACEHOLDER_PASSWORD)}"]', password)
        with page.expect_navigation():
            page.click(f'button:has-text("{t(Labels.LOGIN)}")')
        return urlparse(page.url).path


def run(context: FessContext) -> None:
    logger.info("Starting user update test")

    page: "Page" = context.get_admin_page()
    label_name: str = context.create_label_name()
    logger.debug(f"Using test user: {label_name}")

    # Step 1: Navigate to user page
    logger.info("Step 1: Navigating to user page")
    page.click(f"text={t(Labels.MENU_USER)}")
    page.click('a[href*="/admin/user/"]')
    assert_equal(page.url, context.url("/admin/user/"))

    # Step 2: Open user details
    logger.info("Step 2: Opening user details")
    page.click(f"text={label_name}")
    assert_startswith(
        page.url, context.url("/admin/user/details/4/"))

    # Step 3: Test edit and cancel
    logger.info("Step 3: Testing edit and cancel")
    page.click(f"text={t(Labels.CRUD_BUTTON_EDIT)}")
    assert_equal(page.url, context.url("/admin/user/"))
    page.click(f"text={t(Labels.CRUD_BUTTON_BACK)}")
    assert_equal(page.url, context.url("/admin/user/"))

    # Step 4: Open edit form
    logger.info("Step 4: Opening edit form")
    page.click(f"text={t(Labels.CRUD_BUTTON_EDIT)}")
    assert_equal(page.url, context.url("/admin/user/"))

    # Step 5: Update password
    logger.info("Step 5: Updating password")
    page.fill("input[name=\"password\"]", NEW_PASSWORD)
    page.fill("input[name=\"confirmPassword\"]", NEW_PASSWORD)

    # Step 6: Submit update
    logger.info("Step 6: Submitting update")
    page.click(f"text={t(Labels.CRUD_BUTTON_UPDATE)}")
    assert_equal(page.url, context.url("/admin/user/"))

    # A password is never shown again, so only signing in tells what was saved.
    logger.info("Step 7: Signing in with the new and the old password")
    path = _login_landing(context, label_name, NEW_PASSWORD)
    assert_startswith(path, "/admin/", f"the new password of {label_name} was refused: {path}")
    path = _login_landing(context, label_name, OLD_PASSWORD)
    assert_startswith(path, "/login/", f"the old password of {label_name} still signs in: {path}")

    logger.info("User update test completed successfully")

if __name__ == "__main__":
    with sync_playwright() as playwright:
        context: FessContext = setup(playwright)
        run(context)
        destroy(context)
