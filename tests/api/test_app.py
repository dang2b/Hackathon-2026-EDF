from fastapi.testclient import TestClient

from src.api.app import app


client = TestClient(app)


def test_root_redirects_to_documentation():
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/docs"


def test_state_endpoint():
    response = client.get("/state?t=2025-01-09T12:00:00")
    assert response.status_code == 200
    assert len(response.json()["lines"]) == 48


def test_diff_endpoint():
    response = client.get("/diff?t1=2027-03-05T10:00:00&t2=2027-03-08T10:00:00")
    assert response.status_code == 200
    assert "changes" in response.json()


def test_constraints_endpoint():
    response = client.get("/constraints/Poste16-Poste40")
    assert response.status_code == 200
    assert len(response.json()["constraints"]) == 3


def test_unknown_constraint_line_returns_404():
    response = client.get("/constraints/unknown")
    assert response.status_code == 404


def test_network_endpoint():
    response = client.get("/network")
    assert response.status_code == 200
    assert len(response.json()["lines"]) == 48


def test_n1_rejects_unknown_virtual_line():
    response = client.get("/n1?t=2027-03-08T10:00:00&line_ids=Ligne-Inconnue")
    assert response.status_code == 422


def test_n1_endpoint_accepts_virtual_outage():
    response = client.get(
        "/n1?t=2027-03-08T10:00:00&line_ids=Poste21-Poste44"
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["virtual_outages"] == ["Poste21-Poste44"]
    assert {"Poste15", "Poste17", "Poste19", "Poste23", "Poste37", "Poste44"} <= set(payload["isolated_stations"])
    assert "risks" in payload


def test_cors_headers_allow_local_interface():
    response = client.get("/network", headers={"Origin": "http://localhost:5500"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5500"


def test_word_export_returns_docx():
    import io
    import zipfile

    response = client.get("/export/word?t=2027-03-08T10:00:00")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    assert response.headers["content-disposition"] == 'attachment; filename="rapport-htb.docx"'
    assert response.content.startswith(b"PK")

    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        media = [name for name in archive.namelist() if name.startswith("word/media/")]
        assert any(name.endswith(".png") for name in media)


def test_invalid_datetime_returns_422():
    response = client.get("/state?t=pas-une-date")
    assert response.status_code == 422


def test_out_of_coverage_datetime_returns_422():
    response = client.get("/state?t=2026-12-10T12:00:00")
    assert response.status_code == 422


def test_config_endpoint_returns_display_settings():
    response = client.get("/config")
    assert response.status_code == 200
    payload = response.json()
    assert payload["line_states"]["out_of_service"]["color"].startswith("#")
    assert {layer["id"] for layer in payload["layers"]} >= {"lines", "stations"}


def test_config_endpoint_reports_invalid_config(monkeypatch):
    import src.api.app as api_app

    def broken():
        raise ValueError("Configuration invalide : display.line_states.energized")

    monkeypatch.setattr(api_app, "load_display", broken)
    response = client.get("/config")
    assert response.status_code == 500
    assert "energized" in response.json()["detail"]


def test_missing_database_returns_503_not_fake_data(monkeypatch, tmp_path):
    import src.api.app as api_app

    monkeypatch.setattr(api_app, "DB_PATH", tmp_path / "absente.db")
    for url in ("/network", "/state?t=2025-06-01T10:00:00", "/constraints/Poste16-Poste40",
                "/n1?t=2025-06-01T10:00:00", "/export/word?t=2025-06-01T10:00:00",
                "/transits?t=2025-06-01T10:00:00", "/antenna"):
        response = client.get(url)
        assert response.status_code == 503, url
        assert "create_db.py" in response.json()["detail"]


def test_empty_database_returns_503(monkeypatch, tmp_path):
    import src.api.app as api_app
    from scripts.create_db import create_db

    empty = tmp_path / "vide.db"
    create_db(empty)
    monkeypatch.setattr(api_app, "DB_PATH", empty)
    response = client.get("/state?t=2025-06-01T10:00:00")
    assert response.status_code == 503
    assert "import_data.py" in response.json()["detail"]


def test_out_of_range_date_names_the_covered_periods():
    response = client.get("/state?t=2026-06-01T10:00:00")
    assert response.status_code == 422
    assert "2025-01-01" in response.json()["detail"] and "2027-12-31" in response.json()["detail"]


def test_database_path_comes_from_config():
    # DB_PATH est remplacé par la base de test (tests/api/conftest.py) :
    # on vérifie donc la ligne qui le définit.
    import inspect

    import src.api.app as api_app

    assert 'DB_PATH = resolve(load_config()["paths"]["database"])' in inspect.getsource(api_app)


def test_transits_endpoint():
    response = client.get("/transits?t=2025-03-11T10:00:00")
    assert response.status_code == 200
    assert len(response.json()["transits"]) == 48
    assert client.get("/transits?t=pas-une-date").status_code == 422


def test_antenna_endpoint():
    response = client.get("/antenna")
    assert response.status_code == 200
    assert len(response.json()["Poste10"]["weekly_load"]) == 52


def test_network_and_state_show_configured_station_names():
    from src.config import load_station_names

    names = load_station_names()
    station, name = next(iter(names.items()))
    for payload in (client.get("/network").json(), client.get("/state?t=2025-03-11T10:00:00").json()):
        entry = next(s for s in payload["stations"] if s["id"] == station)
        assert entry["name"] == name
    lines = client.get("/network").json()["lines"]
    assert any(station in (line["from"], line["to"]) for line in lines)  # les identifiants ne changent pas


def test_capacities_route_serves_open_data_per_station():
    response = client.get("/capacities")
    assert response.status_code == 200
    capacities = response.json()
    assert len(capacities) == 34
    assert all(key.startswith("Poste") for key in capacities)
    assert all("Licence Ouverte" in value["source"] for value in capacities.values())


def test_word_export_of_a_simulation():
    response = client.get("/export/word", params={"t": "2027-06-19T10:00:00", "line_ids": "Poste24-Poste34"})
    assert response.status_code == 200
    assert "rapport-htb-simulation.docx" in response.headers["content-disposition"]
    from io import BytesIO
    from docx import Document
    text = "\n".join(p.text for p in Document(BytesIO(response.content)).paragraphs)
    assert "Loreto – Sagone (Poste24-Poste34)" in text
    assert "Alertes N-1" in text


def test_word_export_rejects_unknown_simulated_line():
    response = client.get("/export/word", params={"t": "2027-06-19T10:00:00", "line_ids": "Inconnue"})
    assert response.status_code == 422


def test_n1_with_added_line_reports_the_reinforcement():
    params = {"t": "2027-06-19T10:00:00", "line_ids": "Poste24-Poste34", "added_lines": "Poste34-Poste15"}
    payload = client.get("/n1", params=params).json()
    assert payload["virtual_additions"] == [{"line_id": "+Poste34-Poste15", "station_a": "Poste34", "station_b": "Poste15"}]
    assert len(payload["risks"]) == 3
    removed = {risk["line_id"] for risk in payload["reinforcement"]["removed_risks"]}
    assert "Poste17-Poste19" in removed


def test_n1_rejects_invalid_added_lines():
    for added in ("Poste34", "Poste34-Inconnu", "Poste34-Poste34"):
        response = client.get("/n1", params={"t": "2027-06-19T10:00:00", "added_lines": added})
        assert response.status_code == 422, added


def test_word_export_describes_the_reinforcement():
    from io import BytesIO
    from docx import Document
    params = {"t": "2027-06-19T10:00:00", "line_ids": "Poste24-Poste34", "added_lines": "Poste34-Poste15"}
    response = client.get("/export/word", params=params)
    assert response.status_code == 200
    text = "\n".join(p.text for p in Document(BytesIO(response.content)).paragraphs)
    assert "Sagone – Calvi (+Poste34-Poste15)" in text
    assert "Risque supprimé : la perte de Castirla – Corscia (Poste17-Poste19)" in text


def test_n1_with_virtual_station_raccordee_en_boucle():
    import json
    stations = json.dumps([{"id": "V1", "name": "Galeria", "lat": 42.33, "lon": 8.60}])
    params = {"t": "2027-06-19T10:00:00", "line_ids": "Poste24-Poste34",
              "added_lines": "V1-Poste34,V1-Poste15", "added_stations": stations}
    payload = client.get("/n1", params=params).json()
    assert payload["virtual_stations"][0]["id"] == "V1"
    assert "V1" not in payload["isolated_stations"]
    assert payload["reinforcement"]["risks_before"] == 7
    assert payload["reinforcement"]["risks_after"] < 7


def test_n1_rejects_invalid_project():
    import json
    t = "2027-06-19T10:00:00"
    assert client.get("/n1", params={"t": t, "added_lines": "V1-Poste34"}).status_code == 422
    far = json.dumps([{"id": "V1", "name": "Paris", "lat": 48.8, "lon": 2.3}])
    assert client.get("/n1", params={"t": t, "added_stations": far}).status_code == 422
    assert client.get("/n1", params={"t": t, "added_stations": "{"}).status_code == 422


def test_word_export_shows_virtual_station():
    import json
    from io import BytesIO
    from docx import Document
    stations = json.dumps([{"id": "V1", "name": "Galeria", "lat": 42.33, "lon": 8.60}])
    params = {"t": "2027-06-19T10:00:00", "added_lines": "V1-Poste34", "added_stations": stations}
    response = client.get("/export/word", params=params)
    assert response.status_code == 200
    assert "simulation" in response.headers["content-disposition"]
    text = "\n".join(p.text for p in Document(BytesIO(response.content)).paragraphs)
    assert "Galeria (projet)" in text


def test_n1_reports_backup_capacity_of_threatened_stations():
    """Fonctionnalité 4 : chaque poste isolé ou menacé est comparé à sa limite de reprise."""
    payload = client.get("/n1", params={"t": "2027-03-08T10:00:00"}).json()
    by_station = {item["station"]: item for item in payload["backup"]}
    threatened = set(payload["isolated_stations"]) | {s for r in payload["risks"] for s in r["isolated_stations"]}
    assert set(by_station) == threatened
    assert by_station["Poste23"]["status"] == "secours partiel"
    assert by_station["Poste23"]["deficit_mw"] == 3.5
    assert by_station["Poste23"]["season"] == "hiver"


def test_cors_allows_local_origins_and_rejects_others():
    local = client.get("/config", headers={"Origin": "http://127.0.0.1:5500"})
    assert local.headers.get("access-control-allow-origin") == "http://127.0.0.1:5500"
    other = client.get("/config", headers={"Origin": "http://exemple.invalid"})
    assert "access-control-allow-origin" not in other.headers


def test_events_lists_outage_episodes_with_isolated_stations():
    events = client.get("/events", params={"period": "forecast"}).json()["events"]
    assert len(events) == 66                      # un épisode par chantier du programme 2027
    assert all(e["start"].startswith("2027") and e["end"] >= e["start"] for e in events)
    assert any(e["isolated_stations"] for e in events)
    assert client.get("/events", params={"period": "2026"}).status_code == 422


def test_dashboard_summarises_a_period():
    d = client.get("/dashboard", params={"period": "forecast"}).json()
    assert d["kpis"]["episodes"] == 66
    assert d["start"].startswith("2027") and len(d["monthly"]) == 12
    assert d["kpis"]["hours_with_isolation"] <= d["kpis"]["hours_with_outage"] <= d["hours"]
    assert client.get("/dashboard", params={"period": "x"}).status_code == 422


def test_dashboard_limited_to_a_period():
    june = {"period": "forecast", "start": "2027-06-01T00:00:00", "end": "2027-06-30T23:00:00"}
    d = client.get("/dashboard", params=june).json()
    assert (d["start"], d["end"], d["hours"]) == ("2027-06-01T00:00:00", "2027-06-30T23:00:00", 720)
    assert all(m["month"] == "2027-06" for m in d["monthly"])
    assert all(june["start"] <= x["longest_start"] <= june["end"] for x in d["lines"])
    assert d["kpis"]["episodes"] < 66


def test_dashboard_rejects_invalid_bounds():
    for bad in ({"start": "2027-07-01T00:00", "end": "2027-06-01T00:00"}, {"start": "2025-06-01T00:00"}, {"end": "pas une date"}):
        assert client.get("/dashboard", params={"period": "forecast", **bad}).status_code == 422


def test_export_dashboard_gives_a_workbook_of_the_period():
    from io import BytesIO

    from openpyxl import load_workbook

    r = client.get("/export/dashboard", params={"period": "forecast", "start": "2027-06-01T00:00:00", "end": "2027-06-30T23:00:00"})
    assert r.status_code == 200
    assert 'filename="tableau-de-bord-2027-06-01-au-2027-06-30.xlsx"' in r.headers["content-disposition"]
    wb = load_workbook(BytesIO(r.content))
    assert wb.sheetnames == ["Synthèse", "Mois", "Lignes coupées", "Postes isolés", "Lignes critiques", "Reprise N-2"]
    assert wb["Synthèse"]["B5"].value == 720
    assert client.get("/export/dashboard", params={"period": "x"}).status_code == 422
