from datetime import datetime

from src.core.dashboard import backup_deficits, build_dashboard

# A — B — C en ligne, plus une boucle A — C : C est isolé seulement si B-C et A-C sont coupées.
STATIONS = [{"id": s} for s in "ABC"]
LINES = [
    {"line_id": "A-B", "station_a": "A", "station_b": "B"},
    {"line_id": "B-C", "station_a": "B", "station_b": "C"},
    {"line_id": "A-C", "station_a": "A", "station_b": "C"},
]
START, END = datetime(2025, 1, 1), datetime(2025, 1, 1, 23)


def ep(line, start, end):
    return {"line_id": line, "start": f"2025-01-01T{start:02d}:00:00", "end": f"2025-01-01T{end:02d}:00:00", "hours": end - start + 1}


def test_counts_outage_and_isolation_hours():
    d = build_dashboard([ep("B-C", 2, 5), ep("A-C", 4, 7)], STATIONS, LINES, START, END)
    k = d["kpis"]
    assert d["hours"] == 24
    assert k["episodes"] == 2 and k["line_hours_out"] == 8
    assert k["hours_with_outage"] == 6          # de 2h à 7h
    assert k["hours_with_isolation"] == 2       # 4h et 5h : C isolé
    assert k["max_simultaneous"] == 2 and k["max_simultaneous_at"] == "2025-01-01T04:00:00"
    assert d["stations"] == [{"station": "C", "hours_isolated": 2, "times_isolated": 1}]


def test_no_outage_gives_empty_dashboard():
    d = build_dashboard([], STATIONS, LINES, START, END)
    assert d["kpis"]["hours_with_outage"] == 0 and d["stations"] == []


def test_backup_deficits_use_season_limit():
    antenna = {"P": {"weekly_load": [10, 5] + [0] * 50, "winter_limit": 8, "summer_limit": 2},
               "Q": {"weekly_load": [1] * 52, "winter_limit": 8, "summer_limit": 8}}
    out = backup_deficits(antenna, 2025, (1, 2, 3, 10, 11, 12))
    assert out == [{"station": "P", "weeks_deficit": 1, "max_deficit_mw": 2.0, "week_of_max": 1}]
