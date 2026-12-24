"""main.main() decides the exit code CI sees.

A run that could not even log in executes no module, so counting failed
modules alone would report it as a pass.
"""
from unittest.mock import MagicMock

import pytest

import main


class _Module:
    __name__ = "fess.test.ui.fake"

    def __init__(self, error=None):
        self._error = error

    def run(self, context):
        if self._error:
            raise self._error


def _run_main(monkeypatch, tmp_path, *, login_error=None, modules=()):
    context = MagicMock()
    context.login.side_effect = login_error
    context.get_current_page.return_value = None
    context.stop_module_trace.return_value = None
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(main, "sync_playwright", MagicMock())
    monkeypatch.setattr(main, "FessContext", lambda playwright: context)
    monkeypatch.setattr(main, "get_modules_to_run", lambda: list(modules))
    monkeypatch.setattr(main, "_initialize_i18n", lambda: {
        "lang": "en", "browser_locale": "en-US", "label_dir": "-",
        "sizes": {"lang": 0, "base": 0},
        "message_sizes": {"lang": 0, "base": 0}, "seed": None,
    })
    return main.main()


def test_a_run_that_could_not_log_in_fails(monkeypatch, tmp_path):
    assert _run_main(monkeypatch, tmp_path,
                     login_error=RuntimeError("no login page"),
                     modules=[_Module()]) == 1


@pytest.mark.parametrize("error", [AssertionError("red"), RuntimeError("broken")])
def test_a_failing_module_fails_the_run(monkeypatch, tmp_path, error):
    assert _run_main(monkeypatch, tmp_path,
                     modules=[_Module(), _Module(error)]) == 1


def test_a_run_whose_modules_pass_succeeds(monkeypatch, tmp_path):
    assert _run_main(monkeypatch, tmp_path, modules=[_Module()]) == 0
