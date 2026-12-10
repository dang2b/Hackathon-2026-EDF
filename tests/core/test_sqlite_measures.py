"""Tests des mesures lues dans la base : transits et postes en antenne."""

import json

import pytest

from src.config import ROOT
from src.core.sqlite_measures import get_antenna_stations_from_db, get_transits_from_db


def test_transits_at_an_hour_of_2025(demo_db):
    result = get_transits_from_db("2025-03-11T10:00:00", demo_db)
    assert result["timestamp"] == "2025-03-11 10:00:00"
    assert len(result["transits"]) == 48
    assert all(isinstance(v, float) for v in result["transits"].values())


def test_no_transits_outside_2025(demo_db):
    assert get_transits_from_db("2027-03-02T10:00:00", demo_db)["transits"] == {}


def test_invalid_instant_is_rejected(demo_db):
    with pytest.raises(ValueError):
        get_transits_from_db("pas-une-date", demo_db)


def test_antenna_stations_shape(demo_db):
    stations = get_antenna_stations_from_db(demo_db)
    assert len(stations) == 28
    poste10 = stations["Poste10"]
    assert len(poste10["weekly_load"]) == 52
    assert poste10["winter_limit"] == 44.0
    assert stations["Poste29"]["winter_limit"] is None  # limite absente de la source


def test_antenna_stations_match_interface_demo_data(demo_db):
    # L'interface doit afficher les mêmes valeurs en mode API et en mode démo.
    prefix = "window.HTB.DEMO = "
    line = next(l for l in (ROOT / "web/js/demo-data.js").read_text(encoding="utf-8").splitlines()
                if l.startswith(prefix))
    demo = json.loads(line[len(prefix):].rstrip(";"))["antenna_stations"]
    assert get_antenna_stations_from_db(demo_db) == demo
