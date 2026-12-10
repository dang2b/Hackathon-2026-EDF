"""Accès à la base SQLite du réseau HTB."""

import sqlite3
from pathlib import Path

SCHEMA = Path(__file__).resolve().parent / "schema.sql"

TABLES = [
    "stations", "lines", "line_availability", "line_power", "outage_events",
    "line_constraints", "station_load", "station_backup_limit",
]


def connect(path: Path) -> sqlite3.Connection:
    """Ouvre la base, clés étrangères activées."""
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    """Crée les tables manquantes (sans effet sur celles qui existent)."""
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
