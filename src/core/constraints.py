from typing import Iterable, Mapping


def get_constraints(line_id: str, constraints: Iterable[Mapping]) -> list[Mapping]:
    matches = [item for item in constraints if item["line_id"] == line_id]
    return sorted(matches, key=lambda item: item.get("order", 0))
