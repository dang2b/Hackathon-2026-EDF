from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse

from src.core.diff import diff_states
from src.exports.word import build_word_report
from src.config import load_config, load_display, load_station_names, resolve
from src.naming import apply_station_names
from src.core.n1 import analyze_n1
from src.core.open_data import load_station_capacities
from src.core.sqlite_measures import get_antenna_stations_from_db, get_transits_from_db
from src.core.sqlite_state import (
    DatabaseNotReady,
    get_constraints_from_db,
    get_network_state_from_db,
    get_network_topology_from_db,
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


@app.get("/n1")
def n1_analysis(
    t: str = Query(..., description="Instant ISO 8601"),
    line_ids: str = Query("", description="Lignes consignées virtuellement, séparées par des virgules"),
):
    try:
        state_data = network_state(t)
        topology = get_network_topology_from_db(DB_PATH)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=f"Instant invalide: {error}") from error

    virtual_ids = {item.strip() for item in line_ids.split(",") if item.strip()}
    known_line_ids = {line["id"] for line in topology["lines"]}
    unknown_ids = virtual_ids - known_line_ids
    if unknown_ids:
        raise HTTPException(status_code=422, detail=f"Ligne(s) inconnue(s): {', '.join(sorted(unknown_ids))}")
    out_ids = {
        line["line_id"]
        for line in state_data["lines"]
        if line["state"] == "out_of_service"
    }

    result = analyze_n1(
        topology["stations"],
        topology["lines"],
        open_line_ids=virtual_ids,
        out_of_service_line_ids=out_ids,
    )
    return {
        "timestamp": state_data["timestamp"],
        "source": state_data["source"],
        "virtual_outages": sorted(virtual_ids),
        **result,
    }


@app.get("/export/word")
def export_word(t: str = Query(..., description="Instant ISO 8601")):
    try:
        state_data = network_state(t)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=f"Instant invalide: {error}") from error

    open_line_ids = {
        line["line_id"]
        for line in state_data["lines"]
        if line["state"] == "out_of_service"
    }
    constraints_data = []
    for open_line_id in sorted(open_line_ids):
        constraints_data.extend(get_constraints_from_db(open_line_id, DB_PATH))
    report = build_word_report(t, state_data, constraints_data, load_display()["line_states"])
    headers = {"Content-Disposition": 'attachment; filename="rapport-htb.docx"'}
    return StreamingResponse(
        report,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers=headers,
    )
