"""A file in an S3-compatible bucket is crawled by an s3:// file config and found.

The object is uploaded through the storage page, a file crawling configuration
points at its directory with the client.* parameters of the S3 crawler client,
and after a crawl an anonymous visitor finds it by a word only it holds.
Everything it creates is removed again, the indexed document included.
"""
import logging
import time

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_true
from fess.test.i18n import t
from fess.test.i18n.keys import Labels
from fess.test.ui import FessContext, storage_ui
from fess.test.ui.cleanup import Cleanup
from fess.test.ui.integration import _crawl

logger = logging.getLogger(__name__)

LIST_PATH = "/admin/fileconfig/"


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def _create_fileconfig(page, context: FessContext, name: str, path: str) -> None:
    page.goto(context.url(LIST_PATH))
    page.wait_for_load_state("domcontentloaded")
    page.click(f"text={t(Labels.CRUD_LINK_CREATE)}")
    page.fill('input[name="name"]', name)
    page.fill('textarea[name="paths"]', path)
    page.fill('textarea[name="configParameter"]', "\n".join([
        f"client.endpoint={storage_ui.ENDPOINT}",
        f"client.accessKey={storage_ui.ACCESS_KEY}",
        f"client.secretKey={storage_ui.SECRET_KEY}",
        "client.region=us-east-1",
    ]))
    page.fill('input[name="numOfThread"]', "1")
    page.fill('input[name="intervalTime"]', "100")
    page.fill('textarea[name="permissions"]', f"{{role}}guest\n{_crawl.ADMIN_PERMISSION}")
    page.click(f'button:has-text("{t(Labels.CRUD_BUTTON_CREATE)}")')
    page.wait_for_load_state("domcontentloaded")
    assert_true(name in page.inner_text("table"), f"fileconfig {name} not in list after create")


def run(context: FessContext) -> None:
    logger.info("start storage crawl workflow integration test")

    page = context.get_admin_page()
    suffix = context.generate_str(8).lower()
    dir_name, file_name = f"e2ecrawl{suffix}", f"e2epage{suffix}.html"
    config_name, marker = f"StorageCrawl_{suffix}", f"storagemarker{suffix}"
    content = (f"<html><head><title>{marker}</title></head>"
               f"<body><p>{marker}</p></body></html>").encode()
    created = set()

    def found() -> bool:
        with context.guest_page() as visitor:
            return any(url.endswith(file_name) for url in _crawl.search_urls(visitor, context, marker))

    with storage_ui.configured_storage(page, context):
        try:
            logger.info("Step 1: upload a page and create a file config for it")
            storage_ui.create_dir(page, context, dir_name)
            storage_ui.upload(page, file_name, content)
            created.add("object")
            _create_fileconfig(page, context, config_name, f"s3://{storage_ui.BUCKET}/{dir_name}/")
            created.add("config")

            logger.info("Step 2: crawl")
            _crawl.start_job(page, context, _crawl.DEFAULT_CRAWLER)
            created.add("crawl")

            logger.info("Step 3: the object is searchable")
            deadline = time.time() + _crawl.CRAWL_TIMEOUT
            while not found():
                assert_true(time.time() < deadline,
                            f"{file_name} was not searchable after {_crawl.CRAWL_TIMEOUT}s")
                time.sleep(_crawl.POLL_INTERVAL)
        finally:
            cleanup = Cleanup()
            if "crawl" in created:
                with cleanup.guard(f"indexed document {file_name}"):
                    _crawl.delete_indexed_pages(page, context, marker, 1)
            if "config" in created:
                with cleanup.guard(f"fileconfig '{config_name}'"):
                    _crawl.delete_via_details(page, context, LIST_PATH, config_name,
                                              t(Labels.CRUD_BUTTON_DELETE))
            if "object" in created:
                with cleanup.guard(f"storage object {dir_name}/{file_name}"):
                    storage_ui.delete(page, context, dir_name, file_name)
            cleanup.escalate()

    logger.info("storage crawl workflow integration test completed successfully")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as playwright:
        context = setup(playwright)
        try:
            run(context)
        finally:
            destroy(context)
