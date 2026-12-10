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
