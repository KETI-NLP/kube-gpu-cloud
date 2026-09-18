"""Current observational context; never allocation, generation or accounting authority."""

from datetime import timedelta

DEFAULT_POLICY = {"revision": 0, "freshness_seconds": 60, "retention_days": 30, "hold": False}


def decision(session, source, policy, now):
    age = (now - session["received_at"]).total_seconds()
    current = not source["revoked"] and session["epoch"] == source["epoch"]
    state = (
        "RevokedOrSuperseded"
        if not current
        else "Conflict"
        if session["conflict"]
        else "Gap"
        if session["maximum_sequence"] > session["head_sequence"] or session["phase"] == "Closed"
        else "SyncIncomplete"
        if session["phase"] != "Observing"
        else "ClockUncertain"
        if age < 0
        else "StaleReceipt"
        if age >= policy["freshness_seconds"]
        else "RecentReceipt"
    )
    return {
        "session_id": str(session["id"]),
        "source_id": str(source["id"]),
        "state": state,
        "evaluated_at": now,
        "last_received_at": session["received_at"],
        "receipt_age_seconds": age,
        "policy_revision": policy["revision"],
        "current_source_revision": source["revision"],
        "head_sequence": session["head_sequence"],
        "head_hash": session["head_hash"],
        "maximum_sequence": session["maximum_sequence"],
        "node_currentness": "Unknown",
        "event_freshness": "Unknown",
        "allocation_generation": None,
        "accounting_eligible": False,
        "execution_enabled": False,
        "release_verified": False,
    }


def retention_plan(source, sessions, policy, now, last_retained):
    blockers = []
    if not source["revoked"]:
        blockers.append("CurrentSource")
    if policy["hold"]:
        blockers.append("InvestigationHold")
    if any(s["phase"] != "Closed" for s in sessions):
        blockers.append("OpenSession")
    if any(s["conflict"] or s["maximum_sequence"] > s["head_sequence"] for s in sessions):
        blockers.append("UnresolvedEvidence")
    timestamps = [s["received_at"] for s in sessions]
    if last_retained is not None:
        timestamps.append(last_retained)
    retain_until = (
        max(timestamps) + timedelta(days=policy["retention_days"]) if timestamps else None
    )
    elapsed = retain_until is not None and now >= retain_until
    if not elapsed:
        blockers.append("RetentionPeriod")
    candidate = not blockers
    blockers.append("ArchiveProtocolUnavailable")
    return {
        "source_id": str(source["id"]),
        "policy": policy,
        "evaluated_at": now,
        "retain_until": retain_until,
        "retention_elapsed": elapsed,
        "policy_candidate": candidate,
        "delete_allowed": False,
        "blockers": blockers,
        "retained_bytes": source["retained_bytes"],
        "accounting_eligible": False,
        "execution_enabled": False,
    }
