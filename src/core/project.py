"""Projet de réseau : postes et lignes ajoutés virtuellement, validés avant toute analyse.

Le projet vient de l'interface (texte JSON). Rien n'est écrit en base : il sert à l'analyse N-1
et au rapport Word. Les éléments « physiques » sont intégrés à la base par scripts/import_data.py.
"""
import json
import re
from collections.abc import Mapping

STATION_ID = re.compile(r"^V\d{1,3}$")
STATION_NAME = re.compile(r"^[\w .,'’()·/-]{1,60}$")


def parse_virtual_stations(raw: str, limits: Mapping) -> list[dict]:
    """Postes virtuels : JSON [{"id": "V1", "name": ..., "lat": ..., "lon": ...}] ; ValueError si invalide."""
    if not raw or not raw.strip():
        return []
    if len(raw) > 8000:
        raise ValueError("projet trop volumineux")
    try:
        items = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError("postes virtuels : JSON invalide") from error
    if not isinstance(items, list):
        raise ValueError("postes virtuels : liste attendue")
    if len(items) > limits["max_stations"]:
        raise ValueError(f"au plus {limits['max_stations']} postes virtuels")
    (lat_min, lat_max), (lon_min, lon_max) = limits["bounds"]["lat"], limits["bounds"]["lon"]
    result, seen = [], set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("poste virtuel : objet attendu")
        station_id, name = str(item.get("id", "")), str(item.get("name", "")).strip()
        if not STATION_ID.match(station_id):
            raise ValueError(f"identifiant de poste virtuel invalide (attendu V1, V2…) : {station_id[:20]}")
        if station_id in seen:
            raise ValueError(f"poste virtuel en double : {station_id}")
        if not STATION_NAME.match(name):
            raise ValueError(f"nom du poste {station_id} invalide (1 à 60 caractères simples)")
        try:
            lat, lon = float(item.get("lat")), float(item.get("lon"))
        except (TypeError, ValueError) as error:
            raise ValueError(f"coordonnées du poste {station_id} invalides") from error
        if not (lat_min <= lat <= lat_max and lon_min <= lon <= lon_max):
            raise ValueError(f"poste {station_id} hors de la zone du réseau")
        seen.add(station_id)
        result.append({"id": station_id, "name": name, "latitude": lat, "longitude": lon})
    return result
