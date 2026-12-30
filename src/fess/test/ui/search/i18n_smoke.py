"""i18n completeness smoke test.

The search pages are the theme SPA, which shows the raw key of a string its
bundle lacks, so each view is rendered and compared with the bundle's keys, in
the visible text and in the attributes the theme translates. The admin top page
is checked for '???labels.x???' and raw '${...}' markers, and for one label
looked up via t().

Requires search/seed to have indexed the sample site.

Detects bug categories:
  1. i18n missing / fallback to English / untranslated key markers
"""
import logging
import re

from playwright.sync_api import Playwright, sync_playwright

from fess.test import assert_equal, assert_true
from fess.test.i18n import t
from fess.test.i18n.keys import Labels
from fess.test.ui import FessContext
from fess.test.ui.search._theme import BUNDLE_PATH, theme_locale
from fess.test.ui.version import bundled_theme, serves_theme

logger = logging.getLogger(__name__)


# LastaFlute renders missing labels as "???labels.x???".
_MISSING_KEY_PATTERN = re.compile(r'\?{2,}labels\.[A-Za-z0-9_.]+\?{2,}')
# Raw JSP/EL expression leaks
_JSP_RESIDUE_PATTERN = re.compile(r'\$\{[^}]+\}')


# theme view -> what shows that it has been rendered
THEME_PAGES = {
    "/?": "#home-view:not([hidden])",
    "/search/?q=page&": "#results h3.title a.link",
    "/search/advance/?": "#advance-view:not([hidden])",
    "/help/?": "#help-view .help-section",
    "/profile/?": "#profile-view:not([hidden])",
}

_RAW_KEYS_JS = """
keys => {
  const known = new Set(keys);
  const found = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent.trim();
    if (known.has(text) && node.parentElement.getClientRects().length) found.add(text);
  }
  for (const name of ['placeholder', 'aria-label', 'title', 'alt'])
    for (const el of document.querySelectorAll(`[${name}]`))
      if (known.has(el.getAttribute(name))) found.add(el.getAttribute(name));
  // a key that no bundle has at all is not in `keys`, but is rendered as itself
  for (const el of document.querySelectorAll('[data-i18n]'))
    if (el.textContent === el.dataset.i18n) found.add(el.dataset.i18n);
  for (const [name, data] of [['placeholder', 'i18nPlaceholder'],
                              ['aria-label', 'i18nAriaLabel'], ['alt', 'i18nAlt']])
    for (const el of document.querySelectorAll(`[data-i18n-${name}]`))
      if (el.getAttribute(name) === el.dataset[data]) found.add(el.dataset[data]);
  return [...found];
}
"""


def setup(playwright: Playwright) -> FessContext:
    context: FessContext = FessContext(playwright)
    context.login()
    return context


def destroy(context: FessContext) -> None:
    context.close()


def _check_no_untranslated_keys(body_text: str, where: str) -> None:
    matches = _MISSING_KEY_PATTERN.findall(body_text)
    assert_true(
        len(matches) == 0,
        f"Untranslated label keys found on {where}: {matches[:5]}")


def _check_no_jsp_residue(body_text: str, where: str) -> None:
    matches = _JSP_RESIDUE_PATTERN.findall(body_text)
    el_like = [m for m in matches if m.startswith('${') and m.endswith('}')]
    assert_true(
        len(el_like) == 0,
        f"Raw EL expressions leaked on {where}: {el_like[:5]}")


def run(context: FessContext) -> None:
    logger.info(f"Starting search/i18n_smoke (lang={context.lang})")
    page = context.get_wrapped_page() or context.get_admin_page()

    # 1. Theme views
    if not serves_theme(context):
        for path in ("/", "/search/?q=page", "/help/"):
            page.goto(context.url(path))
            page.wait_for_load_state("domcontentloaded")
            body = page.inner_text("body")
            _check_no_untranslated_keys(body, path)
            _check_no_jsp_residue(body, path)
    else:
        theme = bundled_theme(context)
        keys = sorted(set(context.api_get(BUNDLE_PATH.format(theme=theme, locale="en")))
                      | set(context.api_get(BUNDLE_PATH.format(theme=theme, locale=theme_locale()))))
        for path, ready in THEME_PAGES.items():
            page.goto(context.url(f"{path}browser_lang={context.lang}"))
            page.wait_for_selector(ready)
            page.wait_for_load_state("networkidle")
            # an unnoticed fallback to English would show no raw key at all
            assert_equal(page.evaluate("() => document.documentElement.lang"),
                         theme_locale(), f"{path} is rendered in another language")
            raw = page.evaluate(_RAW_KEYS_JS, keys)
            assert_equal(raw, [], f"untranslated theme keys shown on {path}: {raw[:5]}")

    # 2. Admin top
    page.goto(context.url("/admin/"))
    page.wait_for_load_state("domcontentloaded")
    body = page.inner_text("body")
    _check_no_untranslated_keys(body, "/admin/")
    _check_no_jsp_residue(body, "/admin/")

    # 3. Verify a known label is rendered (smoke check that locale loaded at all)
    expected_dashboard = t(Labels.MENU_DASHBOARD_CONFIG)
    assert_true(
        expected_dashboard in body,
        f"Expected dashboard menu label {expected_dashboard!r} not found on /admin/")

    logger.info("search/i18n_smoke completed")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with sync_playwright() as p:
        ctx = setup(p)
        try:
            run(ctx)
        finally:
            destroy(ctx)
