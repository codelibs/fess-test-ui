"""Shared check that a saved change is what the record holds afterwards.

An admin form posts to its own list URL, and a rejected save re-renders that
same URL, so neither the URL nor the row still being listed says anything
about the change. Opening the record again does.
"""
from typing import Dict

from fess.test import assert_equal
from fess.test.i18n import t
from fess.test.i18n.keys import Labels


def assert_persisted(page, expected: Dict[str, str]) -> None:
    """With a record's details page open, press Edit and compare each field."""
    page.click(f"text={t(Labels.CRUD_BUTTON_EDIT)}")
    page.wait_for_load_state("domcontentloaded")
    actual = {name: page.input_value(f'[name="{name}"]') for name in expected}
    assert_equal(actual, expected,
                 f"saved values differ at {page.url}: {actual} != {expected}")
