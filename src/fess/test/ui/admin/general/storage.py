"""The storage page works against an S3-compatible server.

/admin/storage/ renders its controls, and, with the storage of compose.yaml
configured on /admin/general/:

1. a directory is created and a file uploaded into it;
2. the root lists the directory, which lists the file;
3. the downloaded bytes are the uploaded ones;
4. tags saved on the file are read back;
5. the file is deleted, and the directory goes with it.

The file is deleted and the storage settings restored even when a step fails.
"""
import logging
from pathlib import Path

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_contains, assert_equal
from fess.test.ui import FessContext, storage_ui
from fess.test.ui.admin._screen import assert_admin_screen
from fess.test.ui.cleanup import Cleanup

logger = logging.getLogger(__name__)

PAGE_URL = "/admin/storage/"
SELECTORS = (
    'input[name="uploadFile"]',
    'button[name="createDir"]',
)


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def _edit_tags(page, name: str) -> None:
    storage_ui.row(page, name).locator('a[name="editTags"]').click()
    page.wait_for_load_state("domcontentloaded")


def run(context: FessContext) -> None:
    logger.info("Starting storage")
    assert_admin_screen(context, context.get_admin_page(), PAGE_URL, *SELECTORS)

    page = context.get_admin_page()
    suffix = context.generate_str(8).lower()
    dir_name, file_name = f"e2edir{suffix}", f"e2efile{suffix}.bin"
    # Every byte value, so a download that is decoded as text cannot match.
    content = bytes(range(256)) * 64
    uploaded = False

    with storage_ui.configured_storage(page, context):
        try:
            logger.info("Step 1: create a directory and upload into it")
            storage_ui.create_dir(page, context, dir_name)
            storage_ui.upload(page, file_name, content)
            uploaded = True

            logger.info("Step 2: list from the root")
            storage_ui.open_dir(page, context, dir_name)
            assert_equal(storage_ui.row(page, file_name).count(), 1, "the file in its directory")

            logger.info("Step 3: download")
            with page.expect_download() as download_info:
                storage_ui.row(page, file_name).locator('a[name="download"]').click()
            download = download_info.value
            assert_equal(download.suggested_filename, file_name, "the downloaded file's name")
            assert_equal(Path(download.path()).read_bytes(), content, "the downloaded bytes")

            logger.info("Step 4: tags")
            _edit_tags(page, file_name)
            page.fill('input[name="tags.name1"]', "e2ekey")
            page.fill('input[name="tags.value1"]', suffix)
            page.click('button[name="updateTags"]')
            page.wait_for_load_state("domcontentloaded")
            assert_contains(page.inner_text("div.alert-success"), file_name, "the tag update is confirmed")
            _edit_tags(page, file_name)
            assert_equal(page.input_value('input[name="tags.name1"]'), "e2ekey", "the saved tag name")
            assert_equal(page.input_value('input[name="tags.value1"]'), suffix, "the saved tag value")

            logger.info("Step 5: delete")
            storage_ui.delete(page, context, dir_name, file_name)
            uploaded = False
            storage_ui.open_root(page, context)
            assert_equal(storage_ui.row(page, dir_name).count(), 0, "the emptied directory")
        finally:
            cleanup = Cleanup()
            if uploaded:
                with cleanup.guard(f"storage object {dir_name}/{file_name}"):
                    storage_ui.delete(page, context, dir_name, file_name)
            cleanup.escalate()

    logger.info("storage completed")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as playwright:
        context = setup(playwright)
        try:
            run(context)
        finally:
            destroy(context)
