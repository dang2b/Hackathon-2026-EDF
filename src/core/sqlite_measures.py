"""Mesures lues dans la base : transits des lignes et charges des postes en antenne.

Formats identiques à ceux du mode démo de l'interface (web/js/demo-engine.js), pour que
l'interface affiche la même chose quelle que soit la source.
"""

from contextlib import closing
from pathlib import Path

from src.core.sqlite_state import require_database, sqlite_timestamp
from src.db import connect

WEEKS_PER_YEAR = 52


def get_transits_from_db(timestamp: str, db_path: Path) -> dict:
    """Transit (MW) de chaque ligne à l'heure t. Vide hors de la période des transits (2025).

    Lève ValueError si l'instant est mal formé.
    """
    require_database(db_path)
    instant = sqlite_timestamp(timestamp)
    with closing(connect(db_path)) as conn:
        rows = conn.execute(
            "SELECT line, power_mw FROM line_power WHERE timestamp = ? ORDER BY line",
            (instant,),
        ).fetchall()
    return {
        "timestamp": instant,
        "transits": {line: power for line, power in rows if power is not None},
    }


def get_antenna_stations_from_db(db_path: Path) -> dict:
    """Pour chaque poste en antenne : limites de reprise N-2 (hiver, été) et charge des 52 semaines.

    {poste: {"winter_limit": float | None, "summer_limit": float | None,
             "weekly_load": [52 valeurs, None si absente]}}
    """
    require_database(db_path)
    with closing(connect(db_path)) as conn:
        loads = conn.execute(
            "SELECT station, week, load_mw FROM station_load ORDER BY station, week"
        ).fetchall()
        limits = conn.execute(
            "SELECT station, season, limit_mw FROM station_backup_limit"
        ).fetchall()

    stations: dict[str, dict] = {}

    def entry(station: str) -> dict:
        return stations.setdefault(station, {
            "winter_limit": None,
            "summer_limit": None,
            "weekly_load": [None] * WEEKS_PER_YEAR,
        })

    for station, week, load in loads:
        if 1 <= week <= WEEKS_PER_YEAR:
            entry(station)["weekly_load"][week - 1] = load
    for station, season, limit in limits:
        entry(station)["winter_limit" if season == "hiver" else "summer_limit"] = limit
    return stations
