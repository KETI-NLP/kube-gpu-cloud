"""Completed scope recovery on fresh PG/TEST cluster, not real GPU authority."""

from datetime import timedelta
from uuid import UUID

import pytest
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.application.serving_scope_operator import ServingScopeOneShotOperator
from gpu_platform.application.serving_scopes import ServingScopeService, ServingScopeWorker
from gpu_platform.domain.models import Problem
from test_quota_accounting import query
from test_scope_worker_access import ready as ready  # noqa: F401
from test_scope_worker_access import scope_snapshot
from test_serving_catalog_scope_access import env as env  # noqa: F401

from scripts import run_release_pilot_scope_operator as owner
from scripts import serving_catalog_scope_access as catalog


def enqueue(h, env, key):
    service = ServingScopeService(h.db.uow)
    row = service.get(h.operator, PROJECT, env.ready.scope_id)
    return service.action(
        h.operator,
        PROJECT,
        env.ready.scope_id,
        row["revision"],
        key,
        "Reconcile",
        "TEST current read",
    )


def reconcile(h, env, key):
    enqueue(h, env, key)
    worker = ServingScopeWorker(h.db.uow, env.runtime)
    for _ in range(64):
        if not worker.once(scope_id=env.ready.scope_id):
            break
    else:
        raise AssertionError("TEST bounded reconciliation did not finish")
    result = ServingScopeService(h.db.uow).get(h.operator, PROJECT, env.ready.scope_id)
    assert result["state"] == "Ready"
    return result


def core(env):
    full = owner._plan(env.args.owner_directory / owner.PLAN_FILE)
    return {k: full[k] for k in owner.IMMUTABLE_DESCRIPTOR_KEYS}


def test_completed_reconcile_allows_catalog_without_reviving_original_execution(h, env):
    reconcile(h, env, "reconcile-one")
    reconcile(h, env, "reconcile-two")
    before = scope_snapshot(h, env.ready)
    calls = list(env.runtime.calls)
    original = {n: (env.args.owner_directory / n).read_bytes() for n in env.ready.originals}

    assert catalog.prepare(env.args)["cluster_mutation_performed"] is False
    assert catalog.execute(env.args)["POST"] == 10
    assert catalog.execute(env.args)["POST"] == 0
    assert scope_snapshot(h, env.ready) == before
    assert original == {n: (env.args.owner_directory / n).read_bytes() for n in original}
    start = len(env.runtime.calls)
    with pytest.raises(Problem, match="ServingScopeOperatorSuperseded"):
        ServingScopeOneShotOperator(h.db.uow, env.runtime).execute(core(env))
    assert env.runtime.calls[start:] == []
    assert not any(c[0] == "DELETE" for c in env.runtime.calls[len(calls) :])
    assert not query(h, "SELECT * FROM control.ledger")
    assert not query(h, "SELECT * FROM control.workloads")


def test_current_worker_access_after_completed_reconcile_is_read_only(h, env):
    reconcile(h, env, "reconcile-before-worker-access")
    before = scope_snapshot(h, env.ready)
    result = owner.worker_access(env.ready.args)
    assert result["objects"] == 4 and result["cluster_mutation_performed"] is False
    assert result["execution_or_release_or_accounting_authority"] is False
    assert scope_snapshot(h, env.ready) == before


@pytest.mark.parametrize(
    "goal,action,state,automatic,conflict",
    [
        ("Apply", "Reconcile", "Done", False, False),
        ("Apply", "Reconcile", "Ready", False, True),
        ("Apply", "Reconcile", "Claimed", False, True),
        ("Apply", "Reconcile", "Failed", False, True),
        ("Delete", "Reconcile", "Done", False, True),
        ("Delete", "Delete", "Done", False, True),
        ("Apply", "Apply", "Done", False, True),
        ("Apply", "Reconcile", "Done", True, True),
    ],
)
def test_only_settled_explicit_read_successors_can_extend_access(
    h, env, goal, action, state, automatic, conflict
):
    descriptor = core(env)
    enqueue(h, env, "TEST-successor")
    query(
        h,
        """UPDATE control.user_serving_scope_commands SET goal=%s,action=%s,state=%s,automatic=%s
        WHERE scope_id=%s AND id<>%s""",
        (goal, action, state, automatic, env.ready.scope_id, descriptor["command_id"]),
    )
    with h.db.uow() as unit:
        command = unit.serving_scopes.command(env.ready.scope_id, UUID(descriptor["command_id"]))
        assert unit.serving_scopes.superseding_command(env.ready.scope_id, command)
        assert (
            unit.serving_scopes.access_successor_conflict(env.ready.scope_id, command) is conflict
        )


def test_failed_read_history_survives_later_complete_same_UID_recovery(h, env, monkeypatch):
    enqueue(h, env, "failing-read")
    original_get = env.runtime.get
    monkeypatch.setattr(env.runtime, "get", lambda path: (403, {}))
    assert ServingScopeWorker(h.db.uow, env.runtime).once(scope_id=env.ready.scope_id)
    failed = query(h, "SELECT * FROM control.user_serving_scope_commands WHERE state='Failed'")
    assert len(failed) == 1
    monkeypatch.setattr(env.runtime, "get", original_get)
    reconcile(h, env, "later-current-read")
    assert catalog.prepare(env.args)["cluster_mutation_performed"] is False
    assert (
        query(h, "SELECT * FROM control.user_serving_scope_commands WHERE state='Failed'") == failed
    )
    assert all(o["create_attempts"] == 1 for o in scope_snapshot(h, env.ready)[1])


@pytest.mark.parametrize("failure", ["expired", "revoked", "namespace-uid", "namespace-body"])
def test_completed_reconcile_does_not_waive_current_checks(h, env, monkeypatch, failure):
    reconcile(h, env, "completed")
    if failure == "expired":
        now = CreditManagement.now
        monkeypatch.setattr(CreditManagement, "now", lambda self: now(self) + timedelta(days=2))
    elif failure == "revoked":
        query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
    else:
        body = env.runtime.objects["/api/v1/namespaces/" + core(env)["namespace"]]
        if failure == "namespace-uid":
            body["metadata"]["uid"] = "11111111-1111-4111-8111-111111111111"
        else:
            body["metadata"]["labels"] = {}
    before = env.runtime.post_number
    with pytest.raises((ValueError, Problem)):
        catalog.prepare(env.args)
    assert env.runtime.post_number == before


def test_new_reconcile_during_dependency_IO_stops_grant_before_POST(h, env, monkeypatch):
    reconcile(h, env, "completed")
    catalog.prepare(env.args)
    original_get = env.runtime.get
    changed = False

    def race(path):
        nonlocal changed
        result = original_get(path)
        if not changed:
            changed = True
            enqueue(h, env, "concurrent-current-check")
        return result

    monkeypatch.setattr(env.runtime, "get", race)
    before = env.runtime.post_number
    with pytest.raises((ValueError, Problem)):
        catalog.execute(env.args)
    assert changed and env.runtime.post_number == before
    assert not (env.args.directory / catalog.RECEIPT).exists()
