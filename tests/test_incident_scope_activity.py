"""Fresh PG formal disposition and scope lifecycle; host/cluster/GPU are TEST."""

import copy
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.adapters.postgres.serving_scopes import ServingScopes
from gpu_platform.application.serving_scopes import ServingScopeService, ServingScopeWorker
from gpu_platform.domain.models import Problem
from test_incident_driver_source_read import delegated as delegated
from test_incident_maintenance import maintenance_case as maintenance_case
from test_incident_resolution import resolution_case as resolution_case
from test_incident_resolution import resolve
from test_incident_resolution import (
    test_new_group_can_reserve_same_physical_scope_without_reopening_original as next_group,
)
from test_quota_accounting import query
from test_serving_groups import bound
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_serving_scope_provisioning import FakeKubernetes, apply, change, drain, plan
from test_user_serving_routes import route_case as original_route_case


@pytest.fixture
def scope(h):
    scope_id, view = plan(h)
    runtime = FakeKubernetes(view["cluster_uid"])
    apply(h, scope_id, view["revision"])
    drain(ServingScopeWorker(h.db.uow, runtime))
    return scope_id, runtime


@pytest.fixture
def route_case(h, scope, monkeypatch):
    import test_user_serving as user
    import test_user_serving_routes as routes

    with h.db.uow() as u:
        row = u.serving_scopes.any(scope[0])
        objects = {o["logical_key"]: o for o in u.serving_scopes.objects(scope[0])}
    binding = bound(h)
    binding.update(
        cluster_uid=str(row["cluster_uid"]),
        scope_id=str(scope[0]),
        namespace=row["namespace"],
        namespace_uid=str(objects["namespace"]["observed_uid"]),
        queue=row["queue"],
        queue_uid=str(next(o["observed_uid"] for o in objects.values() if o["kind"] == "Queue")),
    )
    original_fixture, configured = user.fixture, routes.configured
    baseline = copy.deepcopy(scope[1].objects[objects["default-deny"]["object_path"]])

    def fixture(*args, **kwargs):
        spec, policy, runtime = original_fixture(*args, **kwargs)
        runtime["scope_baseline_policy"] = dict(
            name="default-deny", uid=baseline["metadata"]["uid"]
        )
        return spec, policy, runtime

    def configure(*args, **kwargs):
        api, route = configured(*args, **kwargs)
        namespace = row["namespace"]
        api.objects["/api/v1/namespaces/" + namespace]["metadata"]["annotations"].update(
            scope[1].objects[objects["namespace"]["object_path"]]["metadata"]["annotations"]
        )
        api.objects[f"/apis/networking.k8s.io/v1/namespaces/{namespace}/networkpolicies"][
            "items"
        ].append(copy.deepcopy(baseline))
        return api, route

    monkeypatch.setattr(user, "bound", lambda _: copy.deepcopy(binding))
    monkeypatch.setattr(user, "fixture", fixture)
    monkeypatch.setattr(routes, "configured", configure)
    return original_route_case.__wrapped__(h)


def active(h, scope):
    with h.db.uow() as u:
        return u.serving_scopes.active_group(u.serving_scopes.any(scope[0]))


def expire_future(h, scope):
    # Explicit TEST clock on real SQL, without rewriting immutable scope TTL.
    class FutureConnection:
        def __init__(self, connection):
            self.connection = connection

        def execute(self, statement, args=()):
            return self.connection.execute(
                statement.replace("clock_timestamp()", "(clock_timestamp()+interval '2 hours')"),
                args,
            )

    with h.db.uow() as u:
        result = ServingScopes(FutureConnection(u.serving_scopes.c)).expire_one(scope[0])
        u.commit()
        return result


def test_formal_resolution_unblocks_scope_not_original_attempt_or_normal_settlement(
    h, scope, resolution_case
):
    f = resolution_case
    assert active(h, scope) and expire_future(h, scope) is None
    original_group = query(h, "SELECT * FROM control.serving_groups WHERE id=%s", (f.group["id"],))
    resolve(h, f)
    before = accounting(h)
    assert not active(h, scope)
    assert (
        query(h, "SELECT * FROM control.serving_groups WHERE id=%s", (f.group["id"],))
        == original_group
    )
    with h.db.uow() as u, pytest.raises(Problem, match="ServingIncidentQuarantined"):
        u.serving_incidents.require_runtime_launch_allowed(f.group)
    assert not query(h, "SELECT * FROM control.serving_settlements")
    view = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope[0])
    change(h, scope[0], view["revision"], "Delete")
    drain(ServingScopeWorker(h.db.uow, scope[1]))
    assert ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope[0])["state"] == "Absent"
    assert accounting(h) == before


def test_automatic_expiry_uses_same_formal_resolution_predicate(h, scope, resolution_case):
    assert active(h, scope) and expire_future(h, scope) is None
    resolve(h, resolution_case)
    assert not active(h, scope)
    before = accounting(h)
    assert expire_future(h, scope) is not None
    drain(ServingScopeWorker(h.db.uow, scope[1]))
    assert ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope[0])["state"] == "Absent"
    assert accounting(h) == before


@pytest.mark.parametrize("state", ["ApiAbsent", "Unknown", "Stopping", "Pending"])
def test_api_absence_or_unknown_without_resolution_never_allows_cleanup(
    h, scope, resolution_case, state
):
    query(
        h,
        "UPDATE control.serving_groups SET state=%s WHERE id=%s",
        (state, resolution_case.group["id"]),
    )
    before = accounting(h)
    assert active(h, scope) and expire_future(h, scope) is None
    view = ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope[0])
    with pytest.raises(Problem, match="ServingScopeInUse"):
        change(h, scope[0], view["revision"], "Delete")
    assert accounting(h) == before


@pytest.mark.parametrize("table", ["reservations", "credit_holds"])
def test_even_resolved_marker_does_not_hide_current_unreleased_exposure(
    h, scope, resolution_case, table
):
    resolve(h, resolution_case)
    assert not active(h, scope)
    # Deliberately corrupt a local TEST current row; no operational SQL repair.
    query(
        h,
        f"UPDATE control.{table} SET state='Unknown'"
        + (",released_at=NULL" if table == "credit_holds" else "")
        + " WHERE attempt_id=%s",
        (resolution_case.group["attempt_id"],),
    )
    assert active(h, scope) and expire_future(h, scope) is None


def test_new_group_same_scope_is_active_while_old_resolved_group_stays_retired(
    h, scope, resolution_case
):
    next_group(h, resolution_case, False)
    assert active(h, scope) and expire_future(h, scope) is None


@pytest.mark.parametrize("finish", ["commit", "rollback"])
def test_uncommitted_or_rolled_back_decision_cannot_open_scope_cleanup(
    h, scope, resolution_case, monkeypatch, finish
):
    entered, release = Event(), Event()
    original = Operations.audit

    def audit(self, actor, project, action, target, detail):
        if action.startswith("user-serving.incident-resolve:"):
            entered.set()
            assert release.wait(15)
            if finish == "rollback":
                raise RuntimeError("TEST decision audit rollback")
        return original(self, actor, project, action, target, detail)

    monkeypatch.setattr(Operations, "audit", audit)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(resolve, h, resolution_case)
        try:
            assert entered.wait(15)
            assert active(h, scope) and expire_future(h, scope) is None
        finally:
            release.set()
        if finish == "rollback":
            with pytest.raises(RuntimeError):
                future.result(timeout=15)
        else:
            future.result(timeout=15)
    assert active(h, scope) == (finish == "rollback")
    if finish == "rollback":
        assert expire_future(h, scope) is None


@pytest.mark.parametrize("field", ["tenant_id", "project_id", "cluster_uid", "namespace"])
def test_scope_activity_never_matches_different_identity(h, scope, resolution_case, field):
    with h.db.uow() as u:
        row = u.serving_scopes.any(scope[0])
        assert u.serving_scopes.active_group(row)
        other = {**row, field: "different-namespace" if field == "namespace" else uuid4()}
        assert not u.serving_scopes.active_group(other)
