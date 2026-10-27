"""Lease approval metadata on disposable PostgreSQL; no issued Kubernetes credential."""

# ruff: noqa: F811
import hashlib
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, TENANT
from test_cpu_jobs import cpu  # noqa: F401
from test_inventory_control import headers, managed, show, unchanged  # noqa: F401

PATH = "/api/v1/cluster-access-leases"


def values(h, m):
    scope = show(h, m).json()
    return {
        k: scope[k] for k in ("project_id", "agent_id", "source_id", "cluster_uid", "namespace_uid")
    } | {
        "ttl_seconds": 600,
        "profile": "workload-observer",
        "reason": "inspect own workload",
    }


def create(h, m, body=None, key="lease", token=None):
    return h.client.post(
        PATH, json=body or values(h, m), headers=headers(h, key, token=token or h.token)
    )


def change(h, lease, action, key=None, revision=None, token=None, **extra):
    return h.client.post(
        PATH + f"/{lease['id']}:{action}",
        json={"reason": "reviewed request", **extra},
        headers=headers(
            h,
            key or action,
            revision or lease["revision"],
            token or (h.token if action in {"renew", "revoke"} else h.operator),
        ),
    )


def get(h, lease, token=None):
    return h.client.get(PATH + "/" + lease["id"], headers=headers(h, token=token or h.token))


def stable(view):
    return {k: v for k, v in view.items() if k != "evaluated_at"}


def test_complete_metadata_lifecycle_replay_and_no_credentials(h, managed):
    before = unchanged(h)
    response = create(h, managed)
    assert response.status_code == 201, response.text
    row = response.json()
    assert response.headers["etag"] == '"1"'
    assert response.headers["cache-control"] == "no-store"
    assert row["state"] == row["effective_state"] == "Requested"
    assert row["credentials_available"] is False and row["provisioning_state"] == "Unavailable"
    approved = change(h, row, "approve")
    assert approved.status_code == 200, approved.text
    approved = approved.json()
    assert approved["state"] == "Approved" and approved["approved_by"]
    renewed = change(h, approved, "renew", ttl_seconds=900).json()
    assert renewed["state"] == "Requested" and renewed["approved_by"] is None
    assert renewed["revision"] == 3 and renewed["revocation_generation"] == 1
    assert renewed["max_expires_at"] == row["max_expires_at"]
    assert change(h, renewed, "approve", key="approve2").status_code == 200
    latest = get(h, row).json()
    revoked = change(h, latest, "revoke").json()
    assert revoked["state"] == "Revoked" and revoked["revocation_generation"] == 2
    # Idempotent replies project current state rather than resurrect old approval.
    assert stable(create(h, managed).json()) == stable(revoked)
    assert stable(change(h, row, "approve").json()) == stable(revoked)
    assert stable(change(h, latest, "revoke").json()) == stable(revoked)
    for action in ("renew", "approve", "revoke"):
        assert (
            change(
                h,
                revoked,
                action,
                key="terminal-" + action,
                **({"ttl_seconds": 600} if action == "renew" else {}),
            ).status_code
            == 409
        )
    events = h.client.get(PATH + f"/{row['id']}/events", headers=h.headers).json()["items"]
    assert [e["kind"] for e in events] == ["Requested", "Approve", "Renew", "Approve", "Revoke"]
    assert len(query(h, "SELECT * FROM control.audit WHERE action LIKE 'access.%%'")) == 5
    assert unchanged(h) == before
    assert h.client.get("/api/v1/capabilities", headers=h.headers).json()["cluster_access"] is False
    for suffix in ("kubeconfig",):
        assert (
            h.client.post(PATH + f"/{row['id']}:{suffix}", json={}, headers=h.headers).status_code
            == 405
        )


@pytest.mark.parametrize(
    "field,bad,status",
    [
        pytest.param("source_id", str(uuid4()), 409, id="source-id"),
        pytest.param("namespace_uid", str(uuid4()), 409, id="namespace-uid"),
        ("cluster_uid", "other-cluster", 409),
        pytest.param("project_id", str(uuid4()), 404, id="project-id"),
        ("ttl_seconds", 0, 422),
        ("ttl_seconds", 3601, 422),
        ("ttl_seconds", True, 422),
        ("profile", "infra-admin", 422),
        ("profile", "project-operator", 422),
        ("reason", "   ", 422),
        ("principal_id", str(BOB), 422),
    ],
)
def test_request_rejects_wrong_pins_or_privilege_and_ttl_expansion(h, managed, field, bad, status):
    body = values(h, managed) | {field: bad}
    r = create(h, managed, body)
    assert r.status_code == status, r.text
    assert not query(h, "SELECT * FROM control.access_leases")
    assert not query(h, "SELECT * FROM control.access_lease_events")


def test_owners_admins_project_observer_and_cross_tenant_isolation(h, managed):
    body = values(h, managed) | {"profile": "project-observer"}
    row = create(h, managed, body).json()
    assert change(h, row, "approve", token=h.token).status_code == 403
    assert change(h, row, "approve").json()["profile"] == "project-observer"
    assert get(h, row, h.bob).status_code == 404
    assert change(h, row, "revoke", token=h.bob).status_code == 404
    assert create(h, managed, token=h.bob).status_code == 403
    # Same-project peers still cannot inspect another user's lease.
    query(
        h,
        "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'manager') RETURNING principal_id",
        (TENANT, h.project, BOB),
    )
    assert get(h, row, h.bob).status_code == 404
    assert (
        h.client.get(
            PATH, params={"project_id": h.project}, headers=headers(h, token=h.bob)
        ).json()["items"]
        == []
    )
    assert get(h, row, h.operator).status_code == 200
    tenant, principal = uuid4(), uuid4()
    with psycopg.connect(h.dsn) as c:
        c.execute("INSERT INTO control.tenants(id) VALUES (%s)", (tenant,))
        c.execute(
            "INSERT INTO control.principals(id,tenant_id,subject,token_hash,policy_admin) VALUES (%s,%s,'other-admin',%s,true)",
            (principal, tenant, hashlib.sha256(b"other-admin").hexdigest()),
        )
    assert get(h, row, "other-admin").status_code == 404
    assert change(h, row, "approve", token="other-admin").status_code == 404
    assert create(h, managed, token=managed.http.credential).status_code == 401


@pytest.mark.parametrize("target", ["membership", "principal", "agent", "approver"])
def test_authority_disable_restore_cannot_resurrect_approved_lease(h, managed, target):
    row = change(h, create(h, managed).json(), "approve").json()
    if target == "membership":
        path = f"/api/v1/projects/{h.project}/memberships/{ALICE}"
        changes = [{"active": False, "role": "researcher"}, {"active": True, "role": "researcher"}]
    elif target == "principal":
        path = f"/api/v1/principals/{ALICE}"
        changes = [
            {"disabled": True, "policy_admin": False},
            {"disabled": False, "policy_admin": False},
        ]
    else:
        path, changes = None, []
        # Fault injection exercises monotonic agent/approver identity changes.
        if target == "agent":
            query(h, "UPDATE control.agents SET disabled=false,revision=revision+2 RETURNING id")
        else:
            query(
                h,
                "UPDATE control.principals SET revision=revision+2 WHERE subject='local-operator' RETURNING id",
            )
    for n, body in enumerate(changes):
        r = h.client.request(
            "PUT" if target == "membership" else "PATCH",
            path,
            json={**body, "reason": "authority test"},
            headers=headers(h, f"authority{n}", n + 1),
        )
        assert r.status_code == 200, r.text
    current = get(h, row).json()
    assert current["effective_state"] == "Invalidated"
    assert current["state"] == "Approved"
    assert change(h, current, "renew", ttl_seconds=600).status_code == 409
    assert change(h, current, "approve", key="cannot-reapprove").status_code == 409
    assert change(h, current, "revoke").json()["state"] == "Revoked"


def test_removed_membership_allows_only_owner_metadata_and_cleanup(h, managed):
    row = create(h, managed).json()
    query(
        h,
        "UPDATE control.memberships SET active=false,revision=revision+1 WHERE principal_id=%s RETURNING principal_id",
        (ALICE,),
    )
    assert create(h, managed).status_code == 403  # even cached request needs current membership
    assert get(h, row).json()["effective_state"] == "Invalidated"
    assert change(h, row, "renew", ttl_seconds=600).status_code == 409
    assert change(h, row, "revoke").status_code == 200


def test_expiration_is_immediate_without_worker_and_never_renewable(h, managed):
    row = change(h, create(h, managed).json(), "approve").json()
    query(
        h,
        "UPDATE control.access_leases SET expires_at=clock_timestamp()-interval '1 second' RETURNING id",
    )
    view = get(h, row).json()
    assert view["effective_state"] == "Expired" and view["state"] == "Approved"
    assert view["eligibility_reason"] == "DeadlineReached"
    assert change(h, view, "renew", ttl_seconds=600).status_code == 409
    assert create(h, managed).json()["effective_state"] == "Expired"
    assert change(h, view, "revoke").json()["state"] == "Revoked"


def test_denial_and_key_conflict(h, managed):
    row = create(h, managed).json()
    assert create(h, managed, values(h, managed) | {"reason": "changed"}).status_code == 409
    denied = change(h, row, "deny").json()
    assert denied["state"] == "Denied"
    assert change(h, denied, "renew", ttl_seconds=600).status_code == 409
    assert change(h, denied, "approve").status_code == 409
    assert create(h, managed, key="new-lease").status_code == 201


@pytest.mark.parametrize("same_key", [False, True])
def test_concurrent_approval_has_one_history_event(h, managed, same_key):
    row = create(h, managed).json()
    with ThreadPoolExecutor(max_workers=5) as pool:
        replies = list(
            pool.map(
                lambda n: change(h, row, "approve", key="same" if same_key else str(n)), range(5)
            )
        )
    assert sum(r.status_code == 200 for r in replies) == (5 if same_key else 1)
    assert all(r.status_code in {200, 412} for r in replies), [r.text for r in replies]
    assert len(query(h, "SELECT * FROM control.access_lease_events")) == 2


def test_audit_failure_rolls_back_request_and_decision(h, managed, monkeypatch):
    from gpu_platform.adapters.postgres.repositories import Operations

    original = Operations.audit

    def fail(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        create(h, managed)
    assert not query(h, "SELECT * FROM control.access_leases")
    assert not query(h, "SELECT * FROM control.admin_commands WHERE action LIKE 'access.%%'")
    monkeypatch.setattr(Operations, "audit", original)
    row = create(h, managed).json()
    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        change(h, row, "approve")
    assert get(h, row).json()["revision"] == 1
    assert len(query(h, "SELECT * FROM control.access_lease_events")) == 1
    monkeypatch.setattr(Operations, "audit", original)
    assert change(h, row, "approve").status_code == 200


def test_bounded_pages_and_immutable_events(h, managed):
    rows = [create(h, managed, key=str(n)).json() for n in range(3)]
    page = h.client.get(
        PATH, params={"project_id": h.project, "limit": 2}, headers=h.headers
    ).json()
    rest = h.client.get(
        PATH,
        params={"project_id": h.project, "after_position": page["next_after_position"]},
        headers=h.headers,
    ).json()
    assert [r["id"] for r in page["items"] + rest["items"]] == [r["id"] for r in rows]
    assert rest["next_after_position"] is None
    change(h, rows[0], "approve")
    path = PATH + f"/{rows[0]['id']}/events"
    first = h.client.get(path, params={"limit": 1}, headers=h.headers).json()
    last = h.client.get(
        path, params={"after_revision": first["next_after_revision"]}, headers=h.headers
    ).json()
    assert [r["revision"] for r in first["items"] + last["items"]] == [1, 2]
    for sql in [
        "DELETE FROM control.access_lease_events",
        "UPDATE control.access_lease_events SET kind='rewrite'",
    ]:
        with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
            c.execute(sql)
    for params in [{"limit": 201}, {"after_position": -1}]:
        assert (
            h.client.get(
                PATH, params={"project_id": h.project, **params}, headers=h.headers
            ).status_code
            == 422
        )


@pytest.mark.parametrize(
    "revision,status", [(None, 428), ("1", 400), ('"9999999999999999999"', 400), ('"2"', 412)]
)
def test_revision_is_required_and_bounded(h, managed, revision, status):
    row = create(h, managed).json()
    hdr = headers(h)
    if revision is not None:
        hdr["If-Match"] = revision
    assert (
        h.client.post(
            PATH + f"/{row['id']}:approve", json={"reason": "review"}, headers=hdr
        ).status_code
        == status
    )


def test_revoked_admin_cannot_replay_approval(h, managed):
    row = create(h, managed).json()
    assert change(h, row, "approve").status_code == 200
    query(
        h,
        "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE subject='local-operator' RETURNING id",
    )
    assert change(h, row, "approve").status_code == 403


def test_concurrent_request_replay_does_not_extend_deadline(h, managed):
    with ThreadPoolExecutor(max_workers=5) as pool:
        replies = list(pool.map(lambda _: create(h, managed), range(5)))
    assert all(r.status_code == 201 for r in replies)
    assert len({r.json()["id"] for r in replies}) == 1
    assert len({r.json()["expires_at"] for r in replies}) == 1
    assert len(query(h, "SELECT * FROM control.access_lease_events")) == 1


def test_agent_disabled_new_request_and_total_lifetime_clamp(h, managed):
    row = create(h, managed).json()
    query(
        h,
        "UPDATE control.access_leases SET expires_at=clock_timestamp()+interval '90 seconds',max_expires_at=clock_timestamp()+interval '100 seconds' RETURNING id",
    )
    renewed = change(h, row, "renew", ttl_seconds=3600).json()
    assert renewed["expires_at"] == renewed["max_expires_at"]
    query(h, "UPDATE control.agents SET disabled=true,revision=revision+1 RETURNING id")
    assert create(h, managed, key="disabled").status_code == 409
    assert get(h, row).json()["effective_state"] == "Invalidated"


def test_actual_http_cli_restart_renew_revoke_and_client(h, managed, tmp_path):
    import json
    import socket
    import subprocess
    import sys
    import time

    import httpx
    from gpu_platform_client.client import Client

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
                "cursor_secret": "access-lease-test-at-least-32-characters",
            }
        )
    )
    alice, operator = tmp_path / "alice.token", tmp_path / "operator.token"
    for path, token in [(alice, h.token), (operator, h.operator)]:
        path.write_text(token)
        path.chmod(0o600)
    request = tmp_path / "request.json"
    request.write_text(json.dumps(values(h, managed)))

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
            raise AssertionError("API did not start")
        except BaseException:
            server.terminate()
            server.wait(10)
            raise

    def cli(*args, admin=False):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(operator if admin else alice),
                "cluster",
                "access",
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
        row = cli("request", str(request), "--key", "http-request")
        approve = (
            "approve",
            row["id"],
            "--revision",
            "1",
            "--reason",
            "reviewed",
            "--key",
            "http-approve",
        )
        assert cli(*approve, admin=True)["state"] == "Approved"
        server.terminate()
        server.wait(10)
        server = start()
        assert cli(*approve, admin=True)["revision"] == 2
        assert cli("request", str(request), "--key", "http-request")["state"] == "Approved"
        assert cli("list", h.project)["items"][0]["id"] == row["id"]
        assert (
            cli(
                "renew",
                row["id"],
                "--revision",
                "2",
                "--reason",
                "renew",
                "--ttl-seconds",
                "600",
                "--key",
                "http-renew",
            )["state"]
            == "Requested"
        )
        assert (
            cli(
                "revoke",
                row["id"],
                "--revision",
                "3",
                "--reason",
                "finished",
                "--key",
                "http-revoke",
            )["state"]
            == "Revoked"
        )
        assert cli("show", row["id"])["revision"] == 4
        assert len(cli("events", row["id"])["items"]) == 4
        with Client(url, h.token) as client:
            assert client.access_lease(row["id"])["effective_state"] == "Revoked"
            assert (
                client.access_lease_events(row["id"], after_revision=2)["items"][0]["revision"] == 3
            )
            assert client.access_leases(h.project, limit=1)["items"][0]["id"] == row["id"]
            with pytest.raises(ValueError):
                client.change_access_lease(row["id"], "credential", {}, 4, "forbidden")
    finally:
        server.terminate()
        server.wait(10)


def test_deadline_crossed_during_mutation_cannot_extend_lease(h, managed, monkeypatch):
    from gpu_platform.adapters.postgres.access_leases import AccessLeases

    row = create(h, managed).json()
    original = AccessLeases.change

    def deadline(self, row, actor, action, values):
        # Inject a deadline boundary after the service's eligibility read.
        self.c.execute(
            "UPDATE control.access_leases SET expires_at=clock_timestamp()-interval '1 second' WHERE id=%s",
            (row["id"],),
        )
        return original(self, row, actor, action, values)

    monkeypatch.setattr(AccessLeases, "change", deadline)
    r = change(h, row, "renew", ttl_seconds=3600)
    assert r.status_code == 409, r.text
    assert get(h, row).json()["revision"] == 1
    assert len(query(h, "SELECT * FROM control.access_lease_events")) == 1
