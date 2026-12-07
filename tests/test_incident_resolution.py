"""Fresh PostgreSQL/API; signed host/CUDA/cluster ports are TEST, not pilot proof."""

# ruff: noqa: F811

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.database import PgUnitOfWork
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_incident_resolution import ServingIncidentResolutionService
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem, RuntimeResult
from gpu_platform.transport.api import create_app
from gpu_platform_agent import incident_driver as native
from gpu_platform_client.client import Client
from gpu_platform_contracts.serving_incidents import POLICY, RESOLVED_EVENT
from gpu_platform_evidence import digest
from psycopg.types.json import Jsonb
from test_incident_driver_source_read import delegate, setup_native
from test_incident_driver_source_read import delegated as delegated
from test_incident_maintenance import maintenance_case as maintenance_case
from test_quota_accounting import query
from test_serving_groups import group_row
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as original_incident_case  # noqa: F401
from test_user_serving_routes import route_case as route_case
from typer.testing import CliRunner


@pytest.fixture
def incident_hold():
    return None


@pytest.fixture
def incident_case(h, original_incident_case, incident_hold):
    if incident_hold is not None:
        group = group_row(h, original_incident_case[0])
        query(
            h,
            "UPDATE control.credit_holds SET initial_microcredits=%s,unconsumed_microcredits=%s,provisional_microcredits=%s WHERE attempt_id=%s",
            (*incident_hold, group["attempt_id"]),
        )
    return original_incident_case


@pytest.fixture
def resolution_case(h, delegated, route_case, monkeypatch):
    f = delegated
    for index in range(2):
        delegate(h, f, index)
    journals = [native.probe(*params, create=True) for params in setup_native(h, f, monkeypatch)]
    saved = f["driver"].retain(
        h.operator,
        f["case"]["row"]["id"],
        dict(journals=journals, reason="TEST retained driver"),
        f["case"]["revision"],
        "retain",
    )
    row = f["case"]["row"]
    g = group_row(h, row)
    api, catalog = route_case[2:4]
    api.http = SimpleNamespace(base_url="https://TEST-cluster.invalid/")
    api.ca_sha256 = "a" * 64
    for node, item in zip(g["binding"]["user_runtime"]["nodes"], f["view"]["inputs"], strict=True):
        api.objects["/api/v1/nodes/" + node["name"]]["status"]["nodeInfo"] = dict(
            bootID=item["scope"]["boot_id"], architecture=node["architecture"]
        )
    with h.db.uow() as u:
        reviewer = UserWorkloadService.actor(u, h.bob)
    query(
        h,
        "UPDATE control.principals SET policy_admin=true,revision=revision+1 WHERE id=%s",
        (reviewer.id,),
    )
    manager = ServingIncidentResolutionService(h.db.uow, catalog)
    view = manager.read(h.bob, row["id"])
    values = dict(
        incident_id=view["cut"]["incident_id"],
        plan_sha256=view["cut"]["plan_sha256"],
        resolution_sha256=view["resolution_sha256"],
        policy=POLICY,
        reason="TEST independent final decision",
    )
    return SimpleNamespace(
        row=row,
        group=g,
        api=api,
        catalog=catalog,
        manager=manager,
        body=values,
        revision=f["case"]["revision"],
        reviewer=reviewer,
        driver=saved,
        fixture=f,
    )


def resolve(h, f, key="resolve", **changes):
    return f.manager.resolve(h.bob, f.row["id"], {**f.body, **changes}, f.revision, key)


def refresh(h, f):
    view = f.manager.read(h.bob, f.row["id"])
    f.body.update(
        plan_sha256=view["cut"]["plan_sha256"], resolution_sha256=view["resolution_sha256"]
    )


def add_open(h, f):
    query(
        h,
        """INSERT INTO control.usage_intervals(id,tenant_id,project_id,attempt_id,gpu,cpu,memory,started_at,observed_until)
          VALUES(%s,%s,%s,%s,1,100,1024,clock_timestamp()-interval '1 second',clock_timestamp())""",
        (uuid4(), f.group["tenant_id"], f.group["project_id"], f.group["attempt_id"]),
    )


def test_final_atomic_credit_and_quota_preserves_unknown_and_original_attempt_denial(
    h, resolution_case
):
    f, before = resolution_case, accounting(h)
    old_events = query(h, "SELECT * FROM control.serving_group_events ORDER BY position")
    result = resolve(h, f)
    assert result["state"] == "ResolvedOperatorBorneUnmeasured"
    assert result["operator_loss_microcredits"] is result["loss_cap_microcredits"] is None
    assert result["unmeasured_usage"] == "Unknown"
    assert result["kernel_transition_verified"] and result["device_reaccepted"]
    assert result["reservation_released"] and result["credit_hold_released"]
    for name in (
        "settlement_approved",
        "historical_usage_verified",
        "physical_return_verified",
        "current_native_fence_verified",
        "execution_enabled",
    ):
        assert not result[name]
    after = accounting(h)
    for name in (
        "usage_intervals",
        "ledger",
        "serving_settlements",
        "attempts",
        "serving_commands",
        "serving_deployments",
        "credit_costs",
    ):
        assert after[name] == before[name]
    assert after["reservations"][0]["state"] == after["credit_holds"][0]["state"] == "Released"
    assert all(r["reserved_gpu"] == 0 for r in after["quota_buckets"])
    posting = next(p for p in after["credit_postings"] if p["kind"] == "IncidentDisposition")
    assert (
        posting["amount_microcredits"] == 0
        and posting["group_id"] is None
        and posting["priced_usage_id"] is None
    )
    assert (
        query(h, "SELECT * FROM control.serving_group_events ORDER BY position")[:-1] == old_events
    )
    assert resolve(h, f) == result
    assert (
        ServingIncidentResolutionService(h.db.uow, f.catalog).read(h.bob, f.row["id"])["resolution"]
        == result
    )
    view = ServingIncidentService(h.db.uow).read(h.bob, f.row["id"])
    assert view["execution_retirement"]["retired"] and not view["launch_quarantine"]["blocked"]
    with h.db.uow() as u, pytest.raises(Problem, match="ServingIncidentQuarantined"):
        u.serving_incidents.require_runtime_launch_allowed(f.group)
    with pytest.raises(Problem, match="IncidentAlreadyResolved"):
        resolve(h, f, key="different")


@pytest.mark.parametrize(
    "fault",
    [
        "boot",
        "node",
        "namespace",
        "cluster",
        "source",
        "hold",
        "event",
        "financial",
        "digest",
        "revision",
        "self",
        "revoked",
    ],
)
def test_current_drift_or_bad_authority_refuses_without_financial_writes(h, resolution_case, fault):
    f = resolution_case
    runtime = f.group["binding"]["user_runtime"]
    if fault == "boot":
        f.api.objects["/api/v1/nodes/" + runtime["nodes"][0]["name"]]["status"]["nodeInfo"][
            "bootID"
        ] = str(uuid4())
    elif fault in {"node", "namespace", "cluster"}:
        path = (
            "/api/v1/nodes/" + runtime["nodes"][0]["name"]
            if fault == "node"
            else "/api/v1/namespaces/"
            + ("kube-system" if fault == "cluster" else runtime["namespace"]["name"])
        )
        f.api.objects[path]["metadata"]["uid"] = str(uuid4())
    elif fault == "source":
        query(h, "UPDATE control.release_authority_sources SET revoked=true")
    elif fault == "hold":
        query(
            h,
            "UPDATE control.credit_holds SET unconsumed_microcredits=unconsumed_microcredits+1 WHERE attempt_id=%s",
            (f.group["attempt_id"],),
        )
    elif fault == "event":
        with h.db.uow() as u:
            u.serving_groups.event(f.group["id"], "TEST-new-cut", {})
            u.commit()
    elif fault == "financial":
        add_open(h, f)
    elif fault == "digest":
        f.body["resolution_sha256"] = "f" * 64
    elif fault == "revision":
        f.revision -= 1
    elif fault == "revoked":
        query(h, "UPDATE control.principals SET policy_admin=false WHERE id=%s", (f.reviewer.id,))
    original = accounting(h)
    with pytest.raises(Problem):
        if fault == "self":
            f.manager.resolve(h.operator, f.row["id"], f.body, f.revision, "self")
        else:
            resolve(h, f)
    assert accounting(h) == original
    assert not query(
        h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (RESOLVED_EVENT,)
    )


@pytest.mark.parametrize("incident_hold", [(999, 17, 23)])
def test_open_unknown_not_closed_or_billed_and_hold_not_loss_cap(h, resolution_case, incident_hold):
    f = resolution_case
    add_open(h, f)
    refresh(h, f)
    before = accounting(h)
    result = resolve(h, f)
    after = accounting(h)
    assert after["usage_intervals"] == before["usage_intervals"]
    assert after["ledger"] == before["ledger"] == []
    assert (
        next(r for r in after["credit_holds"] if r["attempt_id"] == f.group["attempt_id"])[
            "initial_microcredits"
        ]
        == 999
    )
    assert result["target"]["credit_hold"]["unconsumed_microcredits"] == "17"
    assert result["target"]["credit_hold"]["provisional_microcredits"] == "23"
    assert result["operator_loss_microcredits"] is None
    with h.db.uow() as u, pytest.raises(Problem, match="ServingIncidentResolved"):
        actor = UserWorkloadService.actor(u, h.bob)
        w = u.workloads.get(actor, f.group["workload_id"], lock=True)
        u.accounting.record(w, RuntimeResult(w["generation"], "Cancel", True, "TEST-empty"), None)


def test_audit_failure_rolls_back_every_financial_and_history_change(
    h, resolution_case, monkeypatch
):
    f, original = resolution_case, accounting(h)

    def fail(*args, **kwargs):
        raise RuntimeError("TEST final audit failure")

    with monkeypatch.context() as patch:
        patch.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError, match="final audit failure"):
            resolve(h, f)
    assert accounting(h) == original
    assert not query(
        h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (RESOLVED_EVENT,)
    )
    assert resolve(h, f)["reservation_released"]


@pytest.mark.parametrize("same", [True, False])
def test_concurrent_decisions_one_disposition_no_double_release(h, resolution_case, same):
    f = resolution_case

    def call(n):
        try:
            return h.db.run(lambda: resolve(h, f, key="same" if same else f"different-{n}"))
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(call, range(4)))
    successes = [v for v in values if isinstance(v, dict)]
    assert len(successes) == (4 if same else 1)
    assert all(v == successes[0] for v in successes)
    assert (
        len(query(h, "SELECT * FROM control.credit_postings WHERE kind='IncidentDisposition'")) == 1
    )


def test_commit_reply_loss_restart_replay_and_permission_recheck(h, resolution_case, monkeypatch):
    f, original = resolution_case, PgUnitOfWork.commit

    def lost(u):
        original(u)
        raise RuntimeError("TEST reply lost after commit")

    with monkeypatch.context() as patch:
        patch.setattr(PgUnitOfWork, "commit", lost)
        with pytest.raises(RuntimeError, match="reply lost"):
            resolve(h, f)
    f.manager = ServingIncidentResolutionService(h.db.uow, f.catalog)
    assert resolve(h, f)["state"] == "ResolvedOperatorBorneUnmeasured"
    query(
        h,
        "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE id=%s",
        (f.reviewer.id,),
    )
    with pytest.raises(Problem):
        resolve(h, f)


def test_official_API_closed_contract_CAS_private_history(h, resolution_case):
    f = resolution_case
    app = create_app(
        h.service, h.db.run, "TEST-resolution-cursor-secret-over-32", user_serving_catalog=f.catalog
    )
    path = f"/api/v1/user-serving-deployments/{f.row['id']}/incident"
    headers = {
        "Authorization": "Bearer " + h.bob,
        "Idempotency-Key": "api",
        "If-Match": f'"{f.revision}"',
    }
    with TestClient(app) as client:
        response = client.get(path + "/resolution", headers=headers)
        assert response.status_code == 200, response.text
        assert response.headers["cache-control"] == "no-store"
        assert (
            client.post(
                path + ":resolve", headers=headers, json={**f.body, "fencing_verified": True}
            ).status_code
            == 422
        )
        assert (
            client.post(
                path + ":resolve",
                headers={k: v for k, v in headers.items() if k != "If-Match"},
                json=f.body,
            ).status_code
            == 428
        )
        response = client.post(path + ":resolve", headers=headers, json=f.body)
        assert response.status_code == 200, response.text
        assert (
            client.post(path + ":resolve", headers=headers, json=f.body).json() == response.json()
        )
        assert client.get(path, headers=headers).json()["resolution"] == response.json()
        group_response = client.get(
            f"/api/v1/serving-deployments/{f.row['id']}/group", headers=h.headers
        )
        assert group_response.status_code == 200, group_response.text
        group = group_response.json()
        assert group["reservation_released"] and not group["release_verified"]
        assert group["incident_resolution"] == response.json()


def test_DB_refuses_partial_resolution_or_unlinked_noncharge_posting(h, resolution_case):
    f = resolution_case
    with pytest.raises(psycopg.Error):
        query(
            h,
            "INSERT INTO control.credit_postings(id,tenant_id,project_id,kind,amount_microcredits) VALUES(%s,%s,%s,'IncidentDisposition',0)",
            (uuid4(), f.group["tenant_id"], f.group["project_id"]),
        )
    view = f.manager.read(h.bob, f.row["id"])
    forged = dict(
        **view["cut"],
        id=str(uuid4()),
        reviewer_id=str(f.reviewer.id),
        reviewer_revision=2,
        credit_posting_id=str(uuid4()),
    )
    with pytest.raises(psycopg.Error):
        query(
            h,
            "INSERT INTO control.serving_group_events(group_id,kind,body) VALUES(%s,%s,%s)",
            (f.group["id"], RESOLVED_EVENT, Jsonb(forged)),
        )
    assert not query(
        h, "SELECT * FROM control.serving_group_events WHERE kind=%s", (RESOLVED_EVENT,)
    )


@pytest.mark.parametrize("fault", ["expired", "mid-read-boot", "denied-transport"])
def test_current_cut_expiry_or_second_read_change_rolls_back(
    h, resolution_case, monkeypatch, fault
):
    f = resolution_case
    original = accounting(h)
    if fault == "expired":
        from gpu_platform.application import serving_incident_resolution as module

        ticks = iter((0, 61))
        monkeypatch.setattr(module.time, "monotonic", lambda: next(ticks))
    else:
        request, calls = f.api.request, []

        def changed(method, path, body=None):
            calls.append(path)
            if fault == "denied-transport":
                return 403, {}
            if len(calls) == 5:
                node = f.group["binding"]["user_runtime"]["nodes"][0]
                f.api.objects["/api/v1/nodes/" + node["name"]]["status"]["nodeInfo"]["bootID"] = (
                    str(uuid4())
                )
            return request(method, path, body)

        monkeypatch.setattr(f.api, "request", changed)
    with pytest.raises(Problem):
        resolve(h, f)
    assert accounting(h) == original


def test_prior_independent_metadata_review_does_not_require_a_third_reviewer(h, resolution_case):
    f = resolution_case
    f.fixture["driver"].review(
        h.bob,
        f.row["id"],
        dict(
            probe_id=f.driver["id"],
            receipt_sha256=digest(f.driver),
            reason="TEST independent review",
        ),
        f.revision,
        "review",
    )
    refresh(h, f)
    assert resolve(h, f)["reviewer_id"] == str(f.reviewer.id)


def test_official_CLI_and_client_to_real_local_API(h, resolution_case, tmp_path, monkeypatch):
    import gpu_platform_cli.main as cli
    from gpu_platform_cli.main import app

    f = resolution_case
    api = create_app(
        h.service, h.db.run, "TEST-resolution-cli-secret-over-32", user_serving_catalog=f.catalog
    )
    with TestClient(api) as http, Client("http://testserver", h.bob) as client:

        def request(method, path, **kwargs):
            response = http.request(
                method,
                path,
                headers={"Authorization": "Bearer " + h.bob, **kwargs.pop("headers", {})},
                **kwargs,
            )
            response.raise_for_status()
            return response.json()

        monkeypatch.setattr(client, "request", request)

        monkeypatch.setattr(cli, "Client", lambda *args, **kwargs: client)
        token = tmp_path / "bob.token"
        token.write_text(h.bob)
        token.chmod(0o600)
        args = ["--url", "http://testserver", "--token-file", str(token)]
        path = tmp_path / "decision.json"
        path.write_text(json.dumps(f.body))
        result = CliRunner().invoke(
            app, [*args, "serving", "incident-resolution", str(f.row["id"])]
        )
        assert result.exit_code == 0, result.output
        assert json.loads(result.stdout)["resolution_sha256"] == f.body["resolution_sha256"]
        result = CliRunner().invoke(
            app,
            [
                *args,
                "serving",
                "incident-resolve",
                str(f.row["id"]),
                str(path),
                "--revision",
                str(f.revision),
                "--key",
                "cli",
            ],
        )
        assert result.exit_code == 0, result.output
        assert json.loads(result.stdout)["state"] == "ResolvedOperatorBorneUnmeasured"


def test_other_unknown_hold_keeps_tenant_protection_and_original_disposition_is_immutable(
    h, resolution_case
):
    f = resolution_case
    other = query(
        h,
        "SELECT id FROM control.credit_holds WHERE attempt_id<>%s LIMIT 1",
        (f.group["attempt_id"],),
    )[0]["id"]
    # Independent TEST exposure; not another proof or an operational mutation.
    query(
        h,
        "UPDATE control.credit_holds SET state='Unknown',released_at=NULL,unconsumed_microcredits=47 WHERE id=%s",
        (other,),
    )
    original = query(h, "SELECT * FROM control.credit_holds WHERE id=%s", (other,))
    result = resolve(h, f)
    assert query(h, "SELECT * FROM control.credit_holds WHERE id=%s", (other,)) == original
    with h.db.uow() as u:
        assert u.credit_execution.uncertain(f.group["tenant_id"])
    with pytest.raises(psycopg.Error):
        query(h, "DELETE FROM control.credit_postings WHERE id=%s", (result["credit_posting_id"],))
    with pytest.raises(psycopg.Error):
        query(
            h, "UPDATE control.serving_group_events SET body='{}' WHERE kind=%s", (RESOLVED_EVENT,)
        )


def test_source_registration_contributor_cannot_make_final_decision(h, resolution_case):
    f = resolution_case
    source = query(h, "SELECT id FROM control.release_authority_sources LIMIT 1")[0]["id"]
    with h.db.uow() as u:
        actor = UserWorkloadService.actor(u, h.bob)
        u.operations.audit(
            actor, f.group["project_id"], "release-authority.register", source, dict(TEST=True)
        )
        u.commit()
    original = accounting(h)
    with pytest.raises(Problem, match="IndependentIncidentReviewerRequired"):
        resolve(h, f)
    assert accounting(h) == original


@pytest.mark.parametrize("hold_preserved", [True, False])
def test_new_group_can_reserve_same_physical_scope_without_reopening_original(
    h, resolution_case, hold_preserved
):
    from gpu_platform.application.serving_groups import ServingGroupService
    from test_user_serving import create, draft, reserve

    f = resolution_case
    if hold_preserved:
        before = accounting(h)
        view = f.manager.read_readmission(h.bob, f.row["id"])
        decision = f.manager.readmit(
            h.bob,
            f.row["id"],
            dict(
                incident_id=f.body["incident_id"],
                reason="TEST keep old hold",
                review_sha256=view["review_sha256"],
            ),
            f.revision,
            "future",
        )
        assert accounting(h) == before
    else:
        resolve(h, f)
    values = draft(h)
    values["name"] = "TEST next measured run"
    response = create(h, values, key="next-intent")
    assert response.status_code == 201, response.text
    row = response.json()
    preview = h.client.post(f"/api/v1/serving-deployments/{row['id']}:preflight", headers=h.headers)
    assert preview.status_code == 200, preview.text
    assert preview.json()["credit"]["exposure_blocked"] is False
    assert preview.json()["quota"]["fits"] is (not hold_preserved)
    response = reserve(h, row, key="next-reserve")
    if hold_preserved:
        assert (
            response.status_code == 409 and response.json()["error"]["code"] == "QuotaUnavailable"
        )
        quota_input = dict(
            readmission_id=decision["id"],
            readmission_sha256=digest(decision),
            reason="TEST release only GPU quota",
        )

        def release_quota(credential, key, **changes):
            return f.manager.release_gpu_quota(
                credential, f.row["id"], {**quota_input, **changes}, f.revision, key
            )

        with pytest.raises(Problem, match="IndependentIncidentReviewerRequired"):
            release_quota(h.operator, "quota-operator")
        with pytest.raises(Problem, match="IncidentReadmissionChanged"):
            release_quota(h.bob, "quota-stale", readmission_sha256="0" * 64)
        before_release = accounting(h)
        receipt = release_quota(h.bob, "quota-only")
        assert receipt["gpu"] == 2 and not receipt["credit_hold_released"]
        assert release_quota(h.bob, "quota-only") == receipt
        assert release_quota(h.bob, "quota-other-key") == receipt
        assert accounting(h) == before_release
        response = reserve(h, row, key="next-reserve-with-quota")
    assert response.status_code == 200, response.text
    binding = {
        key: copy.deepcopy(f.group["binding"][key])
        for key in (
            "tenant_id",
            "project_id",
            "pool_id",
            "cluster_uid",
            "namespace",
            "namespace_uid",
            "queue",
            "queue_uid",
            "scope_id",
            "ranks",
        )
    }
    runtime = copy.deepcopy(f.group["binding"]["user_runtime"])
    runtime["revision_sha256"] = row["plan"]["revision_sha256"]
    ServingGroupService(h.db.uow).prepare(
        h.token, row["id"], 2, binding, "next-prepare", user_runtime=runtime
    )
    next_group = group_row(h, row)
    assert next_group["id"] != f.group["id"] and next_group["attempt_id"] != f.group["attempt_id"]
    assert (
        next_group["binding"]["user_runtime"]["nodes"]
        == f.group["binding"]["user_runtime"]["nodes"]
    )
    assert next_group["binding"]["cluster_uid"] == f.group["binding"]["cluster_uid"]
    with h.db.uow() as u:
        assert u.serving_incidents.execution_retirement(f.group)["retired"]
        assert not u.serving_incidents.execution_retirement(next_group)["retired"]


def test_readmit_future_allocations_preserves_hold_and_later_disposition(h, resolution_case):
    f = resolution_case
    before = accounting(h)
    view = f.manager.read_readmission(h.bob, f.row["id"])
    body = dict(
        incident_id=f.body["incident_id"],
        review_sha256=view["review_sha256"],
        reason="TEST reviewed two independent driver journals",
    )

    def readmit(credential=h.bob, key="new-only", **changes):
        return f.manager.readmit(credential, f.row["id"], {**body, **changes}, f.revision, key)

    with pytest.raises(Problem, match="IndependentIncidentReviewerRequired"):
        readmit(h.operator)
    with pytest.raises(Problem, match="IncidentReadmissionChanged"):
        readmit(review_sha256="0" * 64)
    with h.db.uow() as u:
        assert u.serving_incidents.launch_quarantine(f.group["binding"]["user_runtime"])["blocked"]
    result = readmit()
    assert result["original_attempt_permanently_retired"] and result["future_allocations_only"]
    assert not any(
        result[k] for k in ("reservation_released", "credit_hold_released", "settlement_approved")
    )
    assert readmit() == result
    with pytest.raises(Problem, match="IncidentAlreadyReadmitted"):
        readmit(key="other")
    with h.db.uow() as u:
        assert u.serving_incidents.resolution(f.group["id"]) is None
        assert not u.serving_incidents.launch_quarantine(f.group["binding"]["user_runtime"])[
            "blocked"
        ]
        assert u.serving_incidents.execution_retirement(f.group)["retired"]
        assert u.credit_execution.uncertain(f.group["tenant_id"])
        assert not u.credit_execution.uncertain(
            f.group["tenant_id"], serving_project=f.group["project_id"]
        )
        assert u.credit_execution.uncertain(f.group["tenant_id"], serving_project=uuid4())
    assert accounting(h) == before
    assert f.manager.read_readmission(h.bob, f.row["id"])["readmission"] == result
    refresh(h, f)
    assert resolve(h, f)["credit_hold_released"]


@pytest.mark.parametrize("incident_hold", [(1020, 1020, 0)])
def test_readmission_http_one_receipt_preserves_1020_and_denies_client_proof(
    h, resolution_case, incident_hold
):
    f = resolution_case
    app = create_app(
        h.service,
        h.db.run,
        "TEST-readmission-cursor-secret-over-32",
        user_serving_catalog=f.catalog,
    )
    path = f"/api/v1/user-serving-deployments/{f.row['id']}/incident"
    headers = {
        "Authorization": "Bearer " + h.bob,
        "If-Match": f'"{f.revision}"',
        "Idempotency-Key": "driver-review",
    }
    before = accounting(h)
    assert any(
        r["attempt_id"] == f.group["attempt_id"] and r["unconsumed_microcredits"] == 1020
        for r in before["credit_holds"]
    )
    with TestClient(app) as api:
        planned = api.get(path + "/readmission", headers=headers)
        assert planned.status_code == 200
        body = dict(
            incident_id=f.body["incident_id"],
            review_sha256=planned.json()["review_sha256"],
            reason="TEST future reservations only",
        )
        assert (
            api.post(
                path + ":readmit", headers=headers, json={**body, "credit_hold_released": True}
            ).status_code
            == 422
        )
        saved = api.post(path + ":readmit", headers=headers, json=body)
        assert saved.status_code == 200, saved.text
        assert api.post(path + ":readmit", headers=headers, json=body).json() == saved.json()
        historic = api.get(path + "/readmission", headers=headers).json()
        assert historic["readmission"] == saved.json() and historic["historical_receipt"]
    assert accounting(h) == before


def test_readmission_keeps_other_unknown_holds_and_changed_exposure_blocking(h, resolution_case):
    f = resolution_case
    view = f.manager.read_readmission(h.bob, f.row["id"])
    f.manager.readmit(
        h.bob,
        f.row["id"],
        dict(
            incident_id=f.body["incident_id"],
            review_sha256=view["review_sha256"],
            reason="TEST exact hold",
        ),
        f.revision,
        "exact",
    )

    def blocked():
        with h.db.uow() as u:
            return u.credit_execution.uncertain(
                f.group["tenant_id"], serving_project=f.group["project_id"]
            )

    assert not blocked()
    other = query(
        h,
        "SELECT id FROM control.credit_holds WHERE attempt_id<>%s LIMIT 1",
        (f.group["attempt_id"],),
    )[0]["id"]
    query(
        h, "UPDATE control.credit_holds SET state='Unknown',released_at=NULL WHERE id=%s", (other,)
    )
    assert blocked()
    query(
        h,
        "UPDATE control.credit_holds SET state='Released',released_at=clock_timestamp() WHERE id=%s",
        (other,),
    )
    assert not blocked()
    query(
        h,
        "UPDATE control.credit_holds SET initial_microcredits=initial_microcredits+1, unconsumed_microcredits=unconsumed_microcredits+1 WHERE attempt_id=%s",
        (f.group["attempt_id"],),
    )
    assert blocked()
