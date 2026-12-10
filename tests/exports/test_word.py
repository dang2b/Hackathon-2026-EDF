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
