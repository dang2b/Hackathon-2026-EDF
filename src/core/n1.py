from collections import defaultdict, deque
from collections.abc import Iterable, Mapping


def connected_components(stations: Iterable[str], lines: Iterable[Mapping]) -> list[set[str]]:
    station_set = set(stations)
    adjacency = {station: set() for station in station_set}

    for line in lines:
        station_a = line.get("station_a", line.get("from"))
        station_b = line.get("station_b", line.get("to"))
        if station_a in station_set and station_b in station_set:
            adjacency[station_a].add(station_b)
            adjacency[station_b].add(station_a)

    components = []
    remaining = set(station_set)
    while remaining:
        start = remaining.pop()
        component = {start}
        queue = deque([start])
        while queue:
            station = queue.popleft()
            for neighbor in adjacency[station]:
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    component.add(neighbor)
                    queue.append(neighbor)
        components.append(component)

    return components


def largest_component(stations: Iterable[str], lines: Iterable[Mapping]) -> set[str]:
    components = connected_components(stations, lines)
    if not components:
        return set()
    return max(components, key=len)


def analyze_n1(
    stations: Iterable[Mapping],
    lines: Iterable[Mapping],
    open_line_ids: Iterable[str] | None = None,
    out_of_service_line_ids: Iterable[str] | None = None,
    added_lines: Iterable[Mapping] | None = None,
    added_stations: Iterable[str] | None = None,
) -> dict:
    """Analyse topologique N-1 : postes isolés et risques par perte d'une seconde ligne.

    added_lines : lignes ajoutées virtuellement (renforcement simulé), {"line_id", "station_a", "station_b"} ;
    elles comptent comme disponibles, et leur propre perte est analysée comme celle des autres.
    added_stations : identifiants de postes ajoutés virtuellement (projet), raccordés par added_lines.
    """
    station_ids = {station["id"] if "id" in station else station["name"] for station in stations}
    station_ids |= set(added_stations or [])
    open_ids = set(open_line_ids or [])
    out_ids = set(out_of_service_line_ids or [])

    available_lines = []
    already_open = []
    for line in lines:
        line_id = line.get("id", line.get("line_id", line.get("name")))
        normalized = {
            "line_id": line_id,
            "station_a": line.get("station_a", line.get("from")),
            "station_b": line.get("station_b", line.get("to")),
        }
        if line_id in out_ids:
            already_open.append(line_id)
        elif line_id in open_ids:
            already_open.append(line_id)
        else:
            available_lines.append(normalized)
    added_ids = set()
    for line in added_lines or []:
        added_ids.add(line["line_id"])
        available_lines.append({"line_id": line["line_id"], "station_a": line["station_a"], "station_b": line["station_b"]})

    largest = largest_component(station_ids, available_lines)
    isolated = station_ids - largest

    risks = []
    for line in available_lines:
        line_id = line["line_id"]
        remaining = [item for item in available_lines if item["line_id"] != line_id]
        remaining_largest = largest_component(station_ids, remaining)
        affected = largest - remaining_largest
        if affected:
            risk = {"line_id": line_id, "isolated_stations": sorted(affected)}
            if line_id in added_ids:
                risk["added"] = True
            risks.append(risk)

    return {
        "largest_component": sorted(largest),
        "isolated_stations": sorted(isolated),
        "already_open_lines": sorted(already_open),
        "risks": sorted(risks, key=lambda item: (-len(item["isolated_stations"]), item["line_id"])),
    }


ADDED_PREFIX = "+"


def added_line(station_a: str, station_b: str) -> dict:
    """Ligne ajoutée virtuellement entre deux postes ; identifiant « +PosteA-PosteB »."""
    return {"line_id": f"{ADDED_PREFIX}{station_a}-{station_b}", "station_a": station_a, "station_b": station_b}


def compare_risks(before: Mapping, after: Mapping) -> dict:
    """Effet d'un renforcement : postes qui ne sont plus isolés, risques supprimés ou réduits.

    before et after sont deux résultats d'analyze_n1 sur le même instant.
    """
    risks_after = {risk["line_id"]: set(risk["isolated_stations"]) for risk in after["risks"]}
    removed, reduced = [], []
    for risk in before["risks"]:
        stations = set(risk["isolated_stations"])
        remaining = risks_after.get(risk["line_id"], set())
        if not remaining:
            removed.append({"line_id": risk["line_id"], "isolated_stations": sorted(stations)})
        elif remaining < stations:
            reduced.append({
                "line_id": risk["line_id"],
                "isolated_stations": sorted(remaining),
                "no_longer_isolated": sorted(stations - remaining),
            })
    return {
        "reconnected_stations": sorted(set(before["isolated_stations"]) - set(after["isolated_stations"])),
        "removed_risks": removed,
        "reduced_risks": reduced,
        "risks_before": len(before["risks"]),
        "risks_after": len(after["risks"]),
    }
