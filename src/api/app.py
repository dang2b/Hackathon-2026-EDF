from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse

from src.core.diff import diff_states
from src.exports.word import build_word_report
from src.config import load_config, load_display, load_station_names, resolve
from src.naming import apply_station_names
from src.core.backup import assess_backup
from src.core.n1 import added_line, analyze_n1, compare_risks
from src.core.open_data import load_station_capacities
from src.core.sqlite_measures import get_antenna_stations_from_db, get_transits_from_db
from src.core.sqlite_state import (
    DatabaseNotReady,
    get_constraints_from_db,
    get_network_state_from_db,
    get_network_topology_from_db,
    parse_timestamp,
)

app = FastAPI(title="Réseau HTB Corse", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost",
        "http://localhost:5500",
        "http://127.0.0.1",
        "http://127.0.0.1:5500",
    ],
    allow_methods=["GET"],
    allow_headers=["*"],
)
DB_PATH = resolve(load_config()["paths"]["database"])


@app.exception_handler(DatabaseNotReady)
def database_not_ready(request, error: DatabaseNotReady):
    """Base absente ou vide : erreur explicite (503), jamais de données de remplacement."""
    return JSONResponse(status_code=503, content={"detail": str(error)})


def network_state(timestamp: str):
    return apply_station_names(get_network_state_from_db(timestamp, DB_PATH), load_station_names())


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs", status_code=307)


@app.get("/state")
def state(t: str = Query(..., description="Instant ISO 8601")):
    try:
        return network_state(t)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=f"Instant invalide: {error}") from error


@app.get("/diff")
def diff(t1: str, t2: str):
    try:
        before = network_state(t1)
        after = network_state(t2)
        return diff_states(before, after)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=f"Instant invalide: {error}") from error


@app.get("/constraints/{line_id}")
def constraints(line_id: str):
    topology = get_network_topology_from_db(DB_PATH)
    known_lines = {line["id"] for line in topology["lines"]}
    if line_id not in known_lines:
        raise HTTPException(status_code=404, detail="Ligne inconnue")
    return {"line_id": line_id, "constraints": get_constraints_from_db(line_id, DB_PATH)}


@app.get("/network")
def network():
    return apply_station_names(get_network_topology_from_db(DB_PATH), load_station_names())


@app.get("/transits")
def transits(t: str = Query(..., description="Instant ISO 8601")):
    """Transit (MW) de chaque ligne à l'instant t ; vide hors de 2025, seule année mesurée."""
    try:
        return get_transits_from_db(t, DB_PATH)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=f"Instant invalide: {error}") from error


@app.get("/antenna")
def antenna_stations():
    """Postes en antenne : charge hebdomadaire et limites de reprise N-2 (hiver, été)."""
    return get_antenna_stations_from_db(DB_PATH)


@app.get("/capacities")
def station_capacities():
    """Capacités d'accueil des postes sources (open data EDF Corse), par identifiant de poste."""
    paths = load_config()["paths"]
    return load_station_capacities(resolve(paths["open_data_capacities"]), resolve(paths["station_names"]))


@app.get("/config")
def display_config():
    """Couleurs, libellés, couches et unités de config/config.yaml (section display).

    Relu à chaque appel : une modification de la configuration est visible
    au rechargement de la page, sans relancer l'API.
    """
    try:
        return load_display()
    except ValueError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error


def parse_virtual_ids(line_ids: str, topology: dict) -> set[str]:
    """Lignes consignées virtuellement, séparées par des virgules ; 422 si une ligne est inconnue."""
    virtual_ids = {item.strip() for item in line_ids.split(",") if item.strip()}
    unknown_ids = virtual_ids - {line["id"] for line in topology["lines"]}
    if unknown_ids:
        raise HTTPException(status_code=422, detail=f"Ligne(s) inconnue(s): {', '.join(sorted(unknown_ids))}")
    return virtual_ids


def parse_added_lines(added: str, topology: dict) -> list[dict]:
    """Lignes ajoutées virtuellement « PosteA-PosteB », séparées par des virgules ; 422 si invalide."""
    stations = {station["id"] for station in topology["stations"]}
    result, seen = [], set()
    for item in (part.strip() for part in added.split(",")):
        if not item:
            continue
        ends = item.split("-")
        if len(ends) != 2 or not all(ends):
            raise HTTPException(status_code=422, detail=f"Ligne ajoutée mal écrite (attendu PosteA-PosteB): {item}")
        unknown = [end for end in ends if end not in stations]
        if unknown:
            raise HTTPException(status_code=422, detail=f"Poste(s) inconnu(s) dans la ligne ajoutée {item}: {', '.join(unknown)}")
        if ends[0] == ends[1]:
            raise HTTPException(status_code=422, detail=f"Ligne ajoutée entre un poste et lui-même: {item}")
        line = added_line(*ends)
        if line["line_id"] not in seen:
            seen.add(line["line_id"])
            result.append(line)
    return result


def compute_n1(t: str, line_ids: str, added: str = "") -> tuple[dict, dict]:
    """État du réseau à t et analyse N-1, avec les lignes consignées et les lignes ajoutées virtuellement.

    Avec des lignes ajoutées, la réponse contient aussi « reinforcement » : l'effet du renforcement
    par rapport à la même situation sans ces lignes.
    """
    try:
        state_data = network_state(t)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=f"Instant invalide: {error}") from error
    topology = get_network_topology_from_db(DB_PATH)
    virtual_ids = parse_virtual_ids(line_ids, topology)
    additions = parse_added_lines(added, topology)
    out_ids = {line["line_id"] for line in state_data["lines"] if line["state"] == "out_of_service"}

    def analyze(extra):
        return analyze_n1(
            topology["stations"],
            topology["lines"],
            open_line_ids=virtual_ids,
            out_of_service_line_ids=out_ids,
            added_lines=extra,
        )

    result = analyze(additions)
    payload = {
        "timestamp": state_data["timestamp"],
        "source": state_data["source"],
        "virtual_outages": sorted(virtual_ids),
        "virtual_additions": additions,
        **result,
    }
    if additions:
        payload["reinforcement"] = compare_risks(analyze([]), result)
    return state_data, payload


@app.get("/n1")
def n1_analysis(
    t: str = Query(..., description="Instant ISO 8601"),
    line_ids: str = Query("", description="Lignes consignées virtuellement, séparées par des virgules"),
    added_lines: str = Query("", description="Lignes ajoutées virtuellement (renforcement), « PosteA-PosteB » séparées par des virgules"),
):
    return compute_n1(t, line_ids, added_lines)[1]


@app.get("/export/word")
def export_word(
    t: str = Query(..., description="Instant ISO 8601"),
    line_ids: str = Query("", description="Lignes consignées virtuellement (simulation), séparées par des virgules"),
    added_lines: str = Query("", description="Lignes ajoutées virtuellement (renforcement), « PosteA-PosteB » séparées par des virgules"),
):
    """Rapport Word du jour : schéma, état, transits (2025), alertes N-1 et capacités de reprise, contraintes.

    Avec line_ids, le rapport décrit la simulation : ces lignes sont marquées « consignation simulée ».
    Avec added_lines, il décrit aussi le renforcement simulé et son effet sur les risques N-1.
    """
    state_data, n1 = compute_n1(t, line_ids, added_lines)
    virtual_ids = set(n1["virtual_outages"])
    for line in state_data["lines"]:
        if line["line_id"] in virtual_ids:
            line["state"] = "virtual_outage"
    for line in n1["virtual_additions"]:
        state_data["lines"].append({
            "id": line["line_id"], "line_id": line["line_id"], "name": line["line_id"],
            "from": line["station_a"], "to": line["station_b"], "circuit": None,
            "state": "virtual_addition", "source": "simulation",
        })
    open_line_ids = sorted(
        line["line_id"] for line in state_data["lines"] if line["state"] in ("out_of_service", "virtual_outage")
    )
    constraints_data = []
    for open_line_id in open_line_ids:
        constraints_data.extend(get_constraints_from_db(open_line_id, DB_PATH))

    antenna = get_antenna_stations_from_db(DB_PATH)
    winter_months = load_config().get("analysis", {}).get("winter_months", [1, 2, 3, 10, 11, 12])
    at_risk = set(n1["isolated_stations"]) | {s for risk in n1["risks"] for s in risk["isolated_stations"]}
    backup = assess_backup(at_risk, antenna, parse_timestamp(t), winter_months)
    transits = get_transits_from_db(t, DB_PATH)["transits"]

    report = build_word_report(
        t, state_data, constraints_data, load_display()["line_states"],
        n1=n1, backup=backup, transits=transits,
    )
    name = "rapport-htb-simulation.docx" if virtual_ids or n1["virtual_additions"] else "rapport-htb.docx"
    headers = {"Content-Disposition": f'attachment; filename="{name}"'}
    return StreamingResponse(
        report,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers=headers,
    )


