"""Tests de la section display de config/config.yaml."""

import copy

import pytest

from src.config import load_display, validate_display
from src.core.diff import diff_states
from src.core.sqlite_state import get_network_state_from_db


@pytest.fixture(scope="module")
def display():
    return load_display()


def test_shipped_config_is_valid(display):
    validate_display(display)


def test_every_state_returned_by_the_api_has_a_style(display, demo_db):
    # Historique et prévisionnel ; une date hors données est refusée.
    states = set()
    for t in ("2025-01-02T10:00:00", "2027-03-08T10:00:00"):
        states |= {line["state"] for line in get_network_state_from_db(t, demo_db)["lines"]}
    with pytest.raises(ValueError, match="hors des périodes"):
        get_network_state_from_db("2024-01-01T00:00:00", demo_db)
    assert states <= display["line_states"].keys()


def test_every_diff_change_has_a_style(display):
    before = {"lines": [{"line_id": "L1", "state": "energized"}, {"line_id": "L2", "state": "energized"}]}
    after = {"lines": [{"line_id": "L1", "state": "out_of_service"}, {"line_id": "L3", "state": "energized"}]}
    changes = {c["change"] for c in diff_states(before, after)["changes"]}
    assert changes <= display["diff"].keys()


def test_required_layers_are_present(display):
    ids = {layer["id"] for layer in display["layers"]}
    assert {"lines", "stations", "station_names", "n1_alerts"} <= ids


def test_invalid_color_is_reported(display):
    broken = copy.deepcopy(display)
    broken["line_states"]["energized"]["color"] = "vert"
    with pytest.raises(ValueError, match="energized"):
        validate_display(broken)


def test_duplicate_layer_is_reported(display):
    broken = copy.deepcopy(display)
    broken["layers"].append(dict(broken["layers"][0]))
    with pytest.raises(ValueError, match="double"):
        validate_display(broken)
