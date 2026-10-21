"""Real fresh DB/API lifecycle over synthetic LWS. No physical/runtime authority."""

import hashlib
import json
import secrets
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.access_signer import LocalAccessSigner
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB
from gpu_platform.adapters.postgres.execution_objects import ExecutionObjects
from gpu_platform.application.access_credentials import AccessCredentialService
from gpu_platform.application.access_leases import AccessLeaseService
from gpu_platform.application.cluster_sessions import ClusterSessionService
from gpu_platform.application.execution_objects import ExecutionObjectService
from gpu_platform.domain.models import Problem
from gpu_platform.entrypoints.restore_database_audit import _table_state
from gpu_platform.transport.api import create_app
from test_access_credentials import activate
from test_access_leases import change, stable
from test_administration import membership
from test_quota_accounting import query
from test_serving_groups import group_row
from test_user_serving_routes import route_case as route_case

PATH = "/api/v1/cluster-access-leases"


def snapshot(h):
    return {
        table: query(h, "SELECT row_to_json(t) AS row FROM control." + table + " t")
        for table in (
            "reservations",
            "credit_holds",
            "usage_intervals",
            "ledger",
            "quota_buckets",
            "serving_commands",
            "agents",
        )
    }


@pytest.fixture
def serving(h, route_case):
    row, route, api, catalog, manager, worker = route_case
    manager.register(h.operator, row["id"], route, 0, "register")
    manager.start(h.token, row["id"], 3, "start")
    assert worker.once()
    group = group_row(h, row)
    assert group["lws_uid"] is not None
    values = dict(
        project_id=str(group["project_id"]),
        serving_group_id=str(group["id"]),
        lws_uid=str(group["lws_uid"]),
        cluster_uid=group["binding"]["cluster_uid"],
        namespace_uid=group["binding"]["namespace_uid"],
        profile="workload-observer",
        ttl_seconds=600,
        reason="inspect own central LWS",
    )
    return group, values, api, worker


def create(h, values, key="serving-access", token=None):
    return h.client.post(
        PATH,
        json=values,
        headers={"Authorization": "Bearer " + (token or h.token), "Idempotency-Key": key},
    )


def approve(h, values):
    response = create(h, values)
    assert response.status_code == 201, response.text
    response = change(h, response.json(), "approve")
    assert response.status_code == 200, response.text
    return response.json()


def objects(h, group, lease, token=None, **options):
    return h.client.get(
        PATH + f"/{lease['id']}/attempts/{group['attempt_id']}/objects",
        headers={"Authorization": "Bearer " + (token or h.token)},
        **options,
    )


def test_existing_request_approve_objects_renew_revoke_and_restart_without_agent(h, serving):
    group, values, api, _ = serving
    before, calls = snapshot(h), len(api.calls)
    lease = approve(h, values)
    assert lease["agent_id"] is lease["source_id"] is lease["agent_revision"] is None
    assert lease["serving_group_id"] == str(group["id"])
    proof = objects(h, group, lease)
    assert proof.status_code == 200, proof.text
    proof = proof.json()
    assert proof["target_kind"] == "serving-group" and proof["source_id"] is None
    assert not proof["live_observation"] and not proof["accounting_authority"]
    assert len(proof["items"]) == 1
    assert proof["items"][0]["resource"] == "leaderworkersets"
    assert proof["items"][0]["object_uid"] == str(group["lws_uid"])
    assert "job_uid" not in proof["items"][0] and "rank" not in proof["items"][0]
    assert "compiled_manifest" not in json.dumps(proof)
    assert objects(h, group, lease, h.operator).status_code == 403
    assert objects(h, group, lease, h.bob).status_code == 404
    assert objects(h, group, lease, params={"watch": "true"}).status_code == 400
    # Reconstruct the existing service; persisted target is not a process cache.
    assert (
        ExecutionObjectService(h.db.uow).read(h.token, lease["id"], group["attempt_id"])[
            "serving_group_id"
        ]
        == group["id"]
    )
    renewed = change(h, lease, "renew", ttl_seconds=600).json()
    assert objects(h, group, lease).status_code == 403
    approved = change(h, renewed, "approve", key="again").json()
    assert objects(h, group, lease).status_code == 200
    revoked = change(h, approved, "revoke").json()
    assert objects(h, group, lease).status_code == 403
    assert stable(create(h, values).json()) == stable(revoked)
    assert snapshot(h) == before and len(api.calls) == calls


@pytest.mark.parametrize(
    "field", ["serving_group_id", "lws_uid", "cluster_uid", "namespace_uid", "project_id"]
)
def test_wrong_group_uid_project_and_namespace_pins_never_create_lease(h, serving, field):
    _, values, _, _ = serving
    before = snapshot(h)
    bad = values | {field: str(uuid4())}
    result = create(h, bad)
    assert result.status_code in {404, 409}, result.text
    assert not query(h, "SELECT * FROM control.access_leases") and snapshot(h) == before


@pytest.mark.parametrize(
    "extra",
    [
        dict(agent_id=str(uuid4())),
        dict(source_id=str(uuid4())),
        dict(profile="workload-log-reader"),
        dict(profile="infra-admin"),
    ],
)
def test_mixed_agent_or_content_profile_requests_are_not_silently_promoted(h, serving, extra):
    _, values, _, _ = serving
    assert create(h, values | extra).status_code == 422
    assert not query(h, "SELECT * FROM control.access_leases")


def test_probe_credential_reuses_issuer_history_current_checks_and_revoke(h, serving):
    group, values, _, _ = serving
    lease = approve(h, values)
    signer = LocalAccessSigner(uuid4(), uuid4(), secrets.token_bytes(32))
    before = snapshot(h)
    app = create_app(
        h.service, h.db.run, "serving-access-test-secret-over32bytes", access_signer=signer
    )
    with TestClient(app) as client:
        assert activate(h, client).status_code == 200
        response = client.post(
            PATH + f"/{lease['id']}:credential",
            json={"audience": signer.audience},
            headers=h.headers,
        )
        assert response.status_code == 200, response.text
        credential = response.json()["token"]
        result = client.get(
            "/api/v1/access-probe", headers={"Authorization": "Bearer " + credential}
        )
        assert result.status_code == 200, result.text
        assert result.json()["source_id"] is None and result.json()["serving_group_id"] == str(
            group["id"]
        )
        grant = AccessCredentialService(h.db.uow, signer).authorize(credential, lambda g: g)
        assert grant.serving_lws_uid == group["lws_uid"]
        assert (
            client.get("/api/v1/me", headers={"Authorization": "Bearer " + credential}).status_code
            == 401
        )
        assert not client.get("/api/v1/capabilities", headers=h.headers).json()["cluster_access"]
        change(h, lease, "revoke")
        assert (
            client.get(
                "/api/v1/access-probe", headers={"Authorization": "Bearer " + credential}
            ).status_code
            == 403
        )
    rows = query(h, "SELECT token_hash FROM control.access_credentials")
    assert rows == [{"token_hash": hashlib.sha256(credential.encode()).hexdigest()}]
    assert snapshot(h) == before


@pytest.mark.parametrize("fault", ["membership", "principal", "approver", "expiry"])
def test_current_authority_drift_invalidates_approval_and_object_read(h, serving, fault):
    group, values, _, _ = serving
    lease = approve(h, values)
    before = snapshot(h)
    statements = {
        "membership": (
            "UPDATE control.memberships SET revision=revision+1 WHERE principal_id=%s",
            (ALICE,),
        ),
        "principal": ("UPDATE control.principals SET revision=revision+1 WHERE id=%s", (ALICE,)),
        "approver": ("UPDATE control.principals SET revision=revision+1 WHERE policy_admin", ()),
        "expiry": (
            "UPDATE control.access_leases SET expires_at=clock_timestamp() WHERE id=%s",
            (lease["id"],),
        ),
    }
    sql, args = statements[fault]
    query(h, sql, args)
    assert objects(h, group, lease).status_code == 403
    assert snapshot(h) == before


def test_same_request_and_approval_races_have_one_history_and_CAS_winner(h, serving):
    _, values, _, _ = serving
    service = AccessLeaseService(h.db.uow)
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(lambda _: service.request(h.token, values, "same"), range(8)))
    assert len({r["id"] for r in rows}) == 1
    row = rows[0]

    def approve_once(index):
        try:
            service.change(
                h.operator, row["id"], "approve", {"reason": "race"}, 1, "approve-" + str(index)
            )
            return "winner"
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(approve_once, range(8)))
    assert results.count("winner") == 1 and results.count("RevisionMismatch") == 7
    assert len(query(h, "SELECT * FROM control.access_lease_events")) == 2


@pytest.mark.parametrize(
    "mutation",
    [
        "serving_lws_uid",
        "serving_group_id",
        "source_id",
        "agent_id",
        "namespace_uid",
        "principal_id",
        "profile",
    ],
)
def test_database_refuses_mixed_or_rebound_target_without_erasing_history(h, serving, mutation):
    _, values, _, _ = serving
    lease = approve(h, values)
    with pytest.raises(psycopg.Error):
        query(
            h,
            "UPDATE control.access_leases SET " + mutation + "=%s WHERE id=%s",
            ("project-observer" if mutation == "profile" else str(uuid4()), lease["id"]),
        )
    assert (
        query(h, "SELECT serving_lws_uid FROM control.access_leases")[0]["serving_lws_uid"]
        == serving[0]["lws_uid"]
    )


def test_recorded_Pod_UIDs_use_latest_original_event_without_job_or_rank_inference(h, serving):
    group, values, _, _ = serving
    lease = approve(h, values)
    pods = [str(uuid4()), str(uuid4())]
    with h.db.uow() as u:
        u.serving_groups.event(
            group["id"],
            "UidGraphObserved",
            dict(
                state="GroupReady",
                lws_uid=str(group["lws_uid"]),
                pod_uids=pods,
                endpoint_ready=False,
            ),
        )
        u.commit()
    proof = objects(h, group, lease).json()
    members = [item for item in proof["items"] if item["resource"] == "pods"]
    assert {item["object_uid"] for item in members} == set(pods)
    assert all("job_uid" not in item and "rank" not in item for item in members)
    with h.db.uow() as u:
        u.serving_groups.event(
            group["id"],
            "UidGraphObserved",
            dict(state="Pending", lws_uid=str(group["lws_uid"]), pod_uids=[], endpoint_ready=False),
        )
        u.commit()
    assert len(objects(h, group, lease).json()["items"]) == 1


def test_attempt_mismatch_and_deadline_crossing_fail_closed(h, serving, monkeypatch):
    group, values, _, _ = serving
    lease = approve(h, values)
    assert objects(h, group | dict(attempt_id=uuid4()), lease).status_code == 404
    before = snapshot(h)
    read = ExecutionObjects.read

    def expired(self, target, attempt):
        result = read(self, target, attempt)
        self.c.execute(
            "UPDATE control.access_leases SET expires_at=clock_timestamp() WHERE id=%s",
            (target["id"],),
        )
        return result

    monkeypatch.setattr(ExecutionObjects, "read", expired)
    assert objects(h, group, lease).status_code == 403
    assert snapshot(h) == before


def test_project_observer_requires_its_own_approval_without_becoming_owner(h, serving):
    group, values, _, _ = serving
    result = membership(h, target=BOB, revision=0, active=True, key="join-project")
    assert result.status_code == 200, result.text
    assert create(h, values, token=h.bob).status_code == 409
    result = create(h, values | dict(profile="project-observer"), key="project-read", token=h.bob)
    assert result.status_code == 201, result.text
    lease = change(h, result.json(), "approve").json()
    assert objects(h, group, lease, h.bob).status_code == 200
    assert objects(h, group, lease).status_code == 404


def test_serving_target_does_not_activate_legacy_cluster_session_or_mask_restore_history(
    h, serving
):
    _, values, _, _ = serving
    lease = approve(h, values)
    service = ClusterSessionService(h.db.uow, None, None)
    with pytest.raises(Problem, match="ServingClusterReaderUnavailable"):
        service.provision(
            h.token, lease["id"], 0, lease["revision"], "reader not yet verified", "provision"
        )
    assert not query(h, "SELECT * FROM control.cluster_sessions")
    with h.db.uow() as u:
        with pytest.raises(ValueError, match="new access targets"):
            _table_state(u.conn, legacy_access_targets=True)


@pytest.mark.parametrize(
    "pods", [["not-a-uid"], [["nested"]], [str(uuid4())] * 2, [str(uuid4())] * 17]
)
def test_malformed_or_duplicate_member_history_is_not_access_evidence(h, serving, pods):
    group, values, _, _ = serving
    lease = approve(h, values)
    with h.db.uow() as u:
        u.serving_groups.event(
            group["id"], "UidGraphObserved", dict(lws_uid=str(group["lws_uid"]), pod_uids=pods)
        )
        u.commit()
    assert objects(h, group, lease).status_code == 409
