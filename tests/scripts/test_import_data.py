"""Tests de scripts/import_data.py sur le petit classeur synthétique et sur le jeu de démo."""

import sqlite3

import pandas as pd
import pytest

from scripts.import_data import build_antenna, check_events, import_data, read_source
from scripts.make_demo import make_demo
from src.config import ROOT, load_config


def query(db, sql, params=()):
    with sqlite3.connect(db) as conn:
        return conn.execute(sql, params).fetchall()


def test_reads_workbook_and_csv_identically(workbook, tmp_path):
    demo = tmp_path / "demo"
    make_demo(workbook, demo, load_config())
    from_xlsx, from_csv = read_source(workbook), read_source(demo)
    assert from_xlsx.keys() == from_csv.keys()
    assert from_xlsx["lignes_dispo_histo"].shape == from_csv["lignes_dispo_histo"].shape


def test_rejects_unknown_source(tmp_path):
    with pytest.raises(ValueError):
        read_source(tmp_path / "donnees.json")


def test_import_fills_long_format(workbook, tmp_path):
    db = tmp_path / "htb.db"
    counts, _ = import_data(workbook, db)
    # 3 heures x 3 lignes, pour l'historique et le prévisionnel.
    assert counts["line_availability"] == 18
    rows = query(db, "SELECT line FROM line_availability WHERE timestamp = ? AND source = 'histo' "
                     "AND available = 0 ORDER BY line", ("2025-01-01 01:00:00",))
    assert len(rows) == 3


def test_import_splits_line_names(workbook, tmp_path):
    db = tmp_path / "htb.db"
    import_data(workbook, db)
    assert query(db, "SELECT station_a, station_b, circuit FROM lines WHERE name = 'Poste1-Poste2_B'") \
        == [("Poste1", "Poste2", "B")]


def test_missing_station_is_added_without_coordinates(workbook, real_name, tmp_path):
    db = tmp_path / "htb.db"
    _, warnings = import_data(workbook, db)
    assert query(db, "SELECT latitude FROM stations WHERE name = ?", (real_name,)) == [(None,)]
    assert any("sans coordonnées" in w for w in warnings)


def test_reimport_does_not_duplicate(workbook, tmp_path):
    db = tmp_path / "htb.db"
    import_data(workbook, db)
    import_data(workbook, db)
    assert query(db, "SELECT COUNT(*) FROM lines") == [(3,)]


def test_antenna_matrix_is_restructured():
    raw = pd.DataFrame([
        ["Titre", None, None, None],
        ["hiver", 10, None, 30],
        ["été", 9, None, 29],
        [None, "PosteA", None, "PosteB"],
        [1, 5.0, None, 7.0],
        [2, 6.0, None, 8.0],
    ])
    load, limits = build_antenna(raw)
    assert len(load) == 4
    assert load.query("station == 'PosteB' and week == 2")["load_mw"].item() == 8.0
    assert limits.query("station == 'PosteA' and season == 'ete'")["limit_mw"].item() == 9


def test_event_without_unavailability_is_reported():
    events = pd.DataFrame({"line": ["L1"], "outage_begin": ["2027-01-01 00:00:00"],
                           "outage_end": ["2027-01-01 02:00:00"], "duration_h": [5]})
    availability = pd.DataFrame({"timestamp": ["2027-01-01 01:00:00"], "line": ["L1"],
                                 "source": ["prev"], "available": [1]})
    warnings = check_events(events, availability)
    assert len(warnings) == 2  # durée incohérente + ligne jamais indisponible


def test_demo_dataset_imports_cleanly(tmp_path):
    db = tmp_path / "htb.db"
    counts, warnings = import_data(ROOT / "data" / "demo", db)
    assert counts["stations"] == 36 and counts["lines"] == 48
    assert warnings == []
    assert query(db, "PRAGMA foreign_key_check") == []
