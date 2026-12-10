"""Tests de scripts/create_db.py."""

import sqlite3
from contextlib import closing

import pytest

from scripts.create_db import create_db
from src.db import TABLES, connect


def tables(path):
    with sqlite3.connect(path) as conn:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    return {r[0] for r in rows}


def test_creates_all_tables(tmp_path):
    db = tmp_path / "sub" / "htb.db"
    create_db(db)
    assert set(TABLES) <= tables(db)


def test_is_idempotent_and_keeps_data(tmp_path):
    db = tmp_path / "htb.db"
    create_db(db)
    with connect(db) as conn:
        conn.execute("INSERT INTO stations VALUES ('Poste1', 42.0, 9.0)")
    create_db(db)
    with connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM stations").fetchone()[0] == 1


def test_force_recreates_empty_db(tmp_path):
    db = tmp_path / "htb.db"
    create_db(db)
    with closing(connect(db)) as conn:
        conn.execute("INSERT INTO stations VALUES ('Poste1', 42.0, 9.0)")
        conn.commit()
    create_db(db, force=True)
    with closing(connect(db)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM stations").fetchone()[0] == 0


def test_rejects_line_with_unknown_station(tmp_path):
    db = tmp_path / "htb.db"
    create_db(db)
    with connect(db) as conn, pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO lines VALUES ('Poste1-Poste2', 'Poste1', 'Poste2', NULL)")


def test_rejects_invalid_availability(tmp_path):
    db = tmp_path / "htb.db"
    create_db(db)
    with connect(db) as conn:
        conn.execute("INSERT INTO stations VALUES ('Poste1', 42, 9), ('Poste2', 42, 9)")
        conn.execute("INSERT INTO lines VALUES ('Poste1-Poste2', 'Poste1', 'Poste2', NULL)")
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO line_availability VALUES ('2025-01-01 00:00:00', 'Poste1-Poste2', 'histo', 2)")
