"""_infer_service: real on/off transitions only, not availability changes."""

import pytest

from custom_components.instinct.engine import InstinctEngine

infer = InstinctEngine._infer_service


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("off", "on", "turn_on"),
        ("on", "off", "turn_off"),
        ("closed", "open", "turn_on"),
        ("playing", "paused", "turn_off"),
        ("idle", "playing", "turn_on"),
    ],
)
def test_real_transitions(old, new, expected):
    assert infer(old, new) == expected


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("on", "unavailable"),
        ("unavailable", "on"),
        ("off", "unavailable"),
        ("unavailable", "off"),
        ("on", "unknown"),
        ("unknown", "on"),
        ("unknown", "off"),
    ],
)
def test_availability_changes_are_not_actions(old, new):
    assert infer(old, new) is None
