"""Épisodes de coupure : chaque période continue où une ligne est indisponible.

Sert aux repères du curseur temporel de l'interface. Pur Python, sans base ni API :
l'entrée est la liste des heures d'indisponibilité, triée par ligne puis par heure.
"""

from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta

from src.core.n1 import analyze_n1

HOUR = timedelta(hours=1)
ISO = "%Y-%m-%dT%H:%M:%S"


def outage_episodes(unavailable_hours: Iterable[tuple[str, datetime]]) -> list[dict]:
    """Regroupe les heures indisponibles (ligne, heure) en épisodes continus.

    end : dernière heure indisponible (incluse) ; hours : nombre d'heures de l'épisode.
    """
    episodes: list[dict] = []
    current = None
    for line_id, hour in unavailable_hours:
        if current and current["line_id"] == line_id and hour == current["_last"] + HOUR:
            current["_last"] = hour
            continue
        current = {"line_id": line_id, "_start": hour, "_last": hour}
        episodes.append(current)
    return [
        {
            "line_id": e["line_id"],
            "start": e["_start"].strftime(ISO),
            "end": e["_last"].strftime(ISO),
            "hours": int((e["_last"] - e["_start"]) / HOUR) + 1,
        }
        for e in sorted(episodes, key=lambda e: (e["_start"], e["line_id"]))
    ]


def with_isolation(episodes: list[dict], stations: Iterable[Mapping], lines: Iterable[Mapping]) -> list[dict]:
    """Ajoute à chaque épisode les postes isolés au début de l'épisode.

    Toutes les lignes coupées à cette heure-là comptent (travaux simultanés compris).
    """
    stations, lines = list(stations), list(lines)
    result = []
    for episode in episodes:
        at = episode["start"]
        out = {e["line_id"] for e in episodes if e["start"] <= at <= e["end"]}
        isolated = analyze_n1(stations, lines, out_of_service_line_ids=out)["isolated_stations"]
        result.append({**episode, "isolated_stations": sorted(isolated)})
    return result
