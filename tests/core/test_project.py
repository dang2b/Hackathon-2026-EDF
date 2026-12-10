"""Projet de réseau : validation des postes virtuels et analyse N-1 avec postes ajoutés."""
import json

import pytest

from src.config import load_config
from src.core.n1 import added_line, analyze_n1, compare_risks
from src.core.project import parse_virtual_stations

LIMITS = load_config()["analysis"]["project"]
STATIONS = [{"id": "A"}, {"id": "B"}, {"id": "C"}]
LINES = [{"id": "A-B", "from": "A", "to": "B"}, {"id": "B-C", "from": "B", "to": "C"}]


def station(**kw):
    return {"id": "V1", "name": "Nouveau poste", "lat": 42.2, "lon": 9.0, **kw}


def test_valid_virtual_stations_are_normalized():
    parsed = parse_virtual_stations(json.dumps([station(), station(id="V2", name="Galeria")]), LIMITS)
    assert parsed[0] == {"id": "V1", "name": "Nouveau poste", "latitude": 42.2, "longitude": 9.0}
    assert parsed[1]["name"] == "Galeria"
    assert parse_virtual_stations("", LIMITS) == []


@pytest.mark.parametrize("items", [
    "pas du json",
    json.dumps({"id": "V1"}),
    json.dumps([station(id="Poste12")]),
    json.dumps([station(), station()]),
    json.dumps([station(name="<script>")]),
    json.dumps([station(name="")]),
    json.dumps([station(lat=48.8, lon=2.3)]),
    json.dumps([station(lat="nord")]),
])
def test_invalid_virtual_stations_are_refused(items):
    with pytest.raises(ValueError):
        parse_virtual_stations(items, LIMITS)


def test_too_many_virtual_stations_are_refused():
    items = [station(id=f"V{i}") for i in range(1, LIMITS["max_stations"] + 2)]
    with pytest.raises(ValueError):
        parse_virtual_stations(json.dumps(items), LIMITS)


def test_added_station_in_loop_removes_risks_and_counts_them():
    before = analyze_n1(STATIONS, LINES)
    after = analyze_n1(STATIONS, LINES, added_stations=["V1"], added_lines=[added_line("A", "V1"), added_line("V1", "C")])
    assert after["isolated_stations"] == []
    assert after["risks"] == []
    effect = compare_risks(before, after)
    assert {r["line_id"] for r in effect["removed_risks"]} == {"A-B", "B-C"}
    assert (effect["risks_before"], effect["risks_after"]) == (2, 0)


def test_unconnected_added_station_is_isolated():
    result = analyze_n1(STATIONS, LINES, added_stations=["V1"])
    assert result["isolated_stations"] == ["V1"]
