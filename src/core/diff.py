from typing import Iterable, Mapping


def diff_states(before: Mapping, after: Mapping) -> Mapping:
    before_lines = {line["line_id"]: line for line in before.get("lines", [])}
    after_lines = {line["line_id"]: line for line in after.get("lines", [])}

    changes = []
    for line_id in sorted(before_lines.keys() | after_lines.keys()):
        before_line = before_lines.get(line_id)
        after_line = after_lines.get(line_id)

        if before_line is None:
            changes.append({"line_id": line_id, "change": "added", "before": None, "after": after_line})
        elif after_line is None:
            changes.append({"line_id": line_id, "change": "removed", "before": before_line, "after": None})
        elif before_line.get("state") != after_line.get("state"):
            changes.append({
                "line_id": line_id,
                "change": "changed",
                "before": before_line,
                "after": after_line,
            })

    return {
        "t1": before.get("timestamp"),
        "t2": after.get("timestamp"),
        "changes": changes,
    }
