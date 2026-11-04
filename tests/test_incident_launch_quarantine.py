"""Real PG/API node quarantine; synthetic runtime is NOT physical fencing."""

import copy
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from threading import Event
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_groups import ServingGroupService, ServingGroupWorker
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.domain.models import Problem
from gpu_platform_agent.runtime_permission_reader import binding_reference
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_evidence import runtime_member_preparation as member
from gpu_platform_evidence import runtime_program_preparation as program
from test_quota_accounting import query
from test_runtime_permission_api import post, request
from test_serving_groups import Cluster, FixtureLaunch, group_row
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving import create, reserve
from test_user_serving_routes import route_case as route_case


def intake(h, case):
    row, _, revision, service, _, body = case
    return service.request(h.operator, row["id"], body, revision, "quarantine-intake")


@pytest.fixture
def quarantined(h, incident_case):
    intake(h, incident_case)
    row = incident_case[0]
    group = group_row(h, row)
    target = RuntimeTarget.from_group(
        group,
        allocation_id=str(uuid4()),
        generation=1,
        rank=0,
        boot_id=str(uuid4()),
        pod_uid=str(uuid4()),
        container_id="1" * 64,
        spec_sha256="a" * 64,
        allocation_sha256="b" * 64,
    )
    return incident_case, group, target


@pytest.mark.parametrize("phase", ["NewAdmission", "Owned"])
@pytest.mark.parametrize(
    "operation", ["create", "start", "device-allow", "deadline-anchor", "deadline-timer"]
)
def test_incident_denies_launch_even_caller_selected_owned_phase(h, quarantined, phase, operation):
    _, _, target = quarantined
    before = accounting(h)
    response = post(h, request(target, phase=phase, operation=operation))
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "ServingIncidentQuarantined"
    assert accounting(h) == before


@pytest.mark.parametrize(
    "operation",
    [
        "state",
        "kill",
        "terminate",
        "delete",
        "device-deny",
        "deadline-stop-anchor",
        "deadline-stop-timer",
        "deadline-stop-helper",
    ],
)
def test_incident_keeps_owned_cleanup_reads_without_grant_or_refund(h, quarantined, operation):
    _, _, target = quarantined
    before = accounting(h)
    result = post(h, request(target, phase="Owned", operation=operation))
    assert result.status_code == 200, result.text
    assert not result.json()["execution_enabled"]
    assert not result.json()["physical_release_verified"]
    assert accounting(h) == before


@pytest.mark.parametrize("operation", ["deadline-helper"])
def test_incident_also_denies_starting_new_helper(h, quarantined, operation):
    assert post(h, request(quarantined[2], phase="Owned", operation=operation)).status_code == 409


@pytest.mark.parametrize("contract", [program, member], ids=["program", "member"])
def test_incident_denies_pre_custody_preparation(h, quarantined, contract):
    target = replace(quarantined[2], allocation_binding_profile="intent-v2", spec_sha256="0" * 64)
    value = dict(
        profile=contract.PROFILE,
        nonce=str(uuid4()),
        reference=binding_reference(target),
        operation="create",
        phase="NewAdmission",
    )
    contract.request(value)
    result = h.client.post(
        contract.PATH, json=value, headers={"Authorization": "Bearer " + h.operator}
    )
    assert result.status_code == 409, result.text
    assert result.json()["error"]["code"] == "ServingIncidentQuarantined"


@pytest.mark.parametrize("change", ["namespace", "project", "tenant", "name", "epoch"])
def test_physical_node_scope_not_tenant_project_namespace_or_alias(h, quarantined, change):
    _, group, _ = quarantined
    runtime = copy.deepcopy(group["binding"]["user_runtime"])
    if change == "namespace":
        runtime["namespace"] = dict(name="another-workload", uid=str(uuid4()))
    elif change == "name":
        for node in runtime["nodes"]:
            node["name"] = "another-" + node["name"]
    else:
        runtime[change + "_id"] = str(uuid4())
    with h.db.uow() as u:
        view = u.serving_incidents.launch_quarantine(runtime)
        assert view["blocked"] and view["blocking_incidents"] == 1
        assert "incident_id" not in view and "group_id" not in view and "tenant_id" not in view
        assert not view["native_fence_verified"] and not view["device_reaccepted"]
        with pytest.raises(Problem, match="ServingIncidentQuarantined"):
            u.serving_incidents.require_launch_allowed(runtime)


@pytest.mark.parametrize("change", ["cluster", "nodes", "one-overlap"])
def test_scope_is_bounded_and_any_overlapping_node_is_quarantined(h, quarantined, change):
    runtime = copy.deepcopy(quarantined[1]["binding"]["user_runtime"])
    if change == "cluster":
        runtime["cluster_uid"] = str(uuid4())
    else:
        for node in runtime["nodes"][: 1 if change == "one-overlap" else 2]:
            node["uid"] = str(uuid4())
    with h.db.uow() as u:
        assert u.serving_incidents.launch_quarantine(runtime)["blocked"] == (
            change == "one-overlap"
        )


def test_immutable_intake_survives_service_restart_and_stale_plan_without_financial_change(
    h, quarantined
):
    case, group, _ = quarantined
    before = accounting(h)
    with h.db.uow() as u:
        u.serving_groups.event(group["id"], "TESTLaterObservation", dict(test=True))
        u.commit()
    view = ServingIncidentService(h.db.uow).read(h.operator, case[0]["id"])
    assert not view["incident_current"] and view["launch_quarantine"]["blocked"]
    assert not view["fencing_verified"] and not view["device_reaccepted"]
    assert accounting(h) == before


def test_audit_failure_rolls_back_quarantine_with_intake(h, incident_case, monkeypatch):
    def fail(*args):
        raise RuntimeError("TEST audit failure")

    monkeypatch.setattr(Operations, "audit", fail)
    before = accounting(h)
    with pytest.raises(RuntimeError, match="TEST audit failure"):
        intake(h, incident_case)
    group = group_row(h, incident_case[0])
    with h.db.uow() as u:
        assert not u.serving_incidents.launch_quarantine(group["binding"]["user_runtime"])[
            "blocked"
        ]
    assert accounting(h) == before


def second(h, case, *, prepare=True, name="second"):
    # Extra synthetic TEST capacity isolates the launch gate. No Unknown
    # reservation is released or aliased; no actual physical capacity is claimed.
    query(h, "UPDATE control.quota_buckets SET gpu_cap=8 WHERE gpu_cap=2")
    response = create(h, key=name + "-create")
    assert response.status_code == 201, response.text
    row = response.json()
    response = reserve(h, row, key=name + "-reserve")
    assert response.status_code == 200, response.text
    original = group_row(h, case[0])
    bound = {k: v for k, v in original["binding"].items() if k != "user_runtime"}
    runtime = copy.deepcopy(original["binding"]["user_runtime"])
    runtime.pop("attempt_id", None)
    runtime.pop("deadline", None)
    now = datetime.now(UTC)
    runtime.update(
        revision_sha256=row["plan"]["revision_sha256"],
        issued_at=(now - timedelta(seconds=1)).isoformat(),
        expires_at=(now + timedelta(minutes=5)).isoformat(),
    )
    if prepare:
        ServingGroupService(h.db.uow).prepare(
            h.token, row["id"], 2, bound, name + "-prepare", user_runtime=runtime
        )
    return row, bound, runtime


@pytest.fixture
def staged_case(h, route_case, request):
    # Prepare independent groups BEFORE any native dispatch becomes Unknown.
    # Existing CreditExposureUncertain is neither patched nor SQL-cleared.
    from test_serving_deployments import stop

    row, route, api, _, manager, worker = route_case
    service = ServingIncidentService(h.db.uow)
    initial = (row, api, None, service, None, None)
    mode = getattr(request, "param", "pending")
    other = second(h, initial, prepare=mode != "reserved")
    third = second(h, initial, name="third") if mode == "delete" else None
    manager.register(h.operator, row["id"], route, 0, "register")
    manager.start(h.token, row["id"], 3, "start")
    assert worker.once()
    assert stop(h, row, revision=4).status_code == 200
    assert worker.once()
    revision = query(
        h, "SELECT revision FROM control.serving_deployments WHERE id=%s", (row["id"],)
    )[0]["revision"]
    plan = service.read(h.operator, row["id"])
    body = dict(
        plan_sha256=plan["plan_sha256"],
        policy="operator-borne-unmeasured-usage/v1",
        reason="TEST original data unavailable",
    )
    return dict(case=(row, api, revision, service, plan, body), other=other, third=third)


@pytest.mark.parametrize("staged_case", ["reserved"], indirect=True)
def test_new_group_prepare_on_quarantined_nodes_rolls_back_before_replacement_accounting(
    h, staged_case
):
    row, bound, runtime = staged_case["other"]
    intake(h, staged_case["case"])
    before = accounting(h)
    with pytest.raises(Problem, match="ServingIncidentQuarantined"):
        ServingGroupService(h.db.uow).prepare(
            h.token, row["id"], 2, bound, "second-prepare", user_runtime=runtime
        )
    assert accounting(h) == before
    assert not query(
        h, "SELECT id FROM control.serving_groups WHERE deployment_id=%s", (row["id"],)
    )


def test_prepared_group_worker_skips_quarantined_create_without_claim_or_runtime_call(
    h, staged_case
):
    row, bound, _ = staged_case["other"]
    intake(h, staged_case["case"])
    before = accounting(h)
    api = Cluster(bound)
    from gpu_platform.adapters.lws_runtime import LwsRuntime

    worker = ServingGroupWorker(h.db.uow, LwsRuntime(api), FixtureLaunch())
    assert not worker.once()
    assert not api.calls and accounting(h) == before
    assert group_row(h, row)["state"] == "Pending"


@pytest.mark.parametrize("staged_case", ["delete"], indirect=True)
def test_quarantined_create_does_not_starve_another_groups_delete(h, staged_case):
    from test_serving_deployments import stop

    pending, _, _ = staged_case["other"]
    running, _, _ = staged_case["third"]

    class LifecycleFixture:
        # Synthetic object receipts only; never node or physical return proof.
        def __init__(self):
            self.calls = []

        def create(self, group):
            self.calls.append("Create")
            return dict(lws_uid=str(uuid4()))

        def delete(self, group):
            self.calls.append("Delete")
            return dict(api_absent=True)

    runtime = LifecycleFixture()
    worker = ServingGroupWorker(h.db.uow, runtime, FixtureLaunch())
    worker.candidates = lambda: [group_row(h, running)]
    assert worker.once()
    intake(h, staged_case["case"])
    revision = query(
        h, "SELECT revision FROM control.serving_deployments WHERE id=%s", (running["id"],)
    )[0]["revision"]
    assert stop(h, running, revision=revision).status_code == 200
    worker.candidates = lambda: [group_row(h, pending), group_row(h, running)]
    assert worker.once()
    assert group_row(h, pending)["state"] == "Pending"
    assert group_row(h, running)["state"] == "ApiAbsent"
    assert runtime.calls == ["Create", "Delete"]


def second_route(h, staged):
    from gpu_platform.adapters.user_serving_catalog import (
        RegisteredUserLwsRuntime,
        UserServingCatalog,
    )
    from gpu_platform.application.user_serving_routes import (
        RegisteredUserServingWorker,
        UserServingRouteService,
    )
    from test_user_lws_runtime import configured
    from test_user_serving import draft

    row, bound, _ = staged["other"]
    group = group_row(h, row)
    api, route = configured(group, draft(h)["spec"], datetime.now(UTC))
    catalog = UserServingCatalog({bound["cluster_uid"]: api})
    manager = UserServingRouteService(h.db.uow, catalog)
    manager.register(h.operator, row["id"], route, 0, "second-route")
    runtime = RegisteredUserLwsRuntime(h.db.uow, catalog)
    worker = RegisteredUserServingWorker(h.db.uow, runtime, authority=runtime)
    return row, api, manager, worker


def test_official_start_rejects_new_intent_after_intake(h, staged_case):
    row, api, manager, worker = second_route(h, staged_case)
    intake(h, staged_case["case"])
    before, calls = accounting(h), len(api.calls)
    with pytest.raises(Problem, match="ServingIncidentQuarantined"):
        manager.start(h.token, row["id"], 3, "second-start")
    assert not worker.once() and len(api.calls) == calls
    assert not manager.get(h.token, row["id"])["start_requested"]
    assert accounting(h) == before


def test_registered_worker_skips_previous_start_but_preserves_historical_replay(h, staged_case):
    row, api, manager, worker = second_route(h, staged_case)
    assert manager.start(h.token, row["id"], 3, "second-start")["start_requested"]
    intake(h, staged_case["case"])
    before, calls = accounting(h), len(api.calls)
    assert manager.start(h.token, row["id"], 3, "second-start")["start_requested"]
    assert not worker.once() and len(api.calls) == calls
    assert accounting(h) == before and group_row(h, row)["state"] == "Pending"


def test_intake_node_lock_serializes_with_another_group_launch_read(h, incident_case):
    runtime = group_row(h, incident_case[0])["binding"]["user_runtime"]
    entered, finish = Event(), Event()

    def hold_launch_read():
        with h.db.uow() as u:
            assert not u.serving_incidents.launch_quarantine(runtime)["blocked"]
            entered.set()
            assert finish.wait(10)

    with ThreadPoolExecutor(max_workers=2) as pool:
        reader = pool.submit(hold_launch_read)
        assert entered.wait(10)
        request_future = pool.submit(intake, h, incident_case)
        try:
            with pytest.raises(TimeoutError):
                request_future.result(timeout=0.1)
        finally:
            finish.set()
        reader.result(timeout=10)
        request_future.result(timeout=10)
    with h.db.uow() as u:
        assert u.serving_incidents.launch_quarantine(runtime)["blocked"]
