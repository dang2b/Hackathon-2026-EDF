"""Fixtures partagées par toute la suite de tests."""

import pytest

from scripts.create_db import create_db
from scripts.import_data import import_data
from src.config import ROOT


@pytest.fixture(scope="session")
def demo_db(tmp_path_factory):
    """Base SQLite remplie avec le jeu de démo, construite une fois par session.

    Les tests ne dépendent pas de data/htb.db, qui n'est pas versionnée :
    ils passent sur un clone neuf, sans préparation manuelle.
    """
    db = tmp_path_factory.mktemp("db") / "htb.db"
    create_db(db)
    import_data(ROOT / "data" / "demo", db)
    return db
