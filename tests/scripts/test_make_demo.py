"""Tests de scripts/make_demo.py sur un petit classeur synthétique."""

import re

import pandas as pd
import pytest

from scripts.make_demo import build_rename_map, make_demo, split_line
from src.config import load_config

REAL = "VRAINOM"


@pytest.fixture
def workbook(tmp_path):
    """Classeur au format de référence, avec un poste non anonymisé et sans coordonnées."""
    lines = ["Poste1-Poste2_A", "Poste1-Poste2_B", f"{REAL}-Poste2"]
    ts = pd.date_range("2025-01-01", periods=3, freq="h")
    wide = pd.DataFrame({"timestamp": ts, **{l: [1, 0, 1] for l in lines}})
    antenna = pd.DataFrame([
        ["Pointe Soir Q80", None, None],
        ["Preprise poste N-2 limite hiver", 10, 20],
        ["Preprise poste N-2 limite été", 9, 19],
        [None, "Poste1", REAL],
        [1, 12.3456, 7.891],
    ])
    path = tmp_path / "ref.xlsx"
    with pd.ExcelWriter(path) as w:
        pd.DataFrame({"name": ["Poste1", "Poste2"], "Latitude": [42.0, 42.1],
                      "Longitude": [9.0, 9.1]}).to_excel(w, sheet_name="postes", index=False)
        pd.DataFrame({"name": lines}).to_excel(w, sheet_name="lignes", index=False)
        for s in ["lignes_dispo_histo", "lignes_dispo_prev", "lignes_puissance_histo"]:
            wide.to_excel(w, sheet_name=s, index=False)
        pd.DataFrame({"name": [f"{REAL}-Poste2"], "outage_begin": [ts[0]], "outage_end": [ts[2]],
                      "duration_h": [2]}).to_excel(w, sheet_name="evenements_prev", index=False)
        pd.DataFrame({"line": lines, "constraint number": [1, 1, 1],
                      "texte": [f"texte réel {REAL}"] * 3}).to_excel(w, sheet_name="contraintes_texte", index=False)
        antenna.to_excel(w, sheet_name="contrainte_postes_antenne", index=False, header=False)
    return path


def test_split_line_keeps_circuit():
    assert split_line("Poste1-Poste2_A") == ("Poste1", "Poste2", "A")
    assert split_line("Poste1-Poste2") == ("Poste1", "Poste2", None)


def test_rename_map_uses_next_free_number():
    assert build_rename_map({"Poste1", "Poste7", "X"}, r"^Poste\d+$", "Poste") == {"X": "Poste8"}


def test_demo_contains_no_real_name(workbook, tmp_path):
    out = tmp_path / "demo"
    rename = make_demo(workbook, out, load_config())
    assert rename == {REAL: "Poste3"}
    for csv in out.glob("*.csv"):
        assert REAL not in csv.read_text(encoding="utf-8"), csv.name


def test_demo_adds_missing_station_with_coordinates(workbook, tmp_path):
    out = tmp_path / "demo"
    make_demo(workbook, out, load_config())
    postes = pd.read_csv(out / "postes.csv")
    assert set(postes["name"]) == {"Poste1", "Poste2", "Poste3"}
    assert postes.notna().all().all()


def test_demo_keeps_structure(workbook, tmp_path):
    out = tmp_path / "demo"
    make_demo(workbook, out, load_config())
    lines = pd.read_csv(out / "lignes.csv")["name"].tolist()
    assert lines == ["Poste1-Poste2_A", "Poste1-Poste2_B", "Poste3-Poste2"]
    histo = pd.read_csv(out / "lignes_dispo_histo.csv")
    assert list(histo.columns) == ["timestamp", *lines]
    constraints = pd.read_csv(out / "contraintes_texte.csv")
    assert all(re.search("fictive", t) for t in constraints["texte"])
