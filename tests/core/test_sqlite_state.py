from pathlib import Path

from src.core.sqlite_state import (
    get_constraints_from_db,
    get_network_state_from_db,
    get_network_topology_from_db,
)


DB_PATH = Path(__file__).resolve().parents[2] / "data" / "htb.db"


def test_historical_scenario_from_sqlite():
    state = get_network_state_from_db("2025-01-09T10:00:00", DB_PATH)
    open_lines = {
        line["line_id"]
        for line in state["lines"]
        if line["state"] == "out_of_service"
    }
    assert open_lines == {
        "Poste16-Poste26",
        "Poste16-Poste40",
        "Poste21-Poste25_B",
    }


def test_forecast_comparison_from_sqlite():
    before = get_network_state_from_db("2027-03-05T10:00:00", DB_PATH)
    after = get_network_state_from_db("2027-03-08T10:00:00", DB_PATH)

    before_closed = {line["line_id"] for line in before["lines"] if line["state"] == "out_of_service"}
    after_closed = {line["line_id"] for line in after["lines"] if line["state"] == "out_of_service"}

    assert before_closed - after_closed == {"Poste16-Poste25_A", "Poste27-Poste30"}
    assert after_closed - before_closed == {"Poste17-Poste20", "Poste34-Poste37"}


def test_sqlite_constraints_and_topology():
    topology = get_network_topology_from_db(DB_PATH)
    constraints = get_constraints_from_db("Poste16-Poste40", DB_PATH)

    assert len(topology["lines"]) == 48
    assert len(constraints) == 3
