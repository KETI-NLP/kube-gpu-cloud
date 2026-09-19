"""Recovery with delayed senders, expired durable intents, DB restore and actual CLI HTTP."""

import json
import socket
import threading
import time
from datetime import timedelta
from uuid import uuid4

import pytest
import uvicorn
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.application.invocation_recovery import InvocationRecoveryService
from gpu_platform.application.serving import ServingDeployments
from gpu_platform.application.serving_invocation_disposition import ServingInvocationDisposition
from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from gpu_platform_client.client import Client
from test_invocation_recovery import accept, evidence, path, unresolved
from test_invocation_recovery import recovery as _recovery
from test_invocation_recovery import registered as _registered
from test_observation_archive_outbox import restored_db as _restored_db
from test_quota_accounting import query
from test_serving_backend_cli import cli
from test_serving_backends import complete, snapshot
from test_serving_groups import group_row

registered = _registered
recovery = _recovery
restored_db = _restored_db


@pytest.mark.parametrize("expired", [False, True])
def test_fresh_issued_cannot_recover_but_expired_intent_can(h, recovery, expired):
    r = recovery
    group = group_row(h, r.f.row)
    with h.db.uow() as u:
        actor = ServingDeployments.actor(u, h.token)
        now = u.credit_management.now()
        start = now - timedelta(seconds=40) if expired else now
        row = u.serving_invocations.issue(
            actor,
            group,
            "orphan",
            "d" * 64,
            r.f.engine.witness(group),
            start + timedelta(seconds=30),
            start,
        )
        u.serving_backends.bind(row["id"], r.backend["id"])
        u.commit()
    proof = evidence(r, row)
    response = accept(h, r, row, proof)
    if expired:
        assert response.status_code == 200, response.text
        stored = query(h, "SELECT * FROM control.serving_invocations")[0]
        assert stored["state"] == "Unknown" and stored["reason"] == "ResponseDeadlineElapsed"
        assert not query(h, "SELECT * FROM control.serving_invocation_slots")
    else:
        assert response.status_code == 409
        assert query(h, "SELECT * FROM control.serving_invocations")[0] == row
        assert len(query(h, "SELECT * FROM control.serving_invocation_slots")) == 1


@pytest.mark.parametrize("recovered", [False, True])
def test_pg_dump_restore_keeps_slots_receipts_and_never_resends(
    h, recovery, restored_db, recovered
):
    r = recovery
    row = unresolved(h, r)
    proof = evidence(r, row)
    if recovered:
        assert accept(h, r, row, proof).status_code == 200
    before = r.service.get(h.token, r.f.row["id"], row["id"])
    restored = restored_db()
    service = InvocationRecoveryService(restored.uow, r.verifier)
    assert service.get(h.token, r.f.row["id"], row["id"]) == before
    manager = ServingInvocationService(restored.uow, catalog=r.f.catalog)
    assert (
        manager.complete(h.token, r.f.row["id"], {"prompt": "private registration input"}, "call")[
            "state"
        ]
        == "Unknown"
    )
    assert len(r.f.engine.calls) == 1
    if not recovered:
        with pytest.raises(Problem, match="InvocationUnresolved"):
            manager.complete(h.token, r.f.row["id"], {"prompt": "next"}, "new")
    else:
        assert service.accept(h.operator, r.f.row["id"], row["id"], proof, "proof") == before
        assert (
            manager.complete(h.token, r.f.row["id"], {"prompt": "next"}, "new")["state"]
            == "Succeeded"
        )


def test_delayed_sender_must_be_fenced_by_observer_contract(h, recovery):
    r = recovery
    original = r.f.engine.complete
    held = threading.Event()
    resume = threading.Event()
    fenced = set()
    admitted = []

    def engine(group, request_id, body, deadline):
        held.set()
        assert resume.wait(10)
        if request_id in fenced:
            raise OSError("durable observer fence rejected delayed request")
        admitted.append(request_id)
        return original(group, request_id, body, deadline)

    r.f.engine.complete = engine
    result = []
    thread = threading.Thread(target=lambda: result.append(complete(h, r.f)))
    thread.start()
    try:
        assert held.wait(5)
        row = query(h, "SELECT * FROM control.serving_invocations")[0]
        ServingInvocationDisposition(h.db.uow).change(h.token, r.f.row["id"], row["id"])
        # Synthetic implementation of the required engine-side durable tombstone; the API
        # never assumes HTTP timeout/cancel alone provides this guarantee.
        fenced.add(str(row["id"]))
        assert accept(h, r, row, evidence(r, row)).status_code == 200
    finally:
        resume.set()
        thread.join(10)
    assert not thread.is_alive() and result[0].json()["state"] == "Withheld"
    assert not admitted and not r.f.engine.calls
    r.f.engine.complete = original
    assert complete(h, r.f, key="new").json()["state"] == "Succeeded"
    assert len(r.f.engine.calls) == 1


def test_actual_http_python_and_cli_recovery(h, recovery, tmp_path):
    r = recovery
    row = unresolved(h, r)
    proof = evidence(r, row)
    before = snapshot(h)
    app = create_app(
        h.service,
        h.db.run,
        "recovery-cli-secret-over-32-bytes-long",
        completion_catalog=r.f.catalog,
        termination_verifier=r.verifier,
    )
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    token_file, evidence_file = tmp_path / "operator.token", tmp_path / "termination.json"
    token_file.write_text(h.operator)
    token_file.chmod(0o600)
    evidence_file.write_text(json.dumps(proof))
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.02)
        assert server.started
        result = cli(
            url,
            token_file,
            "recover-invocation",
            r.f.row["id"],
            row["id"],
            evidence_file,
            "--key",
            "cli-proof",
        )
        assert json.loads(result.stdout)["termination_verified"]
        assert h.operator not in result.stdout + result.stderr
        result = cli(url, token_file, "invocation-recovery", r.f.row["id"], row["id"])
        with Client(url, h.token) as user:
            assert user.serving_invocation_recovery(r.f.row["id"], row["id"]) == json.loads(
                result.stdout
            )
        with Client(url, h.operator) as operator:
            assert operator.recover_serving_invocation(
                r.f.row["id"], row["id"], proof, "python-replay"
            )["termination_verified"]
        # Invalid CLI evidence is rejected before an HTTP call and never prints contents.
        evidence_file.write_text("PRIVATE-EVIDENCE-INVALID")
        bad = cli(
            url,
            token_file,
            "recover-invocation",
            r.f.row["id"],
            row["id"],
            evidence_file,
            "--key",
            "bad",
            status=2,
        )
        assert "PRIVATE-EVIDENCE" not in bad.stdout + bad.stderr
        assert snapshot(h) == before
    finally:
        server.should_exit = True
        thread.join(5)
        sock.close()
        assert not thread.is_alive()


def test_success_cannot_be_recovered_and_read_is_private(h, recovery):
    r = recovery
    assert complete(h, r.f).json()["state"] == "Succeeded"
    row = query(h, "SELECT * FROM control.serving_invocations")[0]
    assert accept(h, r, row, evidence(r, row)).status_code == 409
    response = r.client.get(path(r, row), headers=h.headers)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    assert (
        not response.json()["termination_verified"]
        and not response.json()["group_blocked_by_invocation"]
    )
    missing = {**row, "id": uuid4()}
    assert r.client.get(path(r, missing), headers=h.headers).status_code == 404


def test_scoped_token_of_admin_still_cannot_read_another_callers_recovery(h, recovery):
    r = recovery
    row = unresolved(h, r)
    with h.db.uow() as u:
        admin = ServingDeployments.actor(u, h.operator)
        membership = u.conn.execute(
            "SELECT revision FROM control.memberships WHERE tenant_id=%s AND project_id=%s AND principal_id=%s",
            (admin.tenant_id, PROJECT, admin.id),
        ).fetchone()
        u.identity.update_membership(
            admin,
            PROJECT,
            admin.id,
            membership["revision"] if membership else 0,
            {"role": "researcher", "active": True},
        )
        u.commit()
    token = r.f.service.issue_credential(h.operator, r.f.row["id"])["token"]
    assert (
        r.client.get(path(r, row), headers={"Authorization": "Bearer " + h.operator}).status_code
        == 200
    )
    assert (
        r.client.get(path(r, row), headers={"Authorization": "Bearer " + token}).status_code == 404
    )
