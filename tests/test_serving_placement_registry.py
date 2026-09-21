"""Durable approvals, CAS, I/O races and fail-closed execution on fresh PostgreSQL."""

import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import ALICE
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.user_serving_catalog import RegisteredUserLwsRuntime, UserServingCatalog
from gpu_platform.application.serving_placements import ServingPlacementService
from gpu_platform.application.user_serving_prepare import UserServingPrepareService
from gpu_platform.application.user_serving_routes import (
    RegisteredUserServingWorker,
    UserServingRouteService,
)
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from test_quota_accounting import query
from test_serving_groups import group_row
from test_user_lws_runtime import configured
from test_user_serving import draft
from test_user_serving_prepare import placement_case as placement_case


def transport_identity(api):
    api.http = SimpleNamespace(base_url="https://10.1.0.2:6443/")
    api.ca_sha256 = "c" * 64
    return api


@pytest.fixture
def registry_case(h, placement_case):
    row, profile, api, catalog, prepare = placement_case
    transport_identity(api)
    manager = ServingPlacementService(h.db.uow, catalog)
    return SimpleNamespace(
        row=row, profile=profile, api=api, catalog=catalog, prepare=prepare, manager=manager
    )


def publish(h, c, revision=0, key="publish", body=None):
    return c.manager.publish(
        h.operator,
        c.row["id"],
        c.profile["profile_id"],
        body or {"profile": c.profile, "reason": "approved CPU placement"},
        revision,
        key,
    )


def prepare(h, c):
    return c.prepare.prepare(h.operator, c.row["id"], 2, c.profile["profile_id"], "prepare")


def revoke(h, c, revision=1, key="revoke"):
    return c.manager.revoke(
        h.operator, c.row["id"], c.profile["profile_id"], revision, key, "operator revoke"
    )


def test_registry_survives_catalog_restart_and_binds_atomic_provenance(h, registry_case):
    c = registry_case
    record = publish(h, c)
    assert not c.api.calls
    restarted = UserServingCatalog(c.catalog.transports, uow=h.db.uow)
    c.prepare = UserServingPrepareService(h.db.uow, restarted)
    result = prepare(h, c)
    link = query(h, "SELECT * FROM control.user_serving_group_placements")[0]
    assert str(link["group_id"]) == result["group_id"] and str(link["placement_id"]) == record["id"]
    assert len(query(h, "SELECT * FROM control.serving_groups")) == 1
    assert all(call[0] == "GET" for call in c.api.calls)
    revoke(h, c)
    assert prepare(h, c)["deployment"]["state"] == "Stopped"
    assert all(x["state"] == "Released" for x in query(h, "SELECT state FROM control.credit_holds"))
    assert (
        query(h, "SELECT detail FROM control.audit WHERE action='serving.group-prepared'")[0][
            "detail"
        ]["placement_record_id"]
        == record["id"]
    )


def test_cas_history_current_replay_and_no_file_fallback(h, registry_case):
    c = registry_case
    one = publish(h, c)
    two = publish(h, c, 1, "replace")
    assert two["generation"] == 2 and two["id"] != one["id"]
    three = revoke(h, c, 2)
    assert three["generation"] == 3 and not three["active"]
    assert publish(h, c) == three and revoke(h, c, 2) == three
    history = c.manager.history(h.operator, c.row["id"], c.profile["profile_id"], limit=2)
    assert [r["generation"] for r in history["items"]] == [1, 2]
    assert not any(r["active"] for r in history["items"]) and history["next_after_generation"] == 2
    assert (
        c.manager.history(h.operator, c.row["id"], c.profile["profile_id"], after=2)["items"][0]
        == three
    )
    with pytest.raises(Problem, match="UserServingPlacementInactive"):
        prepare(h, c)
    assert not c.api.calls
    with pytest.raises(Problem, match="RevisionMismatch"):
        publish(h, c, 1, "stale")
    four = publish(h, c, 3, "reapprove")
    assert four["generation"] == 4 and four["active"]
    with pytest.raises(Problem, match="IdempotencyConflict"):
        publish(h, c, body={"profile": c.profile, "reason": "different"})


@pytest.mark.parametrize(
    "fault",
    ["user", "scope", "revision", "policy", "expired", "future", "transport", "disabled-owner"],
)
def test_publication_rejects_without_mutation(h, registry_case, fault):
    c = registry_case
    body = {"profile": copy.deepcopy(c.profile), "reason": "approval"}
    credential = h.operator
    if fault == "user":
        credential = h.token
    elif fault == "scope":
        body["profile"]["project_id"] = str(uuid4())
    elif fault == "revision":
        body["profile"]["revision"] = 3
    elif fault == "policy":
        body["profile"]["runtime"]["policy_sha256"] = "f" * 64
    elif fault == "expired":
        body["profile"]["runtime"].update(
            issued_at=(datetime.now(UTC) - timedelta(seconds=60)).isoformat(),
            expires_at=(datetime.now(UTC) - timedelta(seconds=1)).isoformat(),
        )
    elif fault == "future":
        body["profile"]["runtime"].update(
            issued_at=(datetime.now(UTC) + timedelta(seconds=10)).isoformat(),
            expires_at=(datetime.now(UTC) + timedelta(seconds=60)).isoformat(),
        )
    elif fault == "transport":
        c.catalog.transports.clear()
    else:
        query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
    with pytest.raises(Problem):
        c.manager.publish(credential, c.row["id"], c.profile["profile_id"], body, 0, "bad")
    assert not query(h, "SELECT * FROM control.user_serving_placements")
    assert not c.api.calls


@pytest.mark.parametrize("fault", ["revoke", "replace", "approver", "catalog", "owner"])
def test_changes_during_external_reads_preserve_previous_hold(h, registry_case, fault):
    c = registry_case
    publish(h, c)
    original = c.catalog.registered_placement

    def during(*args):
        result = original(*args)
        if fault == "revoke":
            revoke(h, c)
        elif fault == "replace":
            publish(h, c, 1, "replace")
        elif fault == "approver":
            query(h, "UPDATE control.principals SET policy_admin=false WHERE policy_admin")
        elif fault == "owner":
            query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
        else:
            c.api.ca_sha256 = "d" * 64
        return result

    c.catalog.registered_placement = during
    before = query(h, "SELECT id,state FROM control.credit_holds ORDER BY id")
    with pytest.raises(Problem):
        prepare(h, c)
    assert not query(h, "SELECT * FROM control.serving_groups")
    assert query(h, "SELECT id,state FROM control.credit_holds ORDER BY id") == before
    assert all(call[0] == "GET" for call in c.api.calls)


def test_file_prepare_cannot_bypass_registry_published_during_io(h, registry_case):
    c = registry_case
    original = c.catalog.placement

    def during(*args):
        result = original(*args)
        publish(h, c)
        return result

    c.catalog.placement = during
    with pytest.raises(Problem, match="UserServingPlacementChanged"):
        prepare(h, c)
    assert not query(h, "SELECT * FROM control.serving_groups")


@pytest.mark.parametrize("same_key", [True, False])
def test_concurrent_publications_have_one_generation(h, registry_case, same_key):
    c = registry_case

    def run(i):
        try:
            return h.db.run(lambda: publish(h, c, key="same" if same_key else str(i)))
        except Problem as e:
            return e.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, [0, 1]))
    assert len(query(h, "SELECT * FROM control.user_serving_placements")) == 1
    if same_key:
        assert results[0] == results[1]
    else:
        assert sum(isinstance(r, dict) for r in results) == 1 and "RevisionMismatch" in results


def launched(h, c):
    publish(h, c)
    prepare(h, c)
    g = group_row(h, c.row)
    api, route = configured(g, draft(h)["spec"], datetime.now(UTC))
    transport_identity(api)
    c.catalog.transports[g["binding"]["cluster_uid"]] = api
    manager = UserServingRouteService(h.db.uow, c.catalog)
    manager.register(h.operator, c.row["id"], route, 0, "route")
    manager.start(h.token, c.row["id"], 3, "start")
    runtime = RegisteredUserLwsRuntime(h.db.uow, c.catalog)
    worker = RegisteredUserServingWorker(h.db.uow, runtime, authority=runtime)
    assert worker.once()
    return manager, worker, api


@pytest.mark.parametrize("fault", ["revoke", "approver", "expiry"])
def test_restart_reconciles_invalid_running_approval_without_refund(
    h, registry_case, monkeypatch, fault
):
    c = registry_case
    _, worker, api = launched(h, c)
    if fault == "revoke":
        revoke(h, c)
    elif fault == "approver":
        query(h, "UPDATE control.principals SET policy_admin=false WHERE policy_admin")
    else:
        original = CreditManagement.now
        monkeypatch.setattr(
            CreditManagement, "now", lambda self: original(self) + timedelta(seconds=61)
        )
    restarted = RegisteredUserServingWorker(h.db.uow, worker.runtime, authority=worker.runtime)
    restarted.reconcile()
    assert restarted.once()
    assert group_row(h, c.row)["state"] == "ApiAbsent"
    assert len([x for x in api.calls if x[0] == "POST"]) == 1
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
    assert not query(h, "SELECT * FROM control.credit_postings WHERE kind='Charge'")


def test_registry_history_and_group_link_are_immutable(h, registry_case):
    c = registry_case
    publish(h, c)
    prepare(h, c)
    for statement in (
        "UPDATE control.user_serving_placements SET reason='rewrite'",
        "DELETE FROM control.user_serving_placements",
        "UPDATE control.user_serving_group_placements SET created_at=clock_timestamp()",
        "DELETE FROM control.user_serving_group_placements",
    ):
        with pytest.raises(psycopg.errors.RaiseException):
            query(h, statement)


def test_operator_api_auth_strict_input_and_pagination(h, registry_case):
    c = registry_case
    app = create_app(
        h.service,
        h.db.run,
        "placement-registry-test-secret-32-bytes",
        user_serving_catalog=c.catalog,
    )
    base = f"/api/v1/user-serving-deployments/{c.row['id']}/placements"
    path = base + "/" + c.profile["profile_id"]
    headers = {
        "Authorization": "Bearer " + h.operator,
        "If-Match": '"0"',
        "Idempotency-Key": "publish-api",
    }
    with TestClient(app) as client:
        assert client.get(base, headers=h.headers).status_code == 403
        assert client.get(path, headers=h.headers).status_code == 403
        body = {"profile": c.profile, "reason": "API approval"}
        for field in ["token", "url", "password"]:
            assert (
                client.put(path, json={**body, field: "forbidden"}, headers=headers).status_code
                == 422
            )
        assert (
            client.put(
                path, json=body, headers={k: v for k, v in headers.items() if k != "If-Match"}
            ).status_code
            == 428
        )
        assert client.put(path, json=body, headers=headers).status_code == 200
        other = copy.deepcopy(body)
        other["profile"]["profile_id"] = str(uuid4())
        assert (
            client.put(
                base + "/" + other["profile"]["profile_id"],
                json=other,
                headers={**headers, "Idempotency-Key": "second"},
            ).status_code
            == 200
        )
        page = client.get(base, params={"limit": 1}, headers=headers).json()
        assert len(page["items"]) == 1 and page["next_after_id"]
        second = client.get(
            base, params={"limit": 1, "after_id": page["next_after_id"]}, headers=headers
        ).json()
        assert len(second["items"]) == 1 and not second["next_after_id"]
        assert page["items"][0]["profile_id"] != second["items"][0]["profile_id"]
        assert client.get(base, params={"limit": 101}, headers=headers).status_code == 422
        assert (
            client.get(
                path + "/history", params={"after_generation": -1}, headers=headers
            ).status_code
            == 422
        )
        assert (
            client.post(
                path + ":revoke",
                json={"reason": "withdraw"},
                headers={**headers, "If-Match": '"1"', "Idempotency-Key": "withdraw"},
            ).status_code
            == 200
        )
        assert client.get(path, headers=headers).json()["state"] == "Revoked"


def test_publish_before_reserve_does_not_extend_reservation(h, registry_case):
    from test_serving_deployments import stop
    from test_user_serving import create, reserve

    c = registry_case
    assert stop(h, c.row, revision=2).status_code == 200
    row = create(h, key="fresh-draft").json()
    profile = {**c.profile, "deployment_id": row["id"], "profile_id": str(uuid4())}
    c.row, c.profile = row, profile
    publish(h, c)
    assert not c.api.calls and row["state"] == "Draft"
    assert reserve(h, row, key="new-reserve").status_code == 200
    before = query(
        h,
        "SELECT expires_at FROM control.serving_reservations WHERE deployment_id=%s",
        (row["id"],),
    )
    publish(h, c, 1, "replace-after-reserve")
    assert (
        query(
            h,
            "SELECT expires_at FROM control.serving_reservations WHERE deployment_id=%s",
            (row["id"],),
        )
        == before
    )
    assert prepare(h, c)["deployment"]["state"] == "ExecutionPending"


def test_registered_scope_cannot_leak_to_other_tenant(h, registry_case):
    import hashlib

    c = registry_case
    publish(h, c)
    tenant, principal = uuid4(), uuid4()
    query(h, "INSERT INTO control.tenants(id) VALUES(%s) RETURNING id", (tenant,))
    query(
        h,
        "INSERT INTO control.principals(id,tenant_id,subject,policy_admin,token_hash) VALUES(%s,%s,'foreign-admin',true,%s) RETURNING id",
        (principal, tenant, hashlib.sha256(b"foreign-test-token").hexdigest()),
    )
    for operation in (
        lambda: c.manager.get("foreign-test-token", c.row["id"], c.profile["profile_id"]),
        lambda: c.manager.listing("foreign-test-token", c.row["id"]),
        lambda: c.manager.revoke(
            "foreign-test-token", c.row["id"], c.profile["profile_id"], 1, "bad", "foreign"
        ),
    ):
        with pytest.raises(Problem, match="NotFound"):
            operation()
    assert c.manager.get(h.operator, c.row["id"], c.profile["profile_id"])["active"]


def test_revocation_during_inference_withholds_result_and_never_resends(h, registry_case):
    from gpu_platform.application.user_invocations import UserBackendService, UserInvocationService
    from test_user_invocations import Engine

    c = registry_case
    _, worker, _ = launched(h, c)
    engine, profile_id = Engine(), str(uuid4())

    def backend(identity, g):
        assert identity == profile_id
        return {
            "contract": "user-serving-json-backend-v1",
            "profile_id": profile_id,
            "group_id": str(g["id"]),
            "lws_uid": str(g["lws_uid"]),
            "cluster_uid": g["binding"]["cluster_uid"],
            "namespace_uid": g["binding"]["namespace_uid"],
            "configuration_sha256": "a" * 64,
            "audience": "gpu-platform:serving-invocation:v1",
        }, engine

    c.catalog.engine = backend
    UserBackendService(h.db.uow, c.catalog).register(
        h.operator, c.row["id"], profile_id, 0, "backend"
    )
    engine.after = lambda: revoke(h, c)
    invoke = UserInvocationService(h.db.uow, c.catalog)
    with pytest.raises(Problem):
        invoke.complete(h.token, c.row["id"], {"payload": {"private": "result"}}, "request")
    replay = invoke.complete(h.token, c.row["id"], {"payload": {"private": "result"}}, "request")
    assert replay["state"] == "Withheld" and replay["response"] is None
    invocations = query(h, "SELECT state,response FROM control.serving_invocations")
    assert (
        len(invocations) == 1
        and invocations[0]["state"] == "Withheld"
        and invocations[0]["response"] is None
    )
    assert len(engine.calls) == 1
    assert worker.once() and group_row(h, c.row)["state"] == "ApiAbsent"
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")


@pytest.mark.parametrize("action", ["publish", "prepare", "revoke"])
def test_audit_failure_rolls_back_registry_binding_and_credit(
    h, registry_case, monkeypatch, action
):
    from gpu_platform.adapters.postgres.repositories import Operations

    c = registry_case
    if action != "publish":
        publish(h, c)
    if action == "revoke":
        prepare(h, c)
    tables = [
        "user_serving_placements",
        "user_serving_group_placements",
        "serving_deployments",
        "credit_holds",
        "serving_groups",
    ]
    before = {t: query(h, f"SELECT to_jsonb(t) AS row FROM control.{t} t") for t in tables}

    def fail(*args):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        {"publish": publish, "prepare": prepare, "revoke": revoke}[action](h, c)
    for t in tables:
        assert query(h, f"SELECT to_jsonb(t) AS row FROM control.{t} t") == before[t]


def test_route_registration_rechecks_placement_lease_after_external_io(
    h, registry_case, monkeypatch
):
    c = registry_case
    c.profile["runtime"]["expires_at"] = (datetime.now(UTC) + timedelta(seconds=15)).isoformat()
    publish(h, c)
    prepare(h, c)
    g = group_row(h, c.row)
    _, route = configured(g, draft(h)["spec"], datetime.now(UTC))
    original = CreditManagement.now

    def expire(group):
        monkeypatch.setattr(
            CreditManagement, "now", lambda self: original(self) + timedelta(seconds=16)
        )

    c.catalog.resolve = lambda *args: SimpleNamespace(check=expire)
    with pytest.raises(Problem, match="UserServingPlacementInactive"):
        UserServingRouteService(h.db.uow, c.catalog).register(
            h.operator, c.row["id"], route, 0, "expired-during-check"
        )
    assert not query(h, "SELECT * FROM control.user_serving_routes")
