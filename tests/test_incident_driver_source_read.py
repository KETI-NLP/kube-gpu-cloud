"""Real API/PG/source authentication and journals; host/CUDA are explicit TEST."""

import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta
from uuid import UUID, uuid4

import pytest
from gpu_platform.adapters.postgres.database import PgUnitOfWork
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.adapters.postgres.serving_incidents import ServingIncidents
from gpu_platform.application.serving_incident_driver import ServingIncidentDriverService
from gpu_platform.application.serving_incident_driver_source import (
    ServingIncidentDriverSourceService,
)
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform_agent import incident_driver as native
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_client.client import Client
from gpu_platform_contracts.serving_incidents import DRIVER_READ_EVENT, pending_authority
from gpu_platform_evidence import digest
from gpu_platform_evidence import incident_driver as contract
from test_incident_driver_probe import Library, cuda
from test_incident_maintenance import maintenance_case as maintenance_case
from test_incident_source_handover import official_transitions
from test_quota_accounting import query
from test_runtime_allocation_head_api import APITransport
from test_serving_groups import group_row
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case


@pytest.fixture
def delegated(h, maintenance_case, monkeypatch, tmp_path):
    case = maintenance_case
    _, _, tokens = official_transitions(h, case, monkeypatch)
    manager = ServingIncidentDriverSourceService(h.db.uow)
    driver = ServingIncidentDriverService(h.db.uow)
    view = driver.read(h.operator, case["row"]["id"])
    return dict(
        case=case,
        manager=manager,
        driver=driver,
        view=view,
        tokens=tokens,
        release_tokens=tokens[1::2],
        root=tmp_path,
        libraries=[],
    )


def delegate(h, f, index=0, key=None):
    node = f["view"]["inputs"][index]
    return f["manager"].delegate(
        h.operator,
        f["case"]["row"]["id"],
        dict(
            node_uid=node["scope"]["node_uid"],
            plan_sha256=node["scope"]["plan_sha256"],
            reason="TEST own-node source input read",
        ),
        f["case"]["revision"],
        key or f"delegate-{index}",
    )


def source_path(f):
    return f"/internal/v1/incident-driver-inputs/{f['case']['row']['id']}"


def headers(token):
    return {"Authorization": "Bearer " + token}


def rows(h, kind=DRIVER_READ_EVENT):
    return query(
        h, "SELECT body FROM control.serving_group_events WHERE kind=%s ORDER BY position", (kind,)
    )


def setup_native(h, f, monkeypatch):
    original_opened = native.opened

    @contextmanager
    def fixture_library(path, **kwargs):
        with original_opened("/usr/bin/true", **kwargs) as fd:
            yield fd

    monkeypatch.setattr(native, "opened", fixture_library)
    monkeypatch.setattr(native, "persistent_store", lambda journal: journal._paths_current())
    monkeypatch.setattr(native, "device_access", lambda _: None)
    monkeypatch.setattr(
        native.native,
        "host_snapshot",
        lambda b: next(
            n["host"] for n in f["view"]["inputs"] if n["scope"]["node_uid"] == b["node_uid"]
        ),
    )

    def child(fd, binding, node):
        library = Library(binding)
        f["libraries"].append(library)
        return cuda.exercise(library, binding, lambda: None)

    monkeypatch.setattr(native, "run_child", child)
    params = []
    with open("/usr/bin/true", "rb") as stream:
        library_sha = hashlib.sha256(stream.read()).hexdigest()
    for i, node in enumerate(f["view"]["inputs"]):
        remote = native.DriverProbeRemote(
            AuthorityRemote(
                "release", "http://127.0.0.1", f["release_tokens"][i], opener=APITransport(h.client)
            ),
            f["case"]["row"]["id"],
            source_read=True,
        )
        binding, _ = native.selected(
            remote.view(),
            node["scope"]["node_uid"],
            "/usr/lib/x86_64-linux-gnu/libcuda.so.580.0",
            library_sha,
        )
        params.append(
            (
                f["root"] / f"source-probe-{i}",
                binding,
                f["case"]["handover_release_keys"][i],
                remote,
            )
        )
    return params


def test_source_reads_only_own_node_with_no_admin_or_other_node_data(h, delegated):
    f = delegated
    before = accounting(h)
    assert h.client.get(source_path(f), headers=headers(f["release_tokens"][0])).status_code == 404
    receipt = delegate(h, f)
    assert receipt["purpose"] == "current-own-node-driver-inputs-only"
    assert all(receipt[k] is False for k in pending_authority())
    response = h.client.get(source_path(f), headers=headers(f["release_tokens"][0]))
    assert response.status_code == 200, response.text
    value = response.json()
    assert value["inputs"] == [f["view"]["inputs"][0]] and len(value["inputs"]) == 1
    assert value["delegation"]["receipt_sha256"] == digest(receipt)
    assert (
        response.headers["cache-control"] == "no-store" and response.headers["pragma"] == "no-cache"
    )
    assert all(value[k] is False for k in pending_authority())
    for forbidden in [
        h.operator,
        *f["tokens"],
        "token_hash",
        f["view"]["inputs"][1]["scope"]["node_uid"],
    ]:
        assert forbidden not in response.text
    admin = f"/api/v1/user-serving-deployments/{f['case']['row']['id']}/incident/driver-probe"
    assert h.client.get(admin, headers=headers(f["release_tokens"][0])).status_code == 401
    assert f["driver"].read(h.operator, f["case"]["row"]["id"]) == f["view"]
    assert accounting(h) == before


@pytest.mark.parametrize(
    "credential", ["missing", "invalid", "admin", "user", "allocation", "other-release"]
)
def test_internal_input_reader_has_no_admin_bearer_fallback(h, delegated, credential):
    f = delegated
    delegate(h, f)
    value = {
        "missing": None,
        "invalid": "TEST-unknown",
        "admin": h.operator,
        "user": h.token,
        "allocation": f["tokens"][0],
        "other-release": f["release_tokens"][1],
    }[credential]
    response = h.client.get(source_path(f), headers=headers(value) if value else {})
    assert response.status_code == (404 if credential == "other-release" else 401)
    assert response.headers["cache-control"] == "no-store"
    assert "inputs" not in response.json()


@pytest.mark.parametrize(
    "fault",
    [
        "disabled",
        "demoted",
        "issuer-revision",
        "source-revoked",
        "source-rotated",
        "expired",
        "before-created",
        "plan-changed",
    ],
)
def test_every_source_read_rechecks_current_issuer_source_input_and_expiry(
    h, delegated, monkeypatch, fault
):
    f = delegated
    receipt = delegate(h, f)
    token = f["release_tokens"][0]
    issuer = receipt["requester_id"]
    source = receipt["source_id"]
    if fault in {"disabled", "demoted", "issuer-revision"}:
        sql = {
            "disabled": "disabled=true",
            "demoted": "policy_admin=false",
            "issuer-revision": "revision=revision+1",
        }[fault]
        query(h, "UPDATE control.principals SET " + sql + " WHERE id=%s", (issuer,))
    elif fault == "source-revoked":
        query(
            h,
            "UPDATE control.release_authority_sources SET revoked=true,revision=revision+1 WHERE id=%s",
            (source,),
        )
    elif fault == "source-rotated":
        current = query(
            h, "SELECT body,revision FROM control.release_authority_sources WHERE id=%s", (source,)
        )[0]
        body = copy.deepcopy(current["body"])
        body["registration"].update(
            epoch=str(uuid4()), revision=current["revision"] + 1, public_key="d" * 64
        )
        with h.db.uow() as u:
            actor = UserWorkloadService.actor(u, h.operator, exclusive=True)
            u.release_authority.register(
                body,
                hashlib.sha256(b"TEST-replacement-token").hexdigest(),
                current["revision"],
                actor,
                UUID(str(f["case"]["row"]["project_id"])),
            )
            u.commit()
    elif fault in {"expired", "before-created"}:
        value = datetime.fromisoformat(
            receipt["expires_at"] if fault == "expired" else receipt["created_at"]
        )
        if fault == "before-created":
            value -= timedelta(microseconds=1)
        monkeypatch.setattr(ServingIncidents, "now", lambda _: value)
    else:
        query(
            h,
            "UPDATE control.reservations SET gpu=gpu+1 WHERE attempt_id=%s",
            (group_row(h, f["case"]["row"])["attempt_id"],),
        )
    before = accounting(h)
    response = h.client.get(source_path(f), headers=headers(token))
    assert response.status_code in {401, 403, 409} and "inputs" not in response.json()
    assert accounting(h) == before and len(rows(h)) == 1


def test_delegate_idempotency_concurrency_restart_supersession_and_current_plan(h, delegated):
    f = delegated
    before = accounting(h)
    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(lambda _: delegate(h, f), range(8)))
    assert all(v == values[0] for v in values) and len(rows(h)) == 1
    f["manager"] = ServingIncidentDriverSourceService(h.db.uow)
    assert delegate(h, f) == values[0]
    old = f["manager"].read(f["release_tokens"][0], f["case"]["row"]["id"])
    new = delegate(h, f, key="explicit-new-read-delegation")
    assert new["id"] != values[0]["id"] and len(rows(h)) == 2
    assert (
        f["manager"].read(f["release_tokens"][0], f["case"]["row"]["id"])["delegation"]["id"]
        == new["id"]
    )
    assert (
        old["inputs"] == f["manager"].read(f["release_tokens"][0], f["case"]["row"]["id"])["inputs"]
    )
    assert (
        f["driver"].read(h.operator, f["case"]["row"]["id"]) == f["view"]
        and accounting(h) == before
    )


@pytest.mark.parametrize(
    "fault", ["stale-revision", "plan", "node", "user", "extra-permission", "caller-expiry"]
)
def test_delegate_HTTP_rejects_invalid_scope_and_caller_grants_atomically(h, delegated, fault):
    f = delegated
    node = f["view"]["inputs"][0]
    before = accounting(h)
    body = dict(
        node_uid=node["scope"]["node_uid"],
        plan_sha256=node["scope"]["plan_sha256"],
        reason="TEST scope",
    )
    revision = f["case"]["revision"]
    if fault == "plan":
        body["plan_sha256"] = "0" * 64
    if fault == "node":
        body["node_uid"] = str(uuid4())
    if fault == "extra-permission":
        body["execution_enabled"] = True
    if fault == "caller-expiry":
        body["expires_at"] = "2099-01-01T00:00:00+00:00"
    response = h.client.post(
        f"/api/v1/user-serving-deployments/{f['case']['row']['id']}/incident/driver-probe:delegate-source-read",
        json=body,
        headers={
            **headers(h.token if fault == "user" else h.operator),
            "If-Match": f'"{revision - int(fault == "stale-revision")}"',
            "Idempotency-Key": "bad-delegate",
        },
    )
    assert (
        response.status_code in {403, 409, 412, 422} and rows(h) == [] and accounting(h) == before
    )


def test_delegation_audit_failure_rolls_back_and_source_reads_stay_denied(
    h, delegated, monkeypatch
):
    f = delegated
    before = accounting(h)

    def fail(*args, **kwargs):
        raise RuntimeError("TEST audit failure")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit failure"):
        delegate(h, f)
    assert rows(h) == [] and accounting(h) == before
    assert h.client.get(source_path(f), headers=headers(f["release_tokens"][0])).status_code == 404


def test_same_source_reads_serialize_without_source_lock_upgrade_deadlock(h, delegated):
    f = delegated
    delegate(h, f)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(
                lambda _: f["manager"].read(f["release_tokens"][0], f["case"]["row"]["id"]),
                range(16),
            )
        )
    assert all(v == results[0] for v in results) and len(rows(h)) == 1


def test_expiry_is_rechecked_after_slow_plan_read_without_exposure_release(
    h, delegated, monkeypatch
):
    f = delegated
    receipt = delegate(h, f)
    before = accounting(h)
    clocks = iter(
        [
            datetime.fromisoformat(receipt["created_at"]) + timedelta(seconds=1),
            datetime.fromisoformat(receipt["expires_at"]),
        ]
    )
    monkeypatch.setattr(ServingIncidents, "now", lambda _: next(clocks))
    response = h.client.get(source_path(f), headers=headers(f["release_tokens"][0]))
    assert response.status_code == 409 and "inputs" not in response.json()
    assert accounting(h) == before and len(rows(h)) == 1


def test_lost_delegation_commit_reply_replays_original_receipt_without_another_lease(
    h, delegated, monkeypatch
):
    f = delegated
    original = PgUnitOfWork.commit
    before = accounting(h)

    def lost(self):
        original(self)
        raise OSError("TEST lost committed response")

    with monkeypatch.context() as patch:
        patch.setattr(PgUnitOfWork, "commit", lost)
        with pytest.raises(OSError, match="lost committed response"):
            delegate(h, f)
    saved = rows(h)[0]["body"]
    assert delegate(h, f) == saved and len(rows(h)) == 1
    assert (
        f["manager"].read(f["release_tokens"][0], f["case"]["row"]["id"])["delegation"]["id"]
        == saved["id"]
    )
    assert accounting(h) == before


def test_delegation_history_is_immutable_and_a_contributor_cannot_review(h, delegated):
    import psycopg

    f = delegated
    receipt = delegate(h, f)
    for sql in (
        "UPDATE control.serving_group_events SET body=body WHERE kind=%s",
        "DELETE FROM control.serving_group_events WHERE kind=%s",
    ):
        with pytest.raises(psycopg.Error):
            query(h, sql, (DRIVER_READ_EVENT,))
    with h.db.uow() as u:
        assert receipt["requester_id"] in u.serving_incidents.contributors(
            group_row(h, f["case"]["row"])["id"]
        )
    assert len(rows(h)) == 1


def test_native_source_only_probe_original_journals_retain_and_current_cut(
    h, delegated, monkeypatch
):
    f = delegated
    before = accounting(h)
    for i in range(2):
        delegate(h, f, i)
    params = setup_native(h, f, monkeypatch)
    bundles = [native.probe(*p, create=True) for p in params]
    assert len(f["libraries"]) == 2
    for p, bundle in zip(params, bundles, strict=True):
        assert native.probe(*p) == bundle
    receipt = f["driver"].retain(
        h.operator,
        f["case"]["row"]["id"],
        dict(journals=bundles, reason="TEST existing central retention"),
        f["case"]["revision"],
        "source-only-retain",
    )
    assert receipt["state"] == "DriverProbeRetained"
    value = f["driver"].read(h.operator, f["case"]["row"]["id"])
    assert (
        value["probe_current"]
        and value["source_handover_ready"]
        and value["readmission_cut"]["source_and_driver_cut_ready"]
    )
    assert all(value[k] is False for k in pending_authority()) and accounting(h) == before
    assert all("TEST-source-" not in json.dumps(b) for b in bundles)


@pytest.mark.parametrize(
    "failure", ["expiry-after-child", "issuer-revoked-after-child", "superseded-after-child"]
)
def test_expiry_or_revocation_after_cleanup_keeps_original_Dispatch_and_never_retries(
    h, delegated, monkeypatch, failure
):
    f = delegated
    receipts = [delegate(h, f, i) for i in range(2)]
    params = setup_native(h, f, monkeypatch)
    original = native.run_child
    before = accounting(h)

    def child(*args):
        value = original(*args)
        if failure == "expiry-after-child":
            end = datetime.fromisoformat(receipts[0]["expires_at"])
            monkeypatch.setattr(ServingIncidents, "now", lambda _: end)
        elif failure == "issuer-revoked-after-child":
            query(
                h,
                "UPDATE control.principals SET disabled=true WHERE id=%s",
                (receipts[0]["requester_id"],),
            )
        else:
            delegate(h, f, key="new-delegation-after-native-child")
        return value

    monkeypatch.setattr(native, "run_child", child)
    with pytest.raises((ValueError, RuntimeError)):
        native.probe(*params[0], create=True)
    with SignedDispatchJournal(*params[0][:3], contract=contract) as journal:
        assert journal.state()["sequence"] == 1 and journal.state()["probe"] is None
    with pytest.raises(ValueError):
        native.probe(*params[0])
    assert len(f["libraries"]) == 1 and accounting(h) == before


def test_official_client_CLI_delegation_and_source_read_remote_mode_pin(h, delegated):
    import typer
    from gpu_platform_cli.serving import register_serving_cli
    from typer.testing import CliRunner

    f = delegated
    node = f["view"]["inputs"][0]
    body = dict(
        node_uid=node["scope"]["node_uid"],
        plan_sha256=node["scope"]["plan_sha256"],
        reason="TEST official CLI",
    )
    path = f["root"] / "delegation.json"
    path.write_text(json.dumps(body))
    cli = typer.Typer()
    register_serving_cli(
        cli,
        lambda _: Client("http://testserver", h.operator, transport=h.client._transport),
        lambda value: typer.echo(json.dumps(value)),
    )
    result = CliRunner().invoke(
        cli,
        [
            "serving",
            "incident-driver-delegate-source",
            f["case"]["row"]["id"],
            str(path),
            "--revision",
            str(f["case"]["revision"]),
            "--key",
            "source-delegation-cli",
        ],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["state"] == "SourceReadDelegated"
    remote = native.DriverProbeRemote(
        AuthorityRemote(
            "release", "http://127.0.0.1", f["release_tokens"][0], opener=APITransport(h.client)
        ),
        f["case"]["row"]["id"],
        source_read=True,
    )
    assert len(remote.view()["inputs"]) == 1
    remote.source_read = False
    with pytest.raises(ValueError):
        remote.view()


@pytest.mark.parametrize("selector", ["other-deployment", "other-tenant"])
def test_source_cannot_enumerate_another_deployment_or_tenant(h, delegated, selector):
    f = delegated
    delegate(h, f)
    deployment = str(uuid4())
    if selector == "other-tenant":
        tenant, project = uuid4(), uuid4()
        query(h, "INSERT INTO control.tenants(id) VALUES (%s)", (tenant,))
        query(h, "INSERT INTO control.teams(id,tenant_id) VALUES (%s,%s)", (project, tenant))
        query(
            h,
            "INSERT INTO control.projects(id,tenant_id,name,billing_team_id) VALUES (%s,%s,'TEST other tenant',%s)",
            (project, tenant, project),
        )
        query(
            h,
            "UPDATE control.release_authority_sources SET tenant_id=%s,project_id=%s WHERE id=%s",
            (tenant, project, f["view"]["inputs"][0]["scope"]["source_id"]),
        )
        deployment = f["case"]["row"]["id"]
    response = h.client.get(
        "/internal/v1/incident-driver-inputs/" + deployment, headers=headers(f["release_tokens"][0])
    )
    assert response.status_code == 404 and "inputs" not in response.json()
