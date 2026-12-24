"""Shared check that an admin screen rendered its own controls.

The sidebar is on every admin page and already holds a form and every menu
label, so neither of those tells one screen from another, or from an error
page. Only elements the screen alone has do.
"""
from fess.test import assert_equal
from fess.test.ui import FessContext


def assert_admin_screen(context: FessContext, page, path: str, *selectors: str) -> None:
    """Open `path` and assert that every one of `selectors` is on it."""
    response = page.goto(context.url(path))
    page.wait_for_load_state("domcontentloaded")
    assert_equal(response.status, 200, f"{path} answered HTTP {response.status}")
    assert_equal(page.url, context.url(path), f"{path} landed on {page.url}")
    missing = [s for s in selectors if page.locator(s).count() == 0]
    assert_equal(missing, [], f"{path} is missing its own controls: {missing}")
