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
    response = client.get("/export/word?t=2027-03-08T10:00:00")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    assert response.headers["content-disposition"] == 'attachment; filename="rapport-htb.docx"'
    assert response.content.startswith(b"PK")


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
