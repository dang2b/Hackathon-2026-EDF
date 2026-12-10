from src.core.n1 import analyze_n1


STATIONS = [{"id": "A"}, {"id": "B"}, {"id": "C"}, {"id": "D"}]
LINES = [
    {"id": "A-B", "from": "A", "to": "B"},
    {"id": "B-C", "from": "B", "to": "C"},
    {"id": "C-D", "from": "C", "to": "D"},
]


def test_virtual_outage_is_removed():
    result = analyze_n1(STATIONS, LINES, open_line_ids=["B-C"])
    assert result["already_open_lines"] == ["B-C"]
    assert len(result["isolated_stations"]) == 2


def test_second_line_loss_lists_isolated_stations():
    result = analyze_n1(STATIONS, LINES)
    bridge_risk = next(risk for risk in result["risks"] if risk["line_id"] == "B-C")
    assert len(bridge_risk["isolated_stations"]) == 2


def test_empty_lines_keep_all_stations_isolated():
    result = analyze_n1(STATIONS, [])
    assert len(result["isolated_stations"]) == 3


def test_risk_excludes_stations_already_isolated():
    result = analyze_n1(
        STATIONS,
        LINES,
        open_line_ids=["A-B"],
    )

    isolated_before = set(result["isolated_stations"])
    assert isolated_before
    assert all(
        isolated_before.isdisjoint(risk["isolated_stations"])
        for risk in result["risks"]
    )


def test_added_line_removes_the_risk_it_bypasses():
    from src.core.n1 import added_line, compare_risks
    before = analyze_n1(STATIONS, LINES)
    after = analyze_n1(STATIONS, LINES, added_lines=[added_line("A", "D")])
    assert before["risks"] and after["risks"] == []
    effect = compare_risks(before, after)
    assert {risk["line_id"] for risk in effect["removed_risks"]} == {"A-B", "B-C", "C-D"}


def test_added_line_reconnects_isolated_station_and_is_flagged_when_critical():
    from src.core.n1 import added_line, compare_risks
    stations = STATIONS + [{"id": "E"}]
    before = analyze_n1(stations, LINES)
    after = analyze_n1(stations, LINES, added_lines=[added_line("D", "E")])
    assert "E" in before["isolated_stations"] and "E" not in after["isolated_stations"]
    assert compare_risks(before, after)["reconnected_stations"] == ["E"]
    assert {"line_id": "+D-E", "isolated_stations": ["E"], "added": True} in after["risks"]
