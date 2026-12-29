"""Helpers for the tests that use the S3-compatible storage of compose.yaml."""
import logging
from contextlib import contextmanager

from fess.test import assert_contains, assert_equal, assert_true
from fess.test.ui import FessContext
from fess.test.ui.admin.general._saved import assert_saved
from fess.test.ui.cleanup import Cleanup

logger = logging.getLogger(__name__)

ENDPOINT = "http://storage01:9000"
# The fixture account of the storage01 service.
ACCESS_KEY = "e2eadmin"
SECRET_KEY = "e2e-fixture-only"
BUCKET = "fess-e2e"

GENERAL_PATH = "/admin/general/"
STORAGE_PATH = "/admin/storage/"
RESTORED_FIELDS = ("#storageEndpoint", "#storageBucket")


def _open(page, context: FessContext, path: str) -> None:
    page.goto(context.url(path))
    page.wait_for_load_state("domcontentloaded")


def _save_general(page) -> None:
    page.click('button[name="update"]')
    page.wait_for_load_state("domcontentloaded")
    assert_saved(page)


@contextmanager
def configured_storage(page, context: FessContext):
    """Point Fess at the test storage, and put endpoint and bucket back afterwards.

    The keys stay: the general page keeps the stored value when a key field is
    submitted blank, so it offers no way to remove one. Without an endpoint and
    a bucket they are not used.
    """
    _open(page, context, GENERAL_PATH)
    original = {field: page.input_value(field) for field in RESTORED_FIELDS}
    try:
        page.fill("#storageEndpoint", ENDPOINT)
        page.fill("#storageBucket", BUCKET)
        page.fill("#storageAccessKey", ACCESS_KEY)
        page.fill("#storageSecretKey", SECRET_KEY)
        _save_general(page)
        yield
    finally:
        cleanup = Cleanup()
        with cleanup.guard(f"storage settings not restored to {original}"):
            _open(page, context, GENERAL_PATH)
            for field, value in original.items():
                page.fill(field, value)
            _save_general(page)
        cleanup.escalate()


def open_root(page, context: FessContext) -> None:
    _open(page, context, STORAGE_PATH)
    # A storage that cannot be reached renders an empty list and an error.
    assert_equal(page.locator("ul.has-error").count(), 0,
                 "the storage page reports an error: "
                 + " ".join(page.locator("ul.has-error").all_inner_texts()))


def row(page, name: str):
    return page.locator("section.content table tbody tr", has_text=name)


def open_dir(page, context: FessContext, name: str) -> None:
    open_root(page, context)
    row(page, name).click()
    page.wait_for_url("**/admin/storage/list/**")


def create_dir(page, context: FessContext, name: str) -> None:
    """Move into a new directory. It exists once something is uploaded into it."""
    open_root(page, context)
    page.click('a[data-target="#createDir"]')
    page.fill('#createDir input[name="name"]', name)
    page.click('button[name="createDir"]')
    page.wait_for_url("**/admin/storage/list/**")
    assert_contains(page.inner_text("section.content h2.card-title"), name, "the new directory's breadcrumb")


def upload(page, name: str, content: bytes) -> None:
    """Upload into the directory on screen."""
    page.click('a[data-target="#uploadeFile"]')
    page.set_input_files('input[name="uploadFile"]',
                         files=[{"name": name, "mimeType": "text/html", "buffer": content}])
    page.click('button[name="upload"]')
    page.wait_for_load_state("domcontentloaded")
    assert_contains(page.inner_text("div.alert-success"), name, "the upload is confirmed")
    assert_equal(row(page, name).count(), 1, f"rows for the uploaded {name}")


def delete(page, context: FessContext, dir_name: str, name: str) -> None:
    open_dir(page, context, dir_name)
    item = row(page, name)
    item.locator('button[name="delete"][data-toggle="modal"]').click()
    item.locator('.modal button[type="submit"][name="delete"]').click()
    page.wait_for_load_state("domcontentloaded")
    assert_contains(page.inner_text("div.alert-success"), name, "the delete is confirmed")
    assert_true(row(page, name).count() == 0, f"{name} is still listed after deleting it")
