TOPOLOGY = {
    "stations": [
        {"id": "ST-A", "name": "Poste Alpha", "x": 120, "y": 180},
        {"id": "ST-B", "name": "Poste Beta", "x": 430, "y": 100},
        {"id": "ST-C", "name": "Poste Gamma", "x": 690, "y": 220},
    ],
    "lines": [
        {"id": "L-A", "name": "Ligne Alpha-Beta", "from": "ST-A", "to": "ST-B"},
        {"id": "L-B", "name": "Ligne Beta-Gamma", "from": "ST-B", "to": "ST-C"},
        {"id": "L-C", "name": "Ligne Alpha-Gamma", "from": "ST-A", "to": "ST-C"},
    ],
}

HISTORY = [
    {"id": "H-1", "line_id": "L-A", "state": "energized", "start": "2026-01-01T00:00:00", "end": None},
    {"id": "H-2", "line_id": "L-B", "state": "energized", "start": "2026-01-01T00:00:00", "end": "2026-12-09T12:00:00"},
    {"id": "H-3", "line_id": "L-B", "state": "degraded", "start": "2026-12-09T12:00:00", "end": None},
    {"id": "H-4", "line_id": "L-C", "state": "energized", "start": "2026-01-01T00:00:00", "end": None},
]

WORKS = [
    {"id": "W-1", "line_id": "L-A", "state": "degraded", "start": "2026-12-11T08:00:00", "end": "2026-12-11T18:00:00"},
    {"id": "W-2", "line_id": "L-B", "state": "out_of_service", "start": "2026-12-12T06:00:00", "end": "2026-12-12T14:00:00"},
]

CONSTRAINTS = [
    {"line_id": "L-B", "order": 1, "code": "R1", "text": "Maintenir une capacité de secours sur le poste Gamma.", "station_id": "ST-C"},
    {"line_id": "L-B", "order": 2, "code": "R2", "text": "Autorisation locale requise avant remise sous tension.", "station_id": "ST-B"},
]
