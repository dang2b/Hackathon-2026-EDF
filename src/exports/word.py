import struct
import zlib
from io import BytesIO
from typing import Iterable, Mapping

from docx import Document
from docx.shared import Inches


COLORS = {
    "energized": (0, 158, 115),
    "out_of_service": (213, 94, 0),
    "degraded": (230, 159, 0),
    "virtual_outage": (204, 121, 167),
    "unknown": (153, 153, 153),
}


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + chunk_type
        + data
        + struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)
    )


def _draw_line(pixels: bytearray, width: int, x1: int, y1: int, x2: int, y2: int, color: tuple[int, int, int], thickness: int = 3) -> None:
    dx = abs(x2 - x1)
    sx = 1 if x1 < x2 else -1
    dy = -abs(y2 - y1)
    sy = 1 if y1 < y2 else -1
    error = dx + dy

    while True:
        for offset_x in range(-thickness, thickness + 1):
            for offset_y in range(-thickness, thickness + 1):
                if offset_x * offset_x + offset_y * offset_y > thickness * thickness:
                    continue
                px = x1 + offset_x
                py = y1 + offset_y
                if 0 <= px < width and 0 <= py < len(pixels) // (width * 3):
                    index = (py * width + px) * 3
                    pixels[index:index + 3] = bytes(color)

        if x1 == x2 and y1 == y2:
            break
        twice_error = 2 * error
        if twice_error >= dy:
            error += dy
            x1 += sx
        if twice_error <= dx:
            error += dx
            y1 += sy


def _draw_circle(pixels: bytearray, width: int, cx: int, cy: int, radius: int, color: tuple[int, int, int]) -> None:
    height = len(pixels) // (width * 3)
    for py in range(max(0, cy - radius), min(height, cy + radius + 1)):
        for px in range(max(0, cx - radius), min(width, cx + radius + 1)):
            if (px - cx) ** 2 + (py - cy) ** 2 <= radius ** 2:
                index = (py * width + px) * 3
                pixels[index:index + 3] = bytes(color)


def build_network_png(network: Mapping) -> BytesIO:
    """Produit une image PNG locale du réseau sans bibliothèque graphique externe."""
    width, height = 1200, 700
    pixels = bytearray((248, 250, 252) * (width * height))

    stations = network.get("stations", [])
    position_by_id = {}

    coordinate_stations = [
        station for station in stations
        if station.get("latitude") is not None and station.get("longitude") is not None
    ]
    if coordinate_stations:
        latitudes = [float(station["latitude"]) for station in coordinate_stations]
        longitudes = [float(station["longitude"]) for station in coordinate_stations]
        min_lat, max_lat = min(latitudes), max(latitudes)
        min_lon, max_lon = min(longitudes), max(longitudes)
        lat_span = max(max_lat - min_lat, 0.0001)
        lon_span = max(max_lon - min_lon, 0.0001)
        for station in coordinate_stations:
            station_id = station.get("id", station.get("name"))
            x = int(80 + (float(station["longitude"]) - min_lon) / lon_span * (width - 160))
            y = int(height - 80 - (float(station["latitude"]) - min_lat) / lat_span * (height - 160))
            position_by_id[station_id] = (x, y)

    line_items = network.get("lines", [])
    fallback_stations = sorted({
        station
        for line in line_items
        for station in (line.get("from"), line.get("to"))
        if station
    })
    for index, station_id in enumerate(fallback_stations):
        if station_id not in position_by_id:
            columns = 7
            column = index % columns
            row = index // columns
            position_by_id[station_id] = (150 + column * 150, 120 + row * 150)

    for line in line_items:
        station_a = line.get("from", line.get("station_a"))
        station_b = line.get("to", line.get("station_b"))
        if station_a not in position_by_id or station_b not in position_by_id:
            continue
        x1, y1 = position_by_id[station_a]
        x2, y2 = position_by_id[station_b]
        color = COLORS.get(line.get("state", "unknown"), COLORS["unknown"])
        _draw_line(pixels, width, x1, y1, x2, y2, color)

    for position in position_by_id.values():
        _draw_circle(pixels, width, position[0], position[1], 7, (0, 114, 178))

    raw = bytearray()
    for y in range(height):
        raw.append(0)
        start = y * width * 3
        raw.extend(pixels[start:start + width * 3])

    png = BytesIO()
    png.write(b"\x89PNG\r\n\x1a\n")
    png.write(_png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)))
    png.write(_png_chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
    png.write(_png_chunk(b"IEND", b""))
    png.seek(0)
    return png


def build_word_report(
    timestamp: str,
    network: Mapping,
    constraints: Iterable[Mapping],
) -> BytesIO:
    """Génère un rapport Word du réseau à un instant donné (noms réels des postes s'ils sont configurés)."""
    document = Document()
    document.add_heading("Schéma de fonctionnement HTB", level=1)
    document.add_paragraph(f"Instant étudié : {timestamp}")

    document.add_heading("Schéma du réseau", level=2)
    document.add_picture(build_network_png(network), width=Inches(6.8))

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
