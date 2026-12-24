import logging
import os
import random
import string
import time
from contextlib import contextmanager
from datetime import datetime
from typing import Callable, Any, Optional, TYPE_CHECKING
from urllib.parse import urlparse

import requests
from playwright.sync_api import Playwright

from fess.test.capture import HTMLCapture
from fess.test import i18n
from fess.test.i18n.keys import Labels

if TYPE_CHECKING:
    from playwright.sync_api import Page, Response, ElementHandle

logger = logging.getLogger(__name__)


def _normalize_text_selector(selector: str) -> str:
    """Convert `text=X` (substring match) to `text="X"` (exact match).

    Playwright's `text=Foo` does case-insensitive substring matching, so a
    selector like `text=Back` also matches `<p>Backup</p>`. Wrapping the
    body in double quotes forces exact match. This avoids prefix collisions
    in English (e.g. labels.crud_button_back="Back" vs labels.menu_backup=
    "Backup") that don't surface in Japanese because 戻る and バックアップ
    don't overlap.

    Selectors that are already quoted, regex (`text=/.../`), use a different
    engine (`button:has-text(...)`, CSS, attribute selectors), or chain via
    `>>` (which intentionally uses substring matching to drill into a
    container) are returned unchanged.
    """
    if not selector.startswith("text="):
        return selector
    if " >> " in selector:
        return selector
    body = selector[len("text="):]
    if not body:
        return selector
    if body[0] in ('"', "'", '/'):
        return selector
    escaped = body.replace("\\", "\\\\").replace('"', '\\"')
    return f'text="{escaped}"'


class PageWrapper:
    """
    Wrapper for Playwright Page that adds logging to browser operations.

    Logs click, fill, navigation, and other browser interactions at DEBUG level.
    Optionally captures HTML on page navigation for coverage analysis.
    """

    def __init__(self, page: "Page", html_capture: HTMLCapture = None):
        self._page = page
        self._logger = logging.getLogger(f"{__name__}.PageWrapper")
        self._html_capture = html_capture

    def __getattr__(self, name: str):
        """Delegate unknown attributes to the wrapped page."""
        return getattr(self._page, name)

    _REVEAL_TAB_JS = """el => {
        const pane = el.closest('.tab-pane');
        if (pane && !pane.classList.contains('active')) {
            const link = document.getElementById(pane.id + '-tab')
                || document.querySelector('[data-toggle="tab"][href="#' + pane.id + '"]');
            if (link) { link.click(); }
        }
    }"""

    def _reveal(self, selector: str) -> None:
        """Open the tab that holds the element, if it sits in a hidden one.

        Since the long admin forms are split into tabs (Fess 15.10), a field outside the open tab is
        not visible and cannot be filled. A page without tabs, or an element that is not on the page
        yet, is left to the action itself.
        """
        try:
            self._page.locator(selector).first.evaluate(self._REVEAL_TAB_JS, timeout=2000)
        except Exception:
            pass

    def click(self, selector: str, **kwargs) -> None:
        """Click an element with logging."""
        selector = _normalize_text_selector(selector)
        self._logger.debug(f"[CLICK] selector='{selector}'")
        self._reveal(selector)
        try:
            self._page.click(selector, **kwargs)
            self._logger.debug(f"[CLICK] completed: {selector}")
        except Exception as e:
            self._logger.error(f"[CLICK] failed: {selector} - {e}")
            raise

    def fill(self, selector: str, value: str, **kwargs) -> None:
        """Fill an input field with logging."""
        selector = _normalize_text_selector(selector)
        display_value = '***' if self._is_sensitive_field(selector) else self._truncate_value(value)
        self._logger.debug(f"[FILL] selector='{selector}' value='{display_value}'")
        self._reveal(selector)
        try:
            self._page.fill(selector, value, **kwargs)
            self._logger.debug(f"[FILL] completed: {selector}")
        except Exception as e:
            self._logger.error(f"[FILL] failed: {selector} - {e}")
            raise

    def goto(self, url: str, **kwargs) -> "Response":
        """Navigate to a URL with logging and optional HTML capture."""
        self._logger.debug(f"[GOTO] url='{url}'")
        try:
            response = self._page.goto(url, **kwargs)
            status = response.status if response else 'N/A'
            self._logger.debug(f"[GOTO] completed: {url} status={status}")

            # Capture HTML on navigation
            if self._html_capture and self._html_capture.enabled:
                self._html_capture.capture(self._page, "navigate", url)

            return response
        except Exception as e:
            self._logger.error(f"[GOTO] failed: {url} - {e}")
            raise

    def wait_for_selector(self, selector: str, **kwargs) -> "ElementHandle":
        """Wait for a selector with logging."""
        selector = _normalize_text_selector(selector)
        self._logger.debug(f"[WAIT_SELECTOR] selector='{selector}'")
        try:
            result = self._page.wait_for_selector(selector, **kwargs)
            self._logger.debug(f"[WAIT_SELECTOR] found: {selector}")
            return result
        except Exception as e:
            self._logger.error(f"[WAIT_SELECTOR] timeout: {selector} - {e}")
            raise

    def wait_for_load_state(self, state: str = "load", **kwargs) -> None:
        """Wait for load state with logging."""
        self._logger.debug(f"[WAIT_STATE] state='{state}'")
        self._page.wait_for_load_state(state, **kwargs)
        self._logger.debug(f"[WAIT_STATE] completed: {state}")

    def inner_text(self, selector: str, **kwargs) -> str:
        """Get inner text with logging."""
        selector = _normalize_text_selector(selector)
        self._logger.debug(f"[INNER_TEXT] selector='{selector}'")
        result = self._page.inner_text(selector, **kwargs)
        self._logger.debug(f"[INNER_TEXT] length={len(result)}")
        return result

    def input_value(self, selector: str, **kwargs) -> str:
        """Get input value with logging."""
        selector = _normalize_text_selector(selector)
        self._logger.debug(f"[INPUT_VALUE] selector='{selector}'")
        self._reveal(selector)
        result = self._page.input_value(selector, **kwargs)
        display_result = '***' if self._is_sensitive_field(selector) else self._truncate_value(result)
        self._logger.debug(f"[INPUT_VALUE] value='{display_result}'")
        return result

    def select_option(self, selector: str, value=None, **kwargs):
        """Select option with logging."""
        selector = _normalize_text_selector(selector)
        self._logger.debug(f"[SELECT_OPTION] selector='{selector}' value='{value}'")
        self._reveal(selector)
        try:
            result = self._page.select_option(selector, value, **kwargs)
            self._logger.debug(f"[SELECT_OPTION] completed: {selector}")
            return result
        except Exception as e:
            self._logger.error(f"[SELECT_OPTION] failed: {selector} - {e}")
            raise

    def check(self, selector: str, **kwargs) -> None:
        """Check a checkbox, opening its tab first."""
        selector = _normalize_text_selector(selector)
        self._reveal(selector)
        self._page.check(selector, **kwargs)

    def uncheck(self, selector: str, **kwargs) -> None:
        """Uncheck a checkbox, opening its tab first."""
        selector = _normalize_text_selector(selector)
        self._reveal(selector)
        self._page.uncheck(selector, **kwargs)

    def is_checked(self, selector: str, **kwargs) -> bool:
        """Tell whether a checkbox is checked."""
        return self._page.is_checked(_normalize_text_selector(selector), **kwargs)

    def screenshot(self, **kwargs) -> bytes:
        """Take screenshot with logging."""
        path = kwargs.get('path', 'unknown')
        self._logger.debug(f"[SCREENSHOT] path='{path}'")
        return self._page.screenshot(**kwargs)

    def _is_sensitive_field(self, selector: str) -> bool:
        """Check if a selector refers to a sensitive field."""
        sensitive_patterns = ['password', 'secret', 'token', 'key', 'credential']
        selector_lower = selector.lower()
        return any(pattern in selector_lower for pattern in sensitive_patterns)

    def _truncate_value(self, value: str, max_length: int = 50) -> str:
        """Truncate a value for display in logs."""
        if len(value) > max_length:
            return value[:max_length] + '...'
        return value

    @property
    def url(self) -> str:
        """Get current URL."""
        return self._page.url

    @property
    def content(self):
        """Get page content method."""
        return self._page.content


class FessContext:
    def __init__(self, playwright: Playwright) -> None:
        self._playwright = playwright

        # i18n: resolve language and browser locale
        self._lang = i18n.selected_lang()
        self._browser_locale = i18n.selected_browser_locale()
        # Allow explicit BROWSER_LOCALE override (overrides auto-derived)
        explicit_locale = os.environ.get("BROWSER_LOCALE", "").strip()
        playwright_locale = explicit_locale or self._browser_locale

        self._browser = self._create_browser()
        self._playwright_locale = playwright_locale
        self._context = self._browser.new_context(locale=playwright_locale)
        self._base_url: str = os.environ.get(
            "FESS_URL", "http://localhost:8080")
        self._current_page: "Page" = None
        self._test_label_name: str = os.environ.get("TEST_LABEL")
        self._session_lang_set = False
        random.seed(int(datetime.now().timestamp() * 1000))

        # Tracing configuration
        self._trace_on_failure = os.environ.get("TRACE_ON_FAILURE", "false").lower() == "true"
        self._trace_all = os.environ.get("TRACE_ALL", "false").lower() == "true"
        self._trace_dir = os.environ.get("TRACE_DIR", "traces")
        self._tracing_active = False
        self._current_module_name: str = None

        # HTML capture for coverage analysis
        self._html_capture = HTMLCapture()

        # Start tracing if enabled
        if self._trace_all or self._trace_on_failure:
            self._start_tracing()

    def _create_browser(self):
        headless: bool = os.environ.get("HEADLESS", "false").lower() == "true"
        return self._playwright.chromium.launch(headless=headless, slow_mo=500)

    def login(self, username: str = os.environ.get("FESS_USERNAME", "admin"),
              password: str = os.environ.get("FESS_PASSWORD", "admin")) -> None:
        """Sign the shared session in as an administrator.

        Raises AssertionError unless the admin console then opens. Where the
        form answers is no evidence: for admin/admin, Fess 15.10 shows the
        password change form under /login/ with the session already signed in.
        """
        page: "Page" = self._current_page if self._current_page is not None else self._context.new_page()

        # First navigation: include browser_lang to set the Fess session locale.
        # LastaFlute saves the resolved locale to the HTTP session, so all
        # subsequent navigation (without ?browser_lang) uses the same language.
        page.goto(f"{self._base_url}/login/?browser_lang={self._lang}")
        self._session_lang_set = True
        logger.debug(f"URL: {page.url}")

        ph_user = i18n.t(Labels.LOGIN_PLACEHOLDER_USERNAME)
        ph_pass = i18n.t(Labels.LOGIN_PLACEHOLDER_PASSWORD)
        login_text = i18n.t(Labels.LOGIN)

        page.fill(f'[placeholder="{ph_user}"]', username)
        page.fill(f'[placeholder="{ph_pass}"]', password)
        with page.expect_navigation():
            page.click(f'button:has-text("{login_text}")')

        page.goto(f"{self._base_url}/admin/dashboard/")
        if not urlparse(page.url).path.startswith("/admin/"):
            raise AssertionError(
                f"login as {username} did not reach the admin console, got {page.url}")
        logger.debug(f"URL: {page.url}")

    @contextmanager
    def guest_page(self):
        """Yield a page in a separate browser context: same browser and
        locale, but none of the suite's cookies, so it sees Fess as an
        anonymous visitor while the shared admin session stays logged in.
        Closed on exit."""
        guest = self._browser.new_context(locale=self._playwright_locale)
        try:
            yield guest.new_page()
        finally:
            guest.close()

    def _start_tracing(self) -> None:
        """Start Playwright tracing."""
        if not self._tracing_active:
            try:
                self._context.tracing.start(
                    screenshots=True,
                    snapshots=True,
                    sources=True
                )
                self._tracing_active = True
                logger.debug("[TRACE] Tracing started")
            except Exception as e:
                logger.warning(f"[TRACE] Failed to start tracing: {e}")

    def start_module_trace(self, module_name: str) -> None:
        """
        Start a new trace chunk for a test module.

        Args:
            module_name: Name of the test module
        """
        self._current_module_name = module_name

        # Set HTML capture context
        self._html_capture.set_context(module_name)

        if self._tracing_active:
            try:
                self._context.tracing.start_chunk()
                logger.debug(f"[TRACE] Started chunk for module: {module_name}")
            except Exception as e:
                logger.warning(f"[TRACE] Failed to start chunk: {e}")

    def stop_module_trace(self, save: bool = False, status: str = "passed") -> Optional[str]:
        """
        Stop the current trace chunk.

        Args:
            save: Whether to save the trace file
            status: Test status (passed/failed/error)

        Returns:
            Path to saved trace file or None
        """
        if not self._tracing_active:
            return None

        trace_path = None
        should_save = save or self._trace_all or (self._trace_on_failure and status != "passed")

        if should_save and self._current_module_name:
            try:
                os.makedirs(self._trace_dir, exist_ok=True)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                trace_path = os.path.join(
                    self._trace_dir,
                    f"trace_{self._current_module_name}_{self._lang}_{status}_{timestamp}.zip"
                )
                self._context.tracing.stop_chunk(path=trace_path)
                logger.info(f"[TRACE] Saved: {trace_path}")
            except Exception as e:
                logger.warning(f"[TRACE] Failed to save trace: {e}")
        else:
            try:
                self._context.tracing.stop_chunk()
                logger.debug("[TRACE] Stopped chunk (not saved)")
            except Exception as e:
                logger.debug(f"[TRACE] Stop chunk note: {e}")

        return trace_path

    def get_admin_page(self) -> PageWrapper:
        """Get admin page with logging wrapper and HTML capture."""
        page: "Page" = self._current_page if self._current_page is not None else self._context.new_page()
        self._current_page = page
        if not self._session_lang_set:
            page.goto(f"{self._base_url}/admin/?browser_lang={self._lang}")
            self._session_lang_set = True
        else:
            page.goto(f"{self._base_url}/admin/")
        logger.debug(f"URL: {page.url}")
        return PageWrapper(page, self._html_capture)

    def get_current_page(self) -> "Page":
        """Get current raw page (for backwards compatibility)."""
        return self._current_page

    def get_wrapped_page(self) -> Optional[PageWrapper]:
        """Get current page with logging wrapper and HTML capture."""
        if self._current_page is None:
            return None
        return PageWrapper(self._current_page, self._html_capture)

    @property
    def html_capture(self) -> HTMLCapture:
        """Get HTML capture instance for failure diagnosis."""
        return self._html_capture

    @property
    def lang(self) -> str:
        """Selected Fess UI language code (e.g. 'ja', 'pt_BR')."""
        return self._lang

    @property
    def browser_locale(self) -> str:
        """Auto-derived BCP47 browser locale (e.g. 'ja-JP')."""
        return self._browser_locale

    def close(self) -> None:
        """Close browser context and stop tracing."""
        # Stop tracing if active
        if self._tracing_active:
            try:
                self._context.tracing.stop()
                logger.debug("[TRACE] Tracing stopped")
            except Exception as e:
                logger.debug(f"[TRACE] Stop tracing note: {e}")

        if self._current_page is not None:
            self._current_page.close()
        self._context.close()
        self._browser.close()

    def create_label_name(self, len: int = 20) -> str:
        if self._test_label_name is None:
            self._test_label_name = self.generate_str(len)
        return self._test_label_name

    def generate_str(self, len: int = 20) -> str:
        return ''.join(random.choices(string.ascii_letters + string.digits, k=len))

    def url(self, path: str) -> str:
        return self._base_url+path

    def _session_cookies(self) -> dict:
        """Extract cookies from the Playwright browser context so that
        authenticated HTTP calls can reuse the same session as the UI.
        Must be called after login()."""
        jar: dict = {}
        for c in self._context.cookies():
            jar[c["name"]] = c["value"]
        return jar

    def api_get(self, path: str, timeout: int = 10) -> dict:
        """GET a Fess JSON endpoint using the logged-in session.
        path is relative (e.g. '/api/v1/documents?q=*&size=0').
        Returns parsed JSON; raises on non-2xx or non-JSON responses."""
        full_url: str = self.url(path)
        logger.debug(f"[API_GET] {full_url}")
        resp = requests.get(full_url, cookies=self._session_cookies(), timeout=timeout)
        resp.raise_for_status()
        return resp.json()

    def api_post(self, path: str, json_body: dict, timeout: int = 30) -> dict:
        """POST JSON to a Fess endpoint using the logged-in session."""
        full_url: str = self.url(path)
        logger.debug(f"[API_POST] {full_url}")
        resp = requests.post(full_url, json=json_body,
                              cookies=self._session_cookies(), timeout=timeout)
        resp.raise_for_status()
        return resp.json()

    def api_search(self, q: str, ex_q=None, num: int = 1,
                   timeout: int = 10) -> dict:
        """Query the Fess search JSON API and return a normalized result.

        Prefers the v2 endpoint (``/api/v2/search``) served by snapshot/dev
        builds and falls back to the v1 endpoint (``/api/v1/documents``)
        served by released Fess 15.x. No version flag is plumbed to the
        runner, so the version is detected at runtime: v2 is tried first and
        a 404 triggers the v1 fallback. The versions differ in:

          * path:        ``/api/v2/search`` vs ``/api/v1/documents``
          * page-size:   ``num`` (v2, must be >= 1) vs ``size`` (v1)
          * envelope:    v2 nests the payload under a top-level ``response``
                         key; v1 returns it flat.

        ``q`` is the query string and ``ex_q`` an optional extra-query filter
        (str or list of str; repeatable). Only the total hit count is needed
        by callers, so ``num`` defaults to 1 (v2 rejects ``num <= 0``); the
        returned page of documents is ignored for count-only use.

        Returns a dict with at least:
          * ``record_count`` (int): total number of matching documents
          * ``data`` (list): documents on the first page (may be empty)
        """
        from urllib.parse import quote
        ex_list = [ex_q] if isinstance(ex_q, str) else list(ex_q or [])

        def _query(page_param: str) -> str:
            parts = [f"q={quote(q, safe='*')}", page_param]
            parts += [f"ex_q={quote(e, safe=':*')}" for e in ex_list]
            return "&".join(p for p in parts if p)

        # v2 first (snapshot/dev), falling back to v1 (released 15.x).
        # 15.x has no /api/v2 route: depending on the build it answers the
        # v2 path with a 404 *or* a non-JSON error/redirect page served as
        # HTTP 200 (so resp.json() raises). Treat BOTH an HTTP error status
        # and a non-JSON body (JSONDecodeError, a ValueError subclass) as
        # "v2 unavailable" and fall back. requests.HTTPError is not a
        # ValueError, so both must be listed.
        try:
            body = self.api_get(
                f"/api/v2/search?{_query(f'num={max(1, num)}')}", timeout=timeout)
        except (requests.HTTPError, ValueError) as e:
            logger.info(
                f"v2 search API unavailable ({type(e).__name__}); "
                f"falling back to v1: {e}")
            body = self.api_get(
                f"/api/v1/documents?{_query('size=0')}", timeout=timeout)

        # Unwrap the v2 ``response`` envelope; v1 is already flat. The total
        # hit count is ``record_count`` in both versions (older builds also
        # expose ``total_count`` / ``total``).
        payload = body.get("response", body) or {}
        record_count = int(payload.get("record_count")
                           or payload.get("total_count")
                           or payload.get("total")
                           or 0)
        return {"record_count": record_count, "data": payload.get("data") or []}

    def retry_on_failure(self, func: Callable[[], Any], max_attempts: int = 3,
                        delay: float = 1.0, context_name: str = "operation") -> Any:
        """
        Retry a function on failure (for handling flaky tests).

        Args:
            func: Function to execute
            max_attempts: Maximum number of attempts (default: 3)
            delay: Delay between retries in seconds (default: 1.0)
            context_name: Name for logging context

        Returns:
            Result of the function

        Raises:
            Exception: If all attempts fail, raises the last exception
        """
        last_exception = None

        for attempt in range(1, max_attempts + 1):
            try:
                logger.info(f"[RETRY] {context_name}: attempt {attempt}/{max_attempts}")
                result = func()
                if attempt > 1:
                    logger.info(f"[RETRY] {context_name}: succeeded on attempt {attempt}")
                return result

            except Exception as e:
                last_exception = e
                if attempt < max_attempts:
                    logger.warning(
                        f"[RETRY] {context_name}: attempt {attempt} failed: {e}. "
                        f"Retrying in {delay}s..."
                    )
                    time.sleep(delay)
                else:
                    logger.error(
                        f"[RETRY] {context_name}: all {max_attempts} attempts failed"
                    )

        # If we get here, all attempts failed
        raise last_exception

    def log_step(self, step_name: str, capture_screenshot: bool = False):
        """
        Log a test step for better debugging.

        Args:
            step_name: Name of the step
            capture_screenshot: Whether to capture screenshot (default: False)
        """
        logger.info(f"[STEP] {step_name}")

        if capture_screenshot and self._current_page:
            try:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                os.makedirs('screenshots/steps', exist_ok=True)
                screenshot_path = f'screenshots/steps/step_{timestamp}.png'
                self._current_page.screenshot(path=screenshot_path)
                logger.debug(f"[STEP] Screenshot saved: {screenshot_path}")
            except Exception as e:
                logger.warning(f"[STEP] Failed to capture screenshot: {e}")

    def capture_screenshot(self, name: str) -> Optional[str]:
        """
        Capture a screenshot with a custom name.

        Args:
            name: Name for the screenshot file

        Returns:
            Path to saved screenshot or None if failed
        """
        if not self._current_page:
            logger.warning("No page available for screenshot")
            return None

        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            os.makedirs('screenshots', exist_ok=True)
            screenshot_path = f'screenshots/{name}_{timestamp}.png'
            self._current_page.screenshot(path=screenshot_path)
            logger.info(f"Screenshot saved: {screenshot_path}")
            return screenshot_path
        except Exception as e:
            logger.error(f"Failed to capture screenshot: {e}")
            return None
