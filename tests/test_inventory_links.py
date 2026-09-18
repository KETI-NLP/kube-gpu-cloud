"""Context links preserve scope and attempt release boundaries; Kubernetes is a fixture."""

# ruff: noqa: F811
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.application.investigations import quarantine
from gpu_platform.application.worker import Worker
from gpu_platform_agent.main import run_cycle
from test_agent_transport import ready
from test_cpu_jobs import cpu, cpu_spec  # noqa: F401
from test_inventory_control import headers, managed, review, show, unchanged  # noqa: F401


@pytest.fixture
def bound(h, managed, submit):
    m = managed
    item = submit(body=cpu_spec(h)).json()
    worker = Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime))
    for _ in range(3):
        ready(h)
        worker.cycle()
        run_cycle(m.journal, m.http)
    view = h.client.get("/api/v1/workloads/" + item["workload_id"], headers=h.headers).json()
    return SimpleNamespace(
        m=m,
        workload=item["workload_id"],
        attempt=view["attempt_id"],
        worker=worker,
        path="/api/v1/inventory-scopes/" + m.identity["agent_id"] + "/attempt-links",
    )


def request_values(h, b):
    scope = show(h, b.m).json()
    return {
        "attempt_id": b.attempt,
        "source_id": b.m.identity["source_id"],
        "namespace_uid": b.m.cfg["namespace_uid"],
        "scan_digest": scope["scan_digest"],
        "reason": "operator records assigned attempt context; no ownership claim",
    }, scope["revision"]


def create(h, b, values=None, revision=None, key="link", token=None):
    original, rev = request_values(h, b)
    return h.client.post(
        b.path,
        json=values or original,
        headers=headers(h, key, rev if revision is None else revision, token),
    )


def open_case(h, b):
    with h.db.uow() as u:
        actor = u.identity.authenticate(hashlib.sha256(h.token.encode()).hexdigest())
        workload = u.workloads.get(actor, UUID(b.workload))
    quarantine(h.db.uow, workload, "InvalidRuntimeObservation")
    return query(h, "SELECT * FROM control.investigations")[0]


def test_link_snapshot_replay_events_diagnostics_and_current_case(h, bound):
    b = bound
    before = unchanged(h)
    values, revision = request_values(h, b)
    response = create(h, b, values, revision)
    assert response.status_code == 200, response.text
    link = response.json()
    assert link["investigation_id"] is None
    assert link["context"]["relation"] == "OperatorContextOnly"
    assert link["context"]["scope"]["revision"] == revision
    assert unchanged(h) == before
    assert create(h, b, values, revision).json() == link
    scope = show(h, b.m).json()
    assert scope["revision"] == revision + 1 and scope["state"] == "Quarantined"
    event = query(h, "SELECT body FROM control.inventory_events WHERE kind='AttemptLinked'")[0][
        "body"
    ]
    assert event["link_id"] == link["id"]
    assert len(query(h, "SELECT * FROM control.inventory_attempt_links")) == 1
    assert len(query(h, "SELECT * FROM control.audit WHERE action LIKE 'inventory.link:%%'")) == 1
    case = open_case(h, b)
    page = h.client.get(b.path, headers=h.headers).json()
    assert page["items"][0]["current_investigation_id"] == str(case["id"])
    assert page["items"][0]["current_investigation_state"] == "Open"
    assert "context" not in page["items"][0]
    detail = h.client.get(b.path + "/" + link["id"], headers=h.headers)
    assert detail.json() == link  # later incident cannot rewrite the captured snapshot
    other = h.client.get(
        f"/api/v1/workloads/{b.workload}/inventory-links", headers=h.headers
    ).json()
    assert other == page
    diag = h.client.get(f"/api/v1/workloads/{b.workload}/diagnostics", headers=h.headers).json()
    assert diag["inventory_links"] == page


def test_link_existing_investigation_and_clear_never_recovers_attempt(h, bound):
    b = bound
    case = open_case(h, b)
    before = unchanged(h)
    result = create(h, b)
    assert result.status_code == 200, result.text
    assert result.json()["investigation_id"] == str(case["id"])
    assert result.json()["investigation_revision"] == case["revision"]
    assert review(h, b.m).status_code == 200
    b.m.manager.sync(b.m.http)
    assert show(h, b.m).json()["state"] == "Clear"
    assert unchanged(h) == before
    page = h.client.get(b.path, headers=h.headers).json()["items"][0]
    assert page["current_scope_state"] == "Clear"
    assert page["current_investigation_state"] == "Open"
    assert page["current_release_state"] == "ReleaseUnknown"


@pytest.mark.parametrize(
    "fault",
    [
        "revision",
        "digest",
        "source",
        "namespace",
        "unknown-attempt",
        "missing-command",
        "disabled-agent",
    ],
)
def test_reject_unverified_associations_without_partial_history(h, bound, fault):
    b = bound
    values, revision = request_values(h, b)
    expected = 409
    if fault == "revision":
        revision += 1
    elif fault == "digest":
        values["scan_digest"] = "f" * 64
    elif fault == "source":
        values["source_id"] = str(uuid4())
    elif fault == "namespace":
        values["namespace_uid"] = str(uuid4())
    elif fault == "unknown-attempt":
        values["attempt_id"] = str(uuid4())
        expected = 404
    elif fault == "missing-command":
        # Current source is deliberately mismatched against immutable command history.
        with psycopg.connect(h.dsn) as c:
            c.execute("UPDATE control.agents SET source_id=%s", (uuid4(),))
        values["source_id"] = show(h, b.m).json()["source_id"]
    elif fault == "disabled-agent":
        with psycopg.connect(h.dsn) as c:
            c.execute("UPDATE control.agents SET disabled=true")
    before = unchanged(h)
    scope = show(h, b.m).json()
    r = create(h, b, values, revision)
    assert r.status_code == expected, r.text
    assert not query(h, "SELECT * FROM control.inventory_attempt_links")
    assert show(h, b.m).json() == scope and unchanged(h) == before


@pytest.mark.parametrize("actor", ["member", "agent", "revoked-admin"])
def test_link_writer_auth_and_replay_recheck(h, bound, actor):
    b = bound
    values, revision = request_values(h, b)
    assert create(h, b, values, revision).status_code == 200
    token, expected = h.token, 403
    if actor == "agent":
        token, expected = b.m.http.credential, 401
    if actor == "revoked-admin":
        token = h.operator
        with psycopg.connect(h.dsn) as c:
            c.execute(
                "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE subject='local-operator'"
            )
    assert create(h, b, values, revision, token=token).status_code == expected
    assert len(query(h, "SELECT * FROM control.inventory_attempt_links")) == 1


def test_cross_project_and_revoked_reader_cannot_follow_links(h, bound):
    b = bound
    link = create(h, b).json()
    paths = [
        b.path,
        b.path + "/" + link["id"],
        f"/api/v1/workloads/{b.workload}/inventory-links",
        f"/api/v1/workloads/{b.workload}/diagnostics",
    ]
    for path in paths:
        assert h.client.get(path, headers=headers(h, token=h.bob)).status_code == 404
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "UPDATE control.memberships SET active=false WHERE principal_id=(SELECT id FROM control.principals WHERE subject='alice')"
        )
    for path in paths:
        assert h.client.get(path, headers=h.headers).status_code == 404


def test_wrong_project_attempt_and_missing_scope_are_not_associated(h, bound, submit):
    b = bound
    # A real fake-runtime attempt on another project must not be inferred from its name.
    response = h.client.post(
        "/api/v1/workloads",
        json={"project_id": h.other_project},
        headers={"Authorization": "Bearer " + h.bob, "Idempotency-Key": "bob"},
    )
    other = h.client.get(
        "/api/v1/workloads/" + response.json()["workload_id"], headers=headers(h, token=h.bob)
    ).json()
    values, revision = request_values(h, b)
    values["attempt_id"] = other["attempt_id"]
    assert create(h, b, values, revision).status_code == 404
    assert (
        h.client.get(
            "/api/v1/inventory-scopes/" + str(uuid4()) + "/attempt-links", headers=h.headers
        ).status_code
        == 404
    )


def test_audit_failure_rolls_back_link_event_and_idempotency(h, bound, monkeypatch):
    from gpu_platform.adapters.postgres.repositories import Operations

    b = bound
    scope = show(h, b.m).json()
    original = Operations.audit

    def fail(*args, **kwargs):
        raise RuntimeError("injected audit failure")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="injected audit failure"):
        create(h, b)
    assert not query(h, "SELECT * FROM control.inventory_attempt_links")
    assert show(h, b.m).json() == scope
    monkeypatch.setattr(Operations, "audit", original)
    assert create(h, b).status_code == 200


@pytest.mark.parametrize("same_key", [False, True])
def test_concurrent_link_cas_and_same_request_retry(h, bound, same_key):
    values, revision = request_values(h, bound)
    with ThreadPoolExecutor(max_workers=5) as pool:
        replies = list(
            pool.map(
                lambda n: create(h, bound, values, revision, key="same" if same_key else str(n)),
                range(5),
            )
        )
    assert sum(r.status_code == 200 for r in replies) == (5 if same_key else 1)
    assert all(r.status_code in {200, 409} for r in replies)
    assert len(query(h, "SELECT * FROM control.inventory_attempt_links")) == 1
    assert len(query(h, "SELECT * FROM control.inventory_events WHERE kind='AttemptLinked'")) == 1


def test_link_during_pending_review_preserves_command_and_receipt(h, bound):
    b = bound
    pending = review(h, b.m).json()
    before = unchanged(h)
    assert create(h, b).status_code == 200
    scope = show(h, b.m).json()
    assert scope["request_id"] == pending["request_id"] and scope["state"] == "ClearRequested"
    b.m.manager.sync(b.m.http)
    b.m.journal.check_create()
    assert unchanged(h) == before


def test_bounded_monotonic_pages_and_immutable_rows(h, bound):
    b = bound
    before = unchanged(h)
    ids = []
    for n in range(12):
        b.m.manager.sync(b.m.http)  # new scan sequence, distinct immutable context
        r = create(h, b, key=str(n))
        assert r.status_code == 200, r.text
        ids.append(r.json()["id"])
    first = h.client.get(b.path + "?limit=5", headers=h.headers).json()
    second = h.client.get(
        b.path + f"?after_position={first['next_after_position']}&limit=200", headers=h.headers
    ).json()
    assert [r["id"] for r in first["items"] + second["items"]] == ids
    assert second["next_after_position"] is None
    diag = h.client.get(f"/api/v1/workloads/{b.workload}/diagnostics", headers=h.headers).json()[
        "inventory_links"
    ]
    assert len(diag["items"]) == 10 and diag["next_after_position"] is not None
    assert unchanged(h) == before
    for statement in [
        "DELETE FROM control.inventory_attempt_links",
        "UPDATE control.inventory_attempt_links SET reason='rewrite'",
    ]:
        with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
            c.execute(statement)
    assert h.client.get(b.path + "?limit=201", headers=h.headers).status_code == 422
    assert h.client.get(b.path + "?after_position=-1", headers=h.headers).status_code == 422


def test_duplicate_scan_link_and_key_conflict(h, bound):
    b = bound
    values, rev = request_values(h, b)
    assert create(h, b, values, rev).status_code == 200
    r = create(h, b, key="second")
    assert r.status_code == 409 and r.json()["error"]["code"] == "InventoryLinkExists"
    values["reason"] = "different request"
    assert create(h, b, values, rev).status_code == 409


@pytest.mark.parametrize(
    "match,expected", [(None, 428), ("0", 400), ('"9999999999999999999"', 400)]
)
def test_required_bounded_revision(h, bound, match, expected):
    body, _ = request_values(h, bound)
    hdr = headers(h)
    if match is not None:
        hdr["If-Match"] = match
    assert h.client.post(bound.path, json=body, headers=hdr).status_code == expected


def test_incomplete_scan_can_be_recorded_but_cannot_clear(h, bound):
    b = bound
    b.m.journal._save_scope({**b.m.journal.scope_status(), "scan_complete": False})
    b.m.manager.publish(b.m.http)
    r = create(h, b)
    assert r.status_code == 200
    assert not r.json()["context"]["scope"]["scan"]["scan_complete"]
    assert review(h, b.m).status_code == 409


def test_real_http_cli_bidirectional_links_and_replay_after_restart(h, bound, tmp_path):
    import socket
    import subprocess
    import sys
    import time

    import httpx
    from gpu_platform_client.client import Client

    b = bound
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "scope-link-test-at-least-32-character-secret",
            }
        )
    )
    token = tmp_path / "operator.token"
    token.write_text(h.operator)
    token.chmod(0o600)

    def start():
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
        try:
            for _ in range(150):
                try:
                    if httpx.get(url + "/health/live", timeout=0.2).status_code == 200:
                        return server
                except httpx.HTTPError:
                    pass
                assert server.poll() is None
                time.sleep(0.05)
            raise AssertionError("server not ready")
        except BaseException:
            server.terminate()
            server.wait(10)
            raise

    def cli(*args):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)

    server = start()
    try:
        body, revision = request_values(h, b)
        args = (
            "agent",
            "inventory-link",
            b.m.identity["agent_id"],
            b.attempt,
            "--source-id",
            body["source_id"],
            "--namespace-uid",
            body["namespace_uid"],
            "--scan-digest",
            body["scan_digest"],
            "--revision",
            str(revision),
            "--reason",
            body["reason"],
            "--key",
            "cli-link",
        )
        link = cli(*args)
        server.terminate()
        server.wait(10)
        server = start()
        assert cli(*args) == link
        assert cli("agent", "inventory-link-show", b.m.identity["agent_id"], link["id"]) == link
        scope = cli("agent", "inventory-links", b.m.identity["agent_id"], "--limit", "1")
        assert cli("workload", "inventory-links", b.workload) == scope
        assert cli("workload", "diagnostics", b.workload)["inventory_links"] == scope
        with Client(url, h.token) as client:
            assert client.inventory_attempt_link(b.m.identity["agent_id"], link["id"]) == link
            assert client.workload_inventory_links(b.workload) == scope
    finally:
        server.terminate()
        server.wait(10)
