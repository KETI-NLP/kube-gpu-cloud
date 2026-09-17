"""Phase-local ETA. Reports are telemetry, never allocation or deadline evidence."""

from datetime import datetime
from math import ceil


def estimate(rows, now, active=True):
    result = {
        "seconds": None,
        "scope": "phase",
        "method": "positive-window-v1",
        "reason": "missing-report",
        "window_samples": 0,
    }
    if not rows:
        return result
    latest = rows[-1]["body"]
    observed = datetime.fromisoformat(latest["observed_at"])
    if not active:
        return {**result, "reason": "attempt-inactive"}
    if (now - observed).total_seconds() > 30:
        return {**result, "reason": "stale-report"}
    if latest["total"] is None:
        return {**result, "reason": "unknown-total"}
    matching = [
        r["body"]
        for r in rows
        if (r["body"]["phase_revision"], r["body"]["phase"], r["body"]["unit"], r["body"]["total"])
        == (latest["phase_revision"], latest["phase"], latest["unit"], latest["total"])
        and 0 <= (observed - datetime.fromisoformat(r["body"]["observed_at"])).total_seconds() <= 30
    ]
    result["window_samples"] = len(matching)
    if latest["completed"] == latest["total"]:
        return {**result, "seconds": 0, "reason": "phase-complete"}
    if len(matching) < 3:
        return {**result, "reason": "insufficient-samples"}
    first = matching[0]
    elapsed = (observed - datetime.fromisoformat(first["observed_at"])).total_seconds()
    delta = latest["completed"] - first["completed"]
    if elapsed <= 0 or delta <= 0:
        return {**result, "reason": "no-positive-rate"}
    return {
        **result,
        "seconds": ceil((latest["total"] - latest["completed"]) * elapsed / delta),
        "reason": "estimated",
    }
