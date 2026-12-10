from io import BytesIO
from typing import Iterable, Mapping

from docx import Document


def build_word_report(
    timestamp: str,
    network: Mapping,
    constraints: Iterable[Mapping],
) -> BytesIO:
    """Génère un rapport Word du réseau à un instant donné (noms réels des postes s'ils sont configurés)."""
    document = Document()
    document.add_heading("Schéma de fonctionnement HTB", level=1)
    document.add_paragraph(f"Instant étudié : {timestamp}")

    document.add_heading("État du réseau", level=2)
    table = document.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    headers = table.rows[0].cells
    headers[0].text = "Ligne"
    headers[1].text = "État"
    headers[2].text = "Source"

    for line in network.get("lines", []):
        row = table.add_row().cells
        row[0].text = str(line.get("name", line.get("line_id", "")))
        row[1].text = str(line.get("state", "unknown"))
        row[2].text = str(line.get("source", "none"))

    document.add_heading("Contraintes", level=2)
    constraint_list = list(constraints)
    if constraint_list:
        for constraint in constraint_list:
            number = constraint.get("number", constraint.get("order", ""))
            document.add_paragraph(
                f"{number}. {constraint.get('text', '')}",
                style="List Number",
            )
    else:
        document.add_paragraph("Aucune contrainte renseignée.")

    document.add_heading("Sous-schémas des postes", level=2)
    station_ids = sorted({
        station
        for line in network.get("lines", [])
        for station in (line.get("from"), line.get("to"))
        if station
    })
    names = {station["id"]: station.get("name", station["id"]) for station in network.get("stations", [])}
    if station_ids:
        for station_id in station_ids:
            name = names.get(station_id, station_id)
            document.add_paragraph(station_id if name == station_id else f"{name} ({station_id})")
    else:
        document.add_paragraph("Aucun poste disponible.")

    output = BytesIO()
    document.save(output)
    output.seek(0)
    return output
