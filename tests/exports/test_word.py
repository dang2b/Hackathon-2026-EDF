import zipfile

from docx import Document

from src.exports.word import build_word_report


def test_word_report_contains_network_and_constraints():
    network = {
        "timestamp": "2026-12-10T12:00:00",
        "lines": [
            {"line_id": "L1", "name": "Ligne Alpha", "state": "energized", "source": "historical", "from": "A", "to": "B"}
        ],
    }
    constraints = [{"number": 1, "text": "Maintenir une capacité de secours."}]

    report = build_word_report("2026-12-10T12:00:00", network, constraints)
    document = Document(report)

    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "Schéma de fonctionnement HTB" in text
    assert "Maintenir une capacité de secours." in text
    assert "Poste" not in text or "Aucun poste" not in text

    with zipfile.ZipFile(report) as archive:
        media = [name for name in archive.namelist() if name.startswith("word/media/")]
        assert media
        assert any(name.endswith(".png") for name in media)


def test_word_report_shows_real_station_names_with_identifier():
    network = {
        "lines": [{"line_id": "A-B", "state": "energized", "from": "A", "to": "B"}],
        "stations": [{"id": "A", "name": "Ville A"}, {"id": "B", "name": "B"}],
    }
    text = "\n".join(p.text for p in Document(build_word_report("2025-03-11T10:00:00", network, [])).paragraphs)
    assert "Ville A (A)" in text
    assert "\nB\n" in f"\n{text}\n"


def _corsica_like_network():
    # Deux postes alignés nord-sud et deux est-ouest, à la latitude de la Corse.
    stations = [
        {"id": "N", "name": "Nord", "latitude": 43.0, "longitude": 9.0},
        {"id": "S", "name": "Sud", "latitude": 41.4, "longitude": 9.0},
        {"id": "O", "name": "Ouest", "latitude": 42.2, "longitude": 8.6},
        {"id": "E", "name": "Est", "latitude": 42.2, "longitude": 9.5},
    ]
    lines = [
        {"line_id": "N-S", "from": "N", "to": "S", "state": "energized"},
        {"line_id": "O-E", "from": "O", "to": "E", "state": "out_of_service"},
    ]
    return {"stations": stations, "lines": lines}


def test_network_image_keeps_geographic_proportions():
    from PIL import Image

    from src.exports.word import build_network_png

    with Image.open(build_network_png(_corsica_like_network())) as image:
        # 1,6° de latitude contre 0,9° de longitude (×cos 42°) : l'île est plus haute que large.
        assert image.height > image.width


def test_network_image_uses_configured_colors():
    from PIL import Image

    from src.exports.word import build_network_png

    styles = {"out_of_service": {"color": "#FF00FF", "label": "Coupée"}}
    with Image.open(build_network_png(_corsica_like_network(), styles)) as image:
        colors = {color for _, color in image.convert("RGB").getcolors(maxcolors=1_000_000)}
    assert (255, 0, 255) in colors


def test_network_image_fits_on_a_page():
    from docx.shared import Inches

    document = Document(build_word_report("2025-03-11T10:00:00", _corsica_like_network(), []))
    picture = document.inline_shapes[0]
    assert picture.width <= Inches(6.3) and picture.height <= Inches(8.31)


def test_word_report_describes_simulation_alerts_and_backup():
    network = {
        "lines": [
            {"line_id": "A-B", "state": "virtual_outage", "from": "A", "to": "B"},
            {"line_id": "B-C", "state": "energized", "from": "B", "to": "C"},
        ],
        "stations": [{"id": "A", "name": "Alpha"}, {"id": "B", "name": "Beta"}, {"id": "C", "name": "C"}],
    }
    n1 = {"virtual_outages": ["A-B"], "isolated_stations": ["A"], "risks": [{"line_id": "B-C", "isolated_stations": ["C"]}]}
    backup = [
        {"station": "A", "status": "secours partiel", "load_mw": 20.0, "limit_mw": 15.0, "deficit_mw": 5.0, "season": "hiver"},
        {"station": "C", "status": "inconnu", "load_mw": None, "limit_mw": None, "deficit_mw": None, "season": "hiver"},
    ]
    document = Document(build_word_report("2027-01-10T10:00:00", network, [], n1=n1, backup=backup))
    text = "\n".join(p.text for p in document.paragraphs)
    cells = "\n".join(c.text for t in document.tables for r in t.rows for c in r.cells)
    assert "Simulation : lignes consignées virtuellement : Alpha – Beta (A-B)" in text
    assert "Ce document ne doit pas guider des manœuvres réelles" in text
    assert "Alpha (A) : secours partiel" in text and "déficit de 5,0 MW" in text
    assert "Beta – C (B-C)" in cells and "C : capacité de reprise non renseignée" in cells


def test_word_report_adds_transits_column_for_history():
    network = {"lines": [{"line_id": "A-B", "state": "energized", "from": "A", "to": "B"}], "stations": []}
    document = Document(build_word_report("2025-03-11T10:00:00", network, [], transits={"A-B": 12.34}))
    assert [c.text for c in document.tables[0].rows[0].cells][-1] == "Transit (MW)"
    assert document.tables[0].rows[1].cells[-1].text == "12,3"
