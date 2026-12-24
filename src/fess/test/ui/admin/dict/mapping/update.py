import logging
import re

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
    logger.info("Starting mapping dictionary update test")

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

    # Click :nth-match(:text("mapping.txt"), 3)
    logger.info("Step 3: Open mapping dictionary")
    page.click(":nth-match(:text(\"mapping.txt\"), 3)")
    assert_equal(page.url, context.url("/admin/dict/mapping/?dictId=bWFwcGluZy50eHQ="))

    # Go to last page
    logger.info("Step 4: Navigate to last page")
    page_info: str = page.inner_text("div.col-sm-2")
    last_page = int(re.search(r'(\d+)/(\d+)', page_info).group(2)) if re.search(r'(\d+)/(\d+)', page_info) else None

    # Go to http://localhost:8080/admin/dict/mapping/list/49?dictId=bWFwcGluZy50eHQ=
    page.goto(page.url.replace("/admin/dict/mapping/?dictId=", f"/admin/dict/mapping/list/{last_page}?dictId="))
    assert_equal(page.url, context.url(f"/admin/dict/mapping/list/{last_page}?dictId=bWFwcGluZy50eHQ="))

    page.wait_for_load_state("domcontentloaded")

    # Click text=[一]
    logger.info("Step 5: Open entry details")
    # The list cell renders `data.inputs` (a List) via List.toString(), so a
    # single input shows as `[label_name]` with literal brackets.
    page.click(f"text=[{label_name}]")
    assert_startswith(
        page.url, context.url("/admin/dict/mapping/details/bWFwcGluZy50eHQ%3D/4/"))

    # Click text=編集
    logger.info("Step 6: Click edit button")
    page.click(f"text={t(Labels.CRUD_BUTTON_EDIT)}")
    assert_equal(page.url, context.url("/admin/dict/mapping/"))

    # Click text=戻る
    logger.info("Step 7: Test cancel button")
    page.click(f"text={t(Labels.CRUD_BUTTON_BACK)}")
    assert_equal(page.url, context.url("/admin/dict/mapping/"))

    # Click text=編集
    logger.info("Step 8: Click edit button again")
    page.click(f"text={t(Labels.CRUD_BUTTON_EDIT)}")
    assert_equal(page.url, context.url("/admin/dict/mapping/"))

    # Fill input[name="output"]
    logger.info("Step 9: Update form field")
    page.fill("input[name=\"output\"]", "壱")

    # Click text=更新
    logger.info("Step 10: Submit form to update entry")
    page.click(f'button:has-text("{t(Labels.CRUD_BUTTON_UPDATE)}")')
    assert_equal(page.url, context.url("/admin/dict/mapping/list/1?dictId=bWFwcGluZy50eHQ="))

    logger.info("Reopening the entry to check what was saved")
    page.goto(context.url(f"/admin/dict/mapping/list/{last_page}?dictId=bWFwcGluZy50eHQ="))
    page.click(f"text=[{label_name}]")
    assert_persisted(page, {"output": "壱"})

    logger.info("Mapping dictionary update test completed successfully")
            

if __name__ == "__main__":
    with sync_playwright() as playwright:
        context: FessContext = setup(playwright)
        run(context)
        destroy(context)
