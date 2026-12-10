from src.core.diff import diff_states


def test_diff_reports_state_change():
    before = {
        "timestamp": "2026-12-10T10:00:00",
        "lines": [{"line_id": "L1", "state": "energized"}],
    }
    after = {
        "timestamp": "2026-12-11T10:00:00",
        "lines": [{"line_id": "L1", "state": "out_of_service"}],
    }

    result = diff_states(before, after)

    assert len(result["changes"]) == 1
    assert result["changes"][0]["change"] == "changed"
    assert result["changes"][0]["line_id"] == "L1"


def test_diff_ignores_unchanged_lines():
    before = {"lines": [{"line_id": "L1", "state": "energized"}]}
    after = {"lines": [{"line_id": "L1", "state": "energized"}]}
    assert diff_states(before, after)["changes"] == []
