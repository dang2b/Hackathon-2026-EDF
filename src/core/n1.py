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
) -> dict:
    """Analyse topologique N-1 : postes isolés et risques par perte d'une seconde ligne."""
    station_ids = {station["id"] if "id" in station else station["name"] for station in stations}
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

    largest = largest_component(station_ids, available_lines)
    isolated = station_ids - largest

    risks = []
    for line in available_lines:
        line_id = line["line_id"]
        remaining = [item for item in available_lines if item["line_id"] != line_id]
        remaining_largest = largest_component(station_ids, remaining)
        affected = station_ids - remaining_largest
        if affected:
            risks.append({"line_id": line_id, "isolated_stations": sorted(affected)})

    return {
        "largest_component": sorted(largest),
        "isolated_stations": sorted(isolated),
        "already_open_lines": sorted(already_open),
        "risks": sorted(risks, key=lambda item: (-len(item["isolated_stations"]), item["line_id"])),
    }
