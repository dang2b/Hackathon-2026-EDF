from io import BytesIO

from openpyxl import load_workbook

from src.exports.dashboard_xlsx import build_dashboard_workbook

DATA = {
    "period": "historical", "start": "2025-03-01T00:00:00", "end": "2025-03-07T23:00:00", "hours": 168, "weeks": 2,
    "kpis": {"episodes": 1, "mean_episode_h": 5, "line_hours_out": 5, "hours_with_outage": 5, "hours_with_isolation": 2,
             "stations_isolated": 1, "max_simultaneous": 1, "max_simultaneous_at": "2025-03-02T08:00:00", "mean_critical_lines": 1.5},
    "monthly": [{"month": "2025-03", "hours_with_outage": 5, "hours_with_isolation": 2, "episodes": 1, "line_hours_out": 5}],
    "lines": [{"line_id": "P1-P2", "episodes": 1, "hours": 5, "longest_h": 5, "longest_start": "2025-03-02T08:00:00"}],
    "stations": [{"station": "P2", "hours_isolated": 2, "times_isolated": 1}],
    "critical_lines": [{"line_id": "P1-P2", "hours_critical": 84}],
    "backup": [{"station": "P2", "weeks_deficit": 1, "max_deficit_mw": 3.5, "week_of_max": 9}],
}


def test_workbook_uses_station_names_and_units():
    wb = load_workbook(BytesIO(build_dashboard_workbook(
        DATA, [{"line_id": "P1-P2", "from": "P1", "to": "P2", "circuit": None}], {"P1": "Alpha", "P2": "Beta"}, {"power": "MW"},
    ).getvalue()))
    assert wb["Lignes coupées"]["A2"].value == "Alpha — Beta"
    assert wb["Postes isolés"]["A2"].value == "Beta"
    assert wb["Lignes critiques"]["D2"].value == 50.0
    assert wb["Reprise N-2"]["E1"].value == "Déficit max. (MW)" and wb["Reprise N-2"]["D2"].value == 2
