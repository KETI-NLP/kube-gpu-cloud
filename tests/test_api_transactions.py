from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import assert_all_migrations_applied, query
from gpu_platform.adapters.postgres.bootstrap import ALICE, TENANT
from gpu_platform.adapters.postgres.database import migrate


def test_concurrent_submit_idempotency_and_conflict(h, submit):
    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(lambda _: submit(), range(20)))
    assert {r.status_code for r in results} == {202}
    assert len({r.json()["workload_id"] for r in results}) == 1
    for table in ["workloads", "attempts", "operations", "outbox", "audit", "idempotency"]:
        assert query(h, f"SELECT count(*) AS n FROM control.{table}")[0]["n"] == 1
    assert submit(body={"project_id": h.project, "parameters": {"epochs": 2}}).status_code == 409
    usage = h.client.get(
        "/api/v1/usage", params={"project_id": h.project}, headers=h.headers
    ).json()
    assert usage["settled_gpu_ms"] == "0" and usage["evidence"] == "not_allocated"


def test_object_authorization_and_revoked_cache(h, submit):
    item = submit().json()
    bob = {"Authorization": "Bearer " + h.bob}
    for path in [
        f"/api/v1/workloads/{item['workload_id']}",
        f"/api/v1/operations/{item['operation_id']}",
        f"/api/v1/usage?project_id={h.project}",
        f"/api/v1/workloads?project_id={h.project}",
    ]:
        assert h.client.get(path, headers=bob).status_code == 404
    with psycopg.connect(h.dsn) as c:
        c.execute("SELECT id FROM control.tenants WHERE id=%s FOR SHARE", (TENANT,))
        c.execute("SELECT id FROM control.principals WHERE id=%s FOR UPDATE", (ALICE,))
        c.execute(
            "UPDATE control.principals SET disabled=true,revision=revision+1 WHERE id=%s", (ALICE,)
        )
    assert submit().status_code == 401


def test_cancel_etag_retry_and_final_evidence(h, submit):
    item = submit().json()
    w = item["workload_id"]
    h.worker.once()
    op = h.client.get("/api/v1/operations/" + item["operation_id"], headers=h.headers).json()
    assert op["state"] == "Succeeded"
    assert h.client.get("/api/v1/workloads/" + w, headers=h.headers).json()["phase"] == "Preparing"
    path = f"/api/v1/workloads/{w}:cancel"
    headers = {**h.headers, "Idempotency-Key": "cancel-1"}
    assert h.client.post(path, json={"reason": "test"}, headers=headers).status_code == 428
    assert (
        h.client.post(
            path, json={"reason": "test"}, headers={**headers, "If-Match": '"9"'}
        ).status_code
        == 412
    )
    headers["If-Match"] = '"1"'
    accepted = h.client.post(path, json={"reason": "test"}, headers=headers)
    assert accepted.status_code == 202
    assert h.client.post(path, json={"reason": "test"}, headers=headers).json() == accepted.json()
    assert (
        h.client.post(
            path, json={"reason": "test"}, headers={**headers, "Idempotency-Key": "other"}
        ).status_code
        == 412
    )
    assert (
        h.client.get(
            "/api/v1/operations/" + accepted.json()["operation_id"], headers=h.headers
        ).json()["state"]
        == "Accepted"
    )
    h.worker.once()
    view = h.client.get("/api/v1/workloads/" + w, headers=h.headers).json()
    assert (view["outcome"], view["release_state"]) == ("Cancelled", "ReleaseVerified")
    assert (
        h.client.get(
            "/api/v1/operations/" + accepted.json()["operation_id"], headers=h.headers
        ).json()["state"]
        == "Succeeded"
    )


def test_validation_size_and_production_rejection(h):
    from gpu_platform.transport.api import create_app

    with pytest.raises(RuntimeError):
        create_app(h.service, h.db.run, "x" * 40, "production")
    assert h.client.get("/api/v1/me").status_code == 401
    assert (
        h.client.post(
            "/api/v1/workloads", json={"project_id": h.project}, headers=h.headers
        ).status_code
        == 400
    )
    head = {**h.headers, "Idempotency-Key": "a"}
    assert (
        h.client.post(
            "/api/v1/workloads", json={"project_id": h.project, "raw_pod": {}}, headers=head
        ).status_code
        == 422
    )
    assert (
        h.client.post(
            "/api/v1/workloads",
            json={"project_id": h.project, "reporting": {"required": True}},
            headers=head,
        ).status_code
        == 422
    )
    assert h.client.post("/api/v1/workloads", content=b"x" * 65537, headers=head).status_code == 413
    caps = h.client.get("/api/v1/capabilities", headers=h.headers).json()
    assert caps["fake_prepare_cancel"] and not caps["gpu_execution"] and caps["quota_admission"]


def test_cursor_bound_to_principal_project_and_tamper(h, submit):
    for i in range(3):
        assert submit(str(i)).status_code == 202
    path = f"/api/v1/workloads?project_id={h.project}&limit=2"
    first = h.client.get(path, headers=h.headers).json()
    assert len(first["items"]) == 2 and first["next_cursor"]
    cursor = first["next_cursor"]
    second = h.client.get(
        path, params={"project_id": h.project, "limit": 2, "cursor": cursor}, headers=h.headers
    ).json()
    assert len(second["items"]) == 1 and second["next_cursor"] is None
    assert {i["id"] for i in first["items"]}.isdisjoint({i["id"] for i in second["items"]})
    assert (
        h.client.get(
            "/api/v1/workloads",
            params={"project_id": h.project, "cursor": cursor[:-8] + "tampered"},
            headers=h.headers,
        ).status_code
        == 400
    )
    assert (
        h.client.get(
            "/api/v1/workloads",
            params={"project_id": h.other_project, "cursor": cursor},
            headers=h.headers,
        ).status_code
        == 400
    )


def test_migration_checksum_rollback_and_tenant_fk(h):
    migrate(h.dsn)
    with psycopg.connect(h.dsn) as c:
        assert_all_migrations_applied(c)
    with pytest.raises(RuntimeError):
        with h.db.uow() as u:
            a = u.identity.authenticate(__import__("hashlib").sha256(h.token.encode()).hexdigest())
            u.workloads.create(a, {"project_id": h.project})
            raise RuntimeError("crash before outbox")
    assert query(h, "SELECT count(*) AS n FROM control.workloads")[0]["n"] == 0
    with psycopg.connect(h.dsn) as c:
        c.execute("UPDATE public.schema_migrations SET checksum='tampered'")
    with pytest.raises(RuntimeError, match="checksum"):
        migrate(h.dsn)
    with pytest.raises(psycopg.errors.ForeignKeyViolation), psycopg.connect(h.dsn) as c:
        c.execute(
            "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,%s)",
            (uuid4(), UUID(h.project), ALICE, "researcher"),
        )


def test_shared_guard_allows_independent_project_but_blocks_revoke(h):
    with psycopg.connect(h.dsn) as c:
        c.execute("SELECT id FROM control.tenants WHERE id=%s FOR SHARE", (TENANT,))
        c.execute("SELECT id FROM control.principals WHERE id=%s FOR SHARE", (ALICE,))
        # Another principal/project can finish while tenant policy read guard remains held.
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(
                h.service.submit, h.bob, {"project_id": h.other_project}, "independent"
            )
            assert future.result(timeout=3)["workload_id"]
        with pytest.raises(psycopg.errors.LockNotAvailable), psycopg.connect(h.dsn) as writer:
            writer.execute("SET LOCAL lock_timeout='100ms'")
            writer.execute("SELECT id FROM control.principals WHERE id=%s FOR UPDATE", (ALICE,))


def test_validate_is_read_only_and_integer_input_is_strict(h):
    response = h.client.post(
        "/api/v1/workloads:validate", json={"project_id": h.project}, headers=h.headers
    )
    assert response.status_code == 200 and response.json()["valid"]
    assert query(h, "SELECT count(*) AS n FROM control.workloads")[0]["n"] == 0
    invalid = h.client.post(
        "/api/v1/workloads",
        json={"project_id": h.project, "resources": {"nodes": True}},
        headers={**h.headers, "Idempotency-Key": "strict"},
    )
    assert invalid.status_code == 422
