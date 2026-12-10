from datetime import datetime, timedelta

from src.core.events import outage_episodes, with_isolation


def h(hour: int) -> datetime:
    return datetime(2025, 1, 1) + timedelta(hours=hour)


def test_continuous_hours_form_one_episode_and_gaps_split_them():
    episodes = outage_episodes([("A-B", h(0)), ("A-B", h(1)), ("A-B", h(2)), ("A-B", h(5)), ("B-C", h(1))])
    assert episodes == [
        {"line_id": "A-B", "start": "2025-01-01T00:00:00", "end": "2025-01-01T02:00:00", "hours": 3},
        {"line_id": "B-C", "start": "2025-01-01T01:00:00", "end": "2025-01-01T01:00:00", "hours": 1},
        {"line_id": "A-B", "start": "2025-01-01T05:00:00", "end": "2025-01-01T05:00:00", "hours": 1},
    ]


def test_isolation_counts_every_line_out_at_the_episode_start():
    stations = [{"id": s} for s in "ABCD"]
    lines = [{"line_id": i, "station_a": a, "station_b": b} for i, a, b in (("A-B", "A", "B"), ("B-C", "B", "C"), ("A-C", "A", "C"), ("C-D", "C", "D"))]
    episodes = outage_episodes([("A-C", h(0)), ("A-C", h(1)), ("C-D", h(3))])
    result = with_isolation(episodes, stations, lines)
    assert result[0]["isolated_stations"] == []      # A-C seule : A et C restent reliés par B
    assert result[1]["isolated_stations"] == ["D"]   # C-D est la seule ligne de D
