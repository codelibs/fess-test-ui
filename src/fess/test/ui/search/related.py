"""Related queries and related content configured for a term show up when a
visitor searches for it.

Both are registered in the admin console, so the module creates its own entries
and removes them again. Without an entry the theme keeps both blocks hidden,
which is why searching alone would check nothing.
"""
import logging

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_contains, assert_equal
from fess.test.i18n import t
from fess.test.i18n.keys import Labels
from fess.test.ui import FessContext
from fess.test.ui.cleanup import Cleanup
from fess.test.ui.integration import _crawl
from fess.test.ui.version import serves_theme

logger = logging.getLogger(__name__)

TERM = "intro"


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def _create(page, context: FessContext, list_path: str, field: str, value: str) -> None:
    page.goto(context.url(list_path))
    page.wait_for_load_state("domcontentloaded")
    page.click(f"text={t(Labels.CRUD_LINK_CREATE)}")
    page.wait_for_load_state("domcontentloaded")
    page.fill('input[name="term"]', TERM)
    page.fill(f'textarea[name="{field}"]', value)
    page.click(f'button:has-text("{t(Labels.CRUD_BUTTON_CREATE)}")')
    page.wait_for_load_state("domcontentloaded")
    assert_contains(page.inner_text("table"), TERM,
                    f"the entry for {TERM!r} is not listed at {list_path}")


def run(context: FessContext) -> None:
    logger.info("Starting search/related")
    page = context.get_wrapped_page() or context.get_admin_page()

    related_query = f"q{context.generate_str(10).lower()}"
    related_content = f"c{context.generate_str(10).lower()}"
    entries = [("/admin/relatedquery/", "queries", related_query),
               ("/admin/relatedcontent/", "content", f"<b>{related_content}</b>")]
    created = []
    try:
        for list_path, field, value in entries:
            created.append(list_path)
            _create(page, context, list_path, field, value)

        with context.guest_page() as guest:
            guest.goto(context.url(f"/search/?browser_lang={context.lang}&q={TERM}"))
            if serves_theme(context):
                queries, content = "#related-queries a", "#related-content b"
            else:
                label = t(Labels.SEARCH_RELATED_QUERIES)
                queries, content = f'main p:has-text("{label}") a', "main .row .col > b"
            guest.wait_for_selector(queries)
            assert_equal(guest.locator(queries).all_inner_texts(), [related_query],
                         f"related queries shown for {TERM!r}")
            guest.wait_for_selector(content)
            assert_equal(guest.inner_text(content), related_content,
                         f"related content shown for {TERM!r}")
    finally:
        cleanup = Cleanup()
        for list_path in created:
            with cleanup.guard(f"the {TERM!r} entry at {list_path}"):
                _crawl.delete_via_details(page, context, list_path, TERM,
                                          t(Labels.CRUD_BUTTON_DELETE))
        cleanup.escalate()

    logger.info("search/related completed")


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
