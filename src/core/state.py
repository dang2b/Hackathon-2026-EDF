from datetime import datetime, timezone
from typing import Iterable, Mapping


def parse_datetime(value: datetime | str) -> datetime:
    if isinstance(value, datetime):
        return value
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def _is_active(record: Mapping, timestamp: datetime) -> bool:
    start = parse_datetime(record["start"])
    end = record.get("end")
    if end is None:
        return timestamp >= start
    return start <= timestamp <= parse_datetime(end)


def get_line_state(
    line_id: str,
    timestamp: datetime | str,
    history: Iterable[Mapping],
    works: Iterable[Mapping] | None = None,
) -> Mapping:
    """Calcule l'état d'une ligne à un instant donné."""
    instant = parse_datetime(timestamp)
    history_records = list(history)
    work_records = list(works or [])

    is_future = instant > datetime.now(tz=instant.tzinfo) if instant.tzinfo else instant > datetime.now()
    if is_future:
        active_works = [
            record for record in work_records
            if record["line_id"] == line_id and _is_active(record, instant)
        ]
        if active_works:
            active_works.sort(key=lambda record: parse_datetime(record["start"]), reverse=True)
            work = active_works[0]
            return {
                "line_id": line_id,
                "state": work.get("state", "work"),
                "source": "forecast",
                "record_id": work.get("id"),
            }

    active_history = [
        record for record in history_records
        if record["line_id"] == line_id and _is_active(record, instant)
    ]
    if active_history:
        active_history.sort(key=lambda record: parse_datetime(record["start"]), reverse=True)
        history_record = active_history[0]
        return {
            "line_id": line_id,
            "state": history_record.get("state", "unknown"),
            "source": "historical",
            "record_id": history_record.get("id"),
        }

    return {"line_id": line_id, "state": "unknown", "source": "none", "record_id": None}


def get_network_state(
    timestamp: datetime | str,
    topology: Mapping,
    history: Iterable[Mapping],
    works: Iterable[Mapping] | None = None,
) -> Mapping:
    instant = parse_datetime(timestamp)
    lines = []
    for line in topology["lines"]:
        state = get_line_state(line["id"], instant, history, works)
        lines.append({**line, **state})

    is_future = instant > datetime.now(tz=instant.tzinfo) if instant.tzinfo else instant > datetime.now()
    return {
        "timestamp": instant.isoformat(),
        "source": "forecast" if is_future else "historical",
        "lines": lines,
    }
