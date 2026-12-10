"""Chaque lecture de la base doit fermer sa connexion.

Une connexion oubliée verrouille data/htb.db sous Windows (recréation impossible avec
create_db.py --force). Sous Linux l'oubli passe inaperçu : on compte donc les fermetures.
"""

import sqlite3

import pytest

import src.core.sqlite_measures as sqlite_measures
import src.core.sqlite_state as sqlite_state
from scripts.create_db import create_db


class TrackedConnection(sqlite3.Connection):
    opened = 0
    closed = 0

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        TrackedConnection.opened += 1

    def close(self):
        TrackedConnection.closed += 1
        super().close()


@pytest.fixture
def tracked_db(tmp_path, monkeypatch):
    db = tmp_path / "htb.db"
    create_db(db)
    TrackedConnection.opened = TrackedConnection.closed = 0

    def tracked_connect(path):
        return sqlite3.connect(path, factory=TrackedConnection)

    monkeypatch.setattr(sqlite_state, "connect", tracked_connect)
    monkeypatch.setattr(sqlite_measures, "connect", tracked_connect)
    return db


@pytest.mark.parametrize("call", [
    lambda db: sqlite_state.get_network_state_from_db("2025-01-01T00:00:00", db),
    lambda db: sqlite_state.get_constraints_from_db("Poste1-Poste2", db),
    lambda db: sqlite_state.get_network_topology_from_db(db),
    lambda db: sqlite_state.get_all_constraints_from_db(db),
    lambda db: sqlite_measures.get_transits_from_db("2025-01-01T00:00:00", db),
    lambda db: sqlite_measures.get_antenna_stations_from_db(db),
])
def test_every_query_closes_its_connection(tracked_db, call):
    # La base de test est vide : la lecture d'état lève DatabaseNotReady,
    # la connexion doit être fermée quand même.
    try:
        call(tracked_db)
    except sqlite_state.DatabaseNotReady:
        pass
    assert TrackedConnection.opened == 1
    assert TrackedConnection.closed == 1
