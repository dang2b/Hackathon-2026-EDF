"""Noms réels des postes : lecture de config/noms_postes.csv et application aux réponses."""
import pytest

from src.config import load_config, load_station_names, resolve
from src.naming import apply_station_names


def write(tmp_path, text):
    path = tmp_path / "noms.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_names_are_read_and_blank_rows_ignored(tmp_path):
    path = write(tmp_path, "poste,nom\nPoste10, Ville A \nPoste11,\n,Ville C\n")
    assert load_station_names(path) == {"Poste10": "Ville A"}


def test_missing_file_keeps_identifiers(tmp_path):
    assert load_station_names(tmp_path / "absent.csv") == {}


def test_wrong_columns_are_refused(tmp_path):
    with pytest.raises(ValueError, match="poste,nom"):
        load_station_names(write(tmp_path, "id,label\nPoste10,Ville A\n"))


def test_names_replace_only_the_displayed_name():
    payload = {"stations": [{"id": "Poste10", "name": "Poste10"}, {"id": "Poste11", "name": "Poste11"}]}
    apply_station_names(payload, {"Poste10": "Ville A"})
    assert payload["stations"] == [{"id": "Poste10", "name": "Ville A"}, {"id": "Poste11", "name": "Poste11"}]


def test_configured_file_names_only_known_stations():
    names = load_station_names()
    assert resolve(load_config()["paths"]["station_names"]).exists()
    stations = (resolve(load_config()["paths"]["demo_dir"]) / "postes.csv").read_text(encoding="utf-8")
    assert names and all(station in stations for station in names)


def test_every_demo_station_has_a_distinct_name():
    import csv

    names = load_station_names()
    demo = resolve(load_config()["paths"]["demo_dir"]) / "postes.csv"
    stations = [row["name"] for row in csv.DictReader(demo.open(encoding="utf-8"))]
    assert sorted(names) == sorted(stations)
    assert len(set(names.values())) == len(names)  # deux postes d'une même commune restent distincts
