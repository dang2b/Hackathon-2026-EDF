"""Crée la base SQLite vide du réseau HTB (schéma dans src/db/schema.sql).

Usage : python scripts/create_db.py [--db CHEMIN] [--force]
  --force  supprime la base existante avant de la recréer.
"""

import argparse
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import load_config, resolve  # noqa: E402
from src.db import connect, create_schema  # noqa: E402


def create_db(path: Path, force: bool = False) -> None:
    """Crée la base à `path`. Avec force, repart d'une base vide."""
    if force and path.exists():
        path.unlink()
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as conn, conn:
        create_schema(conn)


def main() -> None:
    cfg = load_config()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=resolve(cfg["paths"]["database"]))
    parser.add_argument("--force", action="store_true", help="supprime la base existante")
    args = parser.parse_args()

    create_db(args.db, args.force)
    print(f"Base créée : {args.db}")


if __name__ == "__main__":
    main()
