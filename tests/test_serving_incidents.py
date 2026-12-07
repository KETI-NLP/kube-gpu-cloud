"""Real fresh PG/API incident intake; synthetic LWS is not a fence authority."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.domain.models import Problem
from gpu_platform_contracts.serving_incidents import POLICY, pending_authority
from gpu_platform_evidence import digest
from test_quota_accounting import query
from test_serving_deployments import stop
from test_serving_groups import group_row
from test_user_serving_routes import route_case as route_case


@pytest.fixture
def incident_case(h, route_case):
    row, route, api, _, manager, worker = route_case
    manager.register(h.operator, row["id"], route, 0, "register")
    manager.start(h.token, row["id"], 3, "start")
    assert worker.once()
    assert stop(h, row, revision=4).status_code == 200
    assert worker.once()
    assert group_row(h, row)["state"] == "ApiAbsent"
    revision = query(
        h, "SELECT revision FROM control.serving_deployments WHERE id=%s", (row["id"],)
    )[0]["revision"]
    service = ServingIncidentService(h.db.uow)
    plan = service.read(h.operator, row["id"])
    body = dict(
        plan_sha256=plan["plan_sha256"], policy=POLICY, reason="TEST original data unavailable"
    )
    return row, api, revision, service, plan, body


def accounting(h):
    return {
        table: query(h, f"SELECT * FROM control.{table} ORDER BY 1")
        for table in (
            "reservations",
            "quota_buckets",
            "credit_holds",
            "credit_postings",
            "credit_costs",
            "usage_intervals",
            "ledger",
            "serving_commands",
            "serving_settlements",
            "serving_deployments",
            "attempts",
        )
    }


def test_current_plan_and_immutable_intent_never_refund_or_launch(h, incident_case):
    row, api, revision, service, plan, body = incident_case
    before, calls = accounting(h), len(api.calls)
    assert plan["plan_sha256"] == digest(plan["target"])
    assert plan["target"]["lws_uid"] == str(group_row(h, row)["lws_uid"])
    assert plan["target"]["reservation"]["gpu"] == 2
    assert not plan["device_scope_resolved"] and plan["incident"] is None
    assert set(plan["required_evidence"]) == {
        "independent-current-launch-fence",
        "positive-runtime-termination",
        "device-identity-and-ownership-reacceptance",
        "current-independent-central-review",
    }
    result = service.request(h.operator, row["id"], body, revision, "incident")
    assert result["state"] == "AwaitingFencing"
    for name, value in pending_authority().items():
        assert plan[name] is result[name] is value
    assert accounting(h) == before and len(api.calls) == calls
    after = service.read(h.operator, row["id"])
    assert after["incident"] == result and after["incident_current"]
    assert after["plan_sha256"] == plan["plan_sha256"]
    assert service.request(h.operator, row["id"], body, revision, "incident") == result

    with pytest.raises(Problem, match="ServingIncidentExists"):
        service.request(h.operator, row["id"], body, revision, "other")
    with pytest.raises(psycopg.Error):
        query(
            h, "DELETE FROM control.serving_group_events WHERE kind='LostEvidenceIncidentRequested'"
        )
    with pytest.raises(psycopg.Error):
        query(
            h,
            "UPDATE control.serving_group_events SET body='{}' WHERE kind='LostEvidenceIncidentRequested'",
        )
    assert accounting(h) == before


def test_incident_signed_inventory_is_scoped_and_read_only(h, incident_case):
    row, _, revision, service, plan, body = incident_case
    result = service.request(h.operator, row["id"], body, revision, "incident")
    before = accounting(h)
    params = {"incident_id": result["id"], "lws_uid": plan["target"]["lws_uid"]}
    path = f"/api/v1/serving-deployments/{row['id']}/incident/signed-evidence"

    def get(token, **overrides):
        return h.client.get(
            path, headers={"Authorization": "Bearer " + token}, params=params | overrides
        )

    assert get(h.token).status_code == 403
    assert get(h.operator, incident_id=str(uuid4())).status_code == 409
    assert get(h.operator, lws_uid=str(uuid4())).status_code == 409
    inventory = get(h.operator).json()
    assert inventory["incident_id"] == result["id"]
    assert inventory["ranks"] == [
        dict(rank=i, allocation_heads=[], release_facts=[]) for i in (0, 1)
    ]
    assert inventory["settlement_authorized"] is inventory["physical_return_verified"] is False
    assert accounting(h) == before


@pytest.mark.parametrize("change", ["event", "hold", "revision"])
def test_current_snapshot_change_rejects_stale_intent_without_writes(h, incident_case, change):
    row, _, revision, service, _, body = incident_case
    if change == "event":
        with h.db.uow() as u:
            u.serving_groups.event(
                group_row(h, row)["id"], "TestConcurrentRuntimeObservation", {"TEST": True}
            )
            u.commit()
    elif change == "hold":
        query(
            h,
            "UPDATE control.credit_holds SET unconsumed_microcredits=unconsumed_microcredits+1 WHERE attempt_id=%s",
            (group_row(h, row)["attempt_id"],),
        )
    else:
        revision -= 1
    before = accounting(h)
    with pytest.raises(Problem, match="RevisionMismatch|ServingIncidentPlanChanged"):
        service.request(h.operator, row["id"], body, revision, "incident")
    assert accounting(h) == before
    assert not query(
        h, "SELECT * FROM control.serving_group_events WHERE kind='LostEvidenceIncidentRequested'"
    )


def test_restart_replay_is_historical_and_current_view_detects_changed_target(h, incident_case):
    row, _, revision, service, _, body = incident_case
    result = service.request(h.operator, row["id"], body, revision, "incident")
    restarted = ServingIncidentService(h.db.uow)
    with h.db.uow() as u:
        u.serving_groups.event(group_row(h, row)["id"], "TestLaterObservation", {"TEST": True})
        u.commit()
    assert restarted.request(h.operator, row["id"], body, revision, "incident") == result
    current = restarted.read(h.operator, row["id"])
    assert current["incident"] == result and not current["incident_current"]
    assert not current["fencing_verified"]


@pytest.mark.parametrize("mode", ["same-key", "different-key"])
def test_concurrent_requests_retain_exactly_one_intent(h, incident_case, mode):
    row, _, revision, service, _, body = incident_case
    before = accounting(h)

    def request(index):
        try:
            return h.db.run(
                lambda: service.request(
                    h.operator,
                    row["id"],
                    body,
                    revision,
                    "same" if mode == "same-key" else f"key-{index}",
                )
            )
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=4) as workers:
        values = list(workers.map(request, range(4)))
    successes = [v for v in values if isinstance(v, dict)]
    assert len(successes) == (4 if mode == "same-key" else 1)
    assert all(v == successes[0] for v in successes)
    assert all(isinstance(v, dict) or v == "ServingIncidentExists" for v in values)
    assert (
        len(
            query(
                h,
                "SELECT * FROM control.serving_group_events WHERE kind='LostEvidenceIncidentRequested'",
            )
        )
        == 1
    )
    assert accounting(h) == before


def test_audit_failure_rolls_back_intent_and_idempotency(h, incident_case, monkeypatch):
    row, _, revision, service, _, body = incident_case
    before = accounting(h)

    def fail(*args, **kwargs):
        raise RuntimeError("TEST audit unavailable")

    with monkeypatch.context() as patch:
        patch.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError, match="audit unavailable"):
            service.request(h.operator, row["id"], body, revision, "incident")
    assert service.read(h.operator, row["id"])["incident"] is None
    assert accounting(h) == before
    assert (
        service.request(h.operator, row["id"], body, revision, "incident")["state"]
        == "AwaitingFencing"
    )


@pytest.mark.parametrize("stage", ["plan", "request", "replay"])
def test_current_admin_permission_required_including_replay(h, incident_case, stage):
    row, _, revision, service, _, body = incident_case
    if stage == "replay":
        service.request(h.operator, row["id"], body, revision, "incident")
        query(
            h,
            "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE policy_admin",
        )
        credential = h.operator
    else:
        credential = h.token
    before = accounting(h)
    with pytest.raises(Problem):
        if stage == "plan":
            service.read(credential, row["id"])
        else:
            service.request(credential, row["id"], body, revision, "incident")
    assert accounting(h) == before


def test_http_contract_forbids_caller_supplied_fence_and_requires_cas(h, incident_case):
    row, _, revision, _, plan, body = incident_case
    path = f"/api/v1/user-serving-deployments/{row['id']}/incident"
    headers = {"Authorization": "Bearer " + h.operator}
    assert h.client.get(path, headers=headers).json()["plan_sha256"] == plan["plan_sha256"]
    assert h.client.get(path, headers=h.headers).status_code == 403
    assert h.client.get(path.replace(row["id"], str(uuid4())), headers=headers).status_code == 404
    assert h.client.post(path, json=body, headers=headers).status_code == 428
    headers.update({"If-Match": f'"{revision}"', "Idempotency-Key": "http"})
    assert (
        h.client.post(path, json={**body, "fencing_verified": True}, headers=headers).status_code
        == 422
    )
    assert (
        h.client.post(path, json={**body, "policy": "refund-anything"}, headers=headers).status_code
        == 422
    )
    response = h.client.post(path, json=body, headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["state"] == "AwaitingFencing"


def test_client_and_cli_use_exact_current_hash_and_resume_by_read(h, incident_case):
    import json

    import typer
    from gpu_platform_cli.serving import register_serving_cli
    from gpu_platform_client.client import Client
    from typer.testing import CliRunner

    row, _, revision, _, plan, _ = incident_case
    cli = typer.Typer()
    register_serving_cli(
        cli,
        lambda _: Client("http://testserver", h.operator, transport=h.client._transport),
        lambda v: typer.echo(json.dumps(v)),
    )
    runner = CliRunner()
    result = runner.invoke(cli, ["serving", "incident", row["id"]])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["plan_sha256"] == plan["plan_sha256"]
    args = [
        "serving",
        "incident-request",
        row["id"],
        "--plan-sha256",
        plan["plan_sha256"],
        "--revision",
        str(revision),
        "--reason",
        "TEST incident",
        "--key",
        "cli",
    ]
    result = runner.invoke(cli, args)
    assert result.exit_code == 0, result.output
    receipt = json.loads(result.output)
    assert receipt["state"] == "AwaitingFencing" and not receipt["reservation_released"]
    replay = runner.invoke(cli, args)
    assert replay.exit_code == 0 and json.loads(replay.output) == receipt


def test_revoked_original_owner_does_not_block_admin_cleanup_intake(h, incident_case):
    row, _, revision, service, plan, body = incident_case
    query(
        h, "UPDATE control.memberships SET active=false WHERE principal_id=%s", (row["owner_id"],)
    )
    assert service.read(h.operator, row["id"])["plan_sha256"] == plan["plan_sha256"]
    assert (
        service.request(h.operator, row["id"], body, revision, "cleanup")["state"]
        == "AwaitingFencing"
    )


def test_unissued_reservation_uses_existing_cancel_not_incident(h, route_case):
    row = route_case[0]
    with pytest.raises(Problem, match="ServingIncidentNotReady"):
        ServingIncidentService(h.db.uow).read(h.operator, row["id"])


def test_same_key_changed_policy_intent_conflicts_and_never_rewrites(h, incident_case):
    row, _, revision, service, _, body = incident_case
    original = service.request(h.operator, row["id"], body, revision, "incident")
    with pytest.raises(Problem, match="IdempotencyConflict"):
        service.request(
            h.operator, row["id"], {**body, "reason": "different"}, revision, "incident"
        )
    assert service.read(h.operator, row["id"])["incident"] == original
