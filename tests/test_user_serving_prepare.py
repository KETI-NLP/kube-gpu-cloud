"""Operator API preparation and journey on real PostgreSQL, synthetic cluster/engine."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.lws_runtime import DIGEST
from gpu_platform.adapters.postgres.bootstrap import ALICE
from gpu_platform.adapters.user_serving_catalog import RegisteredUserLwsRuntime, UserServingCatalog
from gpu_platform.application.user_serving_prepare import UserServingPrepareService
from gpu_platform.application.user_serving_routes import RegisteredUserServingWorker
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from test_quota_accounting import query
from test_serving_deployments import stop
from test_serving_groups import bound, group_row
from test_user_invocations import Engine
from test_user_lws_runtime import configured
from test_user_serving import create, draft, reserve
from test_user_submissions import configure_credit, installed, policy, publish
from test_workload_compiler import fixture, policy_digest


@pytest.fixture
def placement_case(h):
    installed(h)
    configure_credit(h, kind="user-lws")
    row = create(h).json()
    assert reserve(h, row).status_code == 200
    b = bound(h)
    b["ranks"][1]["architecture"] = "amd64"
    now = datetime.now(UTC)
    _, _, runtime = fixture(training=True, now=now)
    runtime.update(
        revision_sha256=row["plan"]["revision_sha256"],
        policy_sha256=policy_digest(policy(h)["policy"]),
        cluster_uid=b["cluster_uid"],
        namespace={"name": b["namespace"], "uid": b["namespace_uid"]},
        scope_id=b["scope_id"],
        queue={"name": b["queue"], "uid": b["queue_uid"]},
        nodes=[
            {
                "rank": i,
                "name": r["node_name"],
                "uid": r["node_uid"],
                "architecture": r["architecture"],
            }
            for i, r in enumerate(b["ranks"])
        ],
        storage=[],
        secrets=[],
    )
    provisional = {
        "id": uuid4(),
        "attempt_id": runtime["attempt_id"],
        "tenant_id": b["tenant_id"],
        "project_id": b["project_id"],
        "binding": {**b, "user_runtime": runtime},
        "deadline": now + timedelta(seconds=90),
        "compiled_manifest": {"metadata": {"annotations": {DIGEST: "a" * 64}}},
    }
    api, _ = configured(provisional, draft(h)["spec"], now)
    profile = {
        "contract": "user-serving-placement-v1",
        "profile_id": str(uuid4()),
        **{k: b[k] for k in ("tenant_id", "project_id", "pool_id")},
        "deployment_id": row["id"],
        "revision": 2,
        "runtime": runtime,
    }
    catalog = UserServingCatalog({b["cluster_uid"]: api}, placements=[profile], uow=h.db.uow)
    manager = UserServingPrepareService(h.db.uow, catalog)
    return row, profile, api, catalog, manager


def prepare_case(h, case, *, credential=None, key="prepare"):
    row, profile, _, _, manager = case
    return manager.prepare(credential or h.operator, row["id"], 2, profile["profile_id"], key)


def test_operator_prepare_replay_after_stop_has_current_state_no_io(h, placement_case):
    row, profile, api, catalog, manager = placement_case
    result = prepare_case(h, placement_case)
    assert result["deployment"]["state"] == "ExecutionPending"
    assert all(c[0] == "GET" for c in api.calls)
    count = len(api.calls)
    catalog._placements.clear()
    assert prepare_case(h, placement_case) == result
    assert len(api.calls) == count
    assert stop(h, row, revision=3).status_code == 200
    replay = prepare_case(h, placement_case)
    assert replay["deployment"]["state"] == "Stopped"
    assert len(api.calls) == count
    assert all(x["state"] == "Released" for x in query(h, "SELECT state FROM control.credit_holds"))
    assert len(query(h, "SELECT * FROM control.serving_groups")) == 1
    audit = query(h, "SELECT detail FROM control.audit WHERE action='serving.group-prepared'")
    assert audit[0]["detail"]["placement_profile_id"] == profile["profile_id"]
    assert "runtime" not in audit[0]["detail"]
    with pytest.raises(Problem, match="IdempotencyConflict"):
        manager.prepare(h.operator, row["id"], 2, str(uuid4()), "prepare")


@pytest.mark.parametrize(
    "fault",
    [
        "user",
        "revision",
        "missing",
        "disabled",
        "foreign",
        "node",
        "namespace",
        "policy",
        "expired",
        "queue",
        "sa",
        "transport",
    ],
)
def test_fail_closed_before_replacing_any_reservation(h, placement_case, fault):
    row, profile, api, catalog, manager = placement_case
    p = catalog._placements[profile["profile_id"]]
    args = [h.operator, row["id"], 2, profile["profile_id"], "prepare"]
    if fault == "user":
        args[0] = h.token
    elif fault == "revision":
        args[2] = 1
    elif fault == "missing":
        args[3] = str(uuid4())
    elif fault == "disabled":
        manager.catalog = None
    elif fault == "foreign":
        p["deployment_id"] = str(uuid4())
    elif fault == "node":
        api.objects["/api/v1/nodes/rank-0"]["spec"]["unschedulable"] = True
    elif fault == "namespace":
        api.objects["/api/v1/namespaces/gp-serving-fixture"]["metadata"]["uid"] = str(uuid4())
    elif fault == "policy":
        p["runtime"]["policy_sha256"] = "f" * 64
    elif fault == "expired":
        p["runtime"]["issued_at"] = (datetime.now(UTC) - timedelta(seconds=60)).isoformat()
        p["runtime"]["expires_at"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    elif fault == "queue":
        api.objects["/apis/scheduling.volcano.sh/v1beta1/queues/fixture"]["status"]["state"] = (
            "Closed"
        )
    elif fault == "sa":
        path = (
            "/api/v1/namespaces/gp-serving-fixture/serviceaccounts/"
            + p["runtime"]["service_account"]["name"]
        )
        api.objects[path]["automountServiceAccountToken"] = True
    else:
        catalog.transports.clear()
    before = query(h, "SELECT id,state FROM control.credit_holds ORDER BY id")
    with pytest.raises(Problem):
        manager.prepare(*args)
    assert not query(h, "SELECT * FROM control.serving_groups")
    assert query(h, "SELECT id,state FROM control.credit_holds ORDER BY id") == before
    if fault in {
        "user",
        "revision",
        "missing",
        "disabled",
        "foreign",
        "policy",
        "expired",
        "transport",
    }:
        assert not api.calls
    assert all(c[0] == "GET" for c in api.calls)


@pytest.mark.parametrize("fault", ["owner", "admin", "stop", "policy", "policy-revision", "expiry"])
def test_state_changes_during_io_are_rechecked_in_atomic_commit(h, placement_case, fault):
    row, _, api, catalog, _ = placement_case
    original = catalog.placement

    def resolve(*args):
        result = original(*args)
        # A separate DB connection can change state here: no tenant/credit locks held.
        if fault == "owner":
            query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
        elif fault == "admin":
            query(h, "UPDATE control.principals SET policy_admin=false WHERE policy_admin")
        elif fault == "stop":
            assert stop(h, row, revision=2).status_code == 200
        elif fault == "policy":
            assert (
                publish(
                    h, {**policy(h, 2), "enabled": False}, revision=1, key="disable"
                ).status_code
                == 200
            )
        elif fault == "policy-revision":
            assert publish(h, policy(h, 2), revision=1, key="new-policy").status_code == 200
        else:
            result[1]["expires_at"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
        return result

    catalog.placement = resolve
    with pytest.raises(Problem):
        prepare_case(h, placement_case)
    assert api.calls and not query(h, "SELECT * FROM control.serving_groups")
    assert len(query(h, "SELECT * FROM control.workloads")) == 1


def test_concurrent_same_key_creates_one_group(h, placement_case):
    import threading

    *_, catalog, _ = placement_case
    original = catalog.placement
    barrier = threading.Barrier(2)

    def resolve(*args):
        result = original(*args)
        barrier.wait(timeout=10)
        return result

    catalog.placement = resolve
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: prepare_case(h, placement_case), range(2)))
    assert results[0] == results[1]
    assert len(query(h, "SELECT * FROM control.serving_groups")) == 1
    assert len(query(h, "SELECT * FROM control.workloads")) == 2


def test_api_prepare_route_start_invoke_stop_journey(h, placement_case):
    row, profile, _, catalog, _ = placement_case
    app = create_app(
        h.service, h.db.run, "placement-journey-test-secret-over-32", user_serving_catalog=catalog
    )
    runtime = RegisteredUserLwsRuntime(h.db.uow, catalog)
    worker = RegisteredUserServingWorker(h.db.uow, runtime, authority=runtime)
    path = "/api/v1/user-serving-deployments/" + row["id"]
    headers = {
        "Authorization": "Bearer " + h.operator,
        "If-Match": '"2"',
        "Idempotency-Key": "prepare",
    }
    with TestClient(app) as client:
        response = client.post(
            path + ":prepare", json={"profile_id": profile["profile_id"]}, headers=headers
        )
        assert response.status_code == 200, response.text
        assert not worker.once()
        for extra in ("url", "runtime", "token"):
            assert (
                client.post(
                    path + ":prepare",
                    json={"profile_id": profile["profile_id"], extra: "forbidden"},
                    headers=headers,
                ).status_code
                == 422
            )
        g = group_row(h, row)
        api, route = configured(g, draft(h)["spec"], datetime.now(UTC))
        catalog.transports[g["binding"]["cluster_uid"]] = api
        response = client.post(
            path + "/route",
            json=route,
            headers={**headers, "If-Match": '"0"', "Idempotency-Key": "route"},
        )
        assert response.status_code == 200, response.text
        assert not worker.once()
        response = client.post(
            path + ":start", headers={**h.headers, "If-Match": '"3"', "Idempotency-Key": "start"}
        )
        assert response.status_code == 200, response.text
        assert worker.once()
        engine = Engine()
        engine_profile = str(uuid4())

        def resolve(profile_id, current):
            assert profile_id == engine_profile
            return {
                "contract": "user-serving-json-backend-v1",
                "profile_id": engine_profile,
                "group_id": str(current["id"]),
                "lws_uid": str(current["lws_uid"]),
                "cluster_uid": g["binding"]["cluster_uid"],
                "namespace_uid": g["binding"]["namespace_uid"],
                "configuration_sha256": "a" * 64,
                "audience": "gpu-platform:serving-invocation:v1",
            }, engine

        catalog.engine = resolve
        response = client.post(
            path + "/backend",
            json={"profile_id": engine_profile, "revision": 0, "reason": "operator test approval"},
            headers={**headers, "Idempotency-Key": "backend"},
        )
        assert response.status_code == 200, response.text
        response = client.post(
            path + "/invoke",
            json={"payload": {"custom": [1, 2, 3]}},
            headers={**h.headers, "Idempotency-Key": "invoke"},
        )
        assert response.status_code == 200, response.text
        assert response.json()["state"] == "Succeeded"
        assert engine.calls == [{"custom": [1, 2, 3]}]
        rev = query(h, "SELECT revision FROM control.serving_deployments")[0]["revision"]
        assert stop(h, row, revision=rev).status_code == 200
        assert worker.once() and group_row(h, row)["state"] == "ApiAbsent"
        assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
        assert not query(h, "SELECT * FROM control.ledger")
        assert len([c for c in api.calls if c[0] == "POST"]) == 1
        assert (
            client.post(
                path + "/invoke",
                json={"payload": {}},
                headers={**h.headers, "Idempotency-Key": "after-stop"},
            ).status_code
            == 409
        )
        assert len(engine.calls) == 1
