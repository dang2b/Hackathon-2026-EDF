"""Génère le jeu de démonstration anonymisé à partir du classeur de référence.

Le classeur fourni (data/raw/, jamais committé) est lu feuille par feuille, puis :
- un nom listé dans demo.station_aliases est remplacé par le poste existant qu'il désigne ;
- tout autre poste dont le nom ne suit pas le motif anonymisé (config demo.station_pattern)
  est renommé, partout où il apparaît ;
- un poste sans coordonnées reçoit des coordonnées inventées près de ses voisins ;
- les textes de contraintes sont remplacés par des textes fictifs ;
- les valeurs numériques sont arrondies.

Chaque feuille est écrite en CSV dans data/demo/, avec la même structure que la feuille
d'origine : l'import (scripts/import_data.py) lit donc indifféremment le classeur ou le
jeu de démo.

Usage : python scripts/make_demo.py [--source CLASSEUR] [--output DOSSIER]
"""

import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import load_config, resolve  # noqa: E402
from src.naming import join_line, split_line  # noqa: E402

# Feuilles au format large : une colonne timestamp, une colonne par ligne.
WIDE_SHEETS = ["lignes_dispo_histo", "lignes_dispo_prev", "lignes_puissance_histo"]
ANTENNA_SHEET = "contrainte_postes_antenne"
# Ligne (indexée à 0) de la feuille antenne qui contient les noms des postes.
ANTENNA_NAMES_ROW = 3

CONSTRAINT_TEMPLATES = [
    "Transit limité à {mw} MW sur {other} pendant la consignation.",
    "Poste {station} alimenté en antenne : surveiller la charge du transformateur TR{k}.",
    "Report de charge sur {other} : seuil d'alerte à {pct} % de l'intensité admissible.",
    "Manœuvre préalable : ouverture du disjoncteur DJ{k} au poste {station}.",
    "Jeu de barres {k} du poste {station} exploité en couplage ouvert.",
    "Production locale à limiter à {mw} MW côté {station}.",
]


def build_rename_map(stations: set[str], pattern: str, prefix: str) -> dict[str, str]:
    """Associe à chaque poste non anonymisé un nouveau nom PosteNN libre."""
    regex = re.compile(pattern)
    numbers = [int(re.sub(r"\D", "", s)) for s in stations if regex.match(s)]
    next_number = max(numbers, default=0) + 1
    rename = {}
    for station in sorted(s for s in stations if not regex.match(s)):
        rename[station] = f"{prefix}{next_number}"
        next_number += 1
    return rename


def rename_line(name: str, rename: dict[str, str]) -> str:
    a, b, circuit = split_line(name)
    return join_line(rename.get(a, a), rename.get(b, b), circuit)


def invent_coordinates(postes: pd.DataFrame, lines: list[str], station: str,
                       rng: np.random.Generator) -> tuple[float, float]:
    """Place un poste sans coordonnées près de ses voisins, avec un décalage aléatoire."""
    neighbours = set()
    for line in lines:
        a, b, _ = split_line(line)
        if station in (a, b):
            neighbours.add(b if a == station else a)
    known = postes[postes["name"].isin(neighbours)]
    lat, lon = known["Latitude"].mean(), known["Longitude"].mean()
    lat += rng.uniform(0.03, 0.08) * rng.choice([-1, 1])
    lon += rng.uniform(0.03, 0.08) * rng.choice([-1, 1])
    return round(lat, 4), round(lon, 4)


def fake_constraints(constraints: pd.DataFrame, lines: list[str],
                     rng: np.random.Generator) -> pd.Series:
    """Remplace les textes de contraintes par des textes fictifs et plausibles."""
    texts = []
    for line in constraints["line"]:
        a, b, _ = split_line(line)
        others = [l for l in lines if l != line and (a in split_line(l)[:2] or b in split_line(l)[:2])]
        template = CONSTRAINT_TEMPLATES[rng.integers(len(CONSTRAINT_TEMPLATES))]
        texts.append(template.format(
            mw=int(rng.integers(10, 60)),
            pct=int(rng.integers(80, 100)),
            k=int(rng.integers(1, 4)),
            station=rng.choice([a, b]),
            other=rng.choice(others) if others else line,
        ) + " (contrainte fictive)")
    return pd.Series(texts, index=constraints.index)


def make_demo(source: Path, output: Path, cfg: dict) -> dict[str, str]:
    """Écrit le jeu anonymisé dans `output` et renvoie la table de renommage."""
    demo_cfg = cfg["demo"]
    rng = np.random.default_rng(demo_cfg["seed"])
    decimals = demo_cfg["decimals"]

    sheets = pd.read_excel(source, sheet_name=None)
    antenna = pd.read_excel(source, sheet_name=ANTENNA_SHEET, header=None)

    postes = sheets["postes"]
    lines = list(sheets["lignes"]["name"])
    antenna_names = antenna.iloc[ANTENNA_NAMES_ROW, 1:].dropna().astype(str)

    stations = set(postes["name"]) | set(antenna_names)
    for line in lines:
        stations.update(split_line(line)[:2])
    aliases = {k: v for k, v in (demo_cfg.get("station_aliases") or {}).items() if k in stations}
    unknown = sorted(set(aliases.values()) - set(postes["name"]))
    if unknown:
        raise ValueError(f"demo.station_aliases désigne des postes absents de la feuille postes : {unknown}")
    stations -= set(aliases)
    rename = {**build_rename_map(stations, demo_cfg["station_pattern"], demo_cfg["station_prefix"]), **aliases}

    # Postes : ajout des postes sans coordonnées, puis renommage.
    missing = sorted(stations - set(postes["name"]))
    extra = [dict(zip(["name", "Latitude", "Longitude"],
                      [s, *invent_coordinates(postes, lines, s, rng)])) for s in missing]
    postes = pd.concat([postes, pd.DataFrame(extra)], ignore_index=True)
    postes["name"] = postes["name"].replace(rename)

    out = {"postes": postes}
    out["lignes"] = pd.DataFrame({"name": [rename_line(l, rename) for l in lines]})

    for sheet in WIDE_SHEETS:
        df = sheets[sheet].rename(columns=lambda c: c if c == "timestamp" else rename_line(c, rename))
        values = df.columns.drop("timestamp")
        df[values] = df[values].round(decimals)
        out[sheet] = df

    events = sheets["evenements_prev"].copy()
    events["name"] = events["name"].map(lambda l: rename_line(l, rename))
    out["evenements_prev"] = events

    constraints = sheets["contraintes_texte"].copy()
    constraints["line"] = constraints["line"].map(lambda l: rename_line(l, rename))
    constraints["texte"] = fake_constraints(constraints, out["lignes"]["name"].tolist(), rng)
    out["contraintes_texte"] = constraints

    antenna.iloc[ANTENNA_NAMES_ROW] = antenna.iloc[ANTENNA_NAMES_ROW].replace(rename)
    numeric = antenna.apply(pd.to_numeric, errors="coerce")
    antenna = antenna.where(numeric.isna(), numeric.round(decimals))

    output.mkdir(parents=True, exist_ok=True)
    for name, df in out.items():
        df.to_csv(output / f"{name}.csv", index=False)
    antenna.to_csv(output / f"{ANTENNA_SHEET}.csv", index=False, header=False)
    return rename


def main() -> None:
    cfg = load_config()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=resolve(cfg["paths"]["raw_workbook"]))
    parser.add_argument("--output", type=Path, default=resolve(cfg["paths"]["demo_dir"]))
    args = parser.parse_args()

    rename = make_demo(args.source, args.output, cfg)
    print(f"Jeu de démo écrit dans {args.output}")
    print(f"{len(rename)} poste(s) renommé(s) (table non affichée : elle contient des noms réels).")


if __name__ == "__main__":
    main()
