"""Télécharge les données open data d'EDF en Corse utilisées par le prototype.

À lancer à la main, connecté, pour rafraîchir data/open_data/. Le prototype n'appelle
jamais internet : il lit seulement la copie enregistrée dans le dépôt.

Source : portail Open Data du groupe EDF (opendata.edf.fr), jeu « Capacités d'accueil
du réseau - Corse », EDF SEI, Licence Ouverte / Open Licence version 2.0.

    python scripts/fetch_open_data.py
"""
import csv
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import load_config, resolve  # noqa: E402

API = "https://opendata.edf.fr/data-fair/api/v1/datasets/g2wxe-03pfyiy5x7l7573w9l/lines"
FIELDS = [
    "poste",
    "date_de_la_mise_a_jour",
    "capacite_dinjection_sur_le_reseau_htb",
    "capacite_transformation_hors_fa_et_capacite_restante_s2renrs3renr",
    "puissance_totale_en_file_dattente_hta",
    "capacite_reservee_s2renrs3renr",
    "capacite_restante_s2renrs3renr",
]


def fetch_capacities() -> list[dict]:
    url = f"{API}?size=1000&select={','.join(FIELDS)}"
    with urllib.request.urlopen(url, timeout=60) as response:
        rows = json.load(response)["results"]
    return sorted(({key: row.get(key) for key in FIELDS} for row in rows), key=lambda row: row["poste"])


def main() -> None:
    rows = fetch_capacities()
    target = resolve(load_config()["paths"]["open_data_capacities"])
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} postes sources écrits dans {target}")


if __name__ == "__main__":
    main()
