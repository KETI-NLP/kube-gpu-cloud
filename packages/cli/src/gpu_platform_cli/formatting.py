"""Human-readable terminal table formatting for ``gpuctl --output table``."""

from __future__ import annotations

import json
from typing import Any

MAX_CELL = 64


def _cell(value: Any) -> str:
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        text = value.replace("\n", " ")
    elif isinstance(value, list):
        if all(not isinstance(x, (dict, list)) for x in value):
            text = ", ".join(str(x) for x in value)
        else:
            text = f"[{len(value)} items]"
    elif isinstance(value, dict):
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    else:
        text = str(value)
    if len(text) > MAX_CELL:
        return text[: MAX_CELL - 1] + "…"
    return text


def _grid(headers: list[str], rows: list[list[str]]) -> str:
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    head_line = "| " + " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers)) + " |"
    body_lines = [
        "| " + " | ".join(row[i].ljust(widths[i]) for i in range(len(headers))) + " |"
        for row in rows
    ]
    return "\n".join([sep, head_line, sep, *body_lines, sep])


def format_table(value: Any) -> str:
    """Format any CLI JSON payload (list, paginated ``{items: [...]}``, or dict) as a clean table."""
    if isinstance(value, dict) and isinstance(value.get("items"), list):
        items = value["items"]
        if not items:
            return "(empty: 0 items)"
        if all(isinstance(row, dict) for row in items):
            keys: list[str] = []
            for row in items:
                for k in row:
                    if k not in keys:
                        keys.append(str(k))
            # Prefer compact primary columns if payload is very wide
            headers = keys[:8]
            rows = [[_cell(row.get(k)) for k in headers] for row in items]
            footer = f"({len(items)} items)"
            if value.get("next_cursor"):
                footer += "  next_cursor available"
            return _grid(headers, rows) + "\n" + footer
    if isinstance(value, list):
        if not value:
            return "(empty: 0 items)"
        if all(isinstance(row, dict) for row in value):
            keys = []
            for row in value:
                for k in row:
                    if k not in keys:
                        keys.append(str(k))
            headers = keys[:8]
            rows = [[_cell(row.get(k)) for k in headers] for row in value]
            return _grid(headers, rows)
        return _grid(["VALUE"], [[_cell(item)] for item in value])
    if isinstance(value, dict):
        # Special crisp view for cluster preflight checks
        if value.get("contract") == "gpu-platform-cluster-preflight/v1" and isinstance(
            value.get("checks"), list
        ):
            summary = _grid(
                ["KEY", "VALUE"],
                [
                    ["ready", _cell(value.get("ready"))],
                    ["kubernetes_version", _cell(value.get("kubernetes_version"))],
                    ["cri_socket", _cell((value.get("detected") or {}).get("cri_socket"))],
                    [
                        "default_storage_class",
                        _cell((value.get("detected") or {}).get("default_storage_class")),
                    ],
                    ["total_gpus", _cell((value.get("detected") or {}).get("total_gpus"))],
                ],
            )
            checks = _grid(
                ["CHECK", "STATUS", "DETAIL"],
                [
                    [_cell(c.get("id")), _cell(c.get("status")), _cell(c.get("detail"))]
                    for c in value["checks"]
                ],
            )
            return summary + "\n" + checks
        rows = [[str(k), _cell(v)] for k, v in value.items()]
        return _grid(["FIELD", "VALUE"], rows)
    return _cell(value)
