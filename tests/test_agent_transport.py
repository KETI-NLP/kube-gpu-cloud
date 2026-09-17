import hashlib
import json
from datetime import timedelta
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.worker import Worker
from gpu_platform_agent.journal import Journal, ProtocolError, SpoolFull, digest, initialize, iso
from gpu_platform_agent.main import Transport, cycle


def register(h, tmp_path, project=None):
    directory = tmp_path / str(uuid4())
    identity = initialize(directory)
    credential = (directory / "agent.token").read_text()
    body = {
        "id": identity["agent_id"],
        "source_id": identity["source_id"],
        "project_id": project or h.project,
        "cluster_uid": "local-simulator-" + identity["agent_id"],
        "namespace": "cpu-test",
        "token_digest": hashlib.sha256(credential.encode()).hexdigest(),
        "reason": "transport test",
    }
    response = h.client.post(
        "/api/v1/agents",
        json=body,
        headers={"Authorization": "Bearer " + h.operator, "Idempotency-Key": identity["agent_id"]},
    )
    assert response.status_code == 201, response.text
    return directory, identity, credential, body


class Http:
    def __init__(self, h, identity, credential):
        self.h, self.identity, self.credential = h, identity, credential

    def raw(self, path, body=None):
        return self.h.client.request(
            "POST" if body is not None else "GET",
            "/api/v1/agents/" + self.identity["agent_id"] + path,
            json=body,
            headers={"Authorization": "Bearer " + self.credential},
        )

    def request(self, path, body=None):
        result = self.raw(path, body)
        assert result.status_code == 200, result.text
        return result.json()


def ready(h):
    with psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.outbox SET available_at=clock_timestamp() WHERE state='Ready'")


def drive(h, worker, journal, http, workload_id, phase):
    for _ in range(12):
        ready(h)
        worker.cycle()
        cycle(journal, http)
        view = h.service.workload(h.token, UUID(workload_id))
        if view["phase"] == phase:
            return view
    raise AssertionError(view)


def command(identity, action="Prepare", generation=1, attempt=None, payload=None, command_id=None):
    body = {
        "schema_version": 1,
        "agent_id": identity["agent_id"],
        "source_id": identity["source_id"],
        "cluster_uid": "simulation",
        "namespace": "test",
        "command_id": str(command_id or uuid4()),
        "workload_id": "11111111-1111-4111-8111-111111111111",
        "attempt_id": str(attempt or uuid4()),
        "epoch": 1,
        "generation": generation,
        "action": action,
        "payload": payload or {},
    }
    return {"body": body, "body_hash": digest(body)}


def authorize(identity, attempt, now, remaining=10000):
    resources = {
        "nodes": 2,
        "gpu_per_node": 1,
        "cpu_millicores_per_node": 1000,
        "memory_bytes_per_node": 1024,
    }
    payload = {
        "resources": resources,
        "resource_hash": digest(resources),
        "grant_revision": 1,
        "remaining_ms": remaining,
        "start_before": iso(now + 30000),
    }
    return command(identity, "Authorize", attempt=attempt, payload=payload)


def test_agent_registration_scope_replay_and_disable(h, tmp_path, submit):
    directory, identity, credential, body = register(h, tmp_path)
    admin = {"Authorization": "Bearer " + h.operator, "Idempotency-Key": identity["agent_id"]}
    assert h.client.post("/api/v1/agents", json=body, headers=admin).status_code == 201
    assert (
        h.client.post(
            "/api/v1/agents", json={**body, "reason": "changed"}, headers=admin
        ).status_code
        == 409
    )
    assert (
        h.client.post(
            "/api/v1/agents",
            json={**body, "id": str(uuid4())},
            headers={**h.headers, "Idempotency-Key": "bad"},
        ).status_code
        == 403
    )
    other = register(h, tmp_path, project=h.other_project)
    path = "/api/v1/agents/" + identity["agent_id"]
    assert h.client.get(path, headers=h.headers).status_code == 403
    assert h.client.get(path + "/commands", headers=h.headers).status_code == 401
    assert (
        h.client.get(
            path + "/commands", headers={"Authorization": "Bearer " + other[2]}
        ).status_code
        == 401
    )
    view = h.client.get(path, headers=admin)
    assert "token_hash" not in view.text and credential not in view.text
    disabled = h.client.patch(
        path,
        json={"disabled": True, "reason": "maintenance"},
        headers={**admin, "If-Match": '"1"', "Idempotency-Key": "disable"},
    )
    assert disabled.status_code == 200
    assert Http(h, identity, credential).raw("/commands").status_code == 401
    assert submit().status_code == 422
    assert len(list(directory.iterdir())) >= 3


def test_independent_agent_journal_drives_accounting_and_cancel(h, tmp_path, submit):
    directory, identity, credential, _ = register(h, tmp_path)
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    item = submit().json()
    assert query(h, "SELECT agent_id FROM control.attempts")[0]["agent_id"] == UUID(
        identity["agent_id"]
    )
    assert worker.once()  # enqueue only; never report Prepare Applied from poll receipt
    assert h.service.operation(h.token, UUID(item["operation_id"]))["state"] == "Accepted"
    with Journal(directory) as journal:
        http = Http(h, identity, credential)
        view = drive(h, worker, journal, http, item["workload_id"], "Running")
        assert view["execution_mode"] == "fake"
        assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 1
        h.service.cancel(h.token, UUID(item["workload_id"]), "done", 1, "cancel")
        final = drive(h, worker, journal, http, item["workload_id"], "Finished")
        assert final["release_state"] == "ReleaseVerified"
        usage = h.service.usage(h.token, UUID(h.project))
        assert usage["reserved_gpu_units"] == 0 and int(usage["settled_gpu_ms"]) > 0
        assert not journal.pending()
    assert query(h, "SELECT count(*) AS n FROM fake_runtime.executions")[0]["n"] == 0


def test_receipt_holes_hash_conflict_and_duplicate_response_recovery(h, tmp_path, submit):
    directory, identity, credential, _ = register(h, tmp_path)
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    item = submit().json()
    worker.once()
    http = Http(h, identity, credential)
    with Journal(directory) as journal:
        cmd = http.request("/commands")["items"][0]
        first = journal.apply(cmd)
        second = journal.apply(cmd)
        assert http.request("/observations", second)["ack_seq"] == 0
        ready(h)
        worker.once()
        assert h.service.operation(h.token, UUID(item["operation_id"]))["state"] == "Accepted"
        reply = http.request("/observations", first)
        assert reply["ack_seq"] == 2
        # Central commit succeeded, response lost: retained spool is resent after restart.
    with Journal(directory) as journal:
        assert len(journal.pending()) == 2
        assert http.request("/observations", first)["ack_seq"] == 2
        journal.acknowledge(identity["source_id"], 2)
        assert journal.pending() == []
        changed = json.loads(json.dumps(first))
        changed["result"]["release_verified"] = True
        assert http.raw("/observations", changed).status_code == 409
        assert http.raw("/observations", {**first, "source_id": str(uuid4())}).status_code == 409
        assert http.raw("/observations", {**first, "seq": 1027}).status_code == 409
        assert (
            http.raw("/observations", {**first, "command_id": str(uuid4()), "seq": 3}).status_code
            == 404
        )
    ready(h)
    worker.once()
    assert h.service.operation(h.token, UUID(item["operation_id"]))["state"] == "Succeeded"
    assert query(h, "SELECT count(*) AS n FROM control.agent_observations")[0]["n"] == 2
    with pytest.raises(psycopg.Error), psycopg.connect(h.dsn) as c:
        c.execute("DELETE FROM control.agent_observations")


def test_agent_pending_does_not_exhaust_retry_budget_and_disabled_agent_is_unknown(
    h, tmp_path, submit
):
    directory, identity, credential, _ = register(h, tmp_path)
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    item = submit().json()
    for _ in range(7):
        ready(h)
        worker.once()
    assert query(h, "SELECT retries,state FROM control.outbox")[0] == {
        "retries": 0,
        "state": "Ready",
    }
    with Journal(directory) as journal:
        drive(h, worker, journal, Http(h, identity, credential), item["workload_id"], "Running")
    # Disable transport simulates loss of trustworthy observation without editing append-only rows.
    h.client.patch(
        "/api/v1/agents/" + identity["agent_id"],
        json={"disabled": True, "reason": "disconnect"},
        headers={
            "Authorization": "Bearer " + h.operator,
            "Idempotency-Key": "disable",
            "If-Match": '"1"',
        },
    )
    worker.cycle()
    assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Unknown"
    assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 1


def test_stale_snapshot_holds_quota_and_fresh_snapshot_recovers(h, tmp_path, submit, monkeypatch):
    from gpu_platform.adapters.postgres import agents

    directory, identity, credential, _ = register(h, tmp_path)
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    item = submit().json()
    with Journal(directory) as journal:
        http = Http(h, identity, credential)
        drive(h, worker, journal, http, item["workload_id"], "Running")
        # Move the freshness threshold, preserving immutable DB observation timestamps.
        with monkeypatch.context() as patch:
            patch.setattr(agents, "timedelta", lambda **kw: timedelta(seconds=-1))
            worker.cycle()
        view = h.service.workload(h.token, UUID(item["workload_id"]))
        assert view["health"] == "Unknown" and view["release_state"] == "ReleaseUnknown"
        assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 1
        cycle(journal, http)
        worker.cycle()
        view = h.service.workload(h.token, UUID(item["workload_id"]))
        assert view["health"] == "Healthy" and view["release_state"] == "Held"
        assert query(h, "SELECT state FROM control.reservations")[0]["state"] == "Bound"


def test_existing_attempt_keeps_original_runtime_after_registration(h, tmp_path, submit):
    old = submit().json()
    register(h, tmp_path)
    assert query(h, "SELECT agent_id FROM control.attempts")[0]["agent_id"] is None
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    worker.once()
    assert h.service.operation(h.token, UUID(old["operation_id"]))["state"] == "Succeeded"
    assert query(h, "SELECT count(*) AS n FROM fake_runtime.executions")[0]["n"] == 1


def test_agent_database_ownership_constraints_and_immutable_commands(h, tmp_path, submit):
    _, first, _, _ = register(h, tmp_path)
    _, second, _, _ = register(h, tmp_path, project=h.other_project)
    submit()
    Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime)).once()
    cmd = query(h, "SELECT id FROM control.agent_commands")[0]["id"]
    with pytest.raises(psycopg.errors.ForeignKeyViolation), psycopg.connect(h.dsn) as c:
        c.execute(
            "UPDATE control.attempts SET agent_id=%s WHERE agent_id=%s",
            (second["agent_id"], first["agent_id"]),
        )
    with pytest.raises(psycopg.errors.ForeignKeyViolation), psycopg.connect(h.dsn) as c:
        c.execute(
            "INSERT INTO control.agent_observations(agent_id,seq,command_id,body_hash,result) "
            "VALUES (%s,1,%s,'hash','{}'::jsonb)",
            (second["agent_id"], cmd),
        )
    with pytest.raises(psycopg.Error), psycopg.connect(h.dsn) as c:
        c.execute("UPDATE control.agent_commands SET body='{}'::jsonb")


def test_journal_restarts_keep_tombstone_sequence_and_deadline(tmp_path):
    directory = tmp_path / "agent"
    identity = initialize(directory)
    attempt = uuid4()
    now = 1800000000000
    auth = authorize(identity, attempt, now)
    with Journal(directory, clock=lambda: now) as journal:
        journal.apply(command(identity, attempt=attempt))
        journal.apply(auth)
        assert len(journal.pending()[-1]["result"]["allocations"]) == 2
    with Journal(directory, clock=lambda: now + 12000) as journal:
        journal.apply(auth)
        observation = journal.pending()[-1]
        assert observation["result"]["stop_reason"] == "TimedOut"
        assert all(
            milliseconds(a["ended_at"]) - milliseconds(a["started_at"]) == 12000
            for a in observation["result"]["allocations"]
        )
        stopped = journal.apply(command(identity, "Stop", 2, attempt))
        assert stopped["result"]["release_verified"]
        journal.apply(command(identity, attempt=attempt))
        assert journal.pending()[-1]["result"]["desired"] == "Cancel"
        journal.acknowledge(identity["source_id"], journal.pending()[-1]["seq"])
        assert journal.pending() == []
    with Journal(directory, clock=lambda: now + 13000) as journal:
        result = journal.apply(auth)
        assert result["seq"] > stopped["seq"] and result["result"]["desired"] == "Cancel"


def milliseconds(value):
    from gpu_platform_agent.journal import milliseconds as parse

    return parse(value)


def test_journal_cancel_before_create_conflict_owner_version_and_spool_full(tmp_path):
    directory = tmp_path / "agent"
    identity = initialize(directory)
    attempt = uuid4()
    now = 1800000000000
    with Journal(directory, clock=lambda: now) as journal:
        journal.apply(command(identity, "Stop", 2, attempt))
        journal.apply(authorize(identity, attempt, now))
        assert journal.pending()[-1]["result"]["allocations"] == []
        cmd = command(identity, attempt=uuid4())
        journal.apply(cmd)
        changed = json.loads(json.dumps(cmd))
        changed["body"]["payload"] = {"unexpected": "changed"}
        changed["body_hash"] = digest(changed["body"])
        with pytest.raises(ProtocolError, match="conflict"):
            journal.apply(changed)
        changed["body"]["schema_version"] = 2
        changed["body_hash"] = digest(changed["body"])
        with pytest.raises(ProtocolError, match="protocol"):
            journal.apply(changed)
        count = journal.c.execute("SELECT count(*) FROM commands").fetchone()[0]
        journal.max_spool_bytes = 1
        with pytest.raises(SpoolFull):
            journal.apply(command(identity, attempt=uuid4()))
        assert journal.c.execute("SELECT count(*) FROM commands").fetchone()[0] == count
        with pytest.raises(ProtocolError):
            journal.acknowledge(identity["source_id"], 100000)


def test_missing_journal_second_writer_and_unsafe_origins_are_rejected(tmp_path):
    directory = tmp_path / "agent"
    identity = initialize(directory)
    with Journal(directory), pytest.raises(BlockingIOError):
        Journal(directory)
    with pytest.raises(ProtocolError):
        initialize(directory)
    (directory / "journal.sqlite3").unlink()
    with pytest.raises(ProtocolError, match="missing"):
        Journal(directory)
    for origin in [
        "https://example.com",
        "http://127.0.0.1.evil.invalid",
        "http://user:pass@localhost",
        "http://localhost?x=1",
    ]:
        with pytest.raises(ProtocolError):
            Transport(origin, identity["agent_id"], "secret")
    assert (directory / "agent.token").stat().st_mode & 0o077 == 0


def test_v06_observation_replay_preserves_hash_without_new_optional_outcome(h, tmp_path, submit):
    directory, identity, credential, _ = register(h, tmp_path)
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    submit()
    worker.once()
    http = Http(h, identity, credential)
    with Journal(directory) as journal:
        body = journal.apply(http.request("/commands")["items"][0])
        body["result"].pop("outcome")  # Persisted v0.6 spool has no such field.
        assert http.request("/observations", body)["ack_seq"] == 1
        assert (
            "outcome" not in query(h, "SELECT result FROM control.agent_observations")[0]["result"]
        )
        assert http.request("/observations", body)["ack_seq"] == 1
