"""Conventions de nommage des lignes : 'PosteA-PosteB', suffixe '_A'/'_B' pour les circuits."""

import re

LINE_RE = re.compile(r"^(?P<a>[^-]+)-(?P<b>[^_]+)(?:_(?P<circuit>\w+))?$")


def split_line(name: str) -> tuple[str, str, str | None]:
    """Découpe 'PosteA-PosteB_X' en (PosteA, PosteB, X). X vaut None sans suffixe."""
    m = LINE_RE.match(name)
    if not m:
        raise ValueError(f"Nom de ligne inattendu : {name!r}")
    return m["a"], m["b"], m["circuit"]


def join_line(a: str, b: str, circuit: str | None) -> str:
    """Opération inverse de split_line."""
    return f"{a}-{b}" + (f"_{circuit}" if circuit else "")


def apply_station_names(payload: dict, names: dict[str, str]) -> dict:
    """Remplace le champ name des postes par leur nom réel ; l'identifiant id ne change pas."""
    for station in payload.get("stations", []):
        station["name"] = names.get(station["id"], station["id"])
    return payload
