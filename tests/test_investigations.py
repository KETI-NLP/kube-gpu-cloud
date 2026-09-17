from dataclasses import replace
from datetime import timedelta
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import decode_result
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.investigations import quarantine
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.application.worker import Worker
from gpu_platform.domain.models import Problem
from test_quota_accounting import prepared


def ready(h, submit):
    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    return w


class Invalid:
    def __init__(self, runtime, fault="time"):
        self.runtime, self.fault = runtime, fault

    def apply(self, delivery):
        result = self.runtime.apply(delivery)
        a = result.allocations[0]
        if self.fault == "time":
            return replace(result, observed_at=a.started_at - timedelta(milliseconds=1))
        if self.fault == "quantity":
            return replace(result, allocations=(replace(a, cpu=0),))
        if self.fault == "duplicate":
            return replace(result, allocations=(a, a))
        return replace(result, allocations=(replace(a, cpu=a.cpu + 1),))


@pytest.mark.parametrize(
    "fault,code",
    [
        ("time", "InvalidAllocationEvidence"),
        ("quantity", "InvalidAllocationEvidence"),
        ("duplicate", "DuplicateAllocationIdentity"),
        ("envelope", "AllocationEnvelopeExceeded"),
    ],
)
def test_worker_quarantines_invalid_snapshot_and_continues_other_project(h, submit, fault, code):
    w = ready(h, submit)
    worker = Worker(h.db.uow, Invalid(h.runtime, fault))
    assert worker.once()
    assert query(h, "SELECT count(*) n FROM control.usage_intervals")[0]["n"] == 0
    assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 0
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"
    case = query(h, "SELECT * FROM control.investigations")[0]
    assert case["error_code"] == code and case["state"] == "Open"
    assert query(h, "SELECT result_digest FROM control.investigation_events")[0]["result_digest"]
    for _ in range(2):
        query(
            h,
            "UPDATE control.outbox SET available_at=clock_timestamp() WHERE state='Ready' RETURNING id",
        )
        assert worker.once()
    assert query(h, "SELECT count(*) n FROM control.investigation_events")[0]["n"] == 1
    other = h.client.post(
        "/api/v1/workloads",
        json={"project_id": h.other_project},
        headers={"Authorization": "Bearer " + h.bob, "Idempotency-Key": "other"},
    ).json()
    assert h.worker.once()
    assert h.service.operation(h.bob, UUID(other["operation_id"]))["state"] == "Succeeded"
    diagnostics = h.client.get(f"/api/v1/workloads/{w['id']}/diagnostics", headers=h.headers).json()
    assert diagnostics["investigation"]["id"] == str(case["id"])
    assert code in diagnostics["reasons"] and diagnostics["reservation"]["state"] == "Unknown"

    # A valid running snapshot is not a release. Only the subsequent full Stop proof closes it.
    query(
        h,
        "UPDATE control.outbox SET available_at=clock_timestamp() WHERE state='Ready' RETURNING id",
    )
    h.worker.once()
    assert query(h, "SELECT state FROM control.investigations")[0]["state"] == "Open"
    h.service.cancel(h.token, w["id"], "cancel", 1, "cancel")
    assert h.worker.once()
    assert query(h, "SELECT state FROM control.investigations")[0]["state"] == "Recovered"
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Released"
    assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 1


def test_scheduler_isolates_semantic_and_decode_errors(h, submit):
    w = ready(h, submit)
    h.worker.once()
    result = h.runtime.observe(w["attempt_id"])

    class Bad:
        def observe(self, attempt):
            return replace(
                result, observed_at=result.allocations[0].started_at - timedelta(seconds=1)
            )

    Scheduler(h.db.uow, Bad()).tick()
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"

    class Malformed:
        def observe(self, attempt):
            return decode_result({"allocations": [{"id": "invalid"}]})

    Scheduler(h.db.uow, Malformed()).tick()
    assert (
        query(h, "SELECT error_code FROM control.investigations")[0]["error_code"]
        == "InvalidRuntimeObservation"
    )
    assert query(h, "SELECT count(*) n FROM control.investigation_events")[0]["n"] == 2


def test_failed_accounting_transaction_rolls_back_and_stale_lease_cannot_quarantine(
    h, submit, monkeypatch
):
    from gpu_platform.adapters.postgres.accounting import Accounting

    w = ready(h, submit)
    h.worker.once()
    h.service.cancel(h.token, w["id"], "cancel", 1, "cancel")
    original = Accounting.record

    def fail_after_ledger(self, *args):
        original(self, *args)
        raise Problem("InvalidAllocationEvidence", 409, "sensitive raw data must not escape")

    monkeypatch.setattr(Accounting, "record", fail_after_ledger)
    assert h.worker.once()
    assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 0
    assert query(h, "SELECT ended_at FROM control.usage_intervals")[0]["ended_at"] is None
    assert "sensitive" not in str(query(h, "SELECT * FROM control.investigation_events"))
    monkeypatch.setattr(Accounting, "record", original)
    query(
        h,
        "UPDATE control.outbox SET available_at=clock_timestamp() WHERE state='Ready' RETURNING id",
    )
    with h.db.uow() as u:
        old = u.operations.claim(30)
        u.commit()
    query(
        h,
        "UPDATE control.outbox SET lease_until=clock_timestamp()-interval '1 second' WHERE state='Claimed' RETURNING id",
    )
    assert h.worker.once()
    quarantine(h.db.uow, w, "InvalidAllocationEvidence", delivery=old)
    assert query(h, "SELECT state FROM control.investigations")[0]["state"] == "Recovered"
    assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 1
    diagnostics = h.client.get(f"/api/v1/workloads/{w['id']}/diagnostics", headers=h.headers).json()
    assert "InvalidAllocationEvidence" not in diagnostics["reasons"]
    assert diagnostics["investigation"]["state"] == "Recovered"


def make_case(h, submit):
    w = ready(h, submit)
    Worker(h.db.uow, Invalid(h.runtime)).once()
    path = f"/api/v1/workloads/{w['id']}/investigation"
    return w, path


def test_investigation_api_permissions_revision_idempotency_and_no_manual_release(h, submit):
    w, path = make_case(h, submit)
    assert h.client.get(path, headers={"Authorization": "Bearer " + h.bob}).status_code == 404
    assert (
        h.client.get(path + "/events", headers={"Authorization": "Bearer " + h.bob}).status_code
        == 404
    )
    assert (
        h.client.get(
            "/api/v1/investigations",
            params={"project_id": h.project},
            headers={"Authorization": "Bearer " + h.bob},
        ).status_code
        == 404
    )
    view = h.client.get(path, headers=h.headers)
    assert view.status_code == 200 and view.headers["ETag"] == '"1"'
    body = {
        "kind": "RecordEvidence",
        "reason": "review terminal evidence",
        "evidence_ref": "artifact:cpu-run-1",
        "evidence_sha256": "a" * 64,
    }
    headers = {
        "Authorization": "Bearer " + h.operator,
        "Idempotency-Key": "review",
        "If-Match": '"1"',
    }
    assert (
        h.client.post(path + "/reviews", json=body, headers={**headers, **h.headers}).status_code
        == 403
    )
    first = h.client.post(path + "/reviews", json=body, headers=headers)
    assert first.status_code == 200 and first.json()["revision"] == 2
    assert h.client.post(path + "/reviews", json=body, headers=headers).json() == first.json()
    assert (
        h.client.post(
            path + "/reviews", json={**body, "reason": "changed"}, headers=headers
        ).status_code
        == 409
    )
    assert (
        h.client.post(
            path + "/reviews", json=body, headers={**headers, "Idempotency-Key": "stale"}
        ).status_code
        == 412
    )
    assert (
        h.client.post(
            path + "/reviews", json={**body, "release_verified": True}, headers=headers
        ).status_code
        == 422
    )
    assert (
        h.client.post(
            path + "/reviews",
            json={"kind": "RecordEvidence", "reason": "missing evidence"},
            headers=headers,
        ).status_code
        == 422
    )
    assert (
        h.client.post(
            path + "/reviews",
            json=body,
            headers={k: v for k, v in headers.items() if k != "If-Match"},
        ).status_code
        == 428
    )
    events = h.client.get(path + "/events?limit=1", headers=h.headers).json()
    assert events["next_after_revision"] == 1
    second = h.client.get(path + "/events?after_revision=1", headers=h.headers).json()
    assert second["items"][0]["kind"] == "RecordEvidence"
    assert second["items"][0]["evidence_sha256"] == "a" * 64
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"
    assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 0
    query(
        h,
        "UPDATE control.principals SET policy_admin=false WHERE subject='local-operator' RETURNING id",
    )
    assert h.client.post(path + "/reviews", json=body, headers=headers).status_code == 403


def test_review_audit_rollback_append_only_and_case_tenant_fk(h, submit, monkeypatch):
    w, path = make_case(h, submit)
    original = Operations.audit

    def fail(self, *args, **kwargs):
        original(self, *args, **kwargs)
        raise RuntimeError("after audit insert")

    monkeypatch.setattr(Operations, "audit", fail)
    headers = {
        "Authorization": "Bearer " + h.operator,
        "Idempotency-Key": "review",
        "If-Match": '"1"',
    }
    body = {"kind": "EvidenceUnavailable", "reason": "Pod disappeared before terminal evidence"}
    with pytest.raises(RuntimeError):
        h.client.post(path + "/reviews", json=body, headers=headers)
    assert query(h, "SELECT revision FROM control.investigations")[0]["revision"] == 1
    assert query(h, "SELECT count(*) n FROM control.investigation_events")[0]["n"] == 1
    assert query(h, "SELECT count(*) n FROM control.admin_commands")[0]["n"] == 0
    monkeypatch.setattr(Operations, "audit", original)
    assert h.client.post(path + "/reviews", json=body, headers=headers).status_code == 200
    for sql in [
        "UPDATE control.investigation_events SET reason='rewrite'",
        "DELETE FROM control.investigation_events",
    ]:
        with pytest.raises(psycopg.Error), psycopg.connect(h.dsn) as c:
            c.execute(sql)
    with pytest.raises(psycopg.errors.ForeignKeyViolation), psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.investigations SET tenant_id=%s", (uuid4(),))


def test_operator_opens_legacy_unknown_without_releasing_it(h, submit):
    w = ready(h, submit)
    query(
        h,
        "UPDATE control.attempts SET health='Unknown',release_state='ReleaseUnknown' RETURNING id",
    )
    query(h, "UPDATE control.reservations SET state='Unknown' RETURNING id")
    path = f"/api/v1/workloads/{w['id']}/investigation"
    headers = {"Authorization": "Bearer " + h.operator, "Idempotency-Key": "open"}
    r = h.client.post(path, json={"reason": "inspect legacy evidence"}, headers=headers)
    assert r.status_code == 200 and r.json()["state"] == "Open"
    assert (
        h.client.post(path, json={"reason": "inspect legacy evidence"}, headers=headers).json()
        == r.json()
    )
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"
    assert (
        h.client.get(
            "/api/v1/investigations", params={"project_id": h.project}, headers=headers
        ).json()["items"][0]["id"]
        == r.json()["id"]
    )


def test_cli_investigation_over_real_http(h, submit, tmp_path):
    import json
    import socket
    import subprocess
    import sys
    import time

    import httpx

    w, _ = make_case(h, submit)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "investigation-http-test-secret-long-enough",
            }
        )
    )
    credential = tmp_path / "operator.token"
    credential.write_text(h.operator)
    credential.chmod(0o600)
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.main",
            "api",
            "--config",
            str(config),
            "--port",
            str(port),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    def cli(*args):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(credential),
                "investigation",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    try:
        for _ in range(100):
            try:
                if httpx.get(url + "/health/live", timeout=0.2).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            assert server.poll() is None
            time.sleep(0.05)
        wid = str(w["id"])
        assert cli("list", h.project)["items"]
        case = cli("show", wid)
        assert (
            cli("open", wid, "--reason", "inspect existing Unknown", "--key", "open-cli")["id"]
            == case["id"]
        )
        reviewed = cli(
            "review",
            wid,
            "--kind",
            "EvidenceUnavailable",
            "--reason",
            "terminal timestamp missing",
            "--revision",
            str(case["revision"]),
            "--key",
            "review-cli",
        )
        assert reviewed["state"] == "Open" and reviewed["revision"] == case["revision"] + 1
        assert cli("events", wid)["items"][-1]["kind"] == "EvidenceUnavailable"
        assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"
    finally:
        server.terminate()
        server.wait(timeout=10)
