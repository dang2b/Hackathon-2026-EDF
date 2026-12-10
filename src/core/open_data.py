"""Open data EDF Corse rattaché aux postes du réseau (copie locale, aucun appel réseau).

Capacités d'accueil des postes sources : portail Open Data du groupe EDF, jeu
« Capacités d'accueil du réseau - Corse », EDF SEI, Licence Ouverte 2.0.
Le lien entre un identifiant PosteNN et un poste source se fait par la colonne
poste_source de config/noms_postes.csv.
"""
import csv
from pathlib import Path

SOURCE = "Open Data EDF Corse : Capacités d'accueil du réseau (Licence Ouverte 2.0)"


def _number(value: str) -> float | None:
    try:
        return round(float(value), 1)
    except (TypeError, ValueError):
        return None


def load_station_capacities(capacities_path: Path, names_path: Path) -> dict[str, dict]:
    """Capacités d'accueil par identifiant de poste : {PosteNN: {...}}. Fichiers absents : {}."""
    if not capacities_path.exists() or not names_path.exists():
        return {}
    with capacities_path.open(encoding="utf-8", newline="") as handle:
        by_source = {row["poste"]: row for row in csv.DictReader(handle)}
    with names_path.open(encoding="utf-8", newline="") as handle:
        links = {row["poste"]: (row.get("poste_source") or "").strip() for row in csv.DictReader(handle)}
    capacities = {}
    for station, source_name in links.items():
        row = by_source.get(source_name)
        if not row:
            continue
        capacities[station] = {
            "poste_source": source_name,
            "date_mise_a_jour": row["date_de_la_mise_a_jour"],
            "injection_htb": row["capacite_dinjection_sur_le_reseau_htb"],
            "capacite_transformation_mw": _number(row["capacite_transformation_hors_fa_et_capacite_restante_s2renrs3renr"]),
            "file_attente_hta_mw": _number(row["puissance_totale_en_file_dattente_hta"]),
            "capacite_reservee_mw": _number(row["capacite_reservee_s2renrs3renr"]),
            "capacite_restante_mw": _number(row["capacite_restante_s2renrs3renr"]),
            "source": SOURCE,
        }
    return capacities
