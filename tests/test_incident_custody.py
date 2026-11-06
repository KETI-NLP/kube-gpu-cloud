"""Fresh /tmp PG/API; TEST terminal references are never host/fence authority."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
import typer
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.adapters.postgres.serving_incidents import ServingIncidents
from gpu_platform.application.serving_incident_custody import ServingIncidentCustodyService
from gpu_platform.application.serving_incident_resolution import ServingIncidentResolutionService
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.domain.models import Problem
from gpu_platform_cli.serving import register_serving_cli
from gpu_platform_client.client import Client
from gpu_platform_contracts.incident_custody import EVENT, PROFILE, IncidentCustodyInput
from gpu_platform_contracts.serving_incidents import pending_authority
from gpu_platform_evidence import digest
from pydantic import ValidationError
from test_administration import ALICE, principal
from test_quota_accounting import query
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case
from typer.testing import CliRunner


def manifest(target):
    terminal = dict(
        event="NativeExecutionCredentialsClosed",
        original_FDs_closed=True,
        original_namespace_restored=True,
        bootstrap_journal_prepared=True,
        no_runtime_attempt=True,
        no_S1_or_GPU_effects=False,
        normal_route_restoration_checked=False,
        private_credentials_removed=True,
        native_root_preserved=True,
        authority=False,
    )
    return dict(
        profile=PROFILE,
        **{k: target[k] for k in ("cluster_uid", "group_id", "attempt_id")},
        nodes=[
            dict(
                node=node,
                boot_id=str(uuid4()),
                native_attempt_id=str(uuid4()),
                bootstrap_ready_sha256="a" * 64,
                prepared_template_sha256="b" * 64,
                S1_metadata_sha256="c" * 64,
                S1_metadata_bytes=12288,
                S1_header_sha256="d" * 64,
                S1_head="e" * 64,
                terminal_artifact_sha256="f" * 64,
                terminal_exit_code=0,
                terminal=terminal,
            )
            for node in target["nodes"]
        ],
    )


@pytest.fixture
def custody_case(h, incident_case):
    row, api, revision, manager, plan, values = incident_case
    original = manager.request(h.operator, row["id"], values, revision, "incident")
    body = dict(
        incident_id=original["id"],
        request_sha256=digest(original),
        plan_sha256=plan["plan_sha256"],
        custody=manifest(plan["target"]),
        reason="TEST retained forensic references; no raw-byte or host proof",
    )
    return row, api, revision, ServingIncidentCustodyService(h.db.uow), plan, body


def test_custody_is_atomic_immutable_historical_references_not_host_or_release(h, custody_case):
    row, api, revision, service, plan, body = custody_case
    before, calls = accounting(h), list(api.calls)
    assert service.read(h.operator, row["id"])["custody"] is None
    result = service.retain(h.operator, row["id"], body, revision, "custody")
    assert result["state"] == "ForensicReferencesRetained"
    assert result["historical_reference_only"] and not result["artifact_bytes_verified"]
    assert result["custody"] == body["custody"] and result["custody_sha256"] == digest(
        body["custody"]
    )
    assert all(result[k] is v for k, v in pending_authority().items())
    assert service.read(h.operator, row["id"])["target_snapshot_current"]
    assert (
        ServingIncidentService(h.db.uow).read(h.operator, row["id"])["plan_sha256"]
        == plan["plan_sha256"]
    )
    assert accounting(h) == before and api.calls == calls
    with pytest.raises(Problem):
        ServingIncidentResolutionService(h.db.uow, None).read(h.operator, row["id"])
    assert (
        accounting(h) == before
    )  # Forensics do not satisfy missing positive control/reacceptance.
    with pytest.raises(psycopg.Error):
        query(h, "UPDATE control.serving_group_events SET body='{}' WHERE kind=%s", (EVENT,))
    with pytest.raises(psycopg.Error):
        query(h, "DELETE FROM control.serving_group_events WHERE kind=%s", (EVENT,))


def test_custody_requires_existing_original_intake_not_a_new_fence(h, incident_case):
    row, _, revision, _, plan, _ = incident_case
    body = dict(
        incident_id=str(uuid4()),
        request_sha256="a" * 64,
        plan_sha256=plan["plan_sha256"],
        custody=manifest(plan["target"]),
        reason="TEST",
    )
    before = accounting(h)
    service = ServingIncidentCustodyService(h.db.uow)
    with pytest.raises(Problem, match="IncidentCustodyChanged"):
        service.retain(h.operator, row["id"], body, revision, "custody")
    assert service.read(h.operator, row["id"])["custody"] is None
    assert (
        accounting(h) == before
        and not ServingIncidentService(h.db.uow).read(h.operator, row["id"])[
            "execution_retirement"
        ]["retired"]
    )


def test_replan_keeps_original_custody_references_historical_and_immutable(h, custody_case):
    row, _, revision, service, _, body = custody_case
    original = service.retain(h.operator, row["id"], body, revision, "custody")
    manager = ServingIncidentService(h.db.uow)
    with h.db.uow() as u:
        u.serving_groups.event(body["custody"]["group_id"], "TESTChangedCut", {})
        u.commit()
    view = manager.read(h.operator, row["id"])
    values = dict(
        incident_id=body["incident_id"],
        previous_request_sha256=body["request_sha256"],
        plan_sha256=view["plan_sha256"],
        policy=view["policy"],
        reason="TEST changed target",
    )
    before = accounting(h)
    manager.replan(h.operator, row["id"], values, revision, "replan")
    after = service.read(h.operator, row["id"])
    assert after["custody"] == original and not after["target_snapshot_current"]
    assert accounting(h) == before


@pytest.mark.parametrize(
    "fault", ["group", "attempt", "cluster", "node", "rank", "revision", "request", "plan"]
)
def test_wrong_target_or_stale_cut_cannot_retain_or_touch_accounting(h, custody_case, fault):
    row, _, revision, service, _, original = custody_case
    body = copy.deepcopy(original)
    if fault in {"group", "attempt", "cluster"}:
        body["custody"][fault + "_id" if fault != "cluster" else "cluster_uid"] = str(uuid4())
    elif fault == "node":
        body["custody"]["nodes"][0]["node"]["uid"] = str(uuid4())
    elif fault == "rank":
        body["custody"]["nodes"][1]["node"]["rank"] = 9
    elif fault == "revision":
        revision -= 1
    elif fault == "request":
        body["request_sha256"] = "0" * 64
    else:
        body["plan_sha256"] = "0" * 64
    before = accounting(h)
    with pytest.raises(Problem):
        service.retain(h.operator, row["id"], body, revision, "wrong")
    assert accounting(h) == before and service.read(h.operator, row["id"])["custody"] is None


@pytest.mark.parametrize("same", [True, False])
def test_concurrent_retention_one_event_and_no_duplicate_financial_changes(h, custody_case, same):
    row, _, revision, service, _, body = custody_case
    before = accounting(h)

    def retain(index):
        try:
            return h.db.run(
                lambda: service.retain(
                    h.operator, row["id"], body, revision, "same" if same else str(index)
                )
            )
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=4) as workers:
        results = list(workers.map(retain, range(4)))
    successes = [r for r in results if isinstance(r, dict)]
    assert len(successes) == (4 if same else 1) and all(r == successes[0] for r in successes)
    assert all(isinstance(r, dict) or r == "IncidentCustodyChanged" for r in results)
    assert len(query(h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (EVENT,))) == 1
    assert accounting(h) == before


def test_audit_failure_rolls_back_event_and_operation_then_explicit_restart(
    h, custody_case, monkeypatch
):
    row, _, revision, service, _, body = custody_case
    before = accounting(h)

    def fail(*_):
        raise RuntimeError("TEST audit unavailable")

    with monkeypatch.context() as patch:
        patch.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError):
            service.retain(h.operator, row["id"], body, revision, "custody")
    assert not query(h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (EVENT,))
    assert not query(
        h,
        "SELECT * FROM control.idempotency WHERE action=%s",
        (f"user-serving.incident-custody:{row['id']}",),
    )
    assert accounting(h) == before
    assert (
        ServingIncidentCustodyService(h.db.uow).retain(
            h.operator, row["id"], body, revision, "custody"
        )["state"]
        == "ForensicReferencesRetained"
    )


def test_lost_reply_restart_replay_current_revocation_and_target_drift(
    h, custody_case, monkeypatch
):
    row, _, revision, service, _, body = custody_case
    original = service.retain(
        h.operator, row["id"], body, revision, "custody"
    )  # committed reply considered lost
    before = accounting(h)
    restarted = ServingIncidentCustodyService(h.db.uow)
    with h.db.uow() as u:
        u.serving_groups.event(original["custody"]["group_id"], "TESTLaterRuntimeEvent", {})
        u.commit()
    assert restarted.retain(h.operator, row["id"], body, revision, "custody") == original
    view = restarted.read(h.operator, row["id"])
    assert view["custody"] == original and not view["target_snapshot_current"]
    with pytest.raises(Problem, match="IdempotencyConflict"):
        restarted.retain(
            h.operator, row["id"], dict(body, reason="TEST changed"), revision, "custody"
        )
    assert accounting(h) == before
    query(
        h, "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE policy_admin"
    )
    with pytest.raises(Problem):
        restarted.retain(h.operator, row["id"], body, revision, "custody")
    with pytest.raises(Problem):
        restarted.read(h.operator, row["id"])
    assert accounting(h) == before


def test_custodian_contributes_to_existing_independent_reviewer_separation(h, custody_case):
    row, _, revision, service, _, body = custody_case
    assert principal(h, target=ALICE, disabled=False, admin=True).status_code == 200
    receipt = service.retain(h.token, row["id"], body, revision, "alice-custody")
    with h.db.uow() as u:
        group = u.serving_groups.by_id(receipt["custody"]["group_id"])
        assert str(ALICE) in u.serving_incidents.resolution_contributors(group)


def test_current_fields_never_promote_historical_boot_or_resolved_views(
    h, custody_case, monkeypatch
):
    row, _, revision, service, _, body = custody_case
    # Valid but unverified historical boot IDs are references, NOT current boot proof.
    result = service.retain(h.operator, row["id"], body, revision, "custody")
    assert service.read(h.operator, row["id"])["target_snapshot_current"]
    monkeypatch.setattr(ServingIncidents, "resolution", lambda *_: dict(body={"TEST": "resolved"}))
    view = service.read(h.operator, row["id"])
    assert view["custody"] == result and not view["target_snapshot_current"]
    assert not view["artifact_bytes_verified"] and all(
        view[k] is v for k, v in pending_authority().items()
    )


def test_HTTP_client_CLI_exact_cas_private_reads_and_no_authority_flags(h, custody_case, tmp_path):
    row, _, revision, service, _, body = custody_case
    path = f"/api/v1/user-serving-deployments/{row['id']}/incident/custody"
    headers = {"Authorization": "Bearer " + h.operator}
    assert h.client.get(path, headers=h.headers).status_code == 403
    assert h.client.post(path, json=body, headers=headers).status_code == 428
    exact = {**headers, "If-Match": f'"{revision}"', "Idempotency-Key": "http"}
    assert (
        h.client.post(path, json=dict(body, fencing_verified=True), headers=exact).status_code
        == 422
    )
    cli = typer.Typer()
    register_serving_cli(
        cli,
        lambda _: Client("http://testserver", h.operator, transport=h.client._transport),
        lambda v: typer.echo(json.dumps(v)),
    )
    evidence = tmp_path / "TEST-custody.json"
    evidence.write_text(json.dumps(body))
    args = [
        "serving",
        "incident-custody-retain",
        row["id"],
        str(evidence),
        "--revision",
        str(revision),
        "--key",
        "cli",
    ]
    runner = CliRunner()
    result = runner.invoke(cli, args)
    assert result.exit_code == 0, result.output
    receipt = json.loads(result.output)
    assert not receipt["reservation_released"]
    replay = runner.invoke(cli, args)
    assert replay.exit_code == 0 and json.loads(replay.output) == receipt
    view = runner.invoke(cli, ["serving", "incident-custody", row["id"]])
    assert view.exit_code == 0
    assert json.loads(view.output)["custody"] == receipt
    response = h.client.get(path, headers=headers)
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["custody"] == service.read(h.operator, row["id"])["custody"]


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate-node",
        "duplicate-native",
        "rank-order",
        "nonzero-exit",
        "bool-exit",
        "active",
        "unremoved",
        "authority",
        "no-S1-effects",
        "extra",
        "bad-sha",
        "oversize",
    ],
)
def test_bounded_reference_contract_rejects_wrong_shape_not_just_fixture_tags(fault):
    nodes = [
        dict(name="test-node-" + str(i), uid=str(uuid4()), rank=i, architecture="amd64")
        for i in range(2)
    ]
    target = dict(
        cluster_uid=str(uuid4()), group_id=str(uuid4()), attempt_id=str(uuid4()), nodes=nodes
    )
    body = dict(
        incident_id=str(uuid4()),
        request_sha256="a" * 64,
        plan_sha256="b" * 64,
        custody=manifest(target),
        reason="TEST",
    )
    n = body["custody"]["nodes"]
    if fault == "duplicate-node":
        n[1]["node"]["uid"] = n[0]["node"]["uid"]
    elif fault == "duplicate-native":
        n[1]["native_attempt_id"] = n[0]["native_attempt_id"]
    elif fault == "rank-order":
        n.reverse()
    elif fault in {"nonzero-exit", "bool-exit"}:
        n[0]["terminal_exit_code"] = 1 if fault == "nonzero-exit" else False
    elif fault == "active":
        n[0]["terminal"]["no_runtime_attempt"] = False
    elif fault == "unremoved":
        n[0]["terminal"]["private_credentials_removed"] = False
    elif fault == "authority":
        n[0]["terminal"]["authority"] = True
    elif fault == "no-S1-effects":
        n[0]["terminal"]["no_S1_or_GPU_effects"] = True
    elif fault == "extra":
        n[0]["token"] = "TEST-secret-field-forbidden"
    elif fault == "bad-sha":
        n[0]["S1_metadata_sha256"] = "not-a-hash"
    else:
        n[0]["S1_metadata_bytes"] = 1048577
    with pytest.raises(ValidationError):
        IncidentCustodyInput.model_validate(body)
