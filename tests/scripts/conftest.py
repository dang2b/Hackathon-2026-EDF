"""Fixtures partagées : petit classeur au format de référence."""

import pandas as pd
import pytest

# Nom « réel » factice, qui ne doit jamais survivre à l'anonymisation.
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


@pytest.fixture
def real_name():
    return REAL
