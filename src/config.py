"""Lecture du fichier de configuration (config/config.yaml)."""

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
