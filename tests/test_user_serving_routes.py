"""Real DB/API and the real user runtime over a synthetic Kubernetes transport."""

from datetime import UTC, datetime

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import ALICE
from gpu_platform.adapters.user_serving_catalog import RegisteredUserLwsRuntime, UserServingCatalog
from gpu_platform.application.user_serving_routes import (
    RegisteredUserServingWorker,
    UserServingRouteService,
)
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from test_quota_accounting import query
from test_serving_deployments import stop
from test_serving_groups import group_row
from test_user_lws_runtime import configured
from test_user_serving import draft, prepare


@pytest.fixture
def route_case(h):
    row, _, _, _ = prepare(h)
    g = group_row(h, row)
    api, route = configured(g, draft(h)["spec"], datetime.now(UTC))
    catalog = UserServingCatalog({g["binding"]["cluster_uid"]: api})
    manager = UserServingRouteService(h.db.uow, catalog)
    runtime = RegisteredUserLwsRuntime(h.db.uow, catalog)
    worker = RegisteredUserServingWorker(h.db.uow, runtime, authority=runtime)
    return row, route, api, catalog, manager, worker


def test_approve_start_dispatch_stop_and_no_credit_refund(h, route_case):
    row, route, api, _, manager, worker = route_case
    assert not worker.once()
    assert not api.calls
    registered = manager.register(h.operator, row["id"], route, 0, "register")
    assert not registered["start_requested"]
    assert not worker.once()
    value = manager.start(h.token, row["id"], 3, "start")
    assert value["start_requested"] and not value["dispatch_confirmed"]
    assert worker.once()
    assert group_row(h, row)["state"] == "Submitted"
    assert not worker.once()
    assert len([c for c in api.calls if c[0] == "POST"]) == 1
    revision = query(
        h, "SELECT revision FROM control.serving_deployments WHERE id=%s", (row["id"],)
    )[0]["revision"]
    assert stop(h, row, revision=revision).status_code == 200
    assert worker.once()
    assert group_row(h, row)["state"] == "ApiAbsent"
    assert manager.start(h.token, row["id"], 3, "start")["deployment_state"] == "ExecutionUnknown"
    assert not worker.once()
    assert any(r["state"] == "Unknown" for r in query(h, "SELECT state FROM control.credit_holds"))


@pytest.mark.parametrize(
    "change", ["revoke-before", "revoke-after", "approver", "owner", "lost-response"]
)
def test_revocation_or_uncertain_result_never_resends(h, route_case, change):
    row, route, api, _, manager, worker = route_case
    manager.register(h.operator, row["id"], route, 0, "register")
    manager.start(h.token, row["id"], 3, "start")
    if change == "revoke-before":
        manager.revoke(h.operator, row["id"], 1, "revoke")
        assert not worker.once()
        assert all(
            r["state"] == "Released" for r in query(h, "SELECT state FROM control.credit_holds")
        )
    elif change == "approver":
        query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")
        worker.reconcile()
        assert not worker.once()
    elif change == "owner":
        query(h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (ALICE,))
        worker.reconcile()
        assert not worker.once()
    else:
        api.lose_create = change == "lost-response"
        assert worker.once()
        if change == "revoke-after":
            manager.revoke(h.operator, row["id"], 1, "revoke")
            assert worker.once()
            assert group_row(h, row)["state"] == "ApiAbsent"
        else:
            assert group_row(h, row)["state"] == "Unknown"
        assert not worker.once()
    assert len([c for c in api.calls if c[0] == "POST"]) <= 1


def test_admin_only_cas_immutable_route_and_start(h, route_case):
    row, route, _, _, manager, _ = route_case
    with pytest.raises(Problem):
        manager.register(h.token, row["id"], route, 0, "register")
    registered = manager.register(h.operator, row["id"], route, 0, "register")
    assert manager.register(h.operator, row["id"], route, 0, "register") == registered
    with pytest.raises(Problem, match="RevisionMismatch"):
        manager.register(h.operator, row["id"], route, 0, "other")
    with pytest.raises(Problem, match="RevisionMismatch"):
        manager.start(h.token, row["id"], 2, "start")
    manager.start(h.token, row["id"], 3, "start")
    with pytest.raises(Problem, match="UserServingAlreadyStarted"):
        manager.register(h.operator, row["id"], route, 1, "other")
    for statement in (
        "UPDATE control.user_serving_routes SET route_sha256=repeat('0',64)",
        "DELETE FROM control.user_serving_routes",
        "DELETE FROM control.user_serving_starts",
    ):
        with pytest.raises(psycopg.Error):
            query(h, statement)


def test_catalog_disabled_and_http_contract(h, route_case):
    row, route, _, catalog, _, _ = route_case
    with pytest.raises(Problem, match="UserServingCatalogUnavailable"):
        UserServingRouteService(h.db.uow).register(h.operator, row["id"], route, 0, "disabled")
    app = create_app(
        h.service, h.db.run, "user-serving-route-test-secret-32-long", user_serving_catalog=catalog
    )
    path = "/api/v1/user-serving-deployments/" + row["id"]
    with TestClient(app) as client:
        registered = client.post(
            path + "/route",
            json=route,
            headers={
                "Authorization": "Bearer " + h.operator,
                "If-Match": '"0"',
                "Idempotency-Key": "http-register",
            },
        )
        assert registered.status_code == 200, registered.text
        assert "route" not in registered.json() and "token" not in registered.text
        result = client.post(
            path + ":start",
            headers={**h.headers, "If-Match": '"3"', "Idempotency-Key": "http-start"},
        )
        assert result.status_code == 200, result.text
        assert result.json()["start_requested"]
