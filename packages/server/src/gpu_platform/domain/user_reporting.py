"""All-rank phase ETA is advisory; it never emits allocation/accounting evidence."""


def available(rank, now):
    collection = rank.get("collection")
    return (
        rank["health"] == "fresh"
        and collection is not None
        and collection["body"]["state"] in {"Healthy", "Complete"}
        and (
            collection["body"]["state"] == "Complete"
            or (now - collection["received_at"]).total_seconds() <= 30
        )
    )


def user_phase_eta(ranks, now, fallback):
    for rank in ranks:
        if not available(rank, now) and rank.get("eta"):
            rank["eta"] = {**rank["eta"], "seconds": None, "reason": "collector-unavailable"}
    if len(ranks) != 2 or not all(available(rank, now) for rank in ranks):
        return {**fallback, "seconds": None, "reason": "rank-report-unavailable"}
    phases = {
        tuple(rank["latest"]["body"][key] for key in ("phase_revision", "phase", "unit", "total"))
        for rank in ranks
    }
    if len(phases) != 1:
        return {**fallback, "seconds": None, "reason": "rank-phase-mismatch"}
    estimates = [rank["eta"] for rank in ranks]
    return (
        max(estimates, key=lambda eta: eta["seconds"])
        if all(eta["seconds"] is not None for eta in estimates)
        else next(eta for eta in estimates if eta["seconds"] is None)
    )
