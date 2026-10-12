"""Existing bridge reconciliation in the SAME authenticated/locked policy UoW."""

from gpu_platform_evidence.authority_acceptance import RELEASE_CAPABILITIES, node_authority_bindings

from gpu_platform.adapters.postgres.allocation_authority import AllocationAuthority
from gpu_platform.domain.serving_metering import require
from gpu_platform.entrypoints.serving_settlement_bridge import snapshot_connection


def current_receipt(connection, group, settlement_id, reference):
    from gpu_platform.adapters.postgres.serving_metering import ServingMetering

    repository = ServingMetering(connection)
    settlement = repository.get(group["id"], settlement_id)
    require(settlement["state"] == "Approved", "ServingSettlementNotApproved")
    candidate = repository.release_candidate(settlement["id"])
    require(candidate is not None, "ServingReleaseCandidateMissing")
    rows = [
        r
        for r in candidate["snapshot"]["provenance"]
        if r["kind"] in {"allocation", *RELEASE_CAPABILITIES}
    ]
    require(
        len(rows) == 8 and len({r["source_id"] for r in rows}) == 8,
        "ExactAuthorityProvenanceRequired",
    )
    sources, registrations = [], []
    for row in rows:
        kind = "allocation" if row["kind"] == "allocation" else "release"
        current = connection.execute(
            f"SELECT * FROM control.{kind}_authority_sources WHERE id=%s", (row["source_id"],)
        ).fetchone()
        require(current is not None, "AuthoritySourceNotCurrent")
        r = current["body"]["registration"]
        registrations.append(current["body"])
        sources.append(
            {
                "kind": kind,
                "source_id": row["source_id"],
                "epoch": row["source_epoch"],
                "registration_revision": row["source_revision"],
                "registration_digest": row["registration_digest"],
                "node_uid": r["scope"]["node_uid"],
                "capabilities": ["allocation_authority" if kind == "allocation" else row["kind"]],
                "sessions": [
                    {
                        "session_id": row["session_id"],
                        "head_sequence": row["sequence"],
                        "head_hash": row["head_hash"],
                    }
                ],
            }
        )
    try:
        mapped = node_authority_bindings(registrations)
    except (ValueError, TypeError, KeyError):
        require(False, "AuthorityBindingChanged")
    bindings = {v["authority_binding"] for v in mapped.values()}
    spec = {
        "tenant_id": str(group["tenant_id"]),
        "project_id": str(group["project_id"]),
        "group_id": str(group["id"]),
        "attempt_id": str(group["attempt_id"]),
        "settlement_id": str(settlement_id),
    }
    authority = {
        "cluster_uid": group["binding"]["cluster_uid"],
        **(
            {"authority_binding": next(iter(bindings))}
            if len(bindings) == 1
            else {"node_authority_bindings": mapped}
        ),
        "sources": sources,
    }
    # This reuses the existing exact source/session/history, terminal execution,
    # ledger/Credit recomputation and audit checks. No separate accountant.
    snapshot = snapshot_connection(connection, spec, authority)
    allocations = AllocationAuthority(connection).current(group)
    require(
        len(allocations) == 2 and {r["rank"] for r in allocations} == {0, 1},
        "ServingAllocationGraphIncomplete",
    )
    for allocation in allocations:
        matches = [r for r in rows if r["kind"] == "allocation" and r["rank"] == allocation["rank"]]
        require(
            len(matches) == 1
            and matches[0]["allocation_id"] == allocation["allocation_id"]
            and matches[0]["generation"] == allocation["generation"]
            and all(matches[0][k] == allocation["raw"][k] for k in allocation["raw"]),
            "ServingCandidateChainChanged",
        )
    selected = next(r for r in allocations if r["rank"] == reference["rank"])
    return snapshot, {k: v for k, v in selected.items() if k not in {"source", "raw"}}
