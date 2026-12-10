"""Intégration en base des éléments « physiques » d'un projet de réseau exporté par l'interface."""
import json
import sqlite3

import pytest

from scripts.import_data import import_data
from src.config import ROOT

DEMO = ROOT / "data" / "demo"


def project(stations, lines):
    return {"format": "htb-projet", "version": 1, "stations": stations, "lines": lines}


def write(tmp_path, data):
    path = tmp_path / "ajouts.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def query(db, sql):
    with sqlite3.connect(db) as conn:
        return conn.execute(sql).fetchall()


GALERIA = {"id": "V1", "name": "Galeria", "lat": 42.33, "lon": 8.60, "physical": True}
BROUILLON = {"id": "V2", "name": "Brouillon", "lat": 42.0, "lon": 9.0, "physical": False}


def test_physical_elements_are_integrated_with_stable_ids(tmp_path):
    names = tmp_path / "noms.csv"
    names.write_text("poste,nom,poste_source\nPoste10,Aspretto,ASPRETTO\n", encoding="utf-8")
    additions = write(tmp_path, project(
        [GALERIA, BROUILLON],
        [{"from": "V1", "to": "Poste34", "physical": True}, {"from": "V2", "to": "Poste34", "physical": False}],
    ))
    db = tmp_path / "htb.db"
    _, warnings = import_data(DEMO, db, additions, names)
    assert query(db, "SELECT name FROM stations WHERE name = 'Poste46'") == [("Poste46",)]
    assert query(db, "SELECT station_a, station_b FROM lines WHERE name = 'Poste46-Poste34'") == [("Poste46", "Poste34")]
    hours = query(db, "SELECT source, COUNT(*), SUM(available) FROM line_availability WHERE line = 'Poste46-Poste34' GROUP BY source")
    assert all(count == available > 0 for _, count, available in hours) and len(hours) == 2
    assert query(db, "SELECT COUNT(*) FROM stations WHERE name = 'Poste47'") == [(0,)]
    assert any("virtuel" in w for w in warnings)
    assert "Poste46,Galeria," in names.read_text(encoding="utf-8")
    import_data(DEMO, db, additions, names)   # relancer : mêmes identifiants, pas de doublon de nom
    assert names.read_text(encoding="utf-8").count("Galeria") == 1
    assert query(db, "SELECT COUNT(*) FROM lines WHERE name = 'Poste46-Poste34'") == [(1,)]


def test_missing_additions_file_changes_nothing(tmp_path):
    db = tmp_path / "htb.db"
    counts, _ = import_data(DEMO, db, tmp_path / "absent.json", tmp_path / "noms.csv")
    assert counts["stations"] == 36


@pytest.mark.parametrize("data", [
    {"format": "autre"},
    project([GALERIA], [{"from": "V1", "to": "Inconnu", "physical": True}]),
    project([], [{"from": "Poste24", "to": "Poste34", "physical": True}]),
])
def test_invalid_additions_are_refused(tmp_path, data):
    with pytest.raises(ValueError):
        import_data(DEMO, tmp_path / "htb.db", write(tmp_path, data), tmp_path / "noms.csv")
