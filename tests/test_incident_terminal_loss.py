"""Fresh /tmp PG + real S1 denial; holder/kernel positives are TEST ports.

No actual Pod teardown, native/GPU authority, source rotation or budget release.
"""

import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
import typer
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_incident_custody import ServingIncidentCustodyService
from gpu_platform.application.serving_incident_pre_native import ServingIncidentPreNativeService
from gpu_platform.application.serving_incident_resolution import ServingIncidentResolutionService
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.domain.models import Problem
from gpu_platform_agent import incident_native_retirement as retirement
from gpu_platform_cli.serving import register_serving_cli
from gpu_platform_client.client import Client
from gpu_platform_contracts.incident_custody import (
    LOST_EVENT,
    LOST_PROFILE,
    IncidentCustodyInput,
    LostOriginalTerminal,
    OriginalNodeCustody,
    parse_custody,
)
from gpu_platform_contracts.serving_incidents import pending_authority
from gpu_platform_evidence import digest
from pydantic import ValidationError
from test_administration import ALICE, principal
from test_incident_custody import custody_case as custody_case
from test_incident_native_retirement import prepared as prepared
from test_quota_accounting import query
from test_runtime_gpu_host_bootstrap import plan
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case
from typer.testing import CliRunner


def lost(node):
    value = {k: copy.deepcopy(v) for k, v in node.items() if not k.startswith("terminal")}
    uid, cid = str(uuid4()), "a" * 64
    value.update(
        terminal_status="OriginalTerminalLost",
        transport_exit_code=0,  # Explicitly NOT an original terminal exit status.
        original_holder=dict(
            namespace="gpu-platform-pilot-system-test",
            namespace_uid=str(uuid4()),
            pod_name="original-holder-test",
            pod_uid=uid,
            container_id="containerd://" + cid,
            cgroup="/kubepods.slice/kubepods-pod"
            + uid.replace("-", "_")
            + ".slice/cri-containerd-"
            + cid
            + ".scope",
        ),
    )
    return value


@pytest.fixture
def loss_case(custody_case):
    row, api, revision, service, plan, body = custody_case
    body = copy.deepcopy(body)
    body["custody"]["profile"] = LOST_PROFILE
    body["custody"]["nodes"][0] = lost(body["custody"]["nodes"][0])
    return row, api, revision, service, plan, body


def test_mixed_actual_report_and_missing_terminal_are_distinct_not_exit0_coercion(h, loss_case):
    row, api, revision, service, plan, body = loss_case
    before, calls = accounting(h), list(api.calls)
    parsed = IncidentCustodyInput.model_validate(body)
    assert type(parsed.custody.nodes[0]) is LostOriginalTerminal
    assert type(parsed.custody.nodes[1]) is OriginalNodeCustody
    assert not hasattr(parsed.custody.nodes[0], "terminal")
    result = service.retain(h.operator, row["id"], body, revision, "loss")
    assert result["custody"] == body["custody"] and result["custody_sha256"] == digest(
        body["custody"]
    )
    assert result["historical_reference_only"] and not result["artifact_bytes_verified"]
    assert all(result[k] is v for k, v in pending_authority().items())
    assert service.read(h.operator, row["id"])["target_snapshot_current"]
    assert (
        ServingIncidentService(h.db.uow).read(h.operator, row["id"])["plan_sha256"]
        == plan["plan_sha256"]
    )
    assert (
        query(
            h, "SELECT count(*) AS n FROM control.serving_group_events WHERE kind=%s", (LOST_EVENT,)
        )[0]["n"]
        == 1
    )
    # Reconstruct the API service, not an original native owner. Stored unknown stays unknown.
    restarted = ServingIncidentCustodyService(h.db.uow)
    assert restarted.read(h.operator, row["id"])["custody"] == result
    assert restarted.retain(h.operator, row["id"], body, revision, "loss") == result
    assert accounting(h) == before and api.calls == calls
    with pytest.raises(psycopg.Error):
        query(h, "UPDATE control.serving_group_events SET body='{}' WHERE kind=%s", (LOST_EVENT,))
    with pytest.raises(psycopg.Error):
        query(h, "DELETE FROM control.serving_group_events WHERE kind=%s", (LOST_EVENT,))


def test_loss_references_without_current_sources_cannot_resolve_or_touch_accounting(h, loss_case):
    row, _, revision, service, _, body = loss_case
    service.retain(h.operator, row["id"], body, revision, "loss")
    before = accounting(h)
    probe = ServingIncidentPreNativeService(h.db.uow).read(h.operator, row["id"])
    # This forensic-only fixture has NO registered current device/source.
    assert probe["inputs"] == [] and not probe["probe_current"]
    with pytest.raises(Problem):
        ServingIncidentResolutionService(h.db.uow, None).read(h.operator, row["id"])
    assert accounting(h) == before


def test_existing_HTTP_CLI_contract_preserves_unknown_and_has_no_store_to_release_shortcut(
    h, loss_case, tmp_path
):
    row, _, revision, _, _, body = loss_case
    path = f"/api/v1/user-serving-deployments/{row['id']}/incident/custody"
    headers = {"Authorization": "Bearer " + h.operator}
    assert h.client.post(path, headers=headers, json=body).status_code == 428
    headers.update({"If-Match": f'"{revision}"', "Idempotency-Key": "loss-http"})
    denied = {**headers, **h.headers}
    assert h.client.post(path, headers=denied, json=body).status_code == 403
    reply = h.client.post(path, headers=headers, json=body)
    assert reply.status_code == 200, reply.text
    assert reply.json()["custody"]["nodes"][0]["terminal_status"] == "OriginalTerminalLost"
    readback = h.client.get(path, headers=headers)
    assert readback.status_code == 200 and readback.headers["cache-control"] == "no-store"
    assert readback.json()["custody"] == reply.json()
    assert not reply.json()["reservation_released"] and not reply.json()["physical_return_verified"]
    cli = typer.Typer()
    register_serving_cli(
        cli,
        lambda _: Client("http://testserver", h.operator, transport=h.client._transport),
        lambda v: typer.echo(json.dumps(v)),
    )
    evidence = tmp_path / "TEST-terminal-loss.json"
    evidence.write_text(json.dumps(body))
    args = [
        "serving",
        "incident-custody-retain",
        row["id"],
        str(evidence),
        "--revision",
        str(revision),
        "--key",
        "loss-http",
    ]
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 0 and json.loads(result.output) == reply.json()


@pytest.mark.parametrize("same", [True, False])
def test_competing_loss_records_one_immutable_cohort_and_no_financial_delta(h, loss_case, same):
    row, _, revision, service, _, body = loss_case
    before = accounting(h)

    def run(n):
        try:
            return h.db.run(
                lambda: service.retain(
                    h.operator, row["id"], body, revision, "same" if same else str(n)
                )
            )
        except Problem as e:
            return e.code

    with ThreadPoolExecutor(4) as pool:
        replies = list(pool.map(run, range(4)))
    receipts = [v for v in replies if type(v) is dict]
    assert receipts and all(v == receipts[0] for v in receipts)
    assert len(receipts) == (4 if same else 1)
    assert accounting(h) == before


def test_audit_failure_rolls_back_loss_and_all_budget_state(h, loss_case, monkeypatch):
    row, _, revision, service, _, body = loss_case
    before = accounting(h)
    monkeypatch.setattr(
        Operations,
        "audit",
        lambda *_a, **_kw: (_ for _ in ()).throw(RuntimeError("TEST audit failed")),
    )
    with pytest.raises(RuntimeError):
        service.retain(h.operator, row["id"], body, revision, "loss")
    assert service.read(h.operator, row["id"])["custody"] is None
    assert accounting(h) == before


def test_new_loss_contributor_is_not_an_independent_resolution_reviewer(h, loss_case):
    row, _, revision, service, _, body = loss_case
    assert principal(h, target=ALICE, disabled=False, admin=True).status_code == 200
    result = service.retain(h.token, row["id"], body, revision, "alice-loss")
    with h.db.uow() as u:
        group = u.serving_groups.by_id(result["custody"]["group_id"])
        assert str(ALICE) in u.serving_incidents.resolution_contributors(group)
    assert (
        principal(
            h, target=ALICE, revision=2, key="revoke-loss-contributor", disabled=True, admin=True
        ).status_code
        == 200
    )
    with pytest.raises(Problem):
        service.retain(h.token, row["id"], body, revision, "alice-loss")


@pytest.mark.parametrize(
    "fault",
    [
        "terminal",
        "terminal-exit",
        "success-flag",
        "bool-exit",
        "profile",
        "no-loss",
        "duplicate",
        "traversal",
        "foreign-container",
        "oversize",
    ],
)
def test_lost_is_not_a_relaxed_old_terminal_or_fencing_receipt(loss_case, fault):
    body = copy.deepcopy(loss_case[-1])
    node = body["custody"]["nodes"][0]
    if fault == "terminal":
        node["terminal"] = loss_case[-1]["custody"]["nodes"][1]["terminal"]
    elif fault == "terminal-exit":
        node["terminal_exit_code"] = 0
    elif fault == "success-flag":
        node["fencing_verified"] = True
    elif fault == "bool-exit":
        node["transport_exit_code"] = False
    elif fault == "profile":
        body["custody"]["profile"] = "incident-pre-native-custody/v1"
    elif fault == "no-loss":
        body["custody"]["nodes"] = [body["custody"]["nodes"][1]]
    elif fault == "duplicate":
        body["custody"]["nodes"][1] = copy.deepcopy(node)
    elif fault == "traversal":
        node["original_holder"]["cgroup"] = "/a/../b"
    elif fault == "foreign-container":
        node["original_holder"]["container_id"] = "docker://" + "a" * 64
    else:
        node["original_holder"]["cgroup"] = "/" + "a" * 4096
    with pytest.raises(ValidationError):
        IncidentCustodyInput.model_validate(body)


def test_terminal_loss_can_only_add_existing_S1_denial_not_restore_or_return(prepared):
    s = prepared
    receipt = s.view["custody"]["custody"]
    receipt["custody"]["profile"] = LOST_PROFILE
    receipt["custody"]["nodes"][0] = lost(receipt["custody"]["nodes"][0])
    receipt["custody_sha256"] = digest(receipt["custody"])
    assert parse_custody(receipt["custody"]).profile == LOST_PROFILE
    before = s.writer.host_status()
    raw = (s.directory / "s1-install.sqlite").read_bytes()
    result = retirement.retire(s.writer, s.remote, s.ready)
    assert result["created"] and result["marker"]["custody_sha256"] == receipt["custody_sha256"]
    assert all(result[k] is v for k, v in pending_authority().items())
    assert (
        s.writer.host_status() == before and (s.directory / "s1-install.sqlite").read_bytes() == raw
    )
    with pytest.raises(ValueError, match="IncidentNativeAdmissionRetired"):
        s.writer.begin_host_install(plan(s.writer).record(), "parent")
    assert retirement.retire(s.writer, s.remote, s.ready) == dict(result, created=False)
    assert hashlib.sha256(raw).hexdigest() == receipt["custody"]["nodes"][0]["S1_metadata_sha256"]
