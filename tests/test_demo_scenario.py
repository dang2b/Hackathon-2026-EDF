"""Vérifie que le jeu de démo correspond au scénario de docs/scenario_demo.md.

Lit directement les CSV de data/demo/. Quand src/core exposera le calcul d'état à t,
ces tests devront l'appeler à la place, pour couvrir aussi le calcul.
"""

import pandas as pd
import pytest

from src.config import load_config, resolve

DEMO = resolve(load_config()["paths"]["demo_dir"])


def open_lines(source: str, when: str) -> set[str]:
    table = pd.read_csv(DEMO / f"lignes_dispo_{source}.csv", index_col="timestamp")
    row = table.loc[when]
    return set(row[row == 0].index)


@pytest.mark.parametrize("source, when, expected", [
    ("histo", "2025-01-09 10:00:00",
     {"Poste16-Poste26", "Poste16-Poste40", "Poste21-Poste25_B"}),
    ("prev", "2027-03-08 10:00:00",
     {"Poste17-Poste20", "Poste34-Poste37", "Poste44-Poste28"}),
    ("prev", "2027-03-05 10:00:00",
     {"Poste16-Poste25_A", "Poste27-Poste30", "Poste44-Poste28"}),
])
def test_open_lines_match_scenario(source, when, expected):
    assert open_lines(source, when) == expected


def test_comparison_step():
    before = open_lines("prev", "2027-03-05 10:00:00")
    after = open_lines("prev", "2027-03-08 10:00:00")
    assert before - after == {"Poste16-Poste25_A", "Poste27-Poste30"}
    assert after - before == {"Poste17-Poste20", "Poste34-Poste37"}
    assert before & after == {"Poste44-Poste28"}


def test_n1_step_lines_exist():
    """L'étape N-1 s'appuie sur ces lignes ; Poste21-Poste44 doit être en service."""
    open_now = open_lines("prev", "2027-03-08 10:00:00")
    lines = set(pd.read_csv(DEMO / "lignes.csv")["name"])
    for line in ("Poste21-Poste44", "Poste44-Poste28", "Poste34-Poste37"):
        assert line in lines
    assert "Poste21-Poste44" not in open_now  # en service, donc consignable virtuellement


def test_popup_line_has_constraints():
    constraints = pd.read_csv(DEMO / "contraintes_texte.csv")
    assert (constraints["line"] == "Poste16-Poste40").sum() == 3
