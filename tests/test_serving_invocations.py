"""Real PostgreSQL and API tests with an explicitly synthetic engine witness."""

import copy
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, TENANT
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_invocations import completion_output
from gpu_platform.transport.api import create_app
from test_quota_accounting import query
from test_serving_deployments import PATH, stop
from test_serving_groups import group_row, prepared_group, worker


def answer():
    return {
        "model": "trial-model",
        "choices": [{"index": 0, "text": "Paris", "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 1, "total_tokens": 6},
    }


class Engine:
    def __init__(self):
        self.pods = [str(uuid4()), str(uuid4())]
        self.calls = []
        self.after_send = lambda: None
        self.result = answer()
        self.fault = False
        self.proof = lambda v: v

    def witness(self, group):
        return self.proof(
            {
                "group_id": str(group["id"]),
                "lws_uid": str(group["lws_uid"]),
                "pod_uids": self.pods.copy(),
                "model": "trial-model",
                "observed_at": datetime.now(UTC).isoformat(),
            }
        )

    def complete(self, group, request_id, body, deadline):
        self.calls.append((request_id, body, deadline))
        self.after_send()
        if self.fault:
            raise OSError("secret error body containing prompt must never be retained")
        return copy.deepcopy(self.result)


@pytest.fixture
def invocation(h):
    row, binding, _ = prepared_group(h)
    w, _ = worker(h, binding)
    assert w.once()
    engine = Engine()
    app = create_app(
        h.service,
        h.db.run,
        "invocation-test-cursor-secret-over-32-bytes",
        completion_backend=engine,
    )
    with TestClient(app) as client:
        yield row, engine, client


def send(h, fixture, key="completion-1", body=None, token=None):
    row, _, client = fixture
    return client.post(
        f"{PATH}/{row['id']}/completions",
        json=body if body is not None else {"prompt": "private prompt"},
        headers={"Authorization": "Bearer " + (token or h.token), "Idempotency-Key": key},
    )


def test_success_replay_restart_private_response_and_accounting_unchanged(h, invocation):
    row, engine, client = invocation
    before = {
        t: query(h, f"SELECT * FROM control.{t} ORDER BY 1")
        for t in ("ledger", "credit_holds", "reservations", "credit_postings")
    }
    response = send(h, invocation)
    assert response.status_code == 200, response.text
    value = response.json()
    assert value["state"] == "Succeeded" and value["response"]["text"] == "Paris"
    assert response.headers["cache-control"] == "no-store"
    assert send(h, invocation).json() == value and len(engine.calls) == 1
    # A new instance with the disabled backend can read its committed response without I/O.
    restarted = ServingInvocationService(h.db.uow)
    assert (
        restarted.complete(h.token, row["id"], {"prompt": "private prompt"}, "completion-1")
        == value
    )
    assert restarted.get(h.token, row["id"], value["id"]) == value
    assert send(h, invocation, body={"prompt": "changed"}).status_code == 409
    assert (
        client.get(f"{PATH}/{row['id']}/invocations/{value['id']}", headers=h.headers).json()
        == value
    )
    for t, expected in before.items():
        assert query(h, f"SELECT * FROM control.{t} ORDER BY 1") == expected
    stored = query(h, "SELECT * FROM control.serving_invocations")
    assert "private prompt" not in json.dumps(stored, default=str)
    audits = query(h, "SELECT * FROM control.audit WHERE action LIKE 'serving.invocation%%'")
    assert len(audits) == 2 and "Paris" not in json.dumps(audits, default=str)


def test_default_backend_rejects_before_durable_send(h, invocation):
    row, _, _ = invocation
    response = h.client.post(
        f"{PATH}/{row['id']}/completions",
        json={"prompt": "test"},
        headers={**h.headers, "Idempotency-Key": "off"},
    )
    assert (
        response.status_code == 503
        and response.json()["error"]["code"] == "ServingInferenceUnavailable"
    )
    assert query(h, "SELECT * FROM control.serving_invocations") == []


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"prompt": ""},
        {"prompt": "한" * 6000},
        {"prompt": "a", "max_tokens": True},
        {"prompt": "a", "max_tokens": 129},
        {"prompt": "a", "max_tokens": 0},
        {"prompt": "a", "temperature": 3},
        {"prompt": "a", "stream": True},
        {"prompt": "a", "stream": 0},
        {"prompt": "a", "model": "other"},
        {"prompt": "a", "url": "https://outside.invalid"},
    ],
)
def test_invalid_input_does_not_dispatch(h, invocation, body):
    assert send(h, invocation, body=body).status_code == 422
    assert not invocation[1].calls
    assert query(h, "SELECT * FROM control.serving_invocations") == []


def test_concurrent_same_key_dispatches_once_and_other_key_is_blocked(h, invocation):
    row, engine, _ = invocation
    entered, release = threading.Event(), threading.Event()

    def wait():
        entered.set()
        assert release.wait(10)

    engine.after_send = wait
    manager = ServingInvocationService(h.db.uow, engine)
    with ThreadPoolExecutor(max_workers=8) as pool:
        first = pool.submit(manager.complete, h.token, row["id"], {"prompt": "x"}, "one")
        try:
            assert entered.wait(5)
            others = list(
                pool.map(
                    lambda _: manager.complete(h.token, row["id"], {"prompt": "x"}, "one"),
                    range(12),
                )
            )
            assert all(v["state"] == "Issued" for v in others)
            with pytest.raises(Problem, match="ServingInvocationUnresolved"):
                manager.complete(h.token, row["id"], {"prompt": "x"}, "different")
        finally:
            release.set()
        result = first.result()
    assert result["state"] == "Succeeded" and len(engine.calls) == 1
    assert len({v["id"] for v in others} | {result["id"]}) == 1


@pytest.mark.parametrize("fault", ["lost", "malformed", "interrupted"])
def test_unknown_or_crashed_request_is_never_resent(h, invocation, monkeypatch, fault):
    row, engine, _ = invocation
    engine.fault = fault == "lost"
    if fault == "malformed":
        engine.result["choices"] = []
    if fault == "interrupted":

        def interrupted():
            raise KeyboardInterrupt

        engine.after_send = interrupted
        with pytest.raises(KeyboardInterrupt):
            ServingInvocationService(h.db.uow, engine).complete(
                h.token, row["id"], {"prompt": "private prompt"}, "completion-1"
            )
    else:
        assert send(h, invocation).json()["state"] == "Unknown"
    record = query(h, "SELECT * FROM control.serving_invocations")[0]
    monkeypatch.setattr(
        CreditManagement, "now", lambda _: record["deadline"] + timedelta(seconds=1)
    )
    assert send(h, invocation).json()["state"] == "Unknown"
    engine.fault = False
    assert send(h, invocation, key="another").status_code == 409
    assert len(engine.calls) == 1
    assert "secret error" not in json.dumps(record, default=str)


@pytest.mark.parametrize("fault", ["revoke", "stop", "pod", "late", "disabled"])
def test_change_during_inference_withholds_output(h, invocation, monkeypatch, fault):
    row, engine, _ = invocation

    def change():
        if fault == "revoke":
            query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
        elif fault == "disabled":
            query(h, "UPDATE control.principals SET disabled=true WHERE id=%s", (ALICE,))
        elif fault == "stop":
            assert stop(h, row, revision=4).status_code == 200
        elif fault == "pod":
            engine.pods[1] = str(uuid4())
        else:
            end = engine.calls[0][2]
            monkeypatch.setattr(CreditManagement, "now", lambda _: end + timedelta(seconds=1))

    engine.after_send = change
    response = send(h, invocation)
    assert response.status_code in {401, 404, 409, 503}, response.text
    stored = query(h, "SELECT * FROM control.serving_invocations")[0]
    assert stored["state"] == "Withheld" and stored["response"] is None
    assert "Paris" not in response.text


@pytest.mark.parametrize(
    "fault", ["stale", "future", "one-pod", "duplicate", "group", "lws", "model"]
)
def test_invalid_engine_witness_blocks_before_send(h, invocation, fault):
    def change(value):
        if fault in {"stale", "future"}:
            value["observed_at"] = (
                datetime.now(UTC) + timedelta(seconds=-6 if fault == "stale" else 1)
            ).isoformat()
        elif fault == "one-pod":
            value["pod_uids"].pop()
        elif fault == "duplicate":
            value["pod_uids"][1] = value["pod_uids"][0]
        else:
            value[{"group": "group_id", "lws": "lws_uid", "model": "model"}[fault]] = str(uuid4())
        return value

    invocation[1].proof = change
    assert send(h, invocation).status_code == 503
    assert not invocation[1].calls
    assert query(h, "SELECT * FROM control.serving_invocations") == []


def test_response_is_caller_scoped_and_replay_rechecks_membership(h, invocation):
    row, _, client = invocation
    value = send(h, invocation).json()
    query(
        h,
        "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher')",
        (TENANT, h.project, BOB),
    )
    # Even a member of this project cannot see another caller's generated output.
    assert query(
        h,
        "SELECT * FROM control.memberships WHERE principal_id=%s AND project_id=%s AND active",
        (BOB, h.project),
    )
    path = f"{PATH}/{row['id']}/invocations/{value['id']}"
    assert client.get(path, headers={"Authorization": "Bearer " + h.bob}).status_code == 404
    own = send(h, invocation, token=h.bob).json()
    assert own["state"] == "Succeeded" and own["id"] != value["id"]
    query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    assert send(h, invocation).status_code == 404
    assert client.get(path, headers=h.headers).status_code == 404


def test_failure_persisting_response_never_reexecutes(h, invocation, monkeypatch):
    original = Operations.audit

    def fail(self, actor, project, action, resource, values):
        if action == "serving.invocation-succeeded":
            raise RuntimeError("audit result unavailable")
        return original(self, actor, project, action, resource, values)

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit result unavailable"):
        send(h, invocation)
    row = query(h, "SELECT * FROM control.serving_invocations")[0]
    assert row["state"] == "Issued" and row["response"] is None
    assert send(h, invocation).json()["state"] == "Issued"
    assert len(invocation[1].calls) == 1


def test_audit_failure_rolls_back_send_intent(h, invocation, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("audit failed")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError):
        send(h, invocation)
    assert not invocation[1].calls
    assert query(h, "SELECT * FROM control.serving_invocations") == []


def test_db_guards_preserve_intent_and_terminal_response(h, invocation):
    send(h, invocation)
    for sql in (
        "DELETE FROM control.serving_invocations",
        "UPDATE control.serving_invocations SET state='Issued'",
        "UPDATE control.serving_invocations SET request_key='replace'",
        "UPDATE control.serving_invocations SET response='{}'",
    ):
        with pytest.raises(psycopg.Error):
            query(h, sql)
    assert group_row(h, invocation[0])["state"] == "Submitted"


@pytest.mark.parametrize(
    "fault", ["empty", "oversize", "tokens", "total", "boolean", "model", "choices", "reason"]
)
def test_completion_contract_rejects_untrusted_engine_output(fault):
    value = answer()
    if fault == "empty":
        value["choices"][0]["text"] = ""
    elif fault == "oversize":
        value["choices"][0]["text"] = "한" * 30000
    elif fault == "tokens":
        value["usage"]["completion_tokens"] = 9
    elif fault == "total":
        value["usage"]["total_tokens"] = 7
    elif fault == "boolean":
        value["usage"]["completion_tokens"] = True
    elif fault == "model":
        value["model"] = "other"
    elif fault == "choices":
        value["choices"].append(value["choices"][0])
    else:
        value["choices"][0]["finish_reason"] = "tool_calls"
    with pytest.raises(Problem, match="ServingCompletionInvalid"):
        completion_output(value, 8)
