import hashlib
import threading
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, TENANT
from gpu_platform.adapters.postgres.identity import Identity
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.domain.models import Actor, Problem

OPERATOR = UUID("11111111-1111-4111-8111-111111111115")


def headers(h, key="change", revision=1, token=None):
    return {
        "Authorization": "Bearer " + (token or h.operator),
        "Idempotency-Key": key,
        "If-Match": f'"{revision}"',
    }


def principal(h, *, target=ALICE, revision=1, key="change", disabled=True, admin=False, token=None):
    return h.client.patch(
        f"/api/v1/principals/{target}",
        json={"disabled": disabled, "policy_admin": admin, "reason": "test policy change"},
        headers=headers(h, key, revision, token),
    )


def membership(
    h,
    *,
    project=None,
    target=ALICE,
    revision=1,
    key="membership",
    active=False,
    role="researcher",
    token=None,
):
    return h.client.put(
        f"/api/v1/projects/{project or h.project}/memberships/{target}",
        json={"active": active, "role": role, "reason": "test membership change"},
        headers=headers(h, key, revision, token),
    )


def work(h, submit, key="work", running=False):
    result = submit(key)
    assert result.status_code == 202, result.text
    assert h.worker.once()
    with h.db.uow() as u:
        w = u.workloads.get(Actor(TENANT, ALICE, "alice"), UUID(result.json()["workload_id"]))
    if running:
        assert Scheduler(h.db.uow, h.runtime).admit(w)
        assert h.worker.once()
    return w


def test_admin_revision_replay_conflict_validation_and_self_protection(h):
    path = f"/api/v1/principals/{ALICE}"
    assert principal(h, token=h.token).status_code == 403
    result = principal(h)
    assert result.status_code == 200 and result.json()["revision"] == 2
    assert principal(h).json() == result.json()
    assert principal(h, disabled=False).status_code == 409
    assert principal(h, key="other").status_code == 412
    assert h.client.get("/api/v1/me", headers=h.headers).status_code == 401
    assert principal(h, revision=2, key="restore", disabled=False).status_code == 200
    assert h.client.get("/api/v1/me", headers=h.headers).status_code == 200
    assert principal(h, target=OPERATOR).status_code == 409
    assert (
        h.client.patch(
            path,
            json={"disabled": False, "policy_admin": False, "reason": "why"},
            headers={"Authorization": "Bearer " + h.operator, "Idempotency-Key": "x"},
        ).status_code
        == 428
    )
    assert (
        h.client.patch(
            path, json={"disabled": 1, "policy_admin": False, "reason": "why"}, headers=headers(h)
        ).status_code
        == 422
    )
    events = query(h, "SELECT project_id,detail FROM control.audit WHERE action='principal.update'")
    assert len(events) == 2 and all(e["project_id"] is None for e in events)
    assert all(e["detail"]["reason"] == "test policy change" for e in events)


def test_current_admin_permission_is_checked_before_cached_mutation(h):
    assert principal(h, disabled=False, admin=True).status_code == 200
    assert (
        principal(h, target=BOB, token=h.token, key="by-alice", disabled=False).status_code == 200
    )
    assert principal(h, disabled=False, revision=2, key="demote").status_code == 200
    assert (
        principal(h, target=BOB, token=h.token, key="by-alice", disabled=False).status_code == 403
    )


def test_admin_pages_and_foreign_tenant_are_isolated(h):
    tenant, target, project = uuid4(), uuid4(), uuid4()
    with psycopg.connect(h.dsn) as c:
        c.execute("INSERT INTO control.tenants(id) VALUES (%s)", (tenant,))
        c.execute(
            "INSERT INTO control.principals(id,tenant_id,subject,token_hash,policy_admin) VALUES (%s,%s,'foreign',%s,true)",
            (target, tenant, hashlib.sha256(b"foreign-credential").hexdigest()),
        )
        c.execute("INSERT INTO control.teams(id,tenant_id) VALUES (%s,%s)", (project, tenant))
        c.execute(
            "INSERT INTO control.projects(id,tenant_id,name,billing_team_id) VALUES (%s,%s,'foreign',%s)",
            (project, tenant, project),
        )
    auth = headers(h)
    assert principal(h, target=target).status_code == 404
    assert membership(h, target=target, revision=0).status_code == 404
    assert membership(h, project=str(project), revision=0).status_code == 404
    for path in [
        f"/api/v1/principals/{target}",
        f"/api/v1/projects/{project}/memberships",
        f"/api/v1/audit?project_id={project}",
    ]:
        assert h.client.get(path, headers=auth).status_code == 404
    first = h.client.get("/api/v1/principals", params={"limit": 2}, headers=auth).json()
    second = h.client.get(
        "/api/v1/principals", params={"limit": 2, "after_id": first["next_after_id"]}, headers=auth
    ).json()
    ids = {r["id"] for r in first["items"] + second["items"]}
    assert ids == {str(ALICE), str(BOB), str(OPERATOR)}
    assert not second["next_after_id"]
    assert "token_hash" not in str(first) + str(second)
    assert (
        h.client.get("/api/v1/principals", params={"limit": 201}, headers=auth).status_code == 422
    )
    foreign = {"Authorization": "Bearer foreign-credential"}
    assert h.client.get(f"/api/v1/principals/{ALICE}", headers=foreign).status_code == 404
    assert h.client.get("/api/v1/audit", headers=foreign).json()["items"] == []


def test_membership_creation_role_and_audit_read_permissions(h):
    assert (
        membership(h, project=h.other_project, revision=0, active=True, role="manager").status_code
        == 200
    )
    assert h.client.get("/api/v1/projects", headers=h.headers).json()["items"]
    assert (
        h.client.get(
            "/api/v1/audit", params={"project_id": h.other_project}, headers=h.headers
        ).status_code
        == 200
    )
    assert h.client.get("/api/v1/audit", headers=h.headers).status_code == 403
    assert (
        h.client.get(
            "/api/v1/audit", params={"project_id": h.project}, headers=h.headers
        ).status_code
        == 403
    )
    assert (
        membership(h, project=h.other_project, revision=1, key="demote", active=True).status_code
        == 200
    )
    assert (
        h.client.get(
            "/api/v1/audit", params={"project_id": h.other_project}, headers=h.headers
        ).status_code
        == 403
    )
    assert membership(h, token=h.token).status_code == 403
    assert (
        membership(h, project=h.other_project, revision=0, key="stale", active=True).status_code
        == 412
    )


@pytest.mark.parametrize("scope", ["principal", "membership"])
def test_disable_restore_before_worker_preserves_revocation_and_new_submission(h, submit, scope):
    old = work(h, submit, running=True)
    change = principal if scope == "principal" else membership
    assert change(h).status_code == 200
    assert submit("blocked").status_code in (401, 404)
    restore = {"disabled": False} if scope == "principal" else {"active": True}
    assert change(h, revision=2, key="restore", **restore).status_code == 200
    # Worker has not observed either change: persistent fence still prevents old admission.
    assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 1
    diag = h.client.get(f"/api/v1/workloads/{old['id']}/diagnostics", headers=h.headers).json()
    assert diag["authorization_revoked"] and "PermissionRevoked" in diag["reasons"]
    assert h.worker.cycle()  # Must stop even though the principal is active again.
    assert h.service.workload(h.token, old["id"])["stop_reason"] == "PermissionRevoked"
    assert h.service.workload(h.token, old["id"])["phase"] == "Finished"
    assert h.service.usage(h.token, UUID(h.project))["reserved_gpu_units"] == 0
    fresh = work(h, submit, "fresh")
    assert Scheduler(h.db.uow, h.runtime).admit(fresh)
    with pytest.raises(psycopg.Error), psycopg.connect(h.dsn) as c:
        c.execute("DELETE FROM control.revocations")


def test_old_queued_work_cannot_be_admitted_after_restore(h, submit):
    old = work(h, submit)
    assert membership(h).status_code == 200
    assert membership(h, active=True, revision=2, key="restore").status_code == 200
    with pytest.raises(Problem, match="PermissionRevoked"):
        Scheduler(h.db.uow, h.runtime).admit(old)
    assert query(h, "SELECT count(*) AS n FROM control.reservations")[0]["n"] == 0
    assert h.worker.cycle()
    assert h.service.workload(h.token, old["id"])["phase"] == "Finished"


def test_mutation_audit_failure_rolls_back_identity_fence_and_idempotency(h, monkeypatch):
    original = Operations.audit

    def fail(self, *args, **kwargs):
        original(self, *args, **kwargs)
        raise RuntimeError("after audit insert")

    with monkeypatch.context() as m:
        m.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError, match="after audit"):
            principal(h)
    assert query(h, "SELECT disabled,revision FROM control.principals WHERE id=%s", (ALICE,))[
        0
    ] == {"disabled": False, "revision": 1}
    for table in ("revocations", "admin_commands", "audit"):
        assert query(h, f"SELECT count(*) AS n FROM control.{table}")[0]["n"] == 0
    assert principal(h).status_code == 200


@pytest.mark.parametrize("writer_first", [False, True])
def test_actual_admin_writer_and_admission_serialize(h, submit, monkeypatch, writer_first):
    candidate = work(h, submit)
    entered, release = threading.Event(), threading.Event()
    method = "update_principal" if writer_first else "for_admission"
    original = getattr(Identity, method)

    def paused(self, *args, **kwargs):
        value = original(self, *args, **kwargs)
        entered.set()
        assert release.wait(timeout=1.5)
        return value

    scheduler = Scheduler(h.db.uow, h.runtime)
    with monkeypatch.context() as m, ThreadPoolExecutor(max_workers=2) as pool:
        m.setattr(Identity, method, paused)
        first = (
            pool.submit(lambda: principal(h))
            if writer_first
            else pool.submit(scheduler.admit, candidate)
        )
        assert entered.wait(timeout=1)
        second = (
            pool.submit(scheduler.admit, candidate)
            if writer_first
            else pool.submit(lambda: principal(h))
        )
        # The writer/read guard holder determines the legal serialization order.
        release.set()
        result = first.result(timeout=3)
        if writer_first:
            assert result.status_code == 200
            with pytest.raises(Problem, match="PermissionRevoked"):
                second.result(timeout=3)
            expected = 0
        else:
            assert result is True and second.result(timeout=3).status_code == 200
            expected = 1
    assert query(h, "SELECT count(*) AS n FROM control.reservations")[0]["n"] == expected
    # The already-approved case retains quota until its higher-generation Stop is verified.
    assert h.worker.cycle()
    assert (
        query(h, "SELECT count(*) AS n FROM control.reservations WHERE state<>'Released'")[0]["n"]
        == 0
    )


def test_audit_cursor_scope_tamper_and_current_authorization(h, submit):
    w = work(h, submit, running=True)
    assert membership(h, active=True, role="manager").status_code == 200
    params = {"project_id": h.project, "limit": 1}
    first = h.client.get("/api/v1/audit", params=params, headers=h.headers).json()
    cursor = first["next_cursor"]
    assert cursor
    second = h.client.get(
        "/api/v1/audit", params={**params, "cursor": cursor}, headers=h.headers
    ).json()
    assert first["items"][0]["id"] != second["items"][0]["id"]
    for wrong in [
        {"cursor": cursor[:-8] + "bad"},
        {"cursor": cursor, "target_id": str(w["id"])},
        {"cursor": cursor, "project_id": h.other_project},
    ]:
        assert (
            h.client.get("/api/v1/audit", params={**params, **wrong}, headers=h.headers).status_code
            == 400
        )
    assert (
        h.client.get(
            f"/api/v1/workloads/{w['id']}/events", params={"cursor": cursor}, headers=h.headers
        ).status_code
        == 400
    )
    assert (
        h.client.get(
            "/api/v1/audit", params={**params, "cursor": cursor}, headers=headers(h)
        ).status_code
        == 400
    )
    assert membership(h, revision=2, key="demote", active=True).status_code == 200
    assert (
        h.client.get(
            "/api/v1/audit", params={**params, "cursor": cursor}, headers=h.headers
        ).status_code
        == 403
    )


def test_diagnostics_and_events_show_facts_without_credentials(h, submit):
    w = work(h, submit, running=True)
    path = f"/api/v1/workloads/{w['id']}"
    diag = h.client.get(path + "/diagnostics", headers=h.headers)
    assert diag.status_code == 200, diag.text
    assert diag.json()["reservation"]["state"] == "Bound"
    assert diag.json()["eta"]["state"] == "unknown"
    assert diag.json()["worker_liveness"] == "unknown"
    assert "token_hash" not in diag.text and h.token not in diag.text and "payload" not in diag.text
    events = h.client.get(path + "/events", headers=h.headers).json()["items"]
    assert {e["action"] for e in events} == {
        "submit",
        "runtime.prepare",
        "admit",
        "runtime.authorize",
    }
    bob = {"Authorization": "Bearer " + h.bob}
    assert h.client.get(path + "/diagnostics", headers=bob).status_code == 404
    assert h.client.get(path + "/events", headers=bob).status_code == 404
    assert membership(h).status_code == 200
    assert h.client.get(path + "/diagnostics", headers=h.headers).status_code == 404
    assert h.client.get(path + "/events", headers=h.headers).status_code == 404


def test_wait_and_release_diagnostics_are_persistent_reasons(h, submit):
    from gpu_platform.application.worker import Worker
    from gpu_platform.domain.models import RuntimeResult

    first = work(h, submit, "one", running=True)
    work(h, submit, "two", running=True)
    waiting = work(h, submit, "three")
    assert not Scheduler(h.db.uow, h.runtime).admit(waiting)
    response = h.client.get(
        f"/api/v1/workloads/{waiting['id']}/diagnostics", headers=h.headers
    ).json()
    assert "QuotaUnavailable" in response["reasons"]
    h.service.cancel(h.token, first["id"], "finish", 1, "cancel")

    class Uncertain:
        def apply(self, delivery):
            return RuntimeResult(delivery.generation, "Cancel", False, "unknown")

    Worker(h.db.uow, Uncertain()).once()
    response = h.client.get(
        f"/api/v1/workloads/{first['id']}/diagnostics", headers=h.headers
    ).json()
    assert response["reservation"]["state"] == "Unknown"
    assert "ReleaseUnverified" in response["reasons"]
    assert response["command_counts"]["Ready"] >= 1
