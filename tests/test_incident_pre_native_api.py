"""Fresh /tmp PG/HTTP/source/CAS; signed kernel/CUDA facts are TEST only."""

# ruff: noqa: F811
import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
import typer
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.adapters.postgres.serving_incidents import ServingIncidents
from gpu_platform.application.serving_incident_custody import ServingIncidentCustodyService
from gpu_platform.application.serving_incident_driver_source import (
    ServingIncidentDriverSourceService,
)
from gpu_platform.application.serving_incident_pre_native import ServingIncidentPreNativeService
from gpu_platform.application.serving_incident_resolution import ServingIncidentResolutionService
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem
from gpu_platform_cli.serving import register_serving_cli
from gpu_platform_client.client import Client
from gpu_platform_contracts.incident_pre_native import READ_PROFILE, RETAINED, REVIEWED
from gpu_platform_contracts.serving_incidents import pending_authority
from gpu_platform_evidence import digest, generate
from test_incident_custody import manifest
from test_incident_pre_native import binding, bundle
from test_quota_accounting import query
from test_serving_groups import group_row
from test_serving_incident_scope import sources
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_invocations import user_gateway as user_gateway
from test_user_serving_routes import route_case as route_case
from typer.testing import CliRunner


@pytest.fixture
def original_custody_factory():
    return None


@pytest.fixture
def sample(h, incident_case, original_custody_factory):
    row, api, revision, service, _, _ = incident_case
    pairs = sources(h, row)
    keys = []
    tokens = []
    with h.db.uow() as u:
        actor = UserWorkloadService.actor(u, h.operator)
        for index, (_, release) in enumerate(pairs):
            private, public = generate()
            token = "TEST-pre-native-source-" + str(index)
            release["registration"]["public_key"] = public
            release["registration"]["revision"] = 2
            release["registration"]["epoch"] = str(uuid4())
            u.release_authority.register(
                release,
                hashlib.sha256(token.encode()).hexdigest(),
                1,
                actor=actor,
                project_id=group_row(h, row)["project_id"],
            )
            keys.append(private)
            tokens.append(token)
        u.commit()
    view = service.read(h.operator, row["id"])
    original = service.request(
        h.operator,
        row["id"],
        dict(
            plan_sha256=view["plan_sha256"],
            policy=view["policy"],
            reason="TEST original pre-native incident",
        ),
        revision,
        "request",
    )
    custody = manifest(view["target"])
    for node, current in zip(
        custody["nodes"], view["target"]["registered_device_scope"]["candidates"], strict=True
    ):
        node["boot_id"] = current["boot_id"]
    if original_custody_factory is not None:
        original_custody_factory(custody, view["target"])
    ServingIncidentCustodyService(h.db.uow).retain(
        h.operator,
        row["id"],
        dict(
            incident_id=original["id"],
            request_sha256=digest(original),
            plan_sha256=view["plan_sha256"],
            custody=custody,
            reason="TEST references",
        ),
        revision,
        "custody",
    )
    manager = ServingIncidentPreNativeService(h.db.uow)
    inputs = manager.read(h.operator, row["id"])["inputs"]
    assert len(inputs) == 2
    journals = [bundle(binding(node["scope"]), key) for node, key in zip(inputs, keys, strict=True)]
    query(
        h,
        "UPDATE control.principals SET policy_admin=true,revision=revision+1 WHERE id=(SELECT id FROM control.principals WHERE subject='bob')",
    )
    return SimpleNamespace(
        row=row,
        api=api,
        revision=revision,
        manager=manager,
        reader=ServingIncidentDriverSourceService(h.db.uow, pre_native=True),
        inputs=inputs,
        journals=journals,
        keys=keys,
        tokens=tokens,
        body=dict(journals=journals, reason="TEST source signed facts"),
        group=group_row(h, row),
        path=f"/api/v1/user-serving-deployments/{row['id']}/incident/pre-native-probe",
        internal=f"/internal/v1/incident-pre-native-inputs/{row['id']}",
    )


def retain(h, f, key="retain"):
    return f.manager.retain(h.operator, f.row["id"], f.body, f.revision, key)


def delegate(h, f, index=0, key="delegate"):
    return f.reader.delegate(
        h.operator,
        f.row["id"],
        dict(
            node_uid=f.inputs[index]["scope"]["node_uid"],
            plan_sha256=f.inputs[index]["scope"]["plan_sha256"],
            reason="TEST own-node read",
        ),
        f.revision,
        key,
    )


def review_body(saved):
    return dict(
        probe_id=saved["id"],
        receipt_sha256=digest(saved),
        reason="TEST independent facts review, no disposition",
    )


def test_retention_and_independent_review_keep_unknown_and_cannot_resolve(h, sample):
    f = sample
    before = accounting(h)
    saved = retain(h, f)
    assert saved["state"] == "PreNativeProbeRetained" and not saved["termination_verified"]
    assert all(saved[k] is False for k in pending_authority())
    assert retain(h, f) == saved and f.manager.read(h.operator, f.row["id"])["probe_current"]
    with pytest.raises(Problem):
        f.manager.review(h.operator, f.row["id"], review_body(saved), f.revision, "self")
    reviewed = f.manager.review(h.bob, f.row["id"], review_body(saved), f.revision, "review")
    assert reviewed["state"] == "PreNativeProbeReviewed" and not reviewed["termination_verified"]
    assert all(reviewed[k] is False for k in pending_authority())
    with pytest.raises(Problem):
        ServingIncidentResolutionService(h.db.uow, None).read(h.bob, f.row["id"])
    assert accounting(h) == before
    with pytest.raises(psycopg.Error):
        query(h, "UPDATE control.serving_group_events SET body='{}' WHERE kind=%s", (RETAINED,))
    with pytest.raises(psycopg.Error):
        query(h, "DELETE FROM control.serving_group_events WHERE kind=%s", (RETAINED,))


def test_source_only_current_own_node_and_no_admin_credential_forwarding(h, sample):
    f = sample
    before = accounting(h)
    delegate(h, f)
    response = h.client.get(f.internal, headers={"Authorization": "Bearer " + f.tokens[0]})
    assert response.status_code == 200, response.text
    value = response.json()
    assert value["profile"] == READ_PROFILE and value["inputs"] == [f.inputs[0]]
    assert (
        response.headers["cache-control"] == "no-store" and response.headers["pragma"] == "no-cache"
    )
    assert all(value[k] is False for k in pending_authority())
    for secret in (h.operator, *f.tokens, f.inputs[1]["scope"]["node_uid"]):
        assert secret not in response.text
    assert (
        h.client.get(f.path, headers={"Authorization": "Bearer " + f.tokens[0]}).status_code == 401
    )
    assert (
        h.client.get(f.internal, headers={"Authorization": "Bearer " + h.operator}).status_code
        == 401
    )
    assert (
        h.client.get(f.internal, headers={"Authorization": "Bearer " + f.tokens[1]}).status_code
        == 404
    )
    assert h.client.get(f.internal).status_code == 401
    assert (
        h.client.get(
            f.internal.replace("pre-native", "driver"),
            headers={"Authorization": "Bearer " + f.tokens[0]},
        ).status_code
        == 404
    )
    assert accounting(h) == before


@pytest.mark.parametrize(
    "fault",
    [
        "revoked-source",
        "issuer-disabled",
        "issuer-demoted",
        "issuer-revision",
        "expired",
        "future",
        "superseded",
        "input-changed",
    ],
)
def test_every_source_read_rechecks_delegation_and_never_returns_other_inputs(
    h, sample, monkeypatch, fault
):
    f = sample
    saved = delegate(h, f)
    if fault == "revoked-source":
        query(
            h,
            "UPDATE control.release_authority_sources SET revoked=true,revision=revision+1 WHERE id=%s",
            (saved["source_id"],),
        )
    elif fault.startswith("issuer-"):
        value = {
            "issuer-disabled": "disabled=true",
            "issuer-demoted": "policy_admin=false",
            "issuer-revision": "revision=revision+1",
        }[fault]
        query(
            h, "UPDATE control.principals SET " + value + " WHERE id=%s", (saved["requester_id"],)
        )
    elif fault in {"expired", "future"}:
        now = datetime.fromisoformat(
            saved["expires_at" if fault == "expired" else "created_at"]
        ) + timedelta(seconds=1 if fault == "expired" else -1)
        monkeypatch.setattr(ServingIncidents, "now", lambda _: now)
    elif fault == "superseded":
        delegate(h, f, key="new-read")
        discovery = ServingIncidents.driver_read_context

        def stale_discovery(self, *args, **kwargs):
            source, _ = discovery(self, *args, **kwargs)
            return source, saved  # TEST interleaving before the newer delegation commit.

        monkeypatch.setattr(ServingIncidents, "driver_read_context", stale_discovery)
    else:
        with h.db.uow() as u:
            u.serving_groups.event(f.group["id"], "TEST-new-runtime-event", {})
            u.commit()
    before = accounting(h)
    response = h.client.get(f.internal, headers={"Authorization": "Bearer " + f.tokens[0]})
    assert response.status_code in {401, 403, 409} and "inputs" not in response.json()
    assert response.headers["cache-control"] == "no-store" and accounting(h) == before


@pytest.mark.parametrize(
    "fault",
    [
        "node",
        "boot",
        "key",
        "missing-record",
        "wrong-profile",
        "fence-flags",
        "claim-authority",
        "signature",
        "order",
        "revision",
        "source-revoked",
    ],
)
def test_invalid_journals_or_current_cut_leave_no_event_or_accounting_write(h, sample, fault):
    f = sample
    bad = copy.deepcopy(f.body)
    if fault == "node":
        bad["journals"][0]["scope"]["node_uid"] = f.inputs[1]["scope"]["node_uid"]
    elif fault == "boot":
        bad["journals"][0]["scope"]["host"]["boot_id"] = f.inputs[1]["scope"]["boot_id"]
    elif fault == "key":
        bad["journals"][0]["journal_key"] = "e" * 64
    elif fault == "missing-record":
        bad["journals"][0]["records"].pop()
    elif fault == "wrong-profile":
        bad["journals"][0]["scope"]["profile"] = "incident-driver-probe/v1"
    elif fault == "fence-flags":
        bad["journals"][0]["records"][0]["body"]["payload"]["receipt"]["desired_flags"] = 0
    elif fault == "claim-authority":
        bad["journals"][0]["records"][0]["body"]["release_verified"] = True
    elif fault == "signature":
        bad["journals"][0]["records"][0]["body"]["observed_ns"] = 999
    elif fault == "order":
        bad["journals"].reverse()
    elif fault == "source-revoked":
        query(h, "UPDATE control.release_authority_sources SET revoked=true")
    before = accounting(h)
    with pytest.raises(Problem):
        f.manager.retain(h.operator, f.row["id"], bad, f.revision - (fault == "revision"), "bad")
    assert accounting(h) == before and not query(
        h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (RETAINED,)
    )


@pytest.mark.parametrize("same", [True, False])
def test_competing_retain_commits_once_and_preserves_financial_state(h, sample, same):
    f = sample
    before = accounting(h)

    def call(i):
        try:
            return h.db.run(lambda: retain(h, f, "one" if same else str(i)))
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(call, range(4)))
    successes = [v for v in results if isinstance(v, dict)]
    assert len(successes) == (4 if same else 1) and all(v == successes[0] for v in successes)
    assert (
        len(query(h, "SELECT body FROM control.serving_group_events WHERE kind=%s", (RETAINED,)))
        == 1
    )
    assert accounting(h) == before


def test_audit_failure_rolls_back_then_restart_and_lost_reply_replays_historically(
    h, sample, monkeypatch
):
    f = sample
    before = accounting(h)

    def fail(*a, **kw):
        raise RuntimeError("TEST audit failure")

    with monkeypatch.context() as p:
        p.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError):
            retain(h, f)
    assert not query(h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (RETAINED,))
    assert accounting(h) == before
    saved = retain(h, f)
    with h.db.uow() as u:
        u.serving_groups.event(f.group["id"], "TEST-later-runtime", {})
        u.commit()
    restarted = ServingIncidentPreNativeService(h.db.uow)
    assert restarted.retain(h.operator, f.row["id"], f.body, f.revision, "retain") == saved
    assert not restarted.read(h.operator, f.row["id"])["probe_current"]
    with pytest.raises(Problem):
        restarted.review(h.bob, f.row["id"], review_body(saved), f.revision, "review")
    query(
        h, "UPDATE control.principals SET policy_admin=false WHERE id=%s", (saved["observer_id"],)
    )
    with pytest.raises(Problem):
        restarted.retain(h.operator, f.row["id"], f.body, f.revision, "retain")
    assert accounting(h) == before


def test_actual_HTTP_SDK_and_CLI_keep_contracts_and_private_headers(
    h, sample, tmp_path, monkeypatch
):
    f = sample
    api = Client("http://testserver", h.operator, transport=h.client._transport)
    assert api.user_serving_incident_pre_native(f.row["id"])["inputs"] == f.inputs
    app = typer.Typer()
    register_serving_cli(
        app,
        lambda _: Client("http://testserver", h.operator, transport=h.client._transport),
        lambda value: typer.echo(json.dumps(value)),
    )
    evidence = tmp_path / "TEST-journals.json"
    evidence.write_text(json.dumps(f.body))
    evidence.chmod(0o600)
    result = CliRunner().invoke(
        app,
        [
            "serving",
            "incident-pre-native-retain",
            str(f.row["id"]),
            str(evidence),
            "--revision",
            str(f.revision),
            "--key",
            "cli",
        ],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["state"] == "PreNativeProbeRetained"
    response = h.client.get(f.path, headers={"Authorization": "Bearer " + h.operator})
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    wrong = h.client.post(
        f.path,
        headers={
            "Authorization": "Bearer " + h.operator,
            "If-Match": f'"{f.revision}"',
            "Idempotency-Key": "wrong",
        },
        json=dict(f.body, device_reaccepted=True),
    )
    assert wrong.status_code == 422


def test_actual_source_transport_has_fixed_profile_path_and_no_cross_profile_fallback(h, sample):
    from gpu_platform_agent.authority_relay import AuthorityRemote
    from gpu_platform_agent.incident_pre_native import PreNativeProbeRemote
    from test_runtime_allocation_head_api import APITransport

    f = sample
    delegate(h, f)
    remote = PreNativeProbeRemote(
        AuthorityRemote("release", "http://127.0.0.1", f.tokens[0], opener=APITransport(h.client)),
        f.row["id"],
    )
    assert remote.view()["inputs"] == [f.inputs[0]]
    remote.path = remote.path.replace("pre-native", "driver")
    with pytest.raises(ValueError):
        remote.view()


@pytest.mark.parametrize("same", [True, False])
def test_independent_review_race_has_one_immutable_review_and_no_accounting(h, sample, same):
    f = sample
    saved = retain(h, f)
    body = review_body(saved)
    before = accounting(h)

    def call(index):
        try:
            return h.db.run(
                lambda: f.manager.review(
                    h.bob, f.row["id"], body, f.revision, "same-review" if same else str(index)
                )
            )
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=4) as workers:
        results = list(workers.map(call, range(4)))
    successes = [value for value in results if isinstance(value, dict)]
    assert len(successes) == (4 if same else 1)
    assert all(value == successes[0] for value in successes)
    assert (
        len(query(h, "SELECT body FROM control.serving_group_events WHERE kind=%s", (REVIEWED,)))
        == 1
    )
    assert accounting(h) == before


def test_completed_invocation_rules_out_non_acquisition_even_with_an_empty_slot(
    h, user_gateway, route_case
):
    from gpu_platform.application.serving_incidents import ServingIncidentService
    from test_serving_deployments import stop

    row, engine, _, invoker, _ = user_gateway
    deployment = row["id"]
    result = invoker.complete(h.token, deployment, {"payload": {}}, "completed-call")
    assert result["state"] == "Succeeded"
    assert stop(h, row, revision=4).status_code == 200
    assert route_case[-1].once()
    service = ServingIncidentService(h.db.uow)
    sources(h, row)
    plan = service.read(h.operator, deployment)
    assert plan["target"]["invocation_exposure"]["slot"] is None
    revision = query(
        h, "SELECT revision FROM control.serving_deployments WHERE id=%s", (deployment,)
    )[0]["revision"]
    service.request(
        h.operator,
        deployment,
        dict(plan_sha256=plan["plan_sha256"], policy=plan["policy"], reason="TEST missing usage"),
        revision,
        "missing-evidence",
    )
    decision = ServingIncidentPreNativeService(h.db.uow).read(h.operator, deployment)
    assert decision["ineligible_reason"] == "IncidentHasIssuedInvocation"
    assert decision["inputs"] == [] and decision["device_reaccepted"] is False
    group = group_row(h, row)
    with h.db.uow() as unit:
        now = unit.credit_management.now()
        covers = unit.serving_invocations.completed_on_members
        assert covers(group, engine.pods, now - timedelta(minutes=1), now)
        assert not covers(group, engine.pods[::-1], now - timedelta(minutes=1), now)
        assert not covers(group, engine.pods, now, now)
        assert not unit.serving_incidents.has_only_original_allocations(group)
        identities = unit.serving_incidents.original_source_identities(
            plan["target"]["registered_device_scope"]["candidates"]
        )
        assert len(identities) == len({entry["key"] for entry in identities}) == 4
    with pytest.raises(Problem, match="IncidentOriginalOperatingHistoryRequired"):
        ServingIncidentResolutionService(h.db.uow, route_case[3]).read(h.operator, deployment)
