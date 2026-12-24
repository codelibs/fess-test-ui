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
    logger.info("Starting stemmeroverride dictionary update test")

    page: "Page" = context.get_admin_page()
    label_name: str = context.create_label_name()
    logger.debug(f"Using test label: {label_name}")

    # Click text=システム
    logger.info("Step 1: Navigate to System menu")
    page.click(f"text={t(Labels.MENU_SYSTEM)}")

    # Click text=辞書
    logger.info("Step 2: Navigate to Dictionary page")
    page.click(f"text={t(Labels.MENU_DICT)}")
    assert_equal(page.url, context.url("/admin/dict/"))

    # Click text=en/stemmer_override.txt
    logger.info("Step 3: Open stemmeroverride dictionary")
    page.click("text=en/stemmer_override.txt")
    assert_equal(page.url, context.url("/admin/dict/stemmeroverride/?dictId=ZW4vc3RlbW1lcl9vdmVycmlkZS50eHQ="))

    # Click text=running
    logger.info("Step 4: Open entry details")
    page.click(f"text={label_name}")
    assert_equal(page.url, context.url("/admin/dict/stemmeroverride/details/ZW4vc3RlbW1lcl9vdmVycmlkZS50eHQ%3D/4/1"))

    # Click text=編集
    logger.info("Step 5: Click edit button")
    page.click(f"text={t(Labels.CRUD_BUTTON_EDIT)}")
    assert_equal(page.url, context.url("/admin/dict/stemmeroverride/"))

    # Click text=戻る
    logger.info("Step 6: Test cancel button")
    page.click(f"text={t(Labels.CRUD_BUTTON_BACK)}")
    assert_equal(page.url, context.url("/admin/dict/stemmeroverride/"))

    # Click text=編集
    logger.info("Step 7: Click edit button again")
    page.click(f"text={t(Labels.CRUD_BUTTON_EDIT)}")
    assert_equal(page.url, context.url("/admin/dict/stemmeroverride/"))

    # Fill input[name="output"]
    logger.info("Step 8: Update form field")
    page.fill("input[name=\"output\"]", "read")

    # Click text=更新
    logger.info("Step 9: Submit form to update entry")
    page.click(f'button:has-text("{t(Labels.CRUD_BUTTON_UPDATE)}")')
    assert_equal(page.url, context.url("/admin/dict/stemmeroverride/list/1?dictId=ZW4vc3RlbW1lcl9vdmVycmlkZS50eHQ="))

    logger.info("Reopening the entry to check what was saved")
    page.click(f"text={label_name}")
    assert_persisted(page, {"output": "read"})

    logger.info("Stemmeroverride dictionary update test completed successfully")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        context: FessContext = setup(playwright)
        run(context)
        destroy(context)
