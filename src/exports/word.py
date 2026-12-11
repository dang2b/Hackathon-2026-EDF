import math
from io import BytesIO
from pathlib import Path
from typing import Iterable, Mapping

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont


# Couleurs par défaut des états (mêmes valeurs que config/config.yaml, section display.line_states).
COLORS = {
    "energized": "#1057C8",
    "out_of_service": "#FE5815",
    "degraded": "#E0A000",
    "virtual_outage": "#8A4FC8",
    "virtual_addition": "#00965E",
    "unknown": "#999999",
}
LABELS = {
    "energized": "Sous tension",
    "out_of_service": "Consignée pour travaux",
    "degraded": "État spécial (dégradé)",
    "virtual_outage": "Consignation simulée",
    "virtual_addition": "Ligne ajoutée (simulation)",
    "unknown": "État inconnu",
}
STATION_COLOR = "#001A70"
# Charte du document : bleu foncé et orange EDF, police Arial.
NAVY, ORANGE, GREY = "001A70", "FE5815", "5B6779"
# Police Inter, déjà embarquée pour l'interface (licence OFL) : accents et lisibilité.
FONT_PATH = Path(__file__).resolve().parents[2] / "web" / "vendor" / "fonts" / "inter-latin-wght.woff2"
SCALE = 2          # dessin en double résolution puis réduction : traits et textes lissés
WIDTH = 900        # largeur finale de l'image, en pixels
MARGIN = 70


def _project(stations: list[Mapping], width: int, margin: int) -> tuple[dict, int]:
    """Positions (x, y) des postes, proportions géographiques conservées.

    Une seule échelle pour les deux axes, avec la correction cos(latitude) :
    un degré de longitude est plus court qu'un degré de latitude en Corse.
    """
    placed = [s for s in stations if s.get("latitude") is not None and s.get("longitude") is not None]
    if not placed:
        return {}, width
    lats = [float(s["latitude"]) for s in placed]
    lons = [float(s["longitude"]) for s in placed]
    k = math.cos(math.radians((min(lats) + max(lats)) / 2))
    span_x = max((max(lons) - min(lons)) * k, 1e-4)
    span_y = max(max(lats) - min(lats), 1e-4)
    scale = (width - 2 * margin) / span_x
    height = int(span_y * scale) + 2 * margin
    positions = {
        s["id"]: (
            margin + (float(s["longitude"]) - min(lons)) * k * scale,
            margin + (max(lats) - float(s["latitude"])) * scale,
        )
        for s in placed
    }
    return positions, height


def _font(size: int) -> ImageFont.FreeTypeFont:
    """Police Inter en graisse 600 ; police par défaut de Pillow si elle ne peut pas être lue."""
    try:
        font = ImageFont.truetype(str(FONT_PATH), size)
        try:
            font.set_variation_by_axes([600])
        except OSError:
            pass
        return font
    except OSError:
        return ImageFont.load_default(size=size)


def _overlaps(box: tuple, boxes: list[tuple]) -> bool:
    return any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in boxes)


def _dashed(draw: ImageDraw.ImageDraw, a: tuple, b: tuple, fill: str, width: int, dash: float, gap: float) -> None:
    length = math.dist(a, b)
    if length == 0:
        return
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    pos = 0.0
    while pos < length:
        end = min(pos + dash, length)
        draw.line([(a[0] + ux * pos, a[1] + uy * pos), (a[0] + ux * end, a[1] + uy * end)], fill=fill, width=width)
        pos = end + gap


def build_network_png(network: Mapping, line_styles: Mapping | None = None) -> BytesIO:
    """Schéma du réseau en PNG : postes à leurs coordonnées, lignes colorées par état, noms, légende.

    line_styles : section display.line_states de la configuration ({état: {color, label}}) ;
    à défaut, couleurs et libellés par défaut ci-dessus.
    """
    colors = {**COLORS, **{k: v["color"] for k, v in (line_styles or {}).items() if "color" in v}}
    labels = {**LABELS, **{k: v["label"] for k, v in (line_styles or {}).items() if "label" in v}}
    s = SCALE
    stations = list(network.get("stations", []))
    positions, height = _project(stations, WIDTH * s, MARGIN * s)
    lines = [l for l in network.get("lines", []) if l.get("from") in positions and l.get("to") in positions]
    states = [st for st in colors if any(l.get("state", "unknown") == st for l in lines)]
    legend_h = (30 + 26 * len(states)) * s
    image = Image.new("RGB", (WIDTH * s, height + legend_h), "white")
    draw = ImageDraw.Draw(image)
    font = _font(13 * s)

    # Circuits doublés (_A, _B) : légèrement décalés pour rester visibles.
    pairs: dict[tuple, list] = {}
    for line in lines:
        pairs.setdefault(tuple(sorted((line["from"], line["to"]))), []).append(line)
    for group in pairs.values():
        for index, line in enumerate(group):
            (x1, y1), (x2, y2) = positions[line["from"]], positions[line["to"]]
            shift = (index - (len(group) - 1) / 2) * 5 * s
            length = math.dist((x1, y1), (x2, y2)) or 1
            nx, ny = -(y2 - y1) / length * shift, (x2 - x1) / length * shift
            a, b = (x1 + nx, y1 + ny), (x2 + nx, y2 + ny)
            state = line.get("state", "unknown")
            if state == "energized":
                draw.line([a, b], fill=colors[state], width=3 * s)
            else:
                _dashed(draw, a, b, colors.get(state, colors["unknown"]), 4 * s, 9 * s, 5 * s)

    names = {st["id"]: st.get("name") or st["id"] for st in stations}
    center_x = WIDTH * s / 2
    r = 5 * s
    for x, y in positions.values():
        draw.ellipse([x - r, y - r, x + r, y + r], fill=STATION_COLOR, outline="white", width=s)
    # Noms vers l'extérieur de l'île ; si la place est prise, autre côté puis au-dessus ou en dessous.
    placed: list[tuple] = []
    for station_id, (x, y) in sorted(positions.items(), key=lambda item: item[1][1]):
        right = x >= center_x
        d, h = 8 * s, 15 * s
        candidates = [(d, 0, "lm" if right else "rm"), (-d, 0, "rm" if right else "lm"),
                      (0, -h, "md"), (0, h, "ma"), (d, -h, "lm"), (d, h, "lm"), (-d, -h, "rm"), (-d, h, "rm")]
        if not right:
            candidates[0], candidates[1] = (-d, 0, "rm"), (d, 0, "lm")
        chosen = None
        for dx, dy, anchor in candidates:
            box = draw.textbbox((x + dx, y + dy), names[station_id], font=font, anchor=anchor, stroke_width=2 * s)
            if not _overlaps(box, placed):
                chosen = (dx, dy, anchor, box)
                break
        if chosen is None:
            dx, dy, anchor = candidates[0]
            chosen = (dx, dy, anchor, draw.textbbox((x + dx, y + dy), names[station_id], font=font, anchor=anchor))
        dx, dy, anchor, box = chosen
        placed.append(box)
        draw.text((x + dx, y + dy), names[station_id], font=font, fill="#0B1533",
                  anchor=anchor, stroke_width=2 * s, stroke_fill="white")

    # Légende des états présents
    y = height + 10 * s
    draw.text((MARGIN * s, y), "Légende", font=font, fill="#0B1533")
    for state in states:
        y += 26 * s
        a, b = (MARGIN * s, y), (MARGIN * s + 40 * s, y)
        if state == "energized":
            draw.line([a, b], fill=colors[state], width=3 * s)
        else:
            _dashed(draw, a, b, colors[state], 4 * s, 9 * s, 5 * s)
        draw.text((MARGIN * s + 52 * s, y), labels.get(state, state), font=font, fill="#0B1533", anchor="lm")

    image = image.resize((image.width // s, image.height // s), Image.LANCZOS)
    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    output.seek(0)
    return output


def _style_document(document) -> None:
    """Mise en page du rapport : A4, marges de 2 cm, Arial, titres bleu foncé, pied de page numéroté."""
    for section in document.sections:
        section.page_width, section.page_height = Cm(21), Cm(29.7)
        section.left_margin = section.right_margin = Cm(2)
        section.top_margin = section.bottom_margin = Cm(1.8)
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = footer.add_run("Réseau HTB Corse · EDF Horizon, prototype pédagogique · page ")
        run.font.size, run.font.color.rgb = Pt(8), RGBColor.from_string(GREY)
        number = footer.add_run()
        number.font.size, number.font.color.rgb = Pt(8), RGBColor.from_string(GREY)
        for tag, text in (("begin", None), ("instr", " PAGE "), ("end", None)):
            if tag == "instr":
                element = OxmlElement("w:instrText")
                element.set(qn("xml:space"), "preserve")
                element.text = text
            else:
                element = OxmlElement("w:fldChar")
                element.set(qn("w:fldCharType"), tag)
            number._r.append(element)
    sizes = {"Normal": 10, "Title": 22, "Heading 1": 20, "Heading 2": 13, "Heading 3": 11, "List Bullet": 10}
    for name, size in sizes.items():
        style = document.styles[name]
        style.font.name, style.font.size = "Arial", Pt(size)
        style.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            style.element.rPr.rFonts.attrib.pop(qn(attr), None)
        if name.startswith("Heading") or name == "Title":
            style.font.color.rgb, style.font.bold = RGBColor.from_string(NAVY), True
    document.styles["Heading 2"].paragraph_format.space_before = Pt(16)
    document.styles["Heading 2"].paragraph_format.space_after = Pt(6)


def _underline(paragraph, color: str = ORANGE, size: int = 12) -> None:
    """Filet sous un paragraphe (le titre du rapport, souligné en orange)."""
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for key, value in (("w:val", "single"), ("w:sz", str(size)), ("w:space", "4"), ("w:color", color)):
        bottom.set(qn(key), value)
    borders.append(bottom)
    paragraph._p.get_or_add_pPr().append(borders)


def _style_table(table) -> None:
    """En-tête blanc sur bleu foncé, répété en haut de chaque page ; texte en 9 points."""
    header = table.rows[0]
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    header._tr.get_or_add_trPr().append(repeat)
    for row_index, row in enumerate(table.rows):
        for cell in row.cells:
            if row_index == 0:
                shading = OxmlElement("w:shd")
                for key, value in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", NAVY)):
                    shading.set(qn(key), value)
                cell._tc.get_or_add_tcPr().append(shading)
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(9)
                    if row_index == 0:
                        run.font.bold, run.font.color.rgb = True, RGBColor(0xFF, 0xFF, 0xFF)


def _station_label(station_id: str, names: Mapping) -> str:
    name = names.get(station_id, station_id)
    return station_id if name == station_id else f"{name} ({station_id})"


def _line_label(line_id: str, names: Mapping, station_a: str | None = None, station_b: str | None = None) -> str:
    """« Castirla – Corscia (Poste17-Poste19) » si les noms des postes sont connus."""
    if station_a is None or station_b is None:
        ends = line_id.lstrip("+").split("_")[0].split("-")
        if len(ends) != 2:
            return line_id
        station_a, station_b = ends
    a, b = names.get(station_a, station_a), names.get(station_b, station_b)
    return line_id if (a, b) == (station_a, station_b) else f"{a} – {b} ({line_id})"


def _backup_text(entry: Mapping | None) -> str:
    if not entry or entry["status"] == "inconnu":
        return "capacité de reprise non renseignée"
    load = f"{entry['load_mw']:.1f}".replace(".", ",")
    limit = f"{entry['limit_mw']:.1f}".replace(".", ",")
    if entry["status"] == "secours partiel":
        deficit = f"{entry['deficit_mw']:.1f}".replace(".", ",")
        return f"secours partiel : {load} MW à reprendre, {limit} MW de reprise ({entry['season']}), déficit de {deficit} MW"
    return f"secours complet : {load} MW à reprendre, {limit} MW de reprise ({entry['season']})"


def _add_reinforcement(document, reinforcement: Mapping, names: Mapping) -> None:
    """Effet du renforcement simulé : risques supprimés ou réduits, postes reconnectés."""
    document.add_heading("Effet du renforcement simulé", level=3)
    stations = lambda ids: ", ".join(names.get(s, s) for s in ids)
    lines = []
    if reinforcement["reconnected_stations"]:
        lines.append(f"Postes de nouveau alimentés : {stations(reinforcement['reconnected_stations'])}.")
    for risk in reinforcement["removed_risks"]:
        lines.append(f"Risque supprimé : la perte de {_line_label(risk['line_id'], names)} n'isolerait plus {stations(risk['isolated_stations'])}.")
    for risk in reinforcement["reduced_risks"]:
        lines.append(f"Risque réduit : la perte de {_line_label(risk['line_id'], names)} n'isolerait plus {stations(risk['no_longer_isolated'])}.")
    for text in lines or ["Le renforcement ne supprime aucun risque à cet instant."]:
        document.add_paragraph(text, style="List Bullet")


def _add_n1_section(document, n1: Mapping, backup: list[Mapping], names: Mapping) -> None:
    """Alertes N-1 : postes déjà isolés, puis lignes dont la perte isolerait des postes."""
    by_station = {entry["station"]: entry for entry in backup}
    document.add_heading("Alertes N-1", level=2)
    if n1.get("reinforcement"):
        _add_reinforcement(document, n1["reinforcement"], names)
    isolated = n1.get("isolated_stations", [])
    if isolated:
        document.add_paragraph(f"Postes déjà sans alimentation : {len(isolated)}.")
        for station in isolated:
            document.add_paragraph(
                f"{_station_label(station, names)} : {_backup_text(by_station.get(station))}.",
                style="List Bullet",
            )
    else:
        document.add_paragraph("Aucun poste sans alimentation.")

    risks = n1.get("risks", [])
    if not risks:
        document.add_paragraph("Aucune ligne critique : la perte d'une seconde ligne n'isolerait aucun poste.")
        return
    document.add_paragraph(
        f"Lignes critiques : {len(risks)}. La perte d'une de ces lignes, en plus des consignations, "
        "isolerait les postes indiqués (de la plus critique à la moins critique)."
    )
    table = document.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    for cell, title in zip(table.rows[0].cells, ["Perte de la ligne", "Postes qui perdraient leur alimentation", "Capacité de reprise"]):
        cell.text = title
    for risk in risks:
        row = table.add_row().cells
        row[0].text = _line_label(risk["line_id"], names)
        row[1].text = ", ".join(_station_label(s, names) for s in risk["isolated_stations"])
        row[2].text = "\n".join(
            f"{names.get(s, s)} : {_backup_text(by_station.get(s))}" for s in risk["isolated_stations"]
        )
    _style_table(table)


def build_word_report(
    timestamp: str,
    network: Mapping,
    constraints: Iterable[Mapping],
    line_styles: Mapping | None = None,
    n1: Mapping | None = None,
    backup: Iterable[Mapping] | None = None,
    transits: Mapping | None = None,
) -> BytesIO:
    """Génère un rapport Word du réseau à un instant donné (noms réels des postes s'ils sont configurés).

    n1 : résultat de l'analyse N-1 (route /n1), avec les lignes consignées virtuellement ;
    backup : capacités de reprise des postes menacés (src/core/backup.py) ;
    transits : transit (MW) par ligne, pour une date de l'historique.
    """
    names = {station["id"]: station.get("name", station["id"]) for station in network.get("stations", [])}
    virtual = list((n1 or {}).get("virtual_outages", []))
    document = Document()
    _style_document(document)
    _underline(document.add_heading("Schéma de fonctionnement HTB", level=1))
    document.add_paragraph(f"Instant étudié : {timestamp}")
    if virtual:
        document.add_paragraph(
            "Simulation : lignes consignées virtuellement : "
            + ", ".join(_line_label(line_id, names) for line_id in virtual) + "."
        )
    additions = list((n1 or {}).get("virtual_additions", []))
    if additions:
        document.add_paragraph(
            "Simulation : lignes ajoutées virtuellement (renforcement) : "
            + ", ".join(_line_label(line["line_id"], names, line["station_a"], line["station_b"]) for line in additions) + "."
        )
    document.add_paragraph(
        "Prototype pédagogique : données anonymisées, contraintes fictives, unités à valider. "
        "Ce document ne doit pas guider des manœuvres réelles."
    )

    document.add_heading("Schéma du réseau", level=2)
    picture = build_network_png(network, line_styles)
    with Image.open(picture) as image:
        ratio = image.width / image.height
    picture.seek(0)
    # Tenir dans une page A4 portrait : 6,3 pouces de large, 8,3 de haut au plus.
    document.add_picture(picture, width=Inches(min(6.3, 8.3 * ratio)))

    document.add_heading("État du réseau", level=2)
    labels = {**LABELS, **{key: style.get("label", LABELS.get(key, key)) for key, style in (line_styles or {}).items()}}
    transits = transits or {}
    columns = ["Ligne", "État", "Source"] + (["Transit (MW)"] if transits else [])
    table = document.add_table(rows=1, cols=len(columns))
    table.style = "Table Grid"
    for cell, title in zip(table.rows[0].cells, columns):
        cell.text = title

    for line in network.get("lines", []):
        row = table.add_row().cells
        line_id = str(line.get("line_id", line.get("name", "")))
        row[0].text = _line_label(line_id, names, line.get("from"), line.get("to"))
        row[1].text = labels.get(line.get("state", "unknown"), str(line.get("state", "unknown")))
        row[2].text = {"historical": "historique", "forecast": "prévisionnel"}.get(line.get("source"), str(line.get("source", "")))
        if transits:
            value = transits.get(line_id)
            row[3].text = "" if value is None else f"{value:.1f}".replace(".", ",")
    _style_table(table)

    if n1 is not None:
        _add_n1_section(document, n1, list(backup or []), names)

    document.add_heading("Contraintes", level=2)
    constraint_list = list(constraints)
    if constraint_list:
        current_line = None
        for constraint in constraint_list:
            line_id = constraint.get("line_id")
            if line_id and line_id != current_line:
                document.add_heading(_line_label(line_id, names), level=3)
                current_line = line_id
            number = constraint.get("number", constraint.get("order", ""))
            document.add_paragraph(f"{number}. {constraint.get('text', '')}")
    else:
        document.add_paragraph("Aucune contrainte renseignée.")

    document.add_heading("Sous-schémas des postes", level=2)
    station_ids = sorted({
        station
        for line in network.get("lines", [])
        for station in (line.get("from"), line.get("to"))
        if station
    })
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
