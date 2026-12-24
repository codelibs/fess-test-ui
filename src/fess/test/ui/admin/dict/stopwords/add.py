
import logging

from fess.test import assert_contains, assert_equal, assert_not_equal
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
    logger.info("Starting stopwords dictionary add test")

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

    # Click text=en/stopwords.txt
    logger.info("Step 3: Open stopwords dictionary")
    page.click("text=en/stopwords.txt")
    assert_equal(page.url, context.url("/admin/dict/stopwords/?dictId=ZW4vc3RvcHdvcmRzLnR4dA=="))

    # Click text=新規作成
    logger.info("Step 4: Click create new button")
    page.click(f"text={t(Labels.CRUD_LINK_CREATE)}")
    assert_equal(page.url, context.url("/admin/dict/stopwords/createnew/ZW4vc3RvcHdvcmRzLnR4dA%3D%3D/"))

    # Fill input[name="input"]
    logger.info("Step 5: Fill form field")
    page.fill("input[name=\"input\"]", label_name)

    # Click button:has-text("作成")
    logger.info("Step 6: Submit form to create new entry")
    page.click(f'button:has-text("{t(Labels.CRUD_BUTTON_CREATE)}")')
    assert_equal(page.url, context.url("/admin/dict/stopwords/list/1?dictId=ZW4vc3RvcHdvcmRzLnR4dA=="))

    logger.info("Step 7: Verify entry was created (redirected to list page 1)")
    page.wait_for_load_state("domcontentloaded")
    # the new entry is appended, past the entries the file ships with
    page.goto(context.url("/admin/dict/stopwords/list/2?dictId=ZW4vc3RvcHdvcmRzLnR4dA=="))
    assert_contains(page.inner_text("section.content"), label_name,
                    f"{label_name} is not listed after creating it")

    logger.info("Stopwords dictionary add test completed successfully")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        context: FessContext = setup(playwright)
        run(context)
        destroy(context)
