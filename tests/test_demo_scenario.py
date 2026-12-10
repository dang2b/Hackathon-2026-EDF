"""Test de bout en bout du parcours de démo (docs/scenario_demo.md).

Joue chaque étape de la démo à travers l'API, sur une base remplie avec le jeu de
démo. Si ce test échoue, la démo ne montrera pas ce que le pitch annonce : corriger
le calcul, ou refaire le choix des dates et mettre à jour docs/scenario_demo.md.
"""

import pytest
from fastapi.testclient import TestClient

import src.api.app as api_app


@pytest.fixture
def client(demo_db, monkeypatch):
    monkeypatch.setattr(api_app, "DB_PATH", demo_db)
    return TestClient(api_app.app)


def open_lines(client, t):
    response = client.get("/state", params={"t": t})
    assert response.status_code == 200
    return {line["line_id"] for line in response.json()["lines"] if line["state"] == "out_of_service"}


def test_step1_historical_date(client):
    assert open_lines(client, "2025-01-09T10:00:00") == {
        "Poste16-Poste26", "Poste16-Poste40", "Poste21-Poste25_B",
    }
    constraints = client.get("/constraints/Poste16-Poste40").json()["constraints"]
    assert len(constraints) == 3


def test_step2_forecast_date(client):
    response = client.get("/state", params={"t": "2027-03-08T10:00:00"})
    assert response.json()["source"] == "forecast"
    assert open_lines(client, "2027-03-08T10:00:00") == {
        "Poste17-Poste20", "Poste34-Poste37", "Poste44-Poste28",
    }


def test_step3_edf_example_loretto_sagone(client):
    """Cas de la notice EDF : Loretto/Sagone consignée, puis perte de Castirla/Corscia."""
    t = "2027-06-19T10:00:00"
    assert open_lines(client, t) == set()
    base = client.get("/n1", params={"t": t}).json()
    assert base["isolated_stations"] == []
    assert len(base["risks"]) == 4

    simulated = client.get("/n1", params={"t": t, "line_ids": "Poste24-Poste34"}).json()
    assert simulated["isolated_stations"] == []
    assert len(simulated["risks"]) == 7
    assert simulated["risks"][0] == {
        "line_id": "Poste17-Poste19",
        "isolated_stations": ["Poste19", "Poste34", "Poste37"],
    }

    both = client.get(
        "/n1", params={"t": t, "line_ids": "Poste24-Poste34,Poste17-Poste19"}
    ).json()
    assert set(both["isolated_stations"]) == {"Poste19", "Poste34", "Poste37"}


def test_step3_station_names_match_the_edf_example(client):
    names = {s["id"]: s["name"] for s in client.get("/network").json()["stations"]}
    assert [names[s] for s in ("Poste24", "Poste34", "Poste17", "Poste19")] == [
        "Loreto", "Sagone", "Castirla", "Corscia",
    ]


def test_step3_planned_works_isolate_sagone(client):
    assert client.get("/n1", params={"t": "2027-06-21T10:00:00"}).json()["isolated_stations"] == [
        "Poste34", "Poste37",
    ]


def test_step2_oletta_already_isolated(client):
    assert client.get("/n1", params={"t": "2027-03-08T10:00:00"}).json()["isolated_stations"] == ["Poste28"]


def test_step4_comparison(client):
    before = open_lines(client, "2027-03-05T10:00:00")
    after = open_lines(client, "2027-03-08T10:00:00")
    assert before - after == {"Poste16-Poste25_A", "Poste27-Poste30"}
    assert after - before == {"Poste17-Poste20", "Poste34-Poste37"}
    assert before & after == {"Poste44-Poste28"}

    diff = client.get("/diff", params={"t1": "2027-03-05T10:00:00", "t2": "2027-03-08T10:00:00"})
    changed = {change["line_id"] for change in diff.json()["changes"]}
    assert changed == {"Poste16-Poste25_A", "Poste27-Poste30", "Poste17-Poste20", "Poste34-Poste37"}


def test_step5_word_export(client):
    response = client.get("/export/word", params={"t": "2027-03-08T10:00:00"})
    assert response.status_code == 200
    assert response.content[:2] == b"PK"  # un .docx est une archive zip
