"""Withdrawal/erasure races, durability, and invariants against real temporary PostgreSQL."""

import hashlib
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, TENANT
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_invocation_disposition import ServingInvocationDisposition
from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.domain.models import Problem
from test_quota_accounting import query
from test_serving_deployments import PATH, stop
from test_serving_invocations import invocation as _invocation
from test_serving_invocations import send

invocation = _invocation


def path(fixture, invocation_id):
    return f"{PATH}/{fixture[0]['id']}/invocations/{invocation_id}"


def disposition(h, fixture, invocation_id, method="GET", suffix="disposition", token=None):
    return fixture[2].request(
        method,
        path(fixture, invocation_id) + "/" + suffix,
        headers={"Authorization": "Bearer " + (token or h.token)},
    )


def accounting(h):
    return {
        t: query(h, f"SELECT * FROM control.{t} ORDER BY 1")
        for t in ("ledger", "credit_holds", "credit_postings", "reservations", "serving_groups")
    }


def test_success_withdraw_erase_retry_restart_and_immutable_intent(h, invocation):
    first = send(h, invocation).json()
    before = accounting(h)
    original = query(h, "SELECT * FROM control.serving_invocations")[0]
    canonical = query(h, "SELECT response::text AS body FROM control.serving_invocations")[0][
        "body"
    ]
    status = disposition(h, invocation, first["id"]).json()
    assert status["output_retained"] and status["output_deliverable"]
    result = disposition(h, invocation, first["id"], "POST", "withdraw")
    assert result.status_code == 200 and result.headers["cache-control"] == "no-store"
    assert result.json()["stored_state"] == "Succeeded"
    assert result.json()["output_retained"] and not result.json()["output_deliverable"]
    assert not result.json()["group_blocked_by_invocation"]
    replay = send(h, invocation).json()
    assert replay["state"] == "Withheld" and replay["response"] is None
    assert replay["reason"] == "CallerWithdrawn"
    assert disposition(h, invocation, first["id"], "POST", "withdraw").json() == result.json()
    erased = disposition(h, invocation, first["id"], "DELETE", "output")
    assert erased.status_code == 200, erased.text
    value = erased.json()
    assert not value["output_retained"] and not value["output_deliverable"]
    assert value["response_sha256"] == hashlib.sha256(canonical.encode()).hexdigest()
    assert value["response_erased_at"] and value["withdrawn_at"]
    assert not value["engine_cancellation_verified"] and not value["allocation_release_verified"]
    assert disposition(h, invocation, first["id"], "DELETE", "output").json() == value
    restarted = ServingInvocationDisposition(h.db.uow)
    assert restarted.change(h.token, invocation[0]["id"], first["id"], erase=True) == value
    stored = query(h, "SELECT * FROM control.serving_invocations")[0]
    assert stored["response"] is None and stored["response_erased_at"] is not None
    for k in set(original) - {"response", "response_erased_at"}:
        assert original[k] == stored[k]
    assert send(h, invocation).json()["reason"] == "ResponseErased"
    assert send(h, invocation, body={"prompt": "different"}).status_code == 409
    assert len(invocation[1].calls) == 1 and accounting(h) == before
    audits = query(h, "SELECT * FROM control.audit WHERE action LIKE 'serving.invocation%%'")
    assert len(audits) == 4 and "Paris" not in json.dumps(audits, default=str)
    assert send(h, invocation, key="new-after-known-success").json()["state"] == "Succeeded"


@pytest.mark.parametrize("erase", [False, True])
@pytest.mark.parametrize("outcome", ["success", "io-error", "crash"])
def test_withdraw_while_engine_is_running_never_delivers_late_output(h, invocation, erase, outcome):
    row, engine, _ = invocation
    entered, release = threading.Event(), threading.Event()
    before = accounting(h)

    def wait():
        entered.set()
        assert release.wait(15)
        if outcome == "crash":
            raise KeyboardInterrupt

    engine.after_send = wait
    engine.fault = outcome == "io-error"
    manager = ServingInvocationService(h.db.uow, engine)
    withdraw = ServingInvocationDisposition(h.db.uow)
    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(manager.complete, h.token, row["id"], {"prompt": "x"}, "in-flight")
        try:
            assert entered.wait(5)
            request = query(h, "SELECT * FROM control.serving_invocations")[0]
            value = withdraw.change(h.token, row["id"], request["id"], erase=erase)
            assert value["stored_state"] == "Withheld" and value["group_blocked_by_invocation"]
            assert not value["output_retained"] and value["response_erased_at"] is None
            assert not value["engine_cancellation_verified"]
        finally:
            release.set()
        if outcome == "crash":
            with pytest.raises(KeyboardInterrupt):
                future.result()
        elif outcome == "success":
            with pytest.raises(Problem, match="ServingInvocationChanged"):
                future.result()
        else:
            assert future.result()["response"] is None
    replay = manager.complete(h.token, row["id"], {"prompt": "x"}, "in-flight")
    assert replay["state"] == "Withheld" and replay["response"] is None
    with pytest.raises(Problem, match="ServingInvocationUnresolved"):
        manager.complete(h.token, row["id"], {"prompt": "x"}, "another")
    assert len(engine.calls) == 1 and accounting(h) == before
    assert query(h, "SELECT response FROM control.serving_invocations")[0]["response"] is None


@pytest.mark.parametrize("erase", [False, True])
def test_unknown_remains_unknown_in_storage_and_never_clears_busy(h, invocation, erase):
    invocation[1].fault = True
    value = send(h, invocation).json()
    before = query(h, "SELECT * FROM control.serving_invocations")
    state = ServingInvocationDisposition(h.db.uow).change(
        h.token, invocation[0]["id"], value["id"], erase=erase
    )
    assert state["stored_state"] == "Unknown" and state["group_blocked_by_invocation"]
    assert state["response_sha256"] is None and not state["output_retained"]
    assert query(h, "SELECT * FROM control.serving_invocations") == before
    assert send(h, invocation, key="not-a-reset").status_code == 409
    assert send(h, invocation).json()["response"] is None


@pytest.mark.parametrize("action", ["get", "withdraw", "erase"])
@pytest.mark.parametrize("actor", ["bob", "operator", "revoked", "disabled"])
def test_disposition_rechecks_current_caller_acl(h, invocation, action, actor):
    value = send(h, invocation).json()
    if actor == "bob":
        query(
            h,
            "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES(%s,%s,%s,'researcher')",
            (TENANT, h.project, BOB),
        )
    if actor == "revoked":
        query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    if actor == "disabled":
        query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
    method, suffix = {
        "get": ("GET", "disposition"),
        "withdraw": ("POST", "withdraw"),
        "erase": ("DELETE", "output"),
    }[action]
    response = disposition(h, invocation, value["id"], method, suffix, getattr(h, actor, h.token))
    assert response.status_code in {401, 404}, response.text
    assert response.headers["cache-control"] == "no-store" and "Paris" not in response.text
    assert query(h, "SELECT * FROM control.serving_invocation_withdrawals") == []
    assert query(h, "SELECT * FROM control.serving_invocation_erasures") == []


def test_missing_and_cross_deployment_ids_have_no_effect(h, invocation):
    first = send(h, invocation).json()
    for dep, ident in ((invocation[0]["id"], str(uuid4())), (str(uuid4()), first["id"])):
        with pytest.raises(Problem, match="NotFound"):
            ServingInvocationDisposition(h.db.uow).change(h.token, dep, ident, erase=True)
    assert query(h, "SELECT * FROM control.serving_invocation_withdrawals") == []


def test_disposition_allowed_after_group_stop(h, invocation):
    value = send(h, invocation).json()
    assert stop(h, invocation[0], revision=4).status_code == 200
    assert disposition(h, invocation, value["id"], "DELETE", "output").status_code == 200
    assert send(h, invocation).json()["response"] is None


def test_concurrent_withdraw_and_erase_are_single_durable_events(h, invocation):
    first = send(h, invocation).json()
    manager = ServingInvocationDisposition(h.db.uow)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(
                lambda i: manager.change(
                    h.token, invocation[0]["id"], first["id"], erase=bool(i % 2)
                ),
                range(16),
            )
        )
    assert all(r["withdrawn_at"] for r in results)
    assert len(query(h, "SELECT * FROM control.serving_invocation_withdrawals")) == 1
    assert len(query(h, "SELECT * FROM control.serving_invocation_erasures")) == 1
    assert (
        len(
            query(
                h,
                "SELECT * FROM control.audit WHERE action IN ('serving.invocation-withdrawn','serving.invocation-output-erased')",
            )
        )
        == 2
    )
    assert send(h, invocation).json()["reason"] == "ResponseErased"


@pytest.mark.parametrize(
    "action", ["serving.invocation-withdrawn", "serving.invocation-output-erased"]
)
def test_disposition_audit_failure_rolls_back_tombstone_and_output(
    h, invocation, monkeypatch, action
):
    value = send(h, invocation).json()
    original = Operations.audit

    def fail(self, actor, project, event, resource, values):
        if event == action:
            raise RuntimeError("audit unavailable")
        return original(self, actor, project, event, resource, values)

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        ServingInvocationDisposition(h.db.uow).change(
            h.token, invocation[0]["id"], value["id"], erase=True
        )
    assert query(h, "SELECT * FROM control.serving_invocation_withdrawals") == []
    assert query(h, "SELECT * FROM control.serving_invocation_erasures") == []
    assert send(h, invocation).json() == value


def test_sql_guards_reject_forgery_replacement_restoration_and_history_loss(h, invocation):
    value = send(h, invocation).json()
    for statement, args in (
        (
            "UPDATE control.serving_invocations SET response=NULL,response_erased_at=clock_timestamp()",
            (),
        ),
        (
            "INSERT INTO control.serving_invocation_withdrawals(invocation_id,caller_id) VALUES(%s,%s)",
            (value["id"], BOB),
        ),
        (
            "INSERT INTO control.serving_invocation_erasures(invocation_id,caller_id,response_sha256) VALUES(%s,%s,%s)",
            (value["id"], ALICE, "0" * 64),
        ),
    ):
        with pytest.raises(psycopg.Error):
            query(h, statement, args)
    ServingInvocationDisposition(h.db.uow).change(
        h.token, invocation[0]["id"], value["id"], erase=True
    )
    for statement in (
        "DELETE FROM control.serving_invocation_withdrawals",
        "UPDATE control.serving_invocation_withdrawals SET created_at=clock_timestamp()",
        "DELETE FROM control.serving_invocation_erasures",
        "UPDATE control.serving_invocation_erasures SET response_sha256=repeat('0',64)",
        "DELETE FROM control.serving_invocations",
        "UPDATE control.serving_invocations SET response='{}',response_erased_at=NULL",
        "UPDATE control.serving_invocations SET response_erased_at=clock_timestamp()",
        "UPDATE control.serving_invocations SET state='Issued',completed_at=NULL",
    ):
        with pytest.raises(psycopg.Error):
            query(h, statement)
    assert send(h, invocation).json()["reason"] == "ResponseErased"
