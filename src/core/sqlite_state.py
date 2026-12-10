from contextlib import closing
from datetime import datetime
from pathlib import Path

from src.core.events import outage_episodes, with_isolation
from src.db import connect

SETUP_HINT = "lancez python scripts/create_db.py puis python scripts/import_data.py"


class DatabaseNotReady(FileNotFoundError):
    """Base absente ou vide : l'API doit le dire, jamais servir d'autres données."""


def require_database(db_path: Path) -> None:
    if not db_path.exists():
        raise DatabaseNotReady(f"Base introuvable ({db_path}) : {SETUP_HINT}.")


# Périodes couvertes par source, mises en cache par (chemin, date de modification) :
# calculées une fois, recalculées seulement si la base est réimportée.
_coverage_cache: dict[tuple[str, int], dict[str, tuple[str, str]]] = {}


def get_coverage(conn, db_path: Path) -> dict[str, tuple[str, str]]:
    """{source: (premier horodatage, dernier horodatage)} de line_availability."""
    key = (str(db_path.resolve()), db_path.stat().st_mtime_ns)
    if key not in _coverage_cache:
        rows = conn.execute(
            "SELECT source, MIN(timestamp), MAX(timestamp) FROM line_availability GROUP BY source"
        ).fetchall()
        _coverage_cache.clear()
        _coverage_cache[key] = {source: (first, last) for source, first, last in rows}
    return _coverage_cache[key]


def parse_timestamp(value: str) -> datetime:
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1]
    return datetime.fromisoformat(normalized.replace(" ", "T"))


def sqlite_timestamp(value: str) -> str:
    return parse_timestamp(value).strftime("%Y-%m-%d %H:%M:%S")


def get_network_state_from_db(timestamp: str, db_path: Path) -> dict:
    require_database(db_path)

    instant = sqlite_timestamp(timestamp)

    with closing(connect(db_path)) as conn:
        coverage = get_coverage(conn, db_path)
        stations = conn.execute(
            "SELECT name, latitude, longitude FROM stations ORDER BY name"
        ).fetchall()
        lines = conn.execute(
            "SELECT name, station_a, station_b, circuit FROM lines ORDER BY name"
        ).fetchall()

        if not coverage:
            raise DatabaseNotReady(f"Base vide ({db_path}) : {SETUP_HINT}.")

        instant_text = instant
        matching_sources = []
        for source_name, (minimum, maximum) in coverage.items():
            if minimum is not None and maximum is not None and minimum <= instant_text <= maximum:
                matching_sources.append(source_name)

        if not matching_sources:
            periods = ", ".join(f"{name} du {first} au {last}" for name, (first, last) in sorted(coverage.items()))
            raise ValueError(f"Date hors des périodes couvertes par la base ({periods})")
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
    require_database(db_path)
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
    require_database(db_path)
    with closing(connect(db_path)) as conn:
        rows = conn.execute(
            "SELECT line, number, text FROM line_constraints ORDER BY line, number"
        ).fetchall()
    return [
        {"line_id": line_id, "order": number, "number": number, "text": text}
        for line_id, number, text in rows
    ]


def get_network_topology_from_db(db_path: Path) -> dict:
    require_database(db_path)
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


_events_cache: dict[tuple[str, int, str], list[dict]] = {}


def get_outage_events_from_db(source: str, db_path: Path) -> list[dict]:
    """Épisodes de coupure d'une source (« histo » ou « prev »), avec les postes isolés à leur début."""
    require_database(db_path)
    key = (str(db_path.resolve()), db_path.stat().st_mtime_ns, source)
    if key not in _events_cache:
        with closing(connect(db_path)) as conn:
            rows = conn.execute(
                "SELECT line, timestamp FROM line_availability WHERE source = ? AND available = 0 "
                "ORDER BY line, timestamp",
                (source,),
            ).fetchall()
        topology = get_network_topology_from_db(db_path)
        episodes = outage_episodes((line, parse_timestamp(ts)) for line, ts in rows)
        _events_cache.clear()
        _events_cache[key] = with_isolation(episodes, topology["stations"], topology["lines"])
    return _events_cache[key]


def get_periods_from_db(db_path: Path) -> dict[str, tuple[str, str]]:
    """{source: (premier horodatage, dernier horodatage)} : périodes couvertes par la base."""
    require_database(db_path)
    with closing(connect(db_path)) as conn:
        return get_coverage(conn, db_path)
