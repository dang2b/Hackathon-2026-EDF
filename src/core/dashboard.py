"""Tableau de bord d'une période : coupures, postes isolés, lignes critiques, capacités de reprise.

L'état du réseau ne change qu'au début ou à la fin d'une coupure : la période est découpée en
intervalles entre ces instants (et les débuts de mois), et l'analyse N-1 est faite une fois par
intervalle, pondérée par sa durée. Pur Python, sans base ni API.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta

from src.core.n1 import analyze_n1

HOUR = timedelta(hours=1)
ISO = "%Y-%m-%dT%H:%M:%S"
WEEKS = 52


def _month_starts(start: datetime, end: datetime) -> list[datetime]:
    out, m = [], datetime(start.year, start.month, 1)
    while m <= end:
        if m > start:
            out.append(m)
        m = datetime(m.year + (m.month == 12), m.month % 12 + 1, 1)
    return out


def build_dashboard(
    episodes: list[dict],
    stations: Iterable[Mapping],
    lines: Iterable[Mapping],
    start: datetime,
    end: datetime,
    antenna: Mapping[str, Mapping] | None = None,
    winter_months: Iterable[int] = (1, 2, 3, 10, 11, 12),
) -> dict:
    """Indicateurs de la période [start, end] (heures incluses).

    episodes : sortie de src.core.events.outage_episodes (start et end inclus, au format ISO).
    Une coupure à cheval sur une borne est tronquée à la période : seules ses heures dans [start, end] comptent.
    """
    stations, lines = list(stations), list(lines)
    eps = []
    for e in episodes:
        s, f = max(datetime.fromisoformat(e["start"]), start), min(datetime.fromisoformat(e["end"]), end)
        if s <= f:
            eps.append({**e, "start": s.strftime(ISO), "end": f.strftime(ISO), "hours": int((f - s) / HOUR) + 1, "_s": s, "_e": f})
    stop = end + HOUR
    cuts = {start, stop, *_month_starts(start, end)}
    for e in eps:
        cuts.update(t for t in (e["_s"], e["_e"] + HOUR) if start < t < stop)
    cuts = sorted(cuts)

    monthly = defaultdict(lambda: {"line_hours_out": 0, "hours_with_outage": 0, "hours_with_isolation": 0, "episodes": 0})
    station_hours, station_runs, line_critical = defaultdict(int), defaultdict(int), defaultdict(int)
    hours_out = hours_iso = 0
    critical_hours = 0
    peak = (0, None)
    previous: set[str] = set()
    for a, b in zip(cuts, cuts[1:]):
        hours = int((b - a) / HOUR)
        active = {e["line_id"] for e in eps if e["_s"] <= a <= e["_e"]}
        result = analyze_n1(stations, lines, out_of_service_line_ids=active) if active else {"isolated_stations": [], "risks": None}
        isolated = set(result["isolated_stations"])
        month = monthly[a.strftime("%Y-%m")]
        month["line_hours_out"] += hours * len(active)
        if active:
            hours_out += hours
            month["hours_with_outage"] += hours
        if isolated:
            hours_iso += hours
            month["hours_with_isolation"] += hours
        for s in isolated:
            station_hours[s] += hours
            station_runs[s] += s not in previous
        risks = result["risks"] if result["risks"] is not None else analyze_n1(stations, lines)["risks"]
        critical_hours += hours * len(risks)
        for r in risks:
            line_critical[r["line_id"]] += hours
        if len(active) > peak[0]:
            peak = (len(active), a.strftime(ISO))
        previous = isolated

    by_line = defaultdict(lambda: {"episodes": 0, "hours": 0, "longest_h": 0, "longest_start": None})
    for e in eps:
        month = monthly[e["_s"].strftime("%Y-%m")]
        month["episodes"] += 1
        item = by_line[e["line_id"]]
        item["episodes"] += 1
        item["hours"] += e["hours"]
        if e["hours"] > item["longest_h"]:
            item["longest_h"], item["longest_start"] = e["hours"], e["start"]

    total_hours = int((stop - start) / HOUR)
    return {
        "start": start.strftime(ISO),
        "end": end.strftime(ISO),
        "hours": total_hours,
        "weeks": len(_weeks_in(start.year, start, end)),
        "kpis": {
            "episodes": len(eps),
            "line_hours_out": sum(e["hours"] for e in eps),
            "mean_episode_h": round(sum(e["hours"] for e in eps) / len(eps), 1) if eps else 0,
            "hours_with_outage": hours_out,
            "hours_with_isolation": hours_iso,
            "stations_isolated": len(station_hours),
            "max_simultaneous": peak[0],
            "max_simultaneous_at": peak[1],
            "mean_critical_lines": round(critical_hours / total_hours, 1) if total_hours else 0,
        },
        "monthly": [{"month": m, **v} for m, v in sorted(monthly.items())],
        "lines": sorted(({"line_id": k, **v} for k, v in by_line.items()), key=lambda x: (-x["hours"], x["line_id"])),
        "stations": sorted(
            ({"station": s, "hours_isolated": h, "times_isolated": station_runs[s]} for s, h in station_hours.items()),
            key=lambda x: (-x["hours_isolated"], x["station"]),
        ),
        "critical_lines": sorted(
            ({"line_id": k, "hours_critical": h} for k, h in line_critical.items()), key=lambda x: (-x["hours_critical"], x["line_id"])
        ),
        "backup": backup_deficits(antenna or {}, start.year, winter_months, start, end),
    }


def _weeks_in(year: int, start: datetime | None, end: datetime | None) -> list[int]:
    """Numéros (0 à 51) des semaines de l'année qui recoupent [start, end] ; toutes sans bornes."""
    out = []
    for w in range(WEEKS):
        first = datetime(year, 1, 1) + timedelta(days=7 * w)
        last = first + timedelta(days=7) - HOUR
        if (start is None or last >= start) and (end is None or first <= end):
            out.append(w)
    return out


def backup_deficits(
    antenna: Mapping[str, Mapping], year: int, winter_months: Iterable[int],
    start: datetime | None = None, end: datetime | None = None,
) -> list[dict]:
    """Postes dont la charge hebdomadaire dépasse la limite de reprise N-2 de la saison.

    Avec start et end, seules les semaines qui recoupent la période comptent.
    """
    winter = set(winter_months)
    weeks_in = set(_weeks_in(year, start, end))
    out = []
    for station, data in antenna.items():
        loads = data.get("weekly_load") or []
        weeks, worst = 0, (0.0, None)
        for w, load in enumerate(loads[:WEEKS]):
            if w not in weeks_in:
                continue
            month = (datetime(year, 1, 1) + timedelta(days=7 * w + 3)).month
            limit = data.get("winter_limit" if month in winter else "summer_limit")
            if load is None or limit is None or load <= limit:
                continue
            weeks += 1
            if load - limit > worst[0]:
                worst = (round(load - limit, 1), w + 1)
        if weeks:
            out.append({"station": station, "weeks_deficit": weeks, "max_deficit_mw": worst[0], "week_of_max": worst[1]})
    return sorted(out, key=lambda x: (-x["weeks_deficit"], -x["max_deficit_mw"], x["station"]))
