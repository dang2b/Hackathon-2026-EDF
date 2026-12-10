"""Capacités de reprise : un poste qui perd son alimentation peut-il être secouru ?

Compare la charge du poste pour la semaine de l'instant étudié à sa limite de reprise
N-2 de la saison (feuille contrainte_postes_antenne). Pur Python, sans base ni API.
"""

from collections.abc import Iterable, Mapping
from datetime import datetime

WEEKS_PER_YEAR = 52


def week_index(instant: datetime) -> int:
    """Semaine de l'année, de 0 à 51 (même règle que l'interface)."""
    return min(WEEKS_PER_YEAR - 1, (instant.timetuple().tm_yday - 1) // 7)


def assess_backup(
    station_ids: Iterable[str],
    antenna: Mapping[str, Mapping],
    instant: datetime,
    winter_months: Iterable[int],
) -> list[dict]:
    """Pour chaque poste : charge de la semaine, limite de reprise et déficit éventuel.

    status : "secours complet" (charge ≤ limite), "secours partiel" (déficit > 0),
    "inconnu" (poste sans charge ou sans limite dans la source).
    """
    winter = instant.month in set(winter_months)
    season = "hiver" if winter else "été"
    week = week_index(instant)
    result = []
    for station in sorted(set(station_ids)):
        data = antenna.get(station) or {}
        loads = data.get("weekly_load") or []
        load = loads[week] if week < len(loads) else None
        limit = data.get("winter_limit" if winter else "summer_limit")
        if load is None or limit is None:
            deficit, status = None, "inconnu"
        else:
            deficit = round(max(0.0, load - limit), 1)
            status = "secours partiel" if deficit > 0 else "secours complet"
        result.append({
            "station": station, "week": week + 1, "season": season,
            "load_mw": load, "limit_mw": limit, "deficit_mw": deficit, "status": status,
        })
    return result
