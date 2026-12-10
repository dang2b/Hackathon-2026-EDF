from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import RedirectResponse, StreamingResponse

from src.api.demo_data import CONSTRAINTS, HISTORY, TOPOLOGY, WORKS
from src.core.constraints import get_constraints
from src.core.diff import diff_states
from src.core.state import get_network_state
from src.exports.word import build_word_report
from src.config import resolve
from src.core.sqlite_state import (
    get_constraints_from_db,
    get_network_state_from_db,
    get_network_topology_from_db,
)

app = FastAPI(title="Réseau HTB Corse", version="0.1.0")
DB_PATH = resolve("data/htb.db")


def network_state(timestamp: str):
    try:
        return get_network_state_from_db(timestamp, DB_PATH)
    except (FileNotFoundError, ValueError):
        return get_network_state(timestamp, TOPOLOGY, HISTORY, WORKS)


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
    try:
        topology = get_network_topology_from_db(DB_PATH)
        db_constraints = get_constraints_from_db(line_id, DB_PATH)
        known_lines = {line["id"] for line in topology["lines"]}
        if line_id not in known_lines:
            raise HTTPException(status_code=404, detail="Ligne inconnue")
        return {"line_id": line_id, "constraints": db_constraints}
    except FileNotFoundError:
        known_lines = {line["id"] for line in TOPOLOGY["lines"]}
        if line_id not in known_lines:
            raise HTTPException(status_code=404, detail="Ligne inconnue")
        return {"line_id": line_id, "constraints": get_constraints(line_id, CONSTRAINTS)}


@app.get("/network")
def network():
    try:
        return get_network_topology_from_db(DB_PATH)
    except FileNotFoundError:
        return TOPOLOGY


@app.get("/export/word")
def export_word(t: str = Query(..., description="Instant ISO 8601")):
    try:
        state_data = network_state(t)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=f"Instant invalide: {error}") from error

    constraints_data = (
        get_constraints_from_db("Poste16-Poste40", DB_PATH)
        if DB_PATH.exists()
        else CONSTRAINTS
    )
    report = build_word_report(t, state_data, constraints_data)
    headers = {"Content-Disposition": 'attachment; filename="rapport-htb.docx"'}
    return StreamingResponse(
        report,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers=headers,
    )
