"""Pin only the occupied invocation slot, never its private input/output or token."""

from gpu_platform_evidence import digest

from gpu_platform.domain.models import Problem


def exposure(conn, group):
    empty = dict(profile="incident-invocation-exposure/v1", slot=None)
    candidate = conn.execute(
        "SELECT invocation_id FROM control.serving_invocation_slots WHERE group_id=%s",
        (group["id"],),
    ).fetchone()
    if candidate is None:
        return empty
    # All public issue paths hold the deployment/group guard already held by
    # incident planning. Lock the intent BEFORE touching its backend, matching
    # termination's intent->backend->slot order. Never lock slot first: an
    # in-flight finish/termination can hold the intent while deleting the slot.
    row = conn.execute(
        """SELECT id,tenant_id,project_id,deployment_id,group_id,caller_id,state,
        created_at,deadline,completed_at,request_digest,engine_witness
        FROM control.serving_invocations WHERE id=%s FOR UPDATE""",
        (candidate["invocation_id"],),
    ).fetchone()
    current = conn.execute(
        "SELECT invocation_id FROM control.serving_invocation_slots WHERE group_id=%s",
        (group["id"],),
    ).fetchone()
    if current is None:
        return empty  # A concurrent accepted termination completed before our lock.
    if (
        row is None
        or current != candidate
        or any(row[key] != group[key] for key in ("tenant_id", "project_id", "deployment_id"))
        or row["group_id"] != group["id"]
        or row["state"] == "Succeeded"
    ):
        raise Problem("ServingIncidentInvocationChanged", 409, "원래 호출 slot을 다시 확인하세요.")
    backend = conn.execute(
        """SELECT b.id,b.generation,b.descriptor,b.approved_by,b.approver_revision
        FROM control.serving_backends b JOIN control.serving_invocation_backend_bindings x
        ON x.backend_id=b.id WHERE x.invocation_id=%s FOR SHARE OF b""",
        (row["id"],),
    ).fetchone()
    # Stored state is not synthesized from wall time. Deadline expiry and a
    # withdrawal never establish engine termination or release this slot.
    # Response delivery and later backend revocation do not alter the original
    # execution identity. They must not force another host maintenance cycle;
    # final decisions still need current authorization and termination proof.
    return dict(
        profile=empty["profile"],
        slot=dict(
            invocation_id=row["id"],
            caller_id=row["caller_id"],
            state=row["state"],
            created_at=row["created_at"],
            deadline=row["deadline"],
            completed_at=row["completed_at"],
            request_sha256=row["request_digest"],
            engine_witness_sha256=digest(row["engine_witness"]),
            backend={
                **{k: v for k, v in backend.items() if k != "descriptor"},
                "descriptor_sha256": digest(backend["descriptor"]),
            }
            if backend
            else None,
        ),
    )
