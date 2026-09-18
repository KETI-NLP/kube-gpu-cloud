"""Disposable DB and bounded upstream fixtures; no live cluster authorization."""

# ruff: noqa: F811
import copy
import json
from types import SimpleNamespace
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.agent_runtime import RoutedRuntime
from gpu_platform.adapters.postgres.bootstrap import BOB, TENANT
from gpu_platform.adapters.restricted_objects import ObjectBinding, RestrictedObjectReader
from gpu_platform.application.execution_objects import ExecutionObjectService
from gpu_platform.application.worker import Worker
from gpu_platform.domain.models import Problem
from test_access_leases import change, create, values
from test_agent_transport import drive
from test_cpu_jobs import cpu, cpu_spec  # noqa: F401
from test_inventory_control import managed, review, unchanged  # noqa: F401


@pytest.fixture
def o(h, managed, submit):
    m = managed
    assert review(h, m).status_code == 200
    m.manager.sync(m.http)
    item = submit(body=cpu_spec(h)).json()
    drive(
        h,
        Worker(h.db.uow, RoutedRuntime(h.db.uow, h.runtime)),
        m.journal,
        m.http,
        item["workload_id"],
        "Running",
    )
    attempt = query(h, "SELECT id FROM control.attempts")[0]["id"]
    lease = change(h, create(h, m).json(), "approve").json()
    return SimpleNamespace(m=m, attempt=attempt, lease=lease)


def read(h, o, token=None, **kw):
    return h.client.get(
        f"/api/v1/cluster-access-leases/{o.lease['id']}/attempts/{o.attempt}/objects",
        headers={"Authorization": "Bearer " + (token or h.token)},
        **kw,
    )


def test_journal_to_immutable_evidence_and_no_resource_side_effects(h, o):
    before = unchanged(h)
    r = read(h, o)
    assert r.status_code == 200, r.text
    assert r.headers["cache-control"] == "no-store"
    evidence = r.json()
    assert evidence["live_observation"] is False and evidence["evidence_state"] == "Recorded"
    assert {e["object_uid"] for e in evidence["items"]} == {
        o.m.cpu[4].job["metadata"]["uid"],
        o.m.cpu[4].pods[0]["metadata"]["uid"],
    }
    assert {e["resource"] for e in evidence["items"]} == {"jobs", "pods"}
    assert unchanged(h) == before
    assert not h.client.get("/api/v1/capabilities", headers=h.headers).json()["cluster_access"]
    assert "spec" not in json.dumps(evidence) and "image" not in json.dumps(evidence)
    with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
        c.execute("DELETE FROM control.execution_objects")
    for params in ({"watch": "true"}, {"namespace": "other"}, {"labelSelector": "all"}):
        assert read(h, o, params=params).status_code == 400
    assert read(h, o, h.operator).status_code == 403
    assert read(h, o, h.bob).status_code == 404


@pytest.mark.parametrize(
    "fault", ["revoke", "expiry", "member", "principal", "agent", "source", "namespace", "approver"]
)
def test_current_authority_blocks_evidence(h, o, fault):
    if fault == "revoke":
        assert change(h, o.lease, "revoke").status_code == 200
    elif fault == "expiry":
        query(
            h,
            "UPDATE control.access_leases SET expires_at=clock_timestamp()-interval '1 second' RETURNING id",
        )
    elif fault == "member":
        query(h, "UPDATE control.memberships SET revision=revision+1 RETURNING principal_id")
    elif fault in ("principal", "approver"):
        query(
            h,
            "UPDATE control.principals SET revision=revision+1 WHERE subject=%s RETURNING id",
            ("alice" if fault == "principal" else "local-operator",),
        )
    elif fault == "agent":
        query(h, "UPDATE control.agents SET revision=revision+1 RETURNING id")
    elif fault == "source":
        query(h, "UPDATE control.agents SET source_id=%s RETURNING id", (uuid4(),))
    else:
        query(
            h,
            "UPDATE control.inventory_scopes SET namespace_uid=%s RETURNING agent_id",
            (str(uuid4()),),
        )
    r = read(h, o)
    assert r.status_code == 403, r.text
    assert r.headers["cache-control"] == "no-store"


def test_owner_profile_and_explicit_project_delegation(h, o):
    query(
        h,
        "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher') RETURNING principal_id",
        (TENANT, h.project, BOB),
    )
    own = change(
        h, create(h, o.m, key="bob-own", token=h.bob).json(), "approve", key="bob-approve"
    ).json()
    other = SimpleNamespace(attempt=o.attempt, lease=own)
    assert read(h, other, h.bob).status_code == 404
    project = create(
        h,
        o.m,
        body={**values(h, o.m), "profile": "project-observer"},
        key="bob-project",
        token=h.bob,
    )
    other.lease = change(h, project.json(), "approve", key="project-approve").json()
    assert read(h, other, h.bob).status_code == 200
    other.attempt = uuid4()
    assert read(h, other, h.bob).status_code == 404


def test_ack_gap_suppresses_evidence_and_missing_never_infers_labels(h, o):
    ack = query(h, "SELECT ack_seq FROM control.agents")[0]["ack_seq"]
    query(h, "UPDATE control.agents SET ack_seq=0 RETURNING id")
    assert read(h, o).json()["items"] == []
    assert read(h, o).json()["evidence_state"] == "Unavailable"
    query(h, "UPDATE control.agents SET ack_seq=%s RETURNING id", (ack,))
    assert len(read(h, o).json()["items"]) == 2


@pytest.mark.parametrize(
    "fault", ["job", "pod-as-job", "namespace", "pod-without-job", "wrong-runtime"]
)
def test_conflicting_observation_rolls_back_ack_and_evidence(h, o, fault):
    row = query(h, "SELECT * FROM control.agent_observations ORDER BY seq DESC LIMIT 1")[0]
    result = copy.deepcopy(row["result"])
    if fault == "job":
        result["execution"]["job_uid"] = str(uuid4())
    elif fault == "pod-as-job":
        result["execution"]["pod_uids"] = [result["execution"]["job_uid"]]
    elif fault == "namespace":
        result["execution"]["namespace_uid"] = str(uuid4())
    elif fault == "pod-without-job":
        result["execution"]["job_uid"] = None
    else:
        result["evidence"] = "local-simulated"
    before = query(h, "SELECT * FROM control.execution_objects ORDER BY resource")
    response = o.m.http.raw(
        "/observations",
        {
            "schema_version": 1,
            "source_id": o.m.identity["source_id"],
            "seq": row["seq"] + 1,
            "command_id": str(row["command_id"]),
            "result": result,
        },
    )
    assert response.status_code == 409, response.text
    assert query(h, "SELECT * FROM control.execution_objects ORDER BY resource") == before
    assert (
        query(h, "SELECT max(seq) AS seq FROM control.agent_observations")[0]["seq"] == row["seq"]
    )


class Upstream:
    def __init__(self, o):
        self.cfg, self.api = o.m.cfg, o.m.cpu[4]
        self.calls, self.fault = [], None
        self.callback = lambda: None

    def get(self, path):
        self.calls.append(path)
        if path.endswith("/kube-system"):
            return {"metadata": {"uid": self.cfg["cluster_uid"]}}
        if path.endswith("/" + self.cfg["namespace"]):
            return {
                "metadata": {
                    "uid": self.cfg["namespace_uid"] if self.fault != "namespace" else str(uuid4())
                }
            }
        pod = copy.deepcopy(self.api.pods[0])
        pod.update(kind="Pod", apiVersion="v1")
        pod["metadata"]["namespace"] = self.cfg["namespace"]
        pod["metadata"]["ownerReferences"][0].update(kind="Job", apiVersion="batch/v1")
        pod["metadata"]["annotations"] = {"password": "private-secret"}
        pod["status"].update(hostIP="private-ip", message="private-message")
        if self.fault == "owner":
            pod["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
        if self.fault == "type":
            pod["status"]["phase"] = "private-message"
        if self.fault == "malformed":
            pod["metadata"]["uid"] = []
        if self.fault == "replacement":
            pod["metadata"]["uid"] = str(uuid4())
        if self.fault == "timeout":
            raise TimeoutError("upstream credential private-secret")
        other = copy.deepcopy(pod)
        other["metadata"]["uid"] = str(uuid4())
        other["metadata"]["name"] = "another-user"
        self.callback()
        items = [pod, other]
        if self.fault == "duplicate":
            items.append(pod)
        if self.fault == "oversize":
            items *= 501
        return {
            "kind": "PodList",
            "apiVersion": "v1",
            "items": items,
            "metadata": {"continue": "private-cursor" if self.fault == "continue" else ""},
        }


def reader(h, o):
    upstream = Upstream(o)
    binding = ObjectBinding(
        **{k: o.m.cfg[k] for k in ("cluster_uid", "namespace", "namespace_uid")},
        source_id=o.m.identity["source_id"],
    )
    return RestrictedObjectReader(binding, upstream, ExecutionObjectService(h.db.uow)), upstream


def test_restricted_reader_sanitizes_and_filters_and_has_no_public_route(h, o):
    r, upstream = reader(h, o)
    result = r.read(h.token, UUID(o.lease["id"]), o.attempt, "pods")
    assert result["live_observation"] is True and len(result["items"]) == 1
    body = json.dumps(result)
    for private in ("private", "spec", "ownerReferences", "annotations", "another-user", "image"):
        assert private not in body
    assert all(p.startswith("/api/v1/namespaces/") for p in upstream.calls)
    assert all("watch" not in p and "labelSelector" not in p for p in upstream.calls)
    assert h.client.get("/api/v1/namespaces/test/pods", headers=h.headers).status_code == 404


@pytest.mark.parametrize(
    "fault",
    ["namespace", "owner", "type", "malformed", "timeout", "duplicate", "oversize", "continue"],
)
def test_reader_denies_malformed_or_partial_snapshots(h, o, fault):
    r, upstream = reader(h, o)
    upstream.fault = fault
    with pytest.raises(Problem) as error:
        r.read(h.token, UUID(o.lease["id"]), o.attempt, "pods")
    assert error.value.status in {502, 503}
    assert "private" not in str(error.value)


def test_replacement_uid_cannot_inherit_access_and_unsupported_never_calls_upstream(h, o):
    r, upstream = reader(h, o)
    with pytest.raises(Problem, match="UnsupportedObjectResource"):
        r.read(h.token, UUID(o.lease["id"]), o.attempt, "secrets")
    with pytest.raises(Problem, match="NotFound"):
        r.read(h.token, UUID(o.lease["id"]), o.attempt, "pods", uuid4())
    assert upstream.calls == []
    upstream.fault = "replacement"
    uid = o.m.cpu[4].pods[0]["metadata"]["uid"]
    with pytest.raises(Problem, match="NotFound"):
        r.read(h.token, UUID(o.lease["id"]), o.attempt, "pods", uid)


def test_revocation_during_upstream_discards_buffer(h, o):
    r, upstream = reader(h, o)
    upstream.callback = lambda: change(h, o.lease, "revoke")
    with pytest.raises(Problem, match="AccessLeaseUnavailable"):
        r.read(h.token, UUID(o.lease["id"]), o.attempt, "pods")


@pytest.mark.parametrize(
    "fault", ["counter-bool", "counter-negative", "phase-list", "name", "version", "status"]
)
def test_projection_rejects_non_contract_values(fault):
    r = RestrictedObjectReader(ObjectBinding("s", "c", "test", "n"), None, None)
    obj = {
        "kind": "Job",
        "apiVersion": "batch/v1",
        "metadata": {
            "name": "job",
            "uid": str(uuid4()),
            "namespace": "test",
            "resourceVersion": "1",
        },
        "status": {"active": 1},
    }
    resource = "jobs"
    if fault == "counter-bool":
        obj["status"]["active"] = True
    elif fault == "counter-negative":
        obj["status"]["active"] = -1
    elif fault == "phase-list":
        obj.update(kind="Pod", apiVersion="v1", status={"phase": []})
        resource = "pods"
    elif fault == "name":
        obj["metadata"]["name"] = "../../secrets"
    elif fault == "version":
        obj["metadata"]["resourceVersion"] = "private-secret"
    else:
        obj["status"] = []
    with pytest.raises(Problem, match="InvalidObjectSnapshot"):
        r.project(obj, resource)


def test_job_projection_and_namespace_path_binding():
    r = RestrictedObjectReader(ObjectBinding("s", "c", "test", "n"), None, None)
    obj = {
        "kind": "Job",
        "apiVersion": "batch/v1",
        "metadata": {
            "name": "job",
            "uid": str(uuid4()),
            "namespace": "test",
            "resourceVersion": "1",
            "annotations": {"private": "secret"},
        },
        "spec": {"private": "secret"},
        "status": {"active": 1, "ready": 1, "conditions": [{"message": "secret"}]},
    }
    assert r.project(obj, "jobs")["status"] == {"active": 1, "ready": 1}
    assert "secret" not in json.dumps(r.project(obj, "jobs"))
    for namespace in ("../secrets", "https://other.invalid", "test?watch=true", "test%2fother", ""):
        with pytest.raises(ValueError):
            ObjectBinding("s", "c", namespace, "n")


def test_real_http_client_cli_objects_and_restart(h, o, tmp_path):
    import socket
    import subprocess
    import sys
    import time

    import httpx
    from gpu_platform_client.client import ApiError, Client

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    config, credential = tmp_path / "config.json", tmp_path / "alice.token"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "objects-http-test-secret-at-least-32",
            }
        )
    )
    credential.write_text(h.token)
    credential.chmod(0o600)

    def start():
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "gpu_platform.entrypoints.main",
                "api",
                "--config",
                str(config),
                "--port",
                str(port),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            for _ in range(150):
                try:
                    if httpx.get(url + "/health/live", timeout=0.2).status_code == 200:
                        return proc
                except httpx.HTTPError:
                    pass
                assert proc.poll() is None
                time.sleep(0.05)
            raise AssertionError("API not ready")
        except BaseException:
            proc.terminate()
            proc.wait(10)
            raise

    proc = start()
    try:
        cli = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(credential),
                "cluster",
                "access",
                "objects",
                o.lease["id"],
                str(o.attempt),
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert cli.returncode == 0, cli.stderr
        expected = json.loads(cli.stdout)
        assert len(expected["items"]) == 2
        assert h.token not in cli.stdout + cli.stderr
        with Client(url, h.token) as c:
            assert c.access_objects(o.lease["id"], str(o.attempt)) == expected
            proc.terminate()
            proc.wait(10)
            proc = start()
            assert c.access_objects(o.lease["id"], str(o.attempt)) == expected
            assert change(h, o.lease, "revoke").status_code == 200
            with pytest.raises(ApiError) as error:
                c.access_objects(o.lease["id"], str(o.attempt))
            assert error.value.status == 403
    finally:
        proc.terminate()
        proc.wait(10)
