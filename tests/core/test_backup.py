from datetime import datetime

from src.core.backup import assess_backup, week_index

WINTER = [1, 2, 3, 10, 11, 12]
ANTENNA = {"P1": {"winter_limit": 15.0, "summer_limit": 25.0, "weekly_load": [20.0] * 52}}


def test_week_index_matches_interface_rule():
    assert week_index(datetime(2027, 1, 7)) == 0
    assert week_index(datetime(2027, 1, 8)) == 1
    assert week_index(datetime(2027, 12, 31)) == 51


def test_winter_deficit_is_reported():
    [entry] = assess_backup(["P1"], ANTENNA, datetime(2027, 1, 10, 10), WINTER)
    assert entry["status"] == "secours partiel" and entry["deficit_mw"] == 5.0 and entry["season"] == "hiver"


def test_summer_limit_covers_the_load():
    [entry] = assess_backup(["P1"], ANTENNA, datetime(2027, 6, 19, 10), WINTER)
    assert entry["status"] == "secours complet" and entry["deficit_mw"] == 0.0


def test_station_without_data_is_unknown():
    [entry] = assess_backup(["P9"], ANTENNA, datetime(2027, 6, 19), WINTER)
    assert entry["status"] == "inconnu" and entry["deficit_mw"] is None
