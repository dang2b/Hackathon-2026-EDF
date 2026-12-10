"""Vérifie que l'installation du prototype est complète sur la machine.

Usage, depuis la racine du dépôt :

    python scripts/check_install.py            # vérifications + tests
    python scripts/check_install.py --no-tests # sans lancer pytest

N'utilise que la bibliothèque standard : le script doit tourner avant même
l'installation des dépendances, pour dire ce qui manque.
Code de sortie 0 si tout est bon, 1 sinon.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import platform
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# pandas 3 exige Python 3.11 au minimum.
MIN_PYTHON = (3, 11)

REQUIRED_PATHS = ["config/config.yaml", "data/demo", "requirements.txt"]


@dataclass
class Check:
    name: str
    ok: bool
    detail: str = ""


def parse_requirements(text: str) -> list[tuple[str, str]]:
    """Retourne les couples (paquet, version) des lignes « paquet==version »."""
    pins = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        match = re.fullmatch(r"([A-Za-z0-9_.\-]+)\s*==\s*([^\s;]+)", line)
        if match:
            pins.append((match.group(1), match.group(2)))
    return pins


def check_python(version: tuple[int, ...] = tuple(sys.version_info[:3])) -> Check:
    shown = ".".join(map(str, version))
    if version[:2] < MIN_PYTHON:
        need = ".".join(map(str, MIN_PYTHON))
        return Check("Python", False, f"{shown} trouvé, {need} minimum requis")
    return Check("Python", True, shown)


def check_venv() -> Check:
    active = sys.prefix != sys.base_prefix
    detail = sys.prefix if active else "aucun environnement virtuel actif (recommandé : .venv)"
    # Simple avertissement : on ne fait pas échouer la vérification pour ça.
    return Check("Environnement virtuel", True, detail if active else "attention : " + detail)


def check_package(name: str, expected: str) -> Check:
    try:
        installed = importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return Check(name, False, f"absent (attendu {expected})")
    if installed != expected:
        return Check(name, False, f"{installed} installé, {expected} attendu")
    return Check(name, True, installed)


def check_paths(root: Path = ROOT) -> list[Check]:
    return [
        Check(path, (root / path).exists(), "" if (root / path).exists() else "introuvable")
        for path in REQUIRED_PATHS
    ]


# Données réelles et documents EDF : jamais suivis par Git.
SENSITIVE_PATHSPECS = ["data/raw", ":(glob)**/*.xlsx", ":(glob)**/*.docx"]


def check_raw_not_tracked(root: Path = ROOT) -> Check:
    """Vérifie que ni data/raw/, ni classeur .xlsx, ni document .docx n'est suivi par Git."""
    name = "Données sensibles hors de Git"
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z", "--", *SENSITIVE_PATHSPECS],
            cwd=root, capture_output=True, text=True, check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return Check(name, True, "attention : Git indisponible, non vérifié")
    tracked = [path for path in result.stdout.split("\0") if path]
    if tracked:
        return Check(name, False, f"fichiers suivis : {', '.join(tracked)}")
    return Check(name, True)


def run_pytest(root: Path = ROOT) -> Check:
    try:
        import pytest  # noqa: F401
    except ImportError:
        return Check("Tests (pytest)", False, "pytest n'est pas installé")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--no-header"],
        cwd=root, capture_output=True, text=True,
    )
    lines = result.stdout.strip().splitlines()
    summary = lines[-1] if lines else result.stderr.strip()
    return Check("Tests (pytest)", result.returncode == 0, summary)


def run_checks(with_tests: bool = True) -> list[Check]:
    checks = [check_python(), check_venv()]
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    checks += [check_package(name, version) for name, version in parse_requirements(requirements)]
    checks += check_paths()
    checks.append(check_raw_not_tracked())
    if with_tests:
        checks.append(run_pytest())
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description="Vérifie l'installation du prototype.")
    parser.add_argument("--no-tests", action="store_true", help="ne pas lancer pytest")
    args = parser.parse_args()

    print(f"Système : {platform.system()} {platform.release()} ({platform.machine()})")
    print(f"Python  : {sys.executable}\n")

    checks = run_checks(with_tests=not args.no_tests)
    width = max(len(c.name) for c in checks)
    for c in checks:
        mark = "OK   " if c.ok else "ÉCHEC"
        print(f"[{mark}] {c.name.ljust(width)}  {c.detail}")

    failed = [c for c in checks if not c.ok]
    print()
    if failed:
        print(f"{len(failed)} vérification(s) en échec. Voir la section Installation du README.")
        return 1
    print("Installation complète.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
