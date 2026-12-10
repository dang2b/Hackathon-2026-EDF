"""Les tests de l'API lisent la base de démo temporaire, pas data/htb.db."""

import pytest

import src.api.app as api_app


@pytest.fixture(autouse=True)
def use_demo_db(demo_db, monkeypatch):
    monkeypatch.setattr(api_app, "DB_PATH", demo_db)
