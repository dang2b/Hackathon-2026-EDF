"""Lecture du fichier de configuration (config/config.yaml)."""

import csv
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config" / "config.yaml"


def load_config(path: Path = DEFAULT_CONFIG) -> dict:
    """Charge la configuration YAML."""
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve(relative: str) -> Path:
    """Convertit un chemin de la configuration en chemin absolu."""
    return ROOT / relative


HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def validate_display(display: dict) -> None:
    """Vérifie la section display ; lève ValueError avec un message lisible sinon."""
    errors = []

    def check_color(where: str, value) -> None:
        if not isinstance(value, str) or not HEX_COLOR.match(value):
            errors.append(f"{where} : couleur {value!r} invalide (format attendu #RRGGBB)")

    for group in ("line_states", "n1", "diff"):
        for key, entry in display.get(group, {}).items():
            if not entry.get("label"):
                errors.append(f"display.{group}.{key} : libellé manquant")
            check_color(f"display.{group}.{key}", entry.get("color"))
    check_color("display.stations", display.get("stations", {}).get("color"))

    ids = [layer.get("id") for layer in display.get("layers", [])]
    if len(ids) != len(set(ids)):
        errors.append("display.layers : identifiants de couches en double")

    if errors:
        raise ValueError("Configuration invalide :\n- " + "\n- ".join(errors))


def load_display(path: Path = DEFAULT_CONFIG) -> dict:
    """Section display de la configuration, validée. À servir tel quel à l'interface."""
    display = load_config(path)["display"]
    validate_display(display)
    return display


def load_station_names(path: Path | None = None) -> dict[str, str]:
    """Noms réels des postes : {identifiant PosteNN: nom affiché}.

    Fichier CSV à deux colonnes (poste, nom), chemin lu dans paths.station_names.
    Fichier absent ou nom vide : le poste garde son identifiant.
    """
    if path is None:
        relative = load_config()["paths"].get("station_names")
        if not relative:
            return {}
        path = resolve(relative)
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(handle)
        if rows.fieldnames is None or not {"poste", "nom"} <= set(rows.fieldnames):
            raise ValueError(f"Configuration invalide : {path} doit avoir les colonnes poste,nom")
        names = {}
        for row in rows:
            station, name = (row["poste"] or "").strip(), (row["nom"] or "").strip()
            if station and name:
                names[station] = name
    return names
