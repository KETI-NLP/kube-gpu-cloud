"""Current DB approval bridges immutable gateway custody; TEST cluster only."""

# ruff: noqa: F811

import copy
from datetime import timedelta
from uuid import uuid4

import pytest
from gpu_platform.domain.models import Problem
from test_pilot_gateway_bundle import prepared  # noqa: F401
from test_pilot_gateway_scope_handoff import case  # noqa: F401
from test_quota_accounting import query
from test_serving_scope_approval import ready, renew, snapshot  # noqa: F401

from scripts import pilot_gateway_scope_destinations as destinations
from scripts import pilot_gateway_scope_handoff as handoff


def renewed(case):
    before = case.value
    scope = copy.deepcopy(before["next_scope"])
    owner = copy.deepcopy(before["next_owner"])
    scope["plan_expires_at"] = scope.get("plan_expires_at", scope["expires_at"])
    scope["expires_at"] = (handoff.instant(scope["expires_at"]) + timedelta(hours=1)).isoformat()
    scope["revision"] += 1
    owner[0]["expires_at"] = scope["expires_at"]
    owner[0]["prepared_revision"] = scope["revision"]
    owner[0]["prepared_event_head"] += 1
    return handoff.build(
        case.parent,
        before["original_core"],
        before["closed_scope"],
        scope,
        owner,
        before["captured_at"],
    )


def test_renewed_same_scope_custody_retains_original_destination_bodies(case):  # noqa: F811
    current = renewed(case)
    before = copy.deepcopy(case.value)
    destinations.compatible(case.value, current)
    assert case.value == before
    assert destinations.selected(case.parent, case.value) == destinations.selected(
        case.parent, current
    )
    assert not current["allocation_fence_or_accounting_authority"]


@pytest.mark.parametrize(
    "fault", ["expiry", "head", "revision", "command", "token", "plan", "UID", "plan-expiry"]
)
def test_saved_proposal_comparison_cannot_hide_custody_drift(case, fault):  # noqa: F811
    current = renewed(case)
    core = current["next_owner"][0]
    if fault == "expiry":
        core["expires_at"] = case.value["next_owner"][0]["expires_at"]
    elif fault == "head":
        core["prepared_event_head"] = case.value["next_owner"][0]["prepared_event_head"]
    elif fault == "revision":
        core["prepared_revision"] = case.value["next_owner"][0]["prepared_revision"]
    elif fault == "command":
        core["command_id"] = case.value["original_core"]["command_id"]
    elif fault == "token":
        core["ownership_token"] = case.value["original_core"]["ownership_token"]
    elif fault == "plan":
        core["plan_sha256"] = "f" * 64
    elif fault == "UID":
        current["next_owner"][1][0]["uid"] = str(uuid4())
    else:
        current["next_scope"]["plan_expires_at"] = current["next_scope"]["expires_at"]
    with pytest.raises(ValueError, match="GatewayScopeDestinations"):
        destinations.compatible(case.value, current)


def old_owner(h, ready):
    operator = destinations.owner.ServingScopeOneShotOperator(h.db.uow, None)
    scope_id = ready[0]
    command = query(
        h, "SELECT id FROM control.user_serving_scope_commands WHERE scope_id=%s", (scope_id,)
    )[0]["id"]
    return operator._snapshot(scope_id, command, for_completed_access=True)[2]


def test_live_DB_renewal_rechecks_current_approval_without_changing_strict_owner_or_finance(
    h, ready
):  # noqa: F811
    original = old_owner(h, ready)
    approved = renew(h, ready)
    before = snapshot(h)
    with pytest.raises(Problem, match="ServingScopeOperatorPlanChanged"):
        destinations.owner._worker_access_snapshot(h.db, original)
    current, pins = destinations.current_owner_snapshot(h.db, original)
    assert current["expires_at"] == approved["expires_at"]
    assert current["command_id"] == original["command_id"]
    assert current["objects"] == original["objects"] and len(pins) == 11
    assert snapshot(h) == before
    with pytest.raises(Problem, match="ServingScopeOperatorPlanChanged"):
        destinations.owner._worker_access_snapshot(h.db, original)


def test_DB_reapproval_is_not_a_saved_lease_after_approver_revocation(h, ready):  # noqa: F811
    original = old_owner(h, ready)
    renew(h, ready)
    query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
    before = snapshot(h)
    with pytest.raises(ValueError, match="ScopeWorkerApprovalChanged"):
        destinations.current_owner_snapshot(h.db, original)
    assert snapshot(h) == before
