"""User-LWS pins to durable NRI projections; fixtures are not allocation authority."""

# ruff: noqa: F811

import copy
import hashlib
import json
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
import uvicorn
from conftest import query
from gpu_platform.application.serving_observations import ServingObservationService
from gpu_platform_client.client import Client
from gpu_platform_evidence import digest
from test_observation_ingest import admin, append, batches, registration
from test_user_serving_metering import metered_user  # noqa: F401


def accounting_state(h):
    return {
        table: query(h, f"SELECT to_jsonb(t) AS value FROM control.{table} t ORDER BY 1::text")
        for table in (
            "usage_intervals",
            "ledger",
            "credit_holds",
            "credit_postings",
            "reservations",
            "quota_buckets",
            "serving_usage_reports",
            "serving_settlements",
        )
    }


@pytest.fixture
def observed(h, metered_user):
    f = metered_user
    group = query(h, "SELECT * FROM control.serving_groups WHERE id=%s", (f["group"]["id"],))[0]
    key, reg = registration()
    reg["registration"]["scope"].update(
        cluster_uid=f["binding"]["cluster_uid"],
        node_uid=f["binding"]["ranks"][0]["node_uid"],
    )
    reg["pod_uids"] = [f["pods"][0]]
    token = "serving-observer-" + uuid4().hex
    source = {
        "project_id": h.project,
        "registration": reg,
        "token_hash": hashlib.sha256(token.encode()).hexdigest(),
        "reason": "user LWS rank observer",
    }
    result = h.client.post("/api/v1/observation-sources", json=source, headers=admin(h))
    assert result.status_code == 200, result.text
    bs = batches(reg)
    item = {
        "pod": {
            "id": "a" * 64,
            "uid": f["pods"][0],
            "namespace": f["binding"]["namespace"],
            "name": "user-serving-rank-0",
            "runtime_handler": "runc",
        },
        "container": {
            "id": "b" * 64,
            "pod_sandbox_id": "a" * 64,
            "name": "model",
            "state": 2,
            "created_at": 1,
            "started_at": 2,
            "finished_at": None,
        },
    }
    bs[1]["projection"] = [{**copy.deepcopy(item), "assessment": "RecoveredUnproven"}]
    bs[2]["projection"] = [copy.deepcopy(item)]
    for index, batch in enumerate(bs):
        if index:
            batch["previous_hash"] = digest(bs[index - 1])
    obs = key, reg, token, source
    for batch in bs[:3]:
        result = append(h, obs, batch)
        assert result.status_code == 200, result.text
    deployment = query(
        h, "SELECT * FROM control.serving_deployments WHERE id=%s", (group["deployment_id"],)
    )[0]
    values = {
        "source_id": reg["registration"]["source_id"],
        "session_id": bs[0]["session_id"],
        "sequence": 2,
        "rank": 0,
        "pod_uid": f["pods"][0],
        "container_id": "b" * 64,
        "reason": "pin retained rank observation",
    }
    return {
        **f,
        "group": group,
        "deployment": deployment,
        "observer": obs,
        "batches": bs,
        "values": values,
    }


def create_link(h, observed, values=None, key="link"):
    f = observed
    return h.client.post(
        f"/api/v1/serving-deployments/{f['group']['deployment_id']}/observation-links",
        json=values or f["values"],
        headers=admin(h, key, f["deployment"]["revision"]),
    )


def test_controller_links_only_current_signed_member_and_replays_without_a_second_write(
    h, observed
):
    from types import SimpleNamespace

    from scripts.runtime_nvidia_serving import KubernetesNvidiaServing

    g = observed["group"]
    group = {k: str(g[k]) for k in ("id", "deployment_id", "lws_uid", "attempt_id")}
    _, reg, _, _ = observed["observer"]
    pod = observed["values"]["pod_uid"]
    selector = dict(rank=0, pod_uid=pod, boot_id=reg["registration"]["scope"]["boot_id"])
    members = [dict(member_selector=selector)]
    pods = [
        dict(
            metadata=dict(uid=pod),
            status=dict(
                containerStatuses=[
                    dict(
                        name="engine",
                        restartCount=0,
                        state={"running": {}},
                        ready=True,
                        containerID="containerd://" + observed["values"]["container_id"],
                    )
                ]
            ),
        )
    ]
    path = f"/api/v1/serving-deployments/{group['deployment_id']}/observation-links"
    params = dict(
        **selector,
        group_id=group["id"],
        lws_uid=group["lws_uid"],
        container_id=observed["values"]["container_id"],
    )
    assert h.client.get(path + ":candidate", params=params, headers=h.headers).status_code == 403
    for change in (dict(boot_id=str(uuid4())), dict(container_id="d" * 64), dict(rank=1)):
        response = h.client.get(path + ":candidate", params=params | change, headers=admin(h))
        assert response.status_code == 200 and response.json()["candidate"] is None

    def request(method, endpoint, params):
        result = h.client.request(method, endpoint, params=params, headers=admin(h))
        assert result.status_code == 200, result.text
        return result.json()

    def create(dep, values, revision, key):
        assert dep == group["deployment_id"] and revision == observed["deployment"]["revision"]
        result = create_link(h, observed, values=values, key=key)
        assert result.status_code == 200, result.text
        return result.json()

    operator = SimpleNamespace(request=request, create_serving_observation_link=create)
    driver = KubernetesNvidiaServing(
        {"runtime": {"runtime_class": {"object": {"name": "nvidia"}, "handler": "nvidia"}}},
        {},
        None,
        None,
        None,
    )
    driver.observer_operator = operator

    def assessment():
        return h.client.get(
            path.replace("observation-links", "observation-assessment"), headers=h.headers
        ).json()

    before = accounting_state(h)
    assert driver.link_running_members(group, pods, members, assessment())
    assert not driver.link_running_members(group, pods, members, assessment())
    assert len(query(h, "SELECT id FROM control.serving_observation_links")) == 1
    assert accounting_state(h) == before


def test_link_scope_evidence_replay_and_accounting_unchanged(h, observed):
    before = accounting_state(h)
    response = create_link(h, observed)
    assert response.status_code == 200, response.text
    linked = response.json()
    assert linked["current_state"] == "RecentReceipt"
    assert linked["body"]["context_hash"]
    assert linked["body"]["rank"] == 0
    assert linked["body"]["node_uid"] == observed["binding"]["ranks"][0]["node_uid"]
    assert linked["body"]["source_capabilities"] == ["runtime_events"]
    assert linked["body"]["allocation_generation"] is None
    assert not linked["accounting_eligible"]
    assert not linked["execution_enabled"]
    assert not linked["release_verified"]
    assert create_link(h, observed).json() == linked
    assert create_link(h, observed, key="different-key").status_code == 409
    assert len(query(h, "SELECT * FROM control.serving_observation_links")) == 1

    path = f"/api/v1/serving-deployments/{observed['group']['deployment_id']}/observation-links"
    page = h.client.get(path, headers=h.headers).json()
    assert len(page["items"]) == 1
    assert page["items"][0]["id"] == linked["id"]
    assert page["items"][0]["body"] == linked["body"]
    assert page["items"][0]["current_state"] == "RecentReceipt"
    evidence = h.client.get(path + "/" + linked["id"], headers=h.headers).json()
    assert evidence["link"]["id"] == linked["id"]
    assert evidence["link"]["body"] == linked["body"]
    assert evidence["projection"]["projection"][0]["container"]["id"] == "b" * 64
    assert evidence["receipt"]["sequence"] == 2
    assert evidence["wire_preserved"] is False
    assert "private_key" not in str(evidence)
    assert h.client.get(path, headers={"Authorization": "Bearer " + h.bob}).status_code == 404
    assert accounting_state(h) == before


def test_twenty_concurrent_link_replays_create_one_history_row(h, observed):
    before = accounting_state(h)

    def create(_):
        return ServingObservationService(h.db.uow).create(
            h.operator,
            observed["group"]["deployment_id"],
            observed["values"],
            observed["deployment"]["revision"],
            "same-link",
        )

    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(create, range(20)))
    assert all(result == results[0] for result in results)
    assert len(query(h, "SELECT * FROM control.serving_observation_links")) == 1
    assert accounting_state(h) == before


def test_audit_failure_rolls_back_link_revocation_and_idempotency(h, observed, monkeypatch):
    from gpu_platform.adapters.postgres.repositories import Operations

    before = accounting_state(h)
    original = Operations.audit

    def fail(*args, **kwargs):
        raise RuntimeError("injected observation link audit failure")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="injected observation link audit failure"):
        create_link(h, observed, key="audit-create")
    assert query(h, "SELECT * FROM control.serving_observation_links") == []

    monkeypatch.setattr(Operations, "audit", original)
    linked = create_link(h, observed, key="audit-create").json()
    path = (
        f"/api/v1/serving-deployments/{observed['group']['deployment_id']}"
        f"/observation-links/{linked['id']}:revoke"
    )
    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="injected observation link audit failure"):
        h.client.post(
            path,
            json={"reason": "rollback revocation"},
            headers=admin(h, "audit-revoke", 1),
        )
    assert query(h, "SELECT * FROM control.serving_observation_link_revocations") == []

    monkeypatch.setattr(Operations, "audit", original)
    revoked = h.client.post(
        path,
        json={"reason": "rollback revocation"},
        headers=admin(h, "audit-revoke", 1),
    )
    assert revoked.status_code == 200, revoked.text
    assert revoked.json()["current_state"] == "LinkRevoked"
    assert accounting_state(h) == before


def test_runtime_only_assessment_never_projects_usage_or_release(h, observed):
    before = accounting_state(h)
    linked = create_link(h, observed, key="assessment-link").json()
    path = (
        f"/api/v1/serving-deployments/{observed['group']['deployment_id']}/observation-assessment"
    )
    response = h.client.get(path, headers=h.headers)
    assert response.status_code == 200, response.text
    assessment = response.json()
    assert assessment["state"] == "Ineligible"
    assert assessment["usage_projection"] is None
    assert assessment["release_projection"] is None
    assert not assessment["accounting_eligible"] and not assessment["release_verified"]
    assert assessment["observed_capabilities"] == ["runtime_events"]
    assert assessment["provenance"][0]["link_id"] == linked["id"]
    assert "RankLinkMissing:1" in assessment["reason_codes"]
    assert "CapabilityMissing:allocation_authority" in assessment["reason_codes"]
    assert "CapabilityMissing:launch_fence" in assessment["reason_codes"]
    assert "CapabilityMissing:physical_release" in assessment["reason_codes"]
    assert "RuntimeProjectionCannotProveRelease" in assessment["reason_codes"]
    assert h.client.get(path, headers={"Authorization": "Bearer " + h.bob}).status_code == 404
    assert accounting_state(h) == before


def test_observation_link_real_http_python_client_and_cli(h, observed, tmp_path):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(h.app, log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    token = tmp_path / "operator.token"
    token.write_text(h.operator)
    token.chmod(0o600)
    evidence = tmp_path / "link.json"
    evidence.write_text(json.dumps(observed["values"]))
    evidence.chmod(0o600)
    deployment = str(observed["group"]["deployment_id"])

    def cli(*args):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "serving",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert result.returncode == 0, result.stderr
        assert h.operator not in result.stdout
        return json.loads(result.stdout)

    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.02)
        assert server.started
        linked = cli(
            "observation-link-create",
            deployment,
            str(evidence),
            "--revision",
            str(observed["deployment"]["revision"]),
            "--key",
            "cli-link",
        )
        with Client(url, h.token) as client:
            page = client.serving_observation_links(deployment)
            assert page["items"][0]["id"] == linked["id"]
            exported = client.serving_observation_evidence(deployment, linked["id"])
            assert exported["receipt"]["sequence"] == 2
            assessment = client.serving_observation_assessment(deployment)
            assert assessment["state"] == "Ineligible"
        assert cli("observation-link-list", deployment)["items"][0]["id"] == linked["id"]
        assert (
            cli("observation-link-evidence", deployment, linked["id"])["link"]["id"] == linked["id"]
        )
        assert cli("observation-assessment", deployment)["state"] == "Ineligible"
        revoked = cli(
            "observation-link-revoke",
            deployment,
            linked["id"],
            "--revision",
            "1",
            "--reason",
            "CLI review complete",
            "--key",
            "cli-revoke",
        )
        assert revoked["current_state"] == "LinkRevoked"
    finally:
        server.should_exit = True
        thread.join(5)
        sock.close()
        assert not thread.is_alive()


@pytest.mark.parametrize(
    "fault,expected",
    [
        ("stale", "StaleReceipt"),
        ("gap", "Gap"),
        ("source", "SourceRevokedOrSuperseded"),
        ("epoch", "SourceRevokedOrSuperseded"),
        ("graph", "PodGraphChanged"),
        ("group", "GroupNotRunning"),
        ("approver", "ApproverRevoked"),
        ("link", "LinkRevoked"),
    ],
)
def test_link_currentness_rechecks_every_authority(h, observed, fault, expected):
    linked = create_link(h, observed).json()
    source = observed["observer"][1]["registration"]["source_id"]
    path = f"/api/v1/serving-deployments/{observed['group']['deployment_id']}/observation-links"
    if fault == "stale":
        query(
            h,
            "UPDATE control.observation_sessions SET received_at=clock_timestamp()-interval '2 hours' RETURNING id",
        )
    elif fault == "gap":
        assert append(h, observed["observer"], observed["batches"][3]).status_code == 200
    elif fault == "source":
        result = h.client.post(
            f"/api/v1/observation-sources/{source}:revoke",
            json={"reason": "source retired"},
            headers=admin(h, "source-revoke", 1),
        )
        assert result.status_code == 200, result.text
    elif fault == "epoch":
        key, reg = registration()
        del key
        reg["registration"].update(
            source_id=source,
            revision=2,
        )
        reg["registration"]["scope"].update(
            cluster_uid=observed["binding"]["cluster_uid"],
            node_uid=observed["binding"]["ranks"][0]["node_uid"],
        )
        reg["pod_uids"] = [observed["pods"][0]]
        token = "rotated-observer-" + uuid4().hex
        result = h.client.post(
            "/api/v1/observation-sources",
            json={
                "project_id": h.project,
                "registration": reg,
                "token_hash": hashlib.sha256(token.encode()).hexdigest(),
                "reason": "new boot and key",
            },
            headers=admin(h, "source-rotate", 1),
        )
        assert result.status_code == 200, result.text
    elif fault == "graph":
        query(
            h,
            "INSERT INTO control.serving_group_events(group_id,kind,body) VALUES (%s,'UidGraphObserved',%s::jsonb) RETURNING position",
            (
                observed["group"]["id"],
                '{"pod_uids":["' + str(uuid4()) + '"]}',
            ),
        )
    elif fault == "group":
        query(
            h,
            "UPDATE control.serving_groups SET state='Stopping' WHERE id=%s RETURNING id",
            (observed["group"]["id"],),
        )
    elif fault == "approver":
        query(
            h,
            "UPDATE control.principals SET policy_admin=false WHERE subject='local-operator' RETURNING id",
        )
    else:
        response = h.client.post(
            path + "/" + linked["id"] + ":revoke",
            json={"reason": "operator withdrew link"},
            headers=admin(h, "link-revoke", 1),
        )
        assert response.status_code == 200, response.text
        assert response.json()["revision"] == 2
        assert (
            h.client.post(
                path + "/" + linked["id"] + ":revoke",
                json={"reason": "operator withdrew link"},
                headers=admin(h, "link-revoke", 1),
            ).json()
            == response.json()
        )
    if fault in {"source", "epoch"}:
        assert create_link(h, observed).status_code in {404, 409}
    current = h.client.get(path, headers=h.headers).json()["items"][0]
    assert current["current_state"] == expected
    assert not current["accounting_eligible"] and not current["release_verified"]


@pytest.mark.parametrize("fault", ["rank", "pod", "container", "sequence", "project", "graph"])
def test_link_rejects_cross_scope_or_unretained_evidence(h, observed, fault):
    values = copy.deepcopy(observed["values"])
    if fault == "rank":
        values["rank"] = 1
    elif fault == "pod":
        values["pod_uid"] = str(uuid4())
    elif fault == "container":
        values["container_id"] = "c" * 64
    elif fault == "sequence":
        values["sequence"] = 4
    elif fault == "project":
        query(
            h,
            "UPDATE control.observation_sources SET project_id=%s RETURNING id",
            (h.other_project,),
        )
    else:
        query(
            h,
            "INSERT INTO control.serving_group_events(group_id,kind,body) VALUES (%s,'UidGraphObserved',%s::jsonb) RETURNING position",
            (observed["group"]["id"], '{"pod_uids":["' + str(uuid4()) + '"]}'),
        )
    before = accounting_state(h)
    response = create_link(h, observed, values, "bad-" + fault)
    assert response.status_code in {409, 422}, response.text
    assert query(h, "SELECT * FROM control.serving_observation_links") == []
    assert accounting_state(h) == before
