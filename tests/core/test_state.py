from datetime import datetime

from src.core.state import get_line_state, get_network_state


HISTORY = [
    {"id": "H1", "line_id": "L1", "state": "energized", "start": "2026-01-01T00:00:00", "end": None},
]
WORKS = [
    {"id": "W1", "line_id": "L1", "state": "out_of_service", "start": "2026-12-12T08:00:00", "end": "2026-12-12T18:00:00"},
]
TOPOLOGY = {
    "lines": [{"id": "L1", "name": "Ligne test", "from": "A", "to": "B"}],
    "stations": [],
}


def test_unknown_line_is_reported_without_history():
    result = get_line_state("L2", "2026-12-10T12:00:00", HISTORY)
    assert result == {"line_id": "L2", "state": "unknown", "source": "none", "record_id": None}


def test_future_line_uses_active_work():
    result = get_line_state("L1", "2026-12-12T10:00:00Z", HISTORY, WORKS)
    assert result["state"] == "out_of_service"
    assert result["source"] == "forecast"


def test_work_at_end_is_inclusive():
    result = get_line_state("L1", "2026-12-12T18:00:00", HISTORY, WORKS)
    assert result["state"] == "out_of_service"


def test_network_contains_all_topology_lines():
    result = get_network_state("2026-12-10T12:00:00", TOPOLOGY, HISTORY, WORKS)
    assert len(result["lines"]) == 1
    assert result["lines"][0]["id"] == "L1"


def test_latest_overlapping_work_wins():
    overlapping_works = [
        {"id": "W1", "line_id": "L1", "state": "degraded", "start": "2026-12-12T08:00:00", "end": "2026-12-12T18:00:00"},
        {"id": "W2", "line_id": "L1", "state": "out_of_service", "start": "2026-12-12T10:00:00", "end": "2026-12-12T16:00:00"},
    ]
    result = get_line_state("L1", "2026-12-12T12:00:00", HISTORY, overlapping_works)
    assert result["record_id"] == "W2"


def test_timezone_suffix_is_normalized():
    result = get_line_state("L1", "2026-12-12T12:00:00Z", HISTORY, WORKS)
    assert result["state"] == "out_of_service"
