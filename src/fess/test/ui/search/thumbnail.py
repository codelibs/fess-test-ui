"""A page with an og:image gets a thumbnail in the results once the setting is on.

sampledata's thumbnail/with_og.html names thumbnail/thumb.png. The crawl queues
the image, the Thumbnail Generator job (every minute) makes the thumbnail, and
the results show it while 'Thumbnail View' is enabled under /admin/general/.
The setting is off by default, so the module turns it on and puts it back.

Requires search/seed to have indexed the sample site.
"""
import logging
import time

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_true
from fess.test.i18n import t
from fess.test.i18n.keys import Labels
from fess.test.ui import FessContext
from fess.test.ui.admin.general._saved import assert_saved
from fess.test.ui.cleanup import Cleanup
from fess.test.ui.version import serves_theme

logger = logging.getLogger(__name__)

GENERAL_PATH = "/admin/general/"
FIELD = 'input[name="thumbnail"]'
# one Thumbnail Generator period, plus slack
TIMEOUT = 180
POLL_INTERVAL = 5


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def _set_thumbnail(context: FessContext, page, enabled: bool) -> None:
    page.goto(context.url(GENERAL_PATH))
    page.wait_for_load_state("domcontentloaded")
    if enabled:
        page.check(FIELD)
    else:
        page.uncheck(FIELD)
    page.click(f'button:has-text("{t(Labels.CRUD_BUTTON_UPDATE)}")')
    page.wait_for_load_state("domcontentloaded")
    assert_saved(page)


def run(context: FessContext) -> None:
    logger.info("Starting search/thumbnail")
    results = "#results" if serves_theme(context) else "#result"
    links = f"{results} h3.title a.link"
    # the JSP shows a placeholder until the thumbnail has loaded
    thumbnails = f'{results} img.thumbnail[src*="thumbnail/"]'
    page = context.get_wrapped_page() or context.get_admin_page()

    page.goto(context.url(GENERAL_PATH))
    page.wait_for_load_state("domcontentloaded")
    original = page.is_checked(FIELD)
    try:
        _set_thumbnail(context, page, True)
        with context.guest_page() as guest:
            deadline = time.monotonic() + TIMEOUT
            while True:
                guest.goto(context.url(f"/search/?browser_lang={context.lang}&q=thumbnail"))
                guest.wait_for_selector(links)
                guest.wait_for_load_state("networkidle")
                # a thumbnail that is not generated yet answers 404: no picture
                widths = guest.eval_on_selector_all(
                    thumbnails, "imgs => imgs.map(i => i.naturalWidth)")
                if any(widths) or time.monotonic() > deadline:
                    break
                time.sleep(POLL_INTERVAL)
            assert_true(any(widths),
                        f"no thumbnail was shown within {TIMEOUT}s: widths={widths}")
    finally:
        cleanup = Cleanup()
        with cleanup.guard(f"thumbnail setting not restored to {original}"):
            _set_thumbnail(context, page, original)
        cleanup.escalate()

    logger.info("search/thumbnail completed")


def destroy(context: FessContext) -> None:
    context.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as p:
        ctx = setup(p)
        try:
            run(ctx)
        finally:
            destroy(ctx)
