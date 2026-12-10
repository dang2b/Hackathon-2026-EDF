"""Capacités d'accueil (open data EDF Corse) rattachées aux postes par config/noms_postes.csv."""
import csv

from src.config import load_config, resolve
from src.core.open_data import load_station_capacities

CAPACITIES = "poste,date_de_la_mise_a_jour,capacite_dinjection_sur_le_reseau_htb,capacite_transformation_hors_fa_et_capacite_restante_s2renrs3renr,puissance_totale_en_file_dattente_hta,capacite_reservee_s2renrs3renr,capacite_restante_s2renrs3renr\n"


def test_capacities_are_joined_through_the_source_name(tmp_path):
    capacities = tmp_path / "cap.csv"
    capacities.write_text(CAPACITIES + "Ville A,2026-10-01,Disponible,12.345,0.5,16,0\n", encoding="utf-8")
    names = tmp_path / "noms.csv"
    names.write_text("poste,nom,poste_source\nPoste10,Ville A,Ville A\nPoste11,Ville B,\n", encoding="utf-8")
    result = load_station_capacities(capacities, names)
    assert set(result) == {"Poste10"}
    assert result["Poste10"]["capacite_transformation_mw"] == 12.3
    assert result["Poste10"]["injection_htb"] == "Disponible"
    assert "Licence Ouverte" in result["Poste10"]["source"]


def test_missing_files_give_no_capacity(tmp_path):
    assert load_station_capacities(tmp_path / "absent.csv", tmp_path / "absent2.csv") == {}


def test_every_open_data_substation_is_linked_to_one_station():
    paths = load_config()["paths"]
    capacities_path = resolve(paths["open_data_capacities"])
    sources = [row["poste"] for row in csv.DictReader(capacities_path.open(encoding="utf-8"))]
    result = load_station_capacities(capacities_path, resolve(paths["station_names"]))
    linked = sorted(c["poste_source"] for c in result.values())
    assert linked == sorted(sources)  # chaque poste source de l'open data trouve exactement un poste
