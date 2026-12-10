from contextlib import closing
from datetime import datetime
from pathlib import Path

from src.db import connect


def parse_timestamp(value: str) -> datetime:
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1]
    return datetime.fromisoformat(normalized.replace(" ", "T"))


def sqlite_timestamp(value: str) -> str:
    return parse_timestamp(value).strftime("%Y-%m-%d %H:%M:%S")


def get_network_state_from_db(timestamp: str, db_path: Path) -> dict:
    if not db_path.exists():
        raise FileNotFoundError(db_path)

    instant_datetime = parse_timestamp(timestamp)
    instant = sqlite_timestamp(timestamp)

    with closing(connect(db_path)) as conn:
        coverage = dict(conn.execute(
            "SELECT source, COUNT(*) FROM line_availability GROUP BY source"
        ).fetchall())
        bounds = {
            source: conn.execute(
                "SELECT MIN(timestamp), MAX(timestamp) FROM line_availability WHERE source = ?",
                (source,),
            ).fetchone()
            for source in coverage
        }
        stations = conn.execute(
            "SELECT name, latitude, longitude FROM stations ORDER BY name"
        ).fetchall()
        lines = conn.execute(
            "SELECT name, station_a, station_b, circuit FROM lines ORDER BY name"
        ).fetchall()

        if not coverage:
            return {
                "timestamp": instant,
                "source": "none",
                "stations": [
                    {"id": name, "name": name, "latitude": latitude, "longitude": longitude}
                    for name, latitude, longitude in stations
                ],
                "lines": [
                    {
                        "id": name,
                        "line_id": name,
                        "name": name,
                        "from": station_a,
                        "to": station_b,
                        "circuit": circuit,
                        "state": "unknown",
                        "source": "none",
                        "record_id": None,
                    }
                    for name, station_a, station_b, circuit in lines
                ],
            }

        instant_text = instant
        matching_sources = []
        for source_name, (minimum, maximum) in bounds.items():
            if minimum is not None and maximum is not None and minimum <= instant_text <= maximum:
                matching_sources.append(source_name)

        if not matching_sources:
            raise ValueError("Date hors des plages couvertes par la base (historique 2025, prévisionnel 2027)")
        source = matching_sources[0]

        availability = conn.execute(
            """
            WITH ranked AS (
                SELECT
                    line,
                    available,
                    ROW_NUMBER() OVER (
                        PARTITION BY line
                        ORDER BY timestamp DESC
                    ) AS position
                FROM line_availability
                WHERE source = ? AND timestamp <= ?
            )
            SELECT line, available
            FROM ranked
            WHERE position = 1
            """,
            (source, instant),
        ).fetchall()

        outages = conn.execute(
            """
            SELECT line, id
            FROM outage_events
            WHERE outage_begin <= ? AND outage_end >= ?
            """,
            (instant, instant),
        ).fetchall()

    availability_by_line = {line: available for line, available in availability}
    outage_by_line = {line: event_id for line, event_id in outages}

    line_states = []
    for name, station_a, station_b, circuit in lines:
        available = availability_by_line.get(name)
        if source == "prev" and name in outage_by_line:
            state = "out_of_service"
            state_source = "forecast"
            record_id = outage_by_line[name]
        elif available is None:
            state = "unknown"
            state_source = "none"
            record_id = None
        else:
            state = "energized" if available else "out_of_service"
            state_source = "historical" if source == "histo" else "forecast"
            record_id = None

        line_states.append({
            "id": name,
            "line_id": name,
            "name": name,
            "from": station_a,
            "to": station_b,
            "circuit": circuit,
            "state": state,
            "source": state_source,
            "record_id": record_id,
        })

    return {
        "timestamp": instant,
        "source": "historical" if source == "histo" else "forecast",
        "stations": [
            {"id": name, "name": name, "latitude": latitude, "longitude": longitude}
            for name, latitude, longitude in stations
        ],
        "lines": line_states,
    }


def get_constraints_from_db(line_id: str, db_path: Path) -> list[dict]:
    if not db_path.exists():
        raise FileNotFoundError(db_path)
    with closing(connect(db_path)) as conn:
        rows = conn.execute(
            "SELECT number, text FROM line_constraints WHERE line = ? ORDER BY number",
            (line_id,),
        ).fetchall()
    return [
        {"line_id": line_id, "order": number, "number": number, "text": text}
        for number, text in rows
    ]


def get_all_constraints_from_db(db_path: Path) -> list[dict]:
    if not db_path.exists():
        raise FileNotFoundError(db_path)
    with closing(connect(db_path)) as conn:
        rows = conn.execute(
            "SELECT line, number, text FROM line_constraints ORDER BY line, number"
        ).fetchall()
    return [
        {"line_id": line_id, "order": number, "number": number, "text": text}
        for line_id, number, text in rows
    ]


def get_network_topology_from_db(db_path: Path) -> dict:
    if not db_path.exists():
        raise FileNotFoundError(db_path)
    with closing(connect(db_path)) as conn:
        stations = conn.execute(
            "SELECT name, latitude, longitude FROM stations ORDER BY name"
        ).fetchall()
        lines = conn.execute(
            "SELECT name, station_a, station_b, circuit FROM lines ORDER BY name"
        ).fetchall()
    return {
        "stations": [
            {"id": name, "name": name, "latitude": latitude, "longitude": longitude}
            for name, latitude, longitude in stations
        ],
        "lines": [
            {"id": name, "line_id": name, "name": name, "from": station_a, "to": station_b, "circuit": circuit}
            for name, station_a, station_b, circuit in lines
        ],
    }
