"""Layout overflow detector for long-translation languages.

For a fixed set of pages, checks that the page does not scroll sideways and
that no .nav-link or .btn is shown outside it. Soft-warns on text overflow
within their container (since some ellipsis is acceptable).

Requires search/seed to have indexed the sample site.

Detects bug categories:
  2. Layout broken from long translations
"""
import logging

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_true
from fess.test.ui import FessContext
from fess.test.ui.version import serves_theme

logger = logging.getLogger(__name__)


# page -> what shows that it has been rendered
PAGES_TO_CHECK = {
    "/search/": "#home-view:not([hidden])",
    "/search/?q=page": "#results h3.title a.link",
    "/admin/": ".main-sidebar",
    "/admin/dashboard/": ".main-sidebar",
    "/admin/scheduler/": ".main-sidebar",
}


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def run(context: FessContext) -> None:
    logger.info(f"Starting search/layout_overflow (lang={context.lang})")
    page = context.get_wrapped_page() or context.get_admin_page()

    pages = dict(PAGES_TO_CHECK)
    if not serves_theme(context):
        pages.update({"/search/": "#contentQuery",
                      "/search/?q=page": "#result h3.title a.link"})
    hard_failures = []
    for path, ready in pages.items():
        page.goto(context.url(path))
        page.wait_for_selector(ready)
        page.wait_for_load_state("networkidle")

        excess = page.evaluate(
            "() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        if excess > 1:
            hard_failures.append(f"{path}: the page scrolls sideways by {excess}px")

        soft_overflow = page.evaluate("""
            () => {
              const items = document.querySelectorAll('.nav-link, .btn');
              return [...items].filter(el => el.scrollWidth > el.clientWidth + 2)
                                .map(el => ({
                                  text: (el.innerText || '').slice(0, 50),
                                  tag: el.tagName,
                                  scroll: el.scrollWidth,
                                  client: el.clientWidth,
                                }));
            }
        """)
        if soft_overflow:
            logger.warning(
                f"[layout] Soft-overflow on {path} ({len(soft_overflow)} elements): "
                f"{soft_overflow[:3]}")

        offscreen = page.evaluate("""
            () => {
              const items = document.querySelectorAll('.nav-link, .btn');
              return [...items].filter(el => {
                const r = el.getBoundingClientRect();
                return r.width > 0 && (r.left < -100 || r.top < -100
                  || r.right > document.documentElement.clientWidth + 1);
              }).map(el => (el.innerText || '').slice(0, 50));
            }
        """)
        if offscreen:
            hard_failures.append(f"{path}: {len(offscreen)} elements off-screen ({offscreen[:3]})")

    assert_true(
        len(hard_failures) == 0,
        f"Off-screen elements detected: {hard_failures}")

    logger.info("search/layout_overflow completed")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as p:
        ctx = setup(p)
        try:
            run(ctx)
        finally:
            destroy(ctx)
