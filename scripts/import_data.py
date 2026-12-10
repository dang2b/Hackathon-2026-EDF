"""Importe les données du réseau dans la base SQLite.

La source est soit le classeur de référence (.xlsx), soit le dossier du jeu de démo
(un CSV par feuille, même structure). Par défaut : le jeu de démo.

Étapes :
1. lecture de la source (adaptateur : seul endroit qui connaît le format) ;
2. mise en forme : feuilles horaires passées au format long, matrice des postes
   antenne restructurée ;
3. contrôles de cohérence (avertissements, sans bloquer l'import) ;
   ajout des éléments « physiques » du projet de réseau (paths.network_additions), s'il existe ;
4. écriture dans la base, en une transaction, par requêtes paramétrées.
   Les tables sont vidées puis remplies : relancer l'import ne crée pas de doublons.

Usage : python scripts/import_data.py [--source CLASSEUR_OU_DOSSIER] [--db CHEMIN] [--ajouts FICHIER_JSON]
"""

import argparse
import csv
import json
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import load_config, resolve  # noqa: E402
from src.db import connect, create_schema  # noqa: E402
from src.core.project import parse_virtual_stations  # noqa: E402
from src.naming import split_line  # noqa: E402

SHEETS = [
    "postes", "lignes", "lignes_dispo_histo", "lignes_dispo_prev", "evenements_prev",
    "lignes_puissance_histo", "contraintes_texte", "contrainte_postes_antenne",
]
ANTENNA_SHEET = "contrainte_postes_antenne"
# Structure de la feuille antenne (lignes indexées à 0).
ANTENNA_WINTER_ROW, ANTENNA_SUMMER_ROW, ANTENNA_NAMES_ROW, ANTENNA_FIRST_WEEK_ROW = 1, 2, 3, 4

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

# Ordre d'écriture : les tables référencées avant celles qui les référencent.
TABLE_COLUMNS = {
    "stations": ["name", "latitude", "longitude"],
    "lines": ["name", "station_a", "station_b", "circuit"],
    "line_availability": ["timestamp", "line", "source", "available"],
    "line_power": ["timestamp", "line", "power_mw"],
    "outage_events": ["line", "outage_begin", "outage_end", "duration_h"],
    "line_constraints": ["line", "number", "text"],
    "station_load": ["station", "week", "load_mw"],
    "station_backup_limit": ["station", "season", "limit_mw"],
}


# --- 1. Lecture (adaptateur) -------------------------------------------------

def read_source(source: Path) -> dict[str, pd.DataFrame]:
    """Lit le classeur ou le dossier de CSV. Renvoie un DataFrame par feuille.

    La feuille antenne est lue sans en-tête (grille brute) ; les autres avec en-tête.
    """
    if source.is_dir():
        def read(sheet, **kw):
            return pd.read_csv(source / f"{sheet}.csv", **kw)
    elif source.suffix.lower() in (".xlsx", ".xls"):
        def read(sheet, **kw):
            return pd.read_excel(source, sheet_name=sheet, **kw)
    else:
        raise ValueError(f"Source non reconnue : {source} (dossier de CSV ou classeur .xlsx attendu)")
    return {s: read(s, header=None) if s == ANTENNA_SHEET else read(s) for s in SHEETS}


# --- 2. Mise en forme --------------------------------------------------------

def to_text_time(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series).dt.strftime(TIME_FORMAT)


def build_lines(lignes: pd.DataFrame) -> pd.DataFrame:
    parts = [split_line(name) for name in lignes["name"]]
    return pd.DataFrame({
        "name": lignes["name"],
        "station_a": [p[0] for p in parts],
        "station_b": [p[1] for p in parts],
        "circuit": [p[2] for p in parts],
    })


def build_stations(postes: pd.DataFrame, required: set[str]) -> tuple[pd.DataFrame, list[str]]:
    """Postes de la feuille, plus ceux cités ailleurs mais absents (sans coordonnées)."""
    stations = postes.rename(columns={"Latitude": "latitude", "Longitude": "longitude"})
    missing = sorted(required - set(stations["name"]))
    extra = pd.DataFrame({"name": missing, "latitude": None, "longitude": None})
    return pd.concat([stations, extra], ignore_index=True), missing


def wide_to_long(wide: pd.DataFrame, value_name: str) -> pd.DataFrame:
    """Une colonne par ligne -> trois colonnes (timestamp, line, valeur)."""
    long = wide.melt(id_vars="timestamp", var_name="line", value_name=value_name)
    long["timestamp"] = to_text_time(long["timestamp"])
    return long


def build_antenna(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Restructure la matrice antenne en (consommation par semaine, limites de reprise)."""
    names = raw.iloc[ANTENNA_NAMES_ROW, 1:]
    columns = names[names.notna()].index
    station_names = names[columns].astype(str).tolist()

    weeks = raw.iloc[ANTENNA_FIRST_WEEK_ROW:, [0, *columns]]
    weeks.columns = ["week", *station_names]
    weeks = weeks.dropna(subset=["week"])
    load = weeks.melt(id_vars="week", var_name="station", value_name="load_mw")
    load["week"] = pd.to_numeric(load["week"]).astype(int)
    load["load_mw"] = pd.to_numeric(load["load_mw"], errors="coerce")

    limits = pd.DataFrame({
        "station": station_names * 2,
        "season": ["hiver"] * len(columns) + ["ete"] * len(columns),
        "limit_mw": pd.to_numeric(pd.concat([raw.iloc[ANTENNA_WINTER_ROW, columns],
                                             raw.iloc[ANTENNA_SUMMER_ROW, columns]]),
                                  errors="coerce").tolist(),
    })
    return load[["station", "week", "load_mw"]], limits


def build_tables(sheets: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], list[str]]:
    """Construit le contenu de chaque table. Renvoie aussi les avertissements."""
    warnings = []
    lines = build_lines(sheets["lignes"])
    load, limits = build_antenna(sheets[ANTENNA_SHEET])

    required = set(lines["station_a"]) | set(lines["station_b"]) | set(load["station"])
    stations, missing = build_stations(sheets["postes"], required)
    if missing:
        warnings.append(f"{len(missing)} poste(s) sans coordonnées ajouté(s) : {', '.join(missing)}")

    availability = pd.concat([
        wide_to_long(sheets["lignes_dispo_histo"], "available").assign(source="histo"),
        wide_to_long(sheets["lignes_dispo_prev"], "available").assign(source="prev"),
    ])
    power = wide_to_long(sheets["lignes_puissance_histo"], "power_mw")

    events = sheets["evenements_prev"].rename(columns={"name": "line"})
    for col in ("outage_begin", "outage_end"):
        events[col] = to_text_time(events[col])

    constraints = sheets["contraintes_texte"].rename(
        columns={"constraint number": "number", "texte": "text"})

    tables = {
        "stations": stations, "lines": lines, "line_availability": availability,
        "line_power": power, "outage_events": events, "line_constraints": constraints,
        "station_load": load, "station_backup_limit": limits,
    }
    return {name: tables[name][cols] for name, cols in TABLE_COLUMNS.items()}, warnings


# --- 3. Contrôles de cohérence -----------------------------------------------

def check_events(events: pd.DataFrame, availability: pd.DataFrame) -> list[str]:
    """Durées annoncées et indisponibilité prévisionnelle des travaux."""
    warnings = []
    begin, end = pd.to_datetime(events["outage_begin"]), pd.to_datetime(events["outage_end"])
    hours = (end - begin).dt.total_seconds() / 3600
    # Tolérance d'une heure : la durée source compte les heures bornes incluses.
    bad = events[(hours - events["duration_h"]).abs() > 1]
    if len(bad):
        warnings.append(f"{len(bad)} travaux avec une durée incohérente avec leurs dates")

    prev = availability[availability["source"] == "prev"]
    unavailable = set(zip(prev.loc[prev["available"] == 0, "line"], prev.loc[prev["available"] == 0, "timestamp"]))
    not_down = 0
    for line, b, e in zip(events["line"], begin, end):
        hours_range = pd.date_range(b.ceil("h"), e, freq="h").strftime(TIME_FORMAT)
        if not any((line, t) in unavailable for t in hours_range):
            not_down += 1
    if not_down:
        warnings.append(f"{not_down} travaux sans indisponibilité correspondante dans lignes_dispo_prev")
    return warnings


# --- 3 bis. Projet de réseau : éléments rendus « physiques » dans l'interface ---

def apply_additions(tables: dict[str, pd.DataFrame], additions: dict, limits: dict) -> tuple[dict[str, str], list[str]]:
    """Ajoute aux tables les postes et lignes physiques d'un projet exporté par l'interface (format htb-projet).

    Chaque poste V1, V2… reçoit le premier identifiant PosteNN libre, dans l'ordre de son numéro :
    relancer l'import avec le même fichier donne les mêmes identifiants. Une nouvelle ligne est disponible
    à toutes les heures déjà présentes (historique et prévisionnel). Les éléments virtuels sont ignorés.
    Renvoie {nouvel identifiant: nom} et les avertissements.
    """
    warnings = []
    if additions.get("format") != "htb-projet":
        raise ValueError("fichier d'ajouts : format htb-projet attendu")
    physical = [s for s in additions.get("stations", []) if s.get("physical")]
    stations = parse_virtual_stations(json.dumps(physical), limits)
    lines = [l for l in additions.get("lines", []) if l.get("physical")]
    ignored = len(additions.get("stations", [])) - len(physical) + len(additions.get("lines", [])) - len(lines)
    if ignored:
        warnings.append(f"{ignored} élément(s) virtuel(s) du projet ignoré(s) : seuls les éléments physiques sont intégrés")

    existing = set(tables["stations"]["name"])
    numbers = [int(m.group(1)) for n in existing if (m := re.fullmatch(r"Poste(\d+)", str(n)))]
    next_number = max(numbers, default=0) + 1
    ids, names = {}, {}
    for station in sorted(stations, key=lambda s: int(s["id"][1:])):
        new_id = f"Poste{next_number}"
        next_number += 1
        ids[station["id"]] = new_id
        names[new_id] = station["name"]
    new_stations = pd.DataFrame([
        {"name": ids[s["id"]], "latitude": s["latitude"], "longitude": s["longitude"]} for s in stations
    ], columns=TABLE_COLUMNS["stations"])

    known = existing | set(ids.values())
    line_names = set(tables["lines"]["name"])
    new_lines = []
    for line in lines:
        if line.get("replaces"):
            warnings.append(f"modification du tracé de {line['replaces']} non intégrée : à reporter dans la source")
            continue
        a, b = ids.get(line["from"], line["from"]), ids.get(line["to"], line["to"])
        if a not in known or b not in known or a == b:
            raise ValueError(f"ligne du projet invalide : {line['from']}-{line['to']}")
        name = f"{a}-{b}"
        if name in line_names or f"{b}-{a}" in line_names:
            raise ValueError(f"ligne du projet déjà présente dans le réseau : {name}")
        line_names.add(name)
        new_lines.append({"name": name, "station_a": a, "station_b": b, "circuit": None})

    hours = tables["line_availability"][["timestamp", "source"]].drop_duplicates()
    availability = [hours.assign(line=l["name"], available=1) for l in new_lines]
    tables["stations"] = pd.concat([tables["stations"], new_stations], ignore_index=True)
    tables["lines"] = pd.concat([tables["lines"], pd.DataFrame(new_lines, columns=TABLE_COLUMNS["lines"])], ignore_index=True)
    if availability:
        tables["line_availability"] = pd.concat([tables["line_availability"], *availability], ignore_index=True)[TABLE_COLUMNS["line_availability"]]
    return names, warnings


def add_station_names(path: Path, names: dict[str, str]) -> list[str]:
    """Ajoute au fichier des noms (paths.station_names) les noms des postes intégrés qui n'y sont pas."""
    if not names:
        return []
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline=""))) if path.exists() else []
    fields = list(rows[0].keys()) if rows else ["poste", "nom", "poste_source"]
    present = {r["poste"]: r["nom"] for r in rows}
    warnings, added = [], []
    for station_id, name in names.items():
        if station_id in present:
            if present[station_id] != name:
                warnings.append(f"{station_id} a déjà le nom « {present[station_id]} » dans {path.name} : non modifié")
            continue
        added.append({**{f: "" for f in fields}, "poste": station_id, "nom": name})
    if added:
        with path.open("a", encoding="utf-8", newline="") as handle:
            csv.DictWriter(handle, fieldnames=fields).writerows(added)
        warnings.append(f"{len(added)} nom(s) de poste ajouté(s) à {path.name}")
    return warnings


# --- 4. Écriture -------------------------------------------------------------

def write_tables(conn: sqlite3.Connection, tables: dict[str, pd.DataFrame]) -> None:
    """Vide puis remplit les tables, en une transaction, par requêtes paramétrées."""
    create_schema(conn)
    with conn:
        for name in reversed(TABLE_COLUMNS):
            conn.execute(f"DELETE FROM {name}")  # noms de tables internes, pas d'entrée utilisateur
        for name, cols in TABLE_COLUMNS.items():
            df = tables[name].astype(object).where(tables[name].notna(), None)
            placeholders = ", ".join("?" * len(cols))
            conn.executemany(f"INSERT INTO {name} ({', '.join(cols)}) VALUES ({placeholders})",
                             df.itertuples(index=False, name=None))


def import_data(source: Path, db: Path, additions: Path | None = None,
                names_path: Path | None = None) -> tuple[dict[str, int], list[str]]:
    """Importe `source` dans `db`, plus les éléments physiques du projet `additions` s'il existe.

    Renvoie le nombre de lignes par table et les avertissements.
    """
    tables, warnings = build_tables(read_source(source))
    warnings += check_events(tables["outage_events"], tables["line_availability"])
    if additions is not None and additions.exists():
        names, more = apply_additions(tables, json.loads(additions.read_text(encoding="utf-8")),
                                      load_config()["analysis"]["project"])
        warnings += more
        if names_path is not None:
            warnings += add_station_names(names_path, names)
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(db)
    try:
        write_tables(conn, tables)
    finally:
        conn.close()
    return {name: len(df) for name, df in tables.items()}, warnings


def main() -> None:
    cfg = load_config()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=resolve(cfg["paths"]["demo_dir"]),
                        help="classeur .xlsx ou dossier de CSV (défaut : jeu de démo)")
    parser.add_argument("--db", type=Path, default=resolve(cfg["paths"]["database"]))
    parser.add_argument("--ajouts", type=Path, default=resolve(cfg["paths"]["network_additions"]),
                        help="projet de réseau exporté par l'interface (éléments physiques intégrés s'il existe)")
    args = parser.parse_args()

    counts, warnings = import_data(args.source, args.db, args.ajouts, resolve(cfg["paths"]["station_names"]))
    print(f"Import de {args.source} dans {args.db}")
    for name, n in counts.items():
        print(f"  {name:<22} {n:>9} lignes")
    for w in warnings:
        print(f"  Attention : {w}")


if __name__ == "__main__":
    main()
