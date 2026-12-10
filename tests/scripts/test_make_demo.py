"""Tests de scripts/make_demo.py sur un petit classeur synthétique."""

import re

import pandas as pd

from scripts.make_demo import build_rename_map, make_demo
from src.naming import split_line
from src.config import load_config

def test_split_line_keeps_circuit():
    assert split_line("Poste1-Poste2_A") == ("Poste1", "Poste2", "A")
    assert split_line("Poste1-Poste2") == ("Poste1", "Poste2", None)


def test_rename_map_uses_next_free_number():
    assert build_rename_map({"Poste1", "Poste7", "X"}, r"^Poste\d+$", "Poste") == {"X": "Poste8"}


def test_demo_contains_no_real_name(workbook, real_name, tmp_path):
    out = tmp_path / "demo"
    rename = make_demo(workbook, out, load_config())
    assert rename == {real_name: "Poste3"}
    for csv in out.glob("*.csv"):
        assert real_name not in csv.read_text(encoding="utf-8"), csv.name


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


def _with_alias(target):
    cfg = load_config()
    return {**cfg, "demo": {**cfg["demo"], "station_aliases": {"VRAINOM": target}}}


def test_demo_alias_reuses_existing_station(workbook, real_name, tmp_path):
    out = tmp_path / "demo"
    rename = make_demo(workbook, out, _with_alias("Poste1"))
    assert rename == {real_name: "Poste1"}
    assert set(pd.read_csv(out / "postes.csv")["name"]) == {"Poste1", "Poste2"}
    assert pd.read_csv(out / "lignes.csv")["name"].tolist()[-1] == "Poste1-Poste2"
    for csv in out.glob("*.csv"):
        assert real_name not in csv.read_text(encoding="utf-8"), csv.name


def test_demo_alias_to_unknown_station_fails(workbook, tmp_path):
    import pytest
    with pytest.raises(ValueError, match="station_aliases"):
        make_demo(workbook, tmp_path / "demo", _with_alias("Poste99"))
