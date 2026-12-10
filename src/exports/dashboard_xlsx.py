"""Export du tableau de bord d'une période en classeur Excel (openpyxl) : une feuille par tableau.

Entrée : la sortie de src.core.dashboard.build_dashboard (complétée de « period »), la liste des lignes
du réseau (pour leurs extrémités) et les noms affichés des postes. Sortie : un flux .xlsx en mémoire.
"""

from collections.abc import Iterable, Mapping
from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

PERIODS = {"historical": "Historique des consignations", "forecast": "Programme prévisionnel des travaux"}
HEADER_FILL = PatternFill("solid", fgColor="E8EDF2")


def _date(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _sheet(wb: Workbook, title: str, headers: list[str], rows: Iterable[list], first: bool = False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = HEADER_FILL
    for row in rows:
        ws.append(row)
    for i, header in enumerate(headers, start=1):
        width = max([len(str(header))] + [len(str(c.value)) for c in ws[get_column_letter(i)][1:] if c.value is not None])
        ws.column_dimensions[get_column_letter(i)].width = min(60, width + 2)
        for c in ws[get_column_letter(i)][1:]:
            if isinstance(c.value, datetime):
                c.number_format = "dd/mm/yyyy hh:mm"
    ws.freeze_panes = "A2"
    return ws


def build_dashboard_workbook(
    data: Mapping, lines: Iterable[Mapping], station_names: Mapping[str, str], units: Mapping[str, str] | None = None
) -> BytesIO:
    """Classeur : Synthèse, Mois, Lignes coupées, Postes isolés, Lignes critiques, Reprise N-2."""
    power = (units or {}).get("power", "MW")
    name = lambda s: station_names.get(s, s)  # noqa: E731
    ends = {line["line_id"]: line for line in lines}

    def line_label(line_id: str) -> str:
        line = ends.get(line_id)
        if not line:
            return line_id
        circuit = f" ({line['circuit']})" if line.get("circuit") else ""
        return f"{name(line['from'])} — {name(line['to'])}{circuit}"

    k, hours = data["kpis"], data["hours"] or 1
    wb = Workbook()
    _sheet(wb, "Synthèse", ["Indicateur", "Valeur", "Unité"], [
        ["Données", PERIODS.get(data.get("period"), data.get("period")), ""],
        ["Début de la période", _date(data["start"]), ""],
        ["Fin de la période (heure incluse)", _date(data["end"]), ""],
        ["Durée de la période", data["hours"], "h"],
        ["Coupures de lignes", k["episodes"], ""],
        ["Durée moyenne d'une coupure", k["mean_episode_h"], "h"],
        ["Heures-lignes coupées", k["line_hours_out"], "h"],
        ["Au moins une ligne coupée", k["hours_with_outage"], "h"],
        ["Au moins une ligne coupée (part du temps)", round(k["hours_with_outage"] / hours * 100, 1), "%"],
        ["Au moins un poste isolé", k["hours_with_isolation"], "h"],
        ["Au moins un poste isolé (part du temps)", round(k["hours_with_isolation"] / hours * 100, 1), "%"],
        ["Postes isolés au moins une fois", k["stations_isolated"], ""],
        ["Coupures simultanées (max.)", k["max_simultaneous"], ""],
        ["Premier instant du maximum", _date(k["max_simultaneous_at"]), ""],
        ["Lignes critiques en moyenne", k["mean_critical_lines"], ""],
    ], first=True)
    _sheet(wb, "Mois", ["Mois", "Heures avec une ligne coupée", "Heures avec un poste isolé", "Coupures commencées", "Heures-lignes coupées"], (
        [m["month"], m["hours_with_outage"], m["hours_with_isolation"], m["episodes"], m["line_hours_out"]] for m in data["monthly"]
    ))
    _sheet(wb, "Lignes coupées", ["Ligne", "Identifiant", "Coupures", "Heures coupée", "Plus longue (h)", "Début de la plus longue"], (
        [line_label(x["line_id"]), x["line_id"], x["episodes"], x["hours"], x["longest_h"], _date(x["longest_start"])] for x in data["lines"]
    ))
    _sheet(wb, "Postes isolés", ["Poste", "Identifiant", "Fois isolé", "Heures isolé"], (
        [name(x["station"]), x["station"], x["times_isolated"], x["hours_isolated"]] for x in data["stations"]
    ))
    _sheet(wb, "Lignes critiques", ["Ligne", "Identifiant", "Heures critique", "Part du temps (%)"], (
        [line_label(x["line_id"]), x["line_id"], x["hours_critical"], round(x["hours_critical"] / hours * 100, 1)]
        for x in data["critical_lines"]
    ))
    _sheet(wb, "Reprise N-2", ["Poste", "Identifiant", "Semaines en déficit", "Semaines étudiées", f"Déficit max. ({power})", "Semaine du max."], (
        [name(x["station"]), x["station"], x["weeks_deficit"], data.get("weeks"), x["max_deficit_mw"], x["week_of_max"]]
        for x in data["backup"]
    ))
    out = BytesIO()
    wb.save(out)
    out.seek(0)
    return out
