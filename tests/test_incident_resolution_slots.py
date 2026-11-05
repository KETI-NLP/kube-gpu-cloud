"""Real local Unknown/Issued slots. The engine/host/CUDA witnesses are TEST only."""

from datetime import timedelta

import psycopg
import pytest
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.serving_invocation_disposition import ServingInvocationDisposition
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform_contracts.serving_incidents import POLICY
from test_incident_driver_source_read import delegated as delegated
from test_incident_maintenance import maintenance_case as maintenance_case
from test_incident_resolution import resolution_case as resolution_case
from test_incident_resolution import resolve
from test_quota_accounting import query
from test_serving_deployments import stop
from test_serving_groups import group_row
from test_user_invocations import user_gateway as user_gateway
from test_user_serving_routes import route_case as route_case


@pytest.fixture(params=["Unknown", "Withheld", "Issued"])
def incident_case(h, user_gateway, route_case, request):
    row, engine, _, invoker, _ = user_gateway
    if request.param == "Issued":
        with h.db.uow() as u:
            actor = UserWorkloadService.actor(u, h.token)
            group = u.serving_groups.get(actor.tenant_id, row["id"], lock=True)
            now = u.credit_management.now()
            call = u.serving_invocations.issue(
                actor,
                group,
                "original-call",
                "a" * 64,
                engine.witness(group),
                now + timedelta(seconds=15),
                now,
            )
            backend = u.serving_backends.latest(actor.tenant_id, row["id"])
            u.serving_backends.bind(call["id"], backend["id"])
            u.commit()
    else:
        engine.fail = True
        call = invoker.complete(
            h.token, row["id"], {"payload": {"private": "TEST-do-not-publish"}}, "original-call"
        )
        if request.param == "Withheld":
            ServingInvocationDisposition(h.db.uow).change(h.token, row["id"], call["id"])
    assert stop(h, row, revision=4).status_code == 200
    assert route_case[-1].once()
    revision = query(
        h, "SELECT revision FROM control.serving_deployments WHERE id=%s", (row["id"],)
    )[0]["revision"]
    manager = ServingIncidentService(h.db.uow)
    plan = manager.read(h.operator, row["id"])
    return (
        row,
        None,
        revision,
        manager,
        plan,
        dict(plan_sha256=plan["plan_sha256"], policy=POLICY, reason="TEST lost original evidence"),
    )


def test_only_original_slot_released_without_changing_outcome_or_forging_termination(
    h, resolution_case
):
    f = resolution_case
    calls = query(h, "SELECT * FROM control.serving_invocations ORDER BY id")
    assert len(calls) == 1
    with pytest.raises(psycopg.Error):
        query(h, "DELETE FROM control.serving_invocation_slots")
    result = resolve(h, f)
    assert result["invocation_slot_released"]
    assert query(h, "SELECT * FROM control.serving_invocations ORDER BY id") == calls
    assert not query(h, "SELECT * FROM control.serving_invocation_slots")
    assert not query(h, "SELECT * FROM control.serving_invocation_terminations")
    assert "TEST-do-not-publish" not in str(result) and "leader_ip" not in str(result)
    if calls[0]["state"] == "Issued":
        with h.db.uow() as u:
            assert (
                u.serving_invocations.finish(calls[0]["id"], "Succeeded", response={"late": True})
                is None
            )
    with pytest.raises(psycopg.Error):
        query(
            h,
            "INSERT INTO control.serving_invocation_slots(group_id,invocation_id) VALUES(%s,%s)",
            (f.group["id"], calls[0]["id"]),
        )


def test_audit_rollback_keeps_unknown_slot_and_finances(h, resolution_case, monkeypatch):
    from gpu_platform.adapters.postgres.repositories import Operations
    from test_serving_incidents import accounting

    f, original = resolution_case, accounting(h)
    slots = query(h, "SELECT * FROM control.serving_invocation_slots")

    def fail(*args):
        raise RuntimeError("TEST audit failed")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError):
        resolve(h, f)
    assert accounting(h) == original
    assert query(h, "SELECT * FROM control.serving_invocation_slots") == slots


@pytest.mark.parametrize("state", ["Stopped", "Settled"])
def test_unresolved_call_slot_blocks_scope_even_with_terminal_group_label(
    h, resolution_case, state
):
    f = resolution_case
    if state == "Settled":
        # An Unknown call cannot be hidden by inventing a verified settlement.
        with pytest.raises(psycopg.Error, match="verified serving settlement required"):
            query(
                h, "UPDATE control.serving_groups SET state=%s WHERE id=%s", (state, f.group["id"])
            )
    else:
        query(h, "UPDATE control.serving_groups SET state=%s WHERE id=%s", (state, f.group["id"]))
    group = group_row(h, f.row)
    runtime = group["binding"]["user_runtime"]
    with h.db.uow() as u:
        assert u.serving_scopes.active_group(
            dict(
                tenant_id=group["tenant_id"],
                project_id=group["project_id"],
                cluster_uid=runtime["cluster_uid"],
                namespace=runtime["namespace"]["name"],
            )
        )
