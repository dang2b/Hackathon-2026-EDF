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


def test_period_crops_outages_at_its_bounds():
    # B-C coupée de 2h à 5h, A-C de 4h à 7h ; période de 3h à 4h : seules ces heures comptent.
    d = build_dashboard([ep("B-C", 2, 5), ep("A-C", 4, 7)], STATIONS, LINES, datetime(2025, 1, 1, 3), datetime(2025, 1, 1, 4))
    k = d["kpis"]
    assert d["hours"] == 2 and d["start"] == "2025-01-01T03:00:00"
    assert k["episodes"] == 2 and k["line_hours_out"] == 3     # B-C : 3h, 4h ; A-C : 4h
    assert k["hours_with_isolation"] == 1                     # 4h : C isolé
    assert {x["line_id"]: x["longest_start"] for x in d["lines"]} == {"B-C": "2025-01-01T03:00:00", "A-C": "2025-01-01T04:00:00"}


def test_period_without_outage_ignores_outside_episodes():
    d = build_dashboard([ep("B-C", 2, 5)], STATIONS, LINES, datetime(2025, 1, 1, 10), END)
    assert d["kpis"]["episodes"] == 0 and d["lines"] == []


def test_backup_deficits_only_count_weeks_of_the_period():
    antenna = {"P": {"weekly_load": [10, 10, 10] + [0] * 49, "winter_limit": 8, "summer_limit": 8}}
    weeks = (1, 2, 3, 10, 11, 12)
    assert backup_deficits(antenna, 2025, weeks)[0]["weeks_deficit"] == 3
    # Du 8 au 14 janvier 2025 : la 2e semaine seulement.
    out = backup_deficits(antenna, 2025, weeks, datetime(2025, 1, 8), datetime(2025, 1, 14, 23))
    assert out == [{"station": "P", "weeks_deficit": 1, "max_deficit_mw": 2.0, "week_of_max": 2}]
