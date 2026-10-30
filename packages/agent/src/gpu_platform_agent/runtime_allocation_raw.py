"""Original committed raw projection, not a new fact, writer or authority.

Shared by native publication and post-owner recovery. A native committed
Open/Close may precede its transport AllocationSnapshot copy. Never infer an
end from the last observation, deadline, ACK, absence or empty outbox.
"""

from gpu_platform_evidence.allocation_authority import snapshot


def check(value):
    if not value:
        raise ValueError("RuntimeOriginalAllocationRawRejected")


def recovery_options(*, capability="allocation", flush=False, committed_prefix_only=False):
    """Pure original raw transport options; no source/authority selection.

    Preserve the old wire shape by omitting the false/default mode. Release
    facts never use allocation's explicit Open-prefix transport exception.
    """
    check(
        type(capability) is str
        and capability
        in {
            "allocation",
            "independent_deadline",
            "launch_fence",
            "physical_release",
            "operational_release",
        }
    )
    check(type(flush) is type(committed_prefix_only) is bool)
    check(not committed_prefix_only or capability == "allocation")
    return dict(capability=capability, flush=flush) | (
        {"committed_prefix_only": True} if committed_prefix_only else {}
    )


def original(value, state, registered, target, session):
    snapshot(value, registered)
    check(value["session_id"] == session)
    allocation = value["allocation"]
    check(target.matches_allocation(allocation))
    if allocation["ended_at"] is not None:
        closed = state.get("gpu_allocation_close")
        check(closed is not None and closed["snapshot"] == value)
    check(
        all(
            allocation[k] == v
            for k, v in {
                "rank": target.rank,
                "allocation_id": target.allocation_id,
                "generation": target.generation,
                "group_id": target.group_id,
                "attempt_id": str(target.binding.attempt_id),
                "pod_uid": target.pod_uid,
                "container_id": target.container_id,
            }.items()
        )
    )


def projected(state, registered, target, session):
    """Exact original raw, including committed native records awaiting copies."""
    rows = list(state.get("allocation_snapshots", []))
    opened = state.get("gpu_allocation_open")
    if opened is not None and not rows:
        rows.append({"registered": opened["registered"], "snapshot": opened["snapshot"]})
    closed = state.get("gpu_allocation_close")
    if closed is not None and len(rows) < closed["snapshot"]["sequence"]:
        check(closed["snapshot"]["sequence"] == len(rows) + 1)
        rows.append({"registered": closed["registered"], "snapshot": closed["snapshot"]})
    for row in rows:
        check(row["registered"] == registered)
        original(row["snapshot"], state, registered, target, session)
    return rows
