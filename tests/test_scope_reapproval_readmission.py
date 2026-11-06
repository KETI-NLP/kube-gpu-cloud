"""Reapproval -> original owner reconcile -> current read access on fresh TMP PG.

The Kubernetes adapter here is TEST only: no allocation/fence/GPU evidence.
"""

from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.application.serving_scope_operator import ServingScopeOneShotOperator
from gpu_platform.domain.models import Problem
from test_quota_accounting import query
from test_serving_scope_approval import ready, renew, snapshot  # noqa: F401

from scripts.pilot_gateway_scope_handoff import scope_integrity
from scripts.run_release_pilot_scope_operator import _worker_access_snapshot


def prepare_current(h, ready):  # noqa: F811
    scope_id, _, runtime, manager = ready
    owner = ServingScopeOneShotOperator(h.db.uow, runtime)
    original_command = query(
        h, "SELECT id FROM control.user_serving_scope_commands WHERE scope_id=%s", (scope_id,)
    )[0]["id"]
    _, _, stale = owner._snapshot(scope_id, original_command, for_completed_access=True)
    current = renew(h, ready)
    manager.action(
        h.operator,
        PROJECT,
        scope_id,
        current["revision"],
        "current-owner",
        "Reconcile",
        "re-read original UIDs under current approval",
    )
    descriptor = owner.prepare(scope_id, current["cluster_uid"], current["plan_sha256"])
    runtime.calls.clear()
    return owner, descriptor, stale, current


def test_current_owner_reconciles_same_UIDs_without_create_delete_or_finance(h, ready):  # noqa: F811
    owner, descriptor, stale, approved = prepare_current(h, ready)
    before = snapshot(h)
    result = owner.execute(descriptor)
    assert result["accepted"] and result["scope_state"] == "Ready"
    runtime, manager = ready[2:]
    assert len(runtime.calls) == 11 and all(c[0] == "GET" for c in runtime.calls)
    current = manager.get(h.operator, PROJECT, ready[0])
    assert current["objects"] == approved["objects"]
    assert current["plan_sha256"] == approved["plan_sha256"]
    core, pins = _worker_access_snapshot(h.db, descriptor)
    assert core["prepared_state"] == "Ready" and core["expires_at"] == approved["expires_at"]
    assert len(pins) == 11
    assert {p["uid"] for p in pins} == {o["observed_uid"] for o in current["objects"]}
    scope_integrity(current, core, "Ready")
    with pytest.raises(Problem, match="ServingScopeOperatorPlanChanged"):
        _worker_access_snapshot(h.db, stale)
    after = snapshot(h)
    for table in set(before) - {
        "user_serving_scopes",
        "user_serving_scope_commands",
        "user_serving_scope_events",
        "user_serving_scope_objects",
    }:
        assert before[table] == after[table]
    # The shared snapshot orders by scope_id only; all eleven rows share it.
    # Compare the durable logical identity, not incidental SQL heap order.
    previous = {o["logical_key"]: o for o in before["user_serving_scope_objects"]}
    current_objects = {o["logical_key"]: o for o in after["user_serving_scope_objects"]}
    assert previous.keys() == current_objects.keys()
    for key, old in previous.items():
        new = current_objects[key]
        assert old["observed_uid"] == new["observed_uid"]
        assert old["desired_body"] == new["desired_body"]
        assert old["create_attempts"] == new["create_attempts"]
    assert not query(h, "SELECT * FROM control.ledger")


def test_interrupted_read_restarts_exact_command_and_completed_replay_is_read_only(h, ready):  # noqa: F811
    owner, descriptor, _, _ = prepare_current(h, ready)
    with pytest.raises(Problem, match="ServingScopeOperatorTurnLimit"):
        owner.execute(descriptor, max_turns=1)
    # A new Python owner object, same durable command and reviewed descriptor.
    restarted = ServingScopeOneShotOperator(h.db.uow, ready[2])
    assert restarted.execute(descriptor)["accepted"]
    before = snapshot(h)
    calls = list(ready[2].calls)
    assert restarted.execute(descriptor)["accepted"]
    assert snapshot(h) == before and ready[2].calls == calls
    assert all(c[0] == "GET" for c in calls) and len(calls) == 11


@pytest.mark.parametrize("fault", ["expiry", "revoked", "object-uid", "command"])
def test_new_descriptor_never_overrides_current_authority_or_original_identity(h, ready, fault):  # noqa: F811
    owner, descriptor, _, approved = prepare_current(h, ready)
    assert owner.execute(descriptor)["accepted"]
    scope_id, _, runtime, manager = ready
    if fault == "expiry":
        from gpu_platform.adapters.postgres.credit_management import CreditManagement

        now = CreditManagement.now
        with patch.object(CreditManagement, "now", lambda self: now(self) + timedelta(days=2)):
            before = snapshot(h)
            with pytest.raises(ValueError, match="ScopeWorkerExpired"):
                _worker_access_snapshot(h.db, descriptor)
            assert snapshot(h) == before
        return
    if fault == "revoked":
        query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
        expected = "ScopeWorkerApprovalChanged"
    elif fault == "object-uid":
        # Private state corruption is never a replacement live ownership proof.
        query(
            h,
            "UPDATE control.user_serving_scope_objects SET state='Unknown' "
            "WHERE scope_id=%s AND logical_key='namespace'",
            (scope_id,),
        )
        expected = "ScopeWorkerOwnershipMissing"
    else:
        current = manager.get(h.operator, PROJECT, scope_id)
        manager.action(
            h.operator, PROJECT, scope_id, current["revision"], "next", "Reconcile", "TEST"
        )
        expected = "ServingScopeOperatorSuperseded"
    before = snapshot(h)
    with pytest.raises((ValueError, Problem), match=expected):
        _worker_access_snapshot(h.db, descriptor)
    assert snapshot(h) == before
    assert all(c[0] == "GET" for c in runtime.calls)


def test_foreign_live_UID_is_not_recreated_under_renewed_approval(h, ready):  # noqa: F811
    owner, descriptor, _, _ = prepare_current(h, ready)
    runtime = ready[2]
    runtime.objects[descriptor["objects"][0]["object_path"]]["metadata"]["uid"] = str(uuid4())
    result = owner.execute(descriptor)
    assert not result["accepted"] and result["command_state"] == "Failed"
    assert runtime.calls and all(c[0] == "GET" for c in runtime.calls)
    with pytest.raises(ValueError, match="ScopeWorkerInitialOwnerIncomplete"):
        _worker_access_snapshot(h.db, descriptor)
    assert not query(h, "SELECT * FROM control.ledger")
