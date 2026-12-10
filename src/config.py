"""Lecture du fichier de configuration (config/config.yaml)."""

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
