"""Real local PG/API and synthetic gateway. No runtime termination or refunds."""

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from types import SimpleNamespace

import psycopg
import pytest
from gpu_platform.adapters.postgres.serving_incident_invocations import exposure
from gpu_platform.application.serving_incident_maintenance import ServingIncidentMaintenanceService
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.serving_invocation_disposition import ServingInvocationDisposition
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem
from gpu_platform_contracts.serving_incidents import POLICY, pending_authority
from gpu_platform_evidence import digest
from test_incident_maintenance import maintenance_case as maintenance_case
from test_incident_maintenance import transitions
from test_invocation_recovery import evidence, unresolved
from test_invocation_recovery import recovery as recovery
from test_quota_accounting import query
from test_serving_backends import registered as registered
from test_serving_deployments import stop
from test_serving_groups import group_row
from test_serving_incidents import accounting
from test_user_invocations import user_gateway as user_gateway
from test_user_serving_routes import route_case as route_case


@pytest.fixture
def slot_case(h, user_gateway, route_case):
    row, engine, _, invoker, _ = user_gateway
    engine.fail = True
    value = invoker.complete(
        h.token, row["id"], {"payload": {"private": "DO-NOT-PUBLISH-INPUT"}}, "original-call"
    )
    assert value["state"] == "Unknown" and len(engine.calls) == 1
    assert stop(h, row, revision=4).status_code == 200
    assert route_case[-1].once()
    assert group_row(h, row)["state"] == "ApiAbsent"
    revision = query(
        h, "SELECT revision FROM control.serving_deployments WHERE id=%s", (row["id"],)
    )[0]["revision"]
    return SimpleNamespace(row=row, engine=engine, invoker=invoker, call=value, revision=revision)


@pytest.fixture
def incident_case(h, slot_case):
    f = slot_case
    service = ServingIncidentService(h.db.uow)
    plan = service.read(h.operator, f.row["id"])
    body = dict(plan_sha256=plan["plan_sha256"], policy=POLICY, reason="TEST original data lost")
    return f.row, None, f.revision, service, plan, body


def withdraw(h, f):
    return ServingInvocationDisposition(h.db.uow).change(h.token, f.row["id"], f.call["id"])


def before(h):
    return dict(
        financial=accounting(h),
        calls=query(h, "SELECT * FROM control.serving_invocations ORDER BY id"),
        slots=query(h, "SELECT * FROM control.serving_invocation_slots ORDER BY group_id"),
        terminations=query(
            h, "SELECT * FROM control.serving_invocation_terminations ORDER BY invocation_id"
        ),
    )


def test_real_unknown_slot_is_pinned_without_private_payload_or_authority(
    h, slot_case, incident_case
):
    f = slot_case
    row, _, revision, service, plan, body = incident_case
    original = before(h)
    slot = plan["target"]["invocation_exposure"]["slot"]
    call = original["calls"][0]
    backend = query(h, "SELECT * FROM control.serving_backends")[0]
    assert slot["invocation_id"] == f.call["id"]
    assert slot["state"] == "Unknown" and slot["request_sha256"] == call["request_digest"]
    assert slot["engine_witness_sha256"] == digest(call["engine_witness"])
    assert slot["backend"]["id"] == str(backend["id"])
    assert slot["backend"]["descriptor_sha256"] == digest(backend["descriptor"])
    encoded = json.dumps(plan)
    assert "DO-NOT-PUBLISH-INPUT" not in encoded and "leader_ip" not in encoded
    assert not {"response", "payload", "engine_witness", "token_hash", "request_key"} & slot.keys()
    requested = service.request(h.operator, row["id"], body, revision, "incident")
    assert requested["target"]["invocation_exposure"] == plan["target"]["invocation_exposure"]
    assert all(requested[k] is v for k, v in pending_authority().items())
    assert before(h) == original and len(f.engine.calls) == 1
    assert (
        f.invoker.complete(
            h.token, row["id"], {"payload": {"private": "DO-NOT-PUBLISH-INPUT"}}, "original-call"
        )["state"]
        == "Unknown"
    )
    with pytest.raises(Problem):
        f.invoker.complete(h.token, row["id"], {"payload": {}}, "another-call")
    assert len(f.engine.calls) == 1


@pytest.mark.parametrize("change", ["withdrawal", "backend-revoke"])
def test_response_disposition_and_backend_revocation_do_not_invalidate_execution_cut(
    h, slot_case, incident_case, change
):
    row, _, revision, service, old, body = incident_case
    if change == "withdrawal":
        withdraw(h, slot_case)
    else:
        with h.db.uow() as u:
            u.serving_backends.revoke(
                u.serving_backends.latest(group_row(h, row)["tenant_id"], row["id"])
            )
            u.commit()
    original = before(h)
    current = service.read(h.operator, row["id"])
    assert current["plan_sha256"] == old["plan_sha256"]
    service.request(h.operator, row["id"], body, revision, "incident")
    assert before(h) == original
    assert (
        len(
            query(
                h,
                "SELECT * FROM control.serving_group_events WHERE kind='LostEvidenceIncidentRequested'",
            )
        )
        == 1
    )


def test_restart_response_withdrawal_keeps_original_request_current(h, slot_case, incident_case):
    row, _, revision, service, _, body = incident_case
    request = service.request(h.operator, row["id"], body, revision, "incident")
    withdraw(h, slot_case)
    original = before(h)
    restarted = ServingIncidentService(h.db.uow)
    assert restarted.request(h.operator, row["id"], body, revision, "incident") == request
    current = restarted.read(h.operator, row["id"])
    assert current["incident_current"] and current["incident"] == request
    values = dict(
        incident_id=request["id"],
        previous_request_sha256=digest(request),
        plan_sha256=current["plan_sha256"],
        policy=POLICY,
        reason="TEST redundant response metadata replan",
    )
    with pytest.raises(Problem, match="ServingIncidentPlanUnchanged"):
        restarted.replan(h.operator, row["id"], values, revision, "replan")
    assert before(h) == original


def test_response_withdrawal_does_not_force_another_maintenance_or_rewrite_journal(
    h, slot_case, maintenance_case, monkeypatch
):
    f = maintenance_case
    _, body = transitions(h, f, monkeypatch)
    f["manager"].observe(h.operator, f["row"]["id"], body, f["revision"], "observe")
    old = f["manager"].read(h.operator, f["row"]["id"])
    assert old["maintenance_current"]
    withdraw(h, slot_case)
    original = before(h)
    restarted = ServingIncidentMaintenanceService(h.db.uow)
    current = restarted.read(h.operator, f["row"]["id"])
    assert current["maintenance_current"]
    assert current["maintenance"] == old["maintenance"]
    assert before(h) == original


def test_expired_issued_intent_is_not_a_terminal_or_free_slot(h, user_gateway, route_case):
    row, _, _, _, _ = user_gateway
    with h.db.uow() as u:
        actor = UserWorkloadService.actor(u, h.token)
        group = u.serving_groups.get(actor.tenant_id, row["id"], lock=True)
        now = u.credit_management.now() - timedelta(seconds=40)
        witness = {"group_id": str(group["id"]), "lws_uid": str(group["lws_uid"])}
        call = u.serving_invocations.issue(
            actor, group, "TEST-expired", "a" * 64, witness, now + timedelta(seconds=10), now
        )
        u.commit()
    assert stop(h, row, revision=4).status_code == 200 and route_case[-1].once()
    original = before(h)
    plan = ServingIncidentService(h.db.uow).read(h.operator, row["id"])
    slot = plan["target"]["invocation_exposure"]["slot"]
    assert slot["invocation_id"] == str(call["id"]) and slot["state"] == "Issued"
    assert slot["backend"] is None and slot["completed_at"] is None
    assert before(h) == original


@pytest.mark.parametrize("state", ["Issued", "Unknown", "Withheld"])
def test_actual_inflight_call_snapshot_serializes_late_finish(h, user_gateway, route_case, state):
    row, engine, _, invoker, _ = user_gateway
    entered, finish = threading.Event(), threading.Event()

    def wait():
        entered.set()
        assert finish.wait(12)

    engine.after = wait
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(invoker.complete, h.token, row["id"], {"payload": {}}, "inflight")
        try:
            assert entered.wait(8)
            assert stop(h, row, revision=4).status_code == 200 and route_case[-1].once()
            service = ServingIncidentService(h.db.uow)
            initial = service.read(h.operator, row["id"])
            revision = query(
                h, "SELECT revision FROM control.serving_deployments WHERE id=%s", (row["id"],)
            )[0]["revision"]
            body = dict(
                plan_sha256=initial["plan_sha256"], policy=POLICY, reason="TEST in-flight incident"
            )
            requested = service.request(h.operator, row["id"], body, revision, "in-flight-incident")
            with h.db.uow() as u:
                actor = UserWorkloadService.actor(u, h.operator)
                group = u.serving_groups.get(actor.tenant_id, row["id"])
                value = exposure(u.conn, group)
                assert value["slot"]["state"] == "Issued"
                with pytest.raises(psycopg.errors.LockNotAvailable):
                    with h.db.uow() as competing:
                        competing.conn.execute(
                            "SELECT id FROM control.serving_invocations WHERE id=%s FOR UPDATE NOWAIT",
                            (value["slot"]["invocation_id"],),
                        )
                # The external synthetic engine can finish, but it cannot
                # finalize its intent until the current incident cut releases it.
                finish.set()
                assert not future.done()
                if state != "Issued":
                    u.serving_invocations.finish(
                        value["slot"]["invocation_id"], state, reason="TEST outcome"
                    )
                u.commit()
            with pytest.raises(Problem):
                future.result(timeout=8)
            plan = service.read(h.operator, row["id"])
            expected = "Withheld" if state == "Issued" else state
            assert plan["target"]["invocation_exposure"]["slot"]["state"] == expected
            assert not plan["incident_current"] and plan["plan_sha256"] != initial["plan_sha256"]
            assert (
                service.request(h.operator, row["id"], body, revision, "in-flight-incident")
                == requested
            )
            with pytest.raises(Problem, match="ServingIncidentPlanChanged"):
                service.request(h.operator, row["id"], body, revision, "stale-new-key")
            updated = service.replan(
                h.operator,
                row["id"],
                dict(
                    incident_id=requested["id"],
                    previous_request_sha256=digest(requested),
                    plan_sha256=plan["plan_sha256"],
                    policy=POLICY,
                    reason="TEST late outcome current cut",
                ),
                revision,
                "late-outcome-replan",
            )
            assert updated["id"] == requested["id"] and updated["request_revision"] == 2
            assert len(engine.calls) == 1 and len(before(h)["slots"]) == 1
        finally:
            finish.set()


def test_HTTP_incident_plan_is_admin_only_and_never_returns_engine_witness(h, slot_case):
    f = slot_case
    path = f"/api/v1/user-serving-deployments/{f.row['id']}/incident"
    denied = h.client.get(path, headers=h.headers)
    assert denied.status_code == 403 and denied.headers["cache-control"] == "no-store"
    result = h.client.get(path, headers={"Authorization": "Bearer " + h.operator})
    assert result.status_code == 200
    assert result.json()["target"]["invocation_exposure"]["slot"]["invocation_id"] == f.call["id"]
    assert "leader_ip" not in result.text and "DO-NOT-PUBLISH-INPUT" not in result.text
    assert result.headers["cache-control"] == "no-store"


def test_empty_slot_projection_does_not_serialize_successful_private_output(
    h, user_gateway, route_case
):
    row, engine, _, invoker, _ = user_gateway
    engine.output = {"private": "DO-NOT-PUBLISH-OUTPUT"}
    assert invoker.complete(h.token, row["id"], {"payload": {}}, "success")["state"] == "Succeeded"
    assert stop(h, row, revision=4).status_code == 200 and route_case[-1].once()
    plan = ServingIncidentService(h.db.uow).read(h.operator, row["id"])
    assert plan["target"]["invocation_exposure"] == {
        "profile": "incident-invocation-exposure/v1",
        "slot": None,
    }
    assert "DO-NOT-PUBLISH-OUTPUT" not in json.dumps(plan)


def test_slot_query_rechecks_after_committed_independent_termination(h, recovery):
    # Real PG + existing verified termination API, with explicit synthetic
    # signer/engine evidence. Interleave its commit after the first slot read.
    r = recovery
    row = unresolved(h, r)
    group = group_row(h, r.f.row)
    proof = evidence(r, row)
    financial = accounting(h)
    with h.db.uow() as u:

        class Conn:
            calls = 0

            def execute(self, statement, args):
                self.calls += 1
                cursor = u.conn.execute(statement, args)
                if self.calls == 1:
                    original = cursor.fetchone()
                    result = r.service.accept(
                        h.operator, r.f.row["id"], row["id"], proof, "terminal"
                    )
                    assert result["termination_verified"]
                    return SimpleNamespace(fetchone=lambda: original)
                return cursor

        conn = Conn()
        assert exposure(conn, group) == {"profile": "incident-invocation-exposure/v1", "slot": None}
        assert conn.calls == 3
    assert accounting(h) == financial
    assert query(h, "SELECT * FROM control.serving_invocations")[0] == row
    assert not query(h, "SELECT * FROM control.serving_invocation_slots")


@pytest.mark.parametrize("fault", ["tenant_id", "group_id", "slot", "state"])
def test_mismatched_slot_never_becomes_a_current_target(h, slot_case, fault):
    group = group_row(h, slot_case.row)
    row = query(h, "SELECT * FROM control.serving_invocations")[0]
    from uuid import uuid4

    candidate = dict(invocation_id=row["id"])
    current = dict(candidate)
    if fault == "slot":
        current["invocation_id"] = uuid4()
    elif fault == "state":
        row["state"] = "Succeeded"
    else:
        row[fault] = uuid4()

    class Conn:
        calls = 0

        def execute(self, statement, args):
            self.calls += 1
            return SimpleNamespace(fetchone=lambda: (candidate, row, current)[self.calls - 1])

    with pytest.raises(Problem, match="ServingIncidentInvocationChanged"):
        exposure(Conn(), group)
