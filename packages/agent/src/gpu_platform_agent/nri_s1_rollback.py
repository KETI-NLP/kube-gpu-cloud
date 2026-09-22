"""Offline UID-precondition rollback review; never issues Kubernetes requests."""

from uuid import UUID

from gpu_platform_evidence import digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_s1_preflight import _object_path
from gpu_platform_agent.nri_s1_review import pilot_scope, review_candidate

DELETE_ORDER = {
    "Job": 0,
    "DaemonSet": 1,
    "ClusterRoleBinding": 2,
    "RoleBinding": 3,
    "ClusterRole": 4,
    "Role": 5,
    "ConfigMap": 6,
    "ServiceAccount": 7,
    "Namespace": 8,
}


def _uuid(value):
    check(type(value) is str, "S1RollbackUIDRequired")
    try:
        parsed = UUID(value)
    except ValueError as error:
        raise ValueError("S1RollbackUIDRequired") from error
    check(str(parsed) == value.lower(), "S1RollbackUIDRequired")
    return value


def _identity(row):
    metadata = row["metadata"]
    return (row["kind"], metadata.get("namespace"), metadata["name"])


def review_rollback(items, registered, claim, *, pilot_target=None):
    """Render conditional DELETE shapes from *claimed* CREATE responses only.

    A caller-supplied claim is not an immutable installation journal or proof of
    ownership. Missing responses block the entire review instead of treating a
    GET/404 as evidence that an unacknowledged CREATE had no effect.
    """
    registration(registered)
    node_name = (
        pilot_scope(pilot_target, registered)[2] if pilot_target is not None else "workstation1"
    )
    review = review_candidate(items, registered, node_name=node_name, pilot_target=pilot_target)
    scope = registered["registration"]["scope"]
    claim_keys = {
        "attempt_id",
        "manifest_digest",
        "cluster_uid",
        "node_uid",
        "boot_id",
        "create_responses",
    }
    if pilot_target is not None:
        claim_keys |= {"pilot_target_digest", "preexisting_namespace_uids"}
    check(
        type(claim) is dict and set(claim) == claim_keys,
        "S1RollbackClaimShape",
    )
    _uuid(claim["attempt_id"])
    check(
        claim["manifest_digest"] == review["manifest_digest"]
        and claim["cluster_uid"] == scope["cluster_uid"]
        and claim["node_uid"] == scope["node_uid"]
        and claim["boot_id"] == scope["boot_id"],
        "S1RollbackScopeChanged",
    )
    if pilot_target is not None:
        check(
            claim["pilot_target_digest"] == digest(pilot_target)
            and claim["preexisting_namespace_uids"] == review["preexisting_namespace_uids"],
            "S1RollbackScopeChanged",
        )
    responses = claim["create_responses"]
    check(type(responses) is list and len(responses) <= len(items), "S1RollbackClaimShape")
    expected = {_identity(row): row for row in items}
    seen = {}
    uids = set()
    for response in responses:
        check(
            type(response) is dict
            and set(response) == {"kind", "namespace", "name", "uid", "request_digest"},
            "S1RollbackClaimShape",
        )
        key = (response["kind"], response["namespace"], response["name"])
        check(key in expected and key not in seen, "S1RollbackObjectMismatch")
        uid = _uuid(response["uid"])
        check(
            uid not in uids and response["request_digest"] == digest(expected[key]),
            "S1RollbackResponseMismatch",
        )
        seen[key] = uid
        uids.add(uid)
    missing = [
        {"kind": key[0], "namespace": key[1], "name": key[2]}
        for row in items
        if (key := _identity(row)) not in seen
    ]
    # A missing CREATE response might hide an effected request. No other name,
    # namespace or GET result can safely fill this gap after a process restart.
    proposed: list[dict] = []
    if not missing:
        for row in sorted(
            items, key=lambda entry: (DELETE_ORDER[entry["kind"]], entry["metadata"]["name"])
        ):
            key = _identity(row)
            proposed.append(
                {
                    "kind": key[0],
                    "namespace": key[1],
                    "name": key[2],
                    "method": "DELETE",
                    "path": _object_path(row),
                    "requires_previous_absence_verification": bool(proposed),
                    "requires_child_inventory_before_namespace_cleanup": key[0] == "Namespace",
                    "body": {
                        "apiVersion": "v1",
                        "kind": "DeleteOptions",
                        "propagationPolicy": "Foreground",
                        "preconditions": {"uid": seen[key]},
                    },
                }
            )
    report = {
        "attempt_id": claim["attempt_id"],
        "manifest_digest": review["manifest_digest"],
        "missing_create_responses": missing,
        "proposed_uid_precondition_deletes": proposed,
        "claim_is_durable_install_proof": False,
        "current_uid_and_child_state_verified": False,
        "delete_authorized": False,
        "cleanup_complete": False,
    }
    if pilot_target is not None:
        report["pilot_target_digest"] = digest(pilot_target)
        report["preexisting_namespace_uids"] = review["preexisting_namespace_uids"]
    return report


def classify_delete_response(status, *, current_uid=None, expected_uid=None):
    """Classify a simulated delete reply, never as cleanup completion."""
    check(type(status) is int and status in {200, 202, 204, 404, 409}, "S1RollbackStatus")
    check((current_uid is None) == (expected_uid is None), "S1RollbackUIDPair")
    if expected_uid is not None:
        _uuid(expected_uid)
    if current_uid is not None:
        _uuid(current_uid)
    if current_uid is not None and expected_uid is not None and current_uid != expected_uid:
        state = "ReplacementProtected"
    elif current_uid is not None and current_uid == expected_uid:
        state = "StillPresent"
    elif status == 409:
        state = "PreconditionConflict"
    elif status == 404:
        state = "MissingOrUnobserved"
    else:
        state = "DeletionPendingIndependentVerification"
    return {"state": state, "cleanup_complete": False, "gpu_released": False}
