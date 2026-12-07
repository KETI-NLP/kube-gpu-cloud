"""Declared same-project scope handoff for the existing gateway recovery core.

Neither public scope views nor saved owner snapshots are authority. A live
adapter must re-read the original closed scope, current Ready owner/approval,
budget, original CREATE history and three new CREATE proofs before effects.
Runtime/DB quiescence and physical release remain separate requirements.
"""

from __future__ import annotations

import copy
from datetime import UTC, datetime, timedelta
from uuid import UUID

from gpu_platform.domain.serving_scopes import OWNER, render, verify_stored_plan
from gpu_platform_evidence import digest

from scripts import release_pilot_serving_gateway as gateway
from scripts.install_release_pilot_bundle import object_key

CONTRACT = "gpu-platform-pilot-gateway-scope-handoff/v1"
MAX_HANDOFFS = 8
POLICY = (
    "contract",
    "cluster_uid",
    "resources",
    "pod_defaults",
    "gateway_namespace",
    "engine_port",
    "node_names",
    "secret_names",
    "persistent_volume_claim_names",
    "persistent_volume_names",
)


def check(condition, code):
    if not condition:
        raise ValueError("GatewayScopeHandoff" + code)


def instant(value):
    result = datetime.fromisoformat(value)
    check(result.tzinfo is not None and result.utcoffset() is not None, "TimeInvalid")
    return result.astimezone(UTC)


def scope_input(view):
    values = dict(
        contract="user-serving-scope-plan-v2"
        if view.get("pod_defaults") is not None
        else "user-serving-scope-plan-v1",
        cluster_uid=view["cluster_uid"],
        resources=view["resources"],
        gateway_namespace=view["network"]["gateway_namespace"],
        engine_port=view["network"]["engine_port"],
        node_names=view["nodes"],
        secret_names=view["secret_references"],
        persistent_volume_claim_names=view["persistent_volume_claim_references"],
        persistent_volume_names=view["persistent_volume_references"],
        # The immutable plan and the current explicit approval have separate
        # expiries. Re-render the ORIGINAL bytes, not a renewed approval lease.
        # Older, unrenewed views retain the existing fallback/hash validation.
        expires_at=view.get("plan_expires_at") or view["expires_at"],
        reason="same-project gateway scope handoff integrity",
    )
    if any(o.get("logical_key") == "gpu-claim-template" for o in view.get("objects", [])):
        values["contract"] = "user-serving-scope-plan-dra-v1"
    if view.get("pod_defaults") is not None:
        values["pod_defaults"] = view["pod_defaults"]
    return values


def scope_integrity(view, core, state):
    """Re-render through the original scope domain, never accept supplied manifests."""
    check(view["state"] == state and core["command_goal"] == "Apply", "ScopeStateInvalid")
    for key in (
        "scope_id",
        "tenant_id",
        "project_id",
        "cluster_uid",
        "namespace",
        "queue",
        "plan_sha256",
        "approved_by",
        "approver_revision",
    ):
        check(view[key] == core[key], "ScopeIdentityChanged")
    check(instant(view["expires_at"]) == instant(core["expires_at"]), "ScopeExpiryChanged")
    check(
        type(view["revision"]) is int
        and view["revision"] >= core["prepared_revision"] > 0
        and type(core["prepared_event_head"]) is int
        and core["prepared_event_head"] > 0,
        "ScopeRevisionChanged",
    )
    for key in ("scope_id", "tenant_id", "project_id", "cluster_uid", "approved_by"):
        check(str(UUID(view[key])) == view[key], "ScopeIdentityInvalid")
    for key in ("ownership_token", "command_id", "command_requested_by"):
        check(str(UUID(core[key])) == core[key], "OwnerIdentityInvalid")
    plan, rendered = render(
        view["scope_id"], view["project_id"], core["ownership_token"], scope_input(view)
    )
    for key in (
        "namespace",
        "queue",
        "resources",
        "nodes",
        "network",
        "permissions",
        "secret_references",
        "persistent_volume_claim_references",
        "persistent_volume_references",
        "cleanup",
        "service_account",
        "executor_service_account",
    ):
        check(view[key] == plan[key], "ScopePolicyChanged")
    check(view.get("pod_defaults") == plan.get("pod_defaults"), "ScopePolicyChanged")
    integrity = verify_stored_plan(
        dict(
            id=view["scope_id"],
            project_id=view["project_id"],
            ownership_token=core["ownership_token"],
            cluster_uid=view["cluster_uid"],
            namespace=view["namespace"],
            queue=view["queue"],
            plan=plan,
            plan_sha256=view["plan_sha256"],
        ),
        rendered,
    )
    check(
        core["objects_sha256"] == integrity["objects_sha256"]
        and core["objects"] == integrity["objects"],
        "OwnerPlanChanged",
    )
    observed = view["objects"]
    check(
        len(observed) == len(rendered) == len({o["logical_key"] for o in observed}),
        "ObjectCoverageChanged",
    )
    by_key = {o["logical_key"]: o for o in observed}
    for obj in rendered:
        row = by_key[obj["logical_key"]]
        check(
            all(
                row[k] == obj[k]
                for k in ("ordinal", "api_version", "kind", "name", "desired_sha256")
            )
            and row["state"] == state
            and row.get("observed_uid")
            and str(UUID(row["observed_uid"])) == row["observed_uid"],
            "ObjectIdentityChanged",
        )
    return plan, rendered, by_key


def build(
    parent,
    original_core,
    closed_scope,
    next_scope,
    next_owner,
    captured_at,
    *,
    predecessor_handoff=None,
    _depth=0,
):
    check(type(_depth) is int and 0 <= _depth < MAX_HANDOFFS, "LineageTooDeep")
    gateway.validate(parent["plan"])
    previous_namespace = parent["plan"]["execution_namespace"]
    if predecessor_handoff is not None:
        validate(parent, predecessor_handoff, _depth=_depth + 1)
        check(original_core == predecessor_handoff["next_owner"][0], "PredecessorOwnerChanged")
        previous_namespace = predecessor_handoff["execution_namespace"]
    before_plan, _, old_objects = scope_integrity(closed_scope, original_core, "Absent")
    check(len(next_owner) == 2, "OwnerCoverageChanged")
    core, pins = next_owner
    after_plan, rendered, new_objects = scope_integrity(next_scope, core, "Ready")
    check(
        core["prepared_state"] == "Ready" and core["prepared_revision"] == next_scope["revision"],
        "OwnerNotCurrent",
    )
    check(
        instant(captured_at)
        < instant(next_scope["expires_at"])
        <= instant(captured_at) + timedelta(days=1),
        "ScopeExpired",
    )
    check(
        closed_scope["scope_id"] != next_scope["scope_id"]
        and closed_scope["namespace"] != next_scope["namespace"]
        and original_core["ownership_token"] != core["ownership_token"]
        and old_objects["namespace"]["observed_uid"] != new_objects["namespace"]["observed_uid"]
        and closed_scope["tenant_id"] == next_scope["tenant_id"]
        and closed_scope["project_id"] == next_scope["project_id"]
        and closed_scope["cluster_uid"]
        == next_scope["cluster_uid"]
        == parent["plan"]["cluster_uid"],
        "ScopeBoundaryChanged",
    )
    before, after = scope_input(closed_scope), scope_input(next_scope)
    check(all(before.get(k) == after.get(k) for k in POLICY), "ScopePolicyExpansion")
    check(
        before_plan["network"]["gateway_namespace"] == parent["plan"]["namespace"]
        and previous_namespace
        == dict(name=closed_scope["namespace"], uid=old_objects["namespace"]["observed_uid"]),
        "OriginalNamespaceChanged",
    )
    check(
        len(pins) == len(rendered) and len({p["path"] for p in pins}) == len(rendered),
        "OwnerCoverageChanged",
    )
    by_path = {p["path"]: p for p in pins}
    for obj in rendered:
        pin = by_path[obj["object_path"]]
        check(
            pin["body"] == obj["desired_body"]
            and pin["uid"] == new_objects[obj["logical_key"]]["observed_uid"]
            and pin["body"]["metadata"]["annotations"][OWNER] == core["ownership_token"],
            "OwnerObjectChanged",
        )
    value = dict(
        contract=CONTRACT,
        original_core=copy.deepcopy(original_core),
        closed_scope=copy.deepcopy(closed_scope),
        next_scope=copy.deepcopy(next_scope),
        next_owner=copy.deepcopy(list(next_owner)),
        captured_at=captured_at,
        execution_namespace=dict(
            name=after_plan["namespace"], uid=new_objects["namespace"]["observed_uid"]
        ),
        live_original_and_new_owner_CREATE_current_budget_and_quiescence_required=True,
        allocation_fence_or_accounting_authority=False,
    )
    if predecessor_handoff is not None:
        value["predecessor_handoff"] = copy.deepcopy(predecessor_handoff)
    value["sha256"] = digest(value)
    return value


def validate(parent, value, *, _depth=0):
    check(
        value
        == build(
            parent,
            value["original_core"],
            value["closed_scope"],
            value["next_scope"],
            value["next_owner"],
            value["captured_at"],
            predecessor_handoff=value.get("predecessor_handoff"),
            _depth=_depth,
        ),
        "PlanChanged",
    )
    return value


def initial_objects(parent, value):
    """Only three canonical create-only destinations move; original parent stays."""
    validate(parent, value)
    original = parent["plan"]
    source, target = original["execution_namespace"]["name"], value["execution_namespace"]["name"]
    moved = copy.deepcopy(parent["initial"])
    changes = []
    for obj in moved:
        if obj["metadata"].get("namespace") == source:
            check(obj["kind"] in {"Secret", "Role", "RoleBinding"}, "RelocationInvalid")
            changes.append((object_key(obj), obj))
            obj["metadata"]["namespace"] = target
    check(
        len(changes) == 3 and {o["kind"] for _, o in changes} == {"Secret", "Role", "RoleBinding"},
        "RelocationCoverageChanged",
    )
    return moved
