"""Actual fresh PG/API retirement. Cleared-node views below are TEST ONLY.

No fixture clears an incident, proves host termination or refunds exposure.
"""

from concurrent.futures import ThreadPoolExecutor, TimeoutError
from dataclasses import replace
from threading import Event
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.adapters.postgres.serving_incidents import ServingIncidents
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.domain.models import Problem
from gpu_platform_agent.runtime_permission_reader import binding_reference
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_contracts.serving_incidents import EVENT, pending_authority
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_member_preparation as member
from gpu_platform_evidence import runtime_member_resolution as resolution
from gpu_platform_evidence import runtime_program_preparation as program
from gpu_platform_evidence import runtime_sandbox_preparation as sandbox
from test_administration import ALICE, OPERATOR, membership, principal
from test_incident_launch_quarantine import intake
from test_incident_launch_quarantine import quarantined as quarantined
from test_incident_launch_quarantine import staged_case as staged_case
from test_quota_accounting import query
from test_runtime_permission_api import post, request
from test_serving_groups import group_row
from test_serving_incident_scope import replan_body, sources
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case


@pytest.fixture
def node_gate_not_blocked(monkeypatch):
    # Model only the future node gate decision. No SQL update, actual
    # readmission, maintenance success or incident closure is manufactured.
    monkeypatch.setattr(ServingIncidents, "require_launch_allowed", lambda *_: None)


def view(h, row):
    return ServingIncidentService(h.db.uow).read(h.operator, row["id"])


def test_retirement_is_original_immutable_request_not_current_plan_or_financial_decision(
    h, incident_case
):
    row, _, _, _, plan, _ = incident_case
    before = accounting(h)
    assert not plan["execution_retirement"]["retired"]
    assert plan["execution_retirement"]["incident_id"] is None
    assert plan["execution_retirement"]["incident_request_sha256"] is None
    original = intake(h, incident_case)
    result = view(h, row)
    retirement = result["execution_retirement"]
    assert retirement == dict(
        profile="incident-execution-retirement/v1",
        group_id=str(original["target"]["group_id"]),
        attempt_id=str(original["target"]["attempt_id"]),
        retired=True,
        incident_id=original["id"],
        incident_request_sha256=digest(original),
        native_fence_verified=False,
        device_reaccepted=False,
    )
    assert result["plan_sha256"] == plan["plan_sha256"]
    assert all(result[k] is v for k, v in pending_authority().items())
    assert accounting(h) == before


@pytest.mark.parametrize(
    ("phase", "operation"),
    [
        (phase, operation)
        for phase in ("NewAdmission", "Owned")
        for operation in ("create", "start", "device-allow", "deadline-anchor", "deadline-timer")
    ]
    + [("Owned", "deadline-helper")],
)
def test_original_attempt_denial_survives_future_node_readmission(
    h, quarantined, node_gate_not_blocked, phase, operation
):
    before = accounting(h)
    response = post(h, request(quarantined[2], phase=phase, operation=operation))
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "ServingIncidentQuarantined"
    assert "원래 사고 실행" in response.json()["error"]["message"]
    assert response.headers["cache-control"] == "no-store"
    assert accounting(h) == before


@pytest.mark.parametrize(
    "operation",
    [
        "state",
        "terminate",
        "kill",
        "delete",
        "device-deny",
        "deadline-stop-anchor",
        "deadline-stop-timer",
        "deadline-stop-helper",
    ],
)
def test_retired_attempt_keeps_exact_owned_cleanup_with_current_auth_and_no_refund(
    h, quarantined, node_gate_not_blocked, operation
):
    before = accounting(h)
    response = post(h, request(quarantined[2], phase="Owned", operation=operation))
    assert response.status_code == 200, response.text
    assert response.json()["permission_current"] is True
    assert not response.json()["execution_enabled"]
    assert not response.json()["physical_release_verified"]
    assert accounting(h) == before


@pytest.mark.parametrize("contract", [program, member, sandbox, resolution])
def test_retirement_also_denies_all_pre_custody_member_and_program_selection(
    h, quarantined, node_gate_not_blocked, contract
):
    target = replace(quarantined[2], allocation_binding_profile="intent-v2", spec_sha256="0" * 64)
    ref = binding_reference(target)
    if contract in (sandbox, resolution):
        ref = {
            k: v
            for k, v in ref.items()
            if k
            in {
                "target_sha256",
                "binding_sha256",
                "group_id",
                "attempt_id",
                "generation",
                "rank",
                "cluster_uid",
                "node_uid",
                "boot_id",
                "pod_uid",
                "start_before",
                "deadline",
            }
        }
    if contract is resolution:
        ref = {k: ref[k] for k in resolution.SELECTOR_FIELDS}
    body = dict(
        profile=contract.PROFILE,
        nonce=str(uuid4()),
        reference=ref,
        operation="create",
        phase="NewAdmission",
    )
    contract.request(body)
    before = accounting(h)
    response = h.client.post(
        contract.PATH, json=body, headers={"Authorization": "Bearer " + h.operator}
    )
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "ServingIncidentQuarantined"
    assert accounting(h) == before


def test_source_rotation_replan_and_service_restart_never_replace_original_retirement(
    h, quarantined
):
    case, group, _ = quarantined
    row, _, revision, service, _, _ = case
    original = view(h, row)["execution_retirement"]
    before = accounting(h)
    sources(h, row)
    assert not view(h, row)["incident_current"]
    body = replan_body(service, h, row, view(h, row)["incident"])
    replacement = service.replan(h.operator, row["id"], body, revision, "current-source")
    restarted = ServingIncidentService(h.db.uow).read(h.operator, row["id"])
    assert replacement["request_revision"] == 2
    assert digest(replacement) != original["incident_request_sha256"]
    assert restarted["incident_current"]
    assert restarted["execution_retirement"] == original
    with h.db.uow() as u:
        u.serving_groups.event(group["id"], "TESTLaterRecoveryObservation", dict(TEST=True))
        u.commit()
    stale = view(h, row)
    assert not stale["incident_current"] and stale["execution_retirement"] == original
    assert accounting(h) == before


def test_retirement_does_not_ban_another_attempt_on_same_nodes(
    h, staged_case, node_gate_not_blocked
):
    original = staged_case["case"]
    other = group_row(h, staged_case["other"][0])
    intake(h, original)
    before = accounting(h)
    with h.db.uow() as u:
        assert not u.serving_incidents.execution_retirement(other)["retired"]
        u.serving_incidents.require_runtime_launch_allowed(other)
        with pytest.raises(Problem, match="ServingIncidentQuarantined"):
            u.serving_incidents.require_runtime_launch_allowed(group_row(h, original[0]))
    target = RuntimeTarget.from_group(
        other,
        allocation_id=str(uuid4()),
        generation=1,
        rank=0,
        boot_id=str(uuid4()),
        pod_uid=str(uuid4()),
        container_id="1" * 64,
        spec_sha256="a" * 64,
        allocation_sha256="b" * 64,
    )
    # Owned read of a TEST prepared group, NOT NewAdmission/native authority.
    response = post(h, request(target, operation="create", phase="Owned"))
    assert response.status_code == 200, response.text
    assert not response.json()["execution_enabled"]
    assert accounting(h) == before


def test_active_node_quarantine_still_protects_other_nonretired_attempt(h, staged_case):
    original = staged_case["case"]
    other = group_row(h, staged_case["other"][0])
    intake(h, original)
    with h.db.uow() as u:
        assert not u.serving_incidents.execution_retirement(other)["retired"]
        with pytest.raises(Problem, match="ServingIncidentQuarantined"):
            u.serving_incidents.require_runtime_launch_allowed(other)


@pytest.mark.parametrize("loss", ["admin", "membership"])
def test_cleanup_requires_project_permission_and_incident_read_requires_current_tenant_admin(
    h, quarantined, loss
):
    if loss == "admin":
        assert principal(h, target=ALICE, disabled=False, admin=True).status_code == 200
        response = principal(
            h, target=OPERATOR, disabled=False, admin=False, token=h.token, key="revoke-admin"
        )
    else:
        response = membership(h, target=OPERATOR, active=False)
    assert response.status_code == 200, response.text
    before = accounting(h)
    assert post(h, request(quarantined[2], phase="Owned", operation="kill")).status_code in {
        403,
        404,
    }
    view_response = h.client.get(
        f"/api/v1/user-serving-deployments/{quarantined[0][0]['id']}/incident",
        headers={"Authorization": "Bearer " + h.operator},
    )
    if loss == "admin":
        assert view_response.status_code == 403
    else:
        # Existing tenant-admin incident cleanup is independent of project
        # membership; it is NOT the native execution/cleanup permission API.
        assert view_response.status_code == 200
        assert view_response.json()["execution_retirement"]["retired"]
        assert not view_response.json()["fencing_verified"]
    assert accounting(h) == before


def test_intake_audit_rollback_leaves_no_retirement_then_retry_retires(
    h, incident_case, monkeypatch
):
    before = accounting(h)
    with monkeypatch.context() as patch:

        def fail(*_):
            raise RuntimeError("TEST unavailable audit")

        patch.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError, match="TEST unavailable audit"):
            intake(h, incident_case)
    assert not view(h, incident_case[0])["execution_retirement"]["retired"]
    assert not query(h, "SELECT 1 FROM control.serving_group_events WHERE kind=%s", (EVENT,))
    original = intake(h, incident_case)
    assert view(h, incident_case[0])["execution_retirement"]["incident_id"] == original["id"]
    assert accounting(h) == before


def test_intake_commit_serializes_with_runtime_read_without_transient_retirement_gap(
    h, incident_case, monkeypatch, node_gate_not_blocked
):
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
    entered, finish, read_started = Event(), Event(), Event()
    audit = Operations.audit

    def paused_audit(self, *args):
        audit(self, *args)
        if args[2].startswith("user-serving.incident-request:"):
            entered.set()
            assert finish.wait(10)

    monkeypatch.setattr(Operations, "audit", paused_audit)
    before = accounting(h)

    def read():
        read_started.set()
        return post(h, request(target, phase="Owned", operation="create"))

    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = pool.submit(intake, h, incident_case)
        assert entered.wait(10)
        reading = pool.submit(read)
        try:
            assert read_started.wait(10)
            with pytest.raises(TimeoutError):
                reading.result(timeout=0.1)
        finally:
            finish.set()
        pending.result(timeout=10)
        result = reading.result(timeout=10)
    assert result.status_code == 409, result.text
    assert result.json()["error"]["code"] == "ServingIncidentQuarantined"
    assert accounting(h) == before
