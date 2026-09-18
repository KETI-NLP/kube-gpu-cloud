import copy
import importlib.util
import json
from pathlib import Path
from uuid import uuid4

import httpx
import psycopg
import pytest
from gpu_platform.adapters.lws import LWS_LABEL, compile_group, observe
from gpu_platform.domain.serving import IMAGES, REVISION, plan
from gpu_platform_client.client import Client
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]


def ranks():
    return [
        {
            "node_name": "node-" + str(i),
            "node_uid": str(uuid4()),
            "architecture": a,
            "probe_image": "registry.example/probe@sha256:" + "a" * 64,
        }
        for i, a in enumerate(["amd64", "arm64"])
    ]


def snapshot(h):
    with psycopg.connect(h.dsn) as c:
        tables = c.execute("SELECT tablename FROM pg_tables WHERE schemaname='control'").fetchall()
        return {
            name: c.execute(
                sql.SQL("SELECT count(*) FROM control.{}").format(sql.Identifier(name))
            ).fetchone()[0]
            for (name,) in tables
        }


def test_authorized_plan_does_not_reserve_charge_or_publish(h):
    before = snapshot(h)
    for _ in range(2):
        r = h.client.post(
            "/api/v1/serving-plans:validate", json={"project_id": h.project}, headers=h.headers
        )
        assert r.status_code == 200
        value = r.json()
        assert value["state"] == "PlannedNotAdmitted"
        assert value["resource_upper_bound"] == {"gpu_seconds": 600}
        assert not value["execution_enabled"] and not value["reservation_created"]
        assert value["endpoint"] is None and value["credit_quote"] is None
    assert snapshot(h) == before
    assert h.client.get("/api/v1/capabilities", headers=h.headers).json()["serving"] is False


@pytest.mark.parametrize("case", ["other-project", "no-token", "disabled", "membership"])
def test_current_plan_authority(h, case):
    headers = h.headers if case != "no-token" else {}
    project = h.other_project if case == "other-project" else h.project
    if case in {"disabled", "membership"}:
        with psycopg.connect(h.dsn) as c:
            if case == "disabled":
                c.execute("UPDATE control.principals SET disabled=true WHERE subject='alice'")
            else:
                c.execute(
                    "UPDATE control.memberships SET active=false WHERE project_id=%s", (h.project,)
                )
    r = h.client.post(
        "/api/v1/serving-plans:validate", json={"project_id": project}, headers=headers
    )
    assert r.status_code in {401, 403, 404}


@pytest.mark.parametrize(
    "extra",
    [
        {"max_allocated_seconds": True},
        {"max_allocated_seconds": 0},
        {"max_allocated_seconds": 1801},
        {"image": "arbitrary"},
        {"profile": "other"},
        {"replicas": 2},
    ],
)
def test_reject_unsupported_plan(h, extra):
    r = h.client.post(
        "/api/v1/serving-plans:validate", json={"project_id": h.project, **extra}, headers=h.headers
    )
    assert r.status_code == 422


def test_client_posts_json_plan():
    def respond(request):
        assert request.url.path == "/api/v1/serving-plans:validate"
        assert json.loads(request.content)["project_id"] == "p"
        return httpx.Response(200, json={"state": "PlannedNotAdmitted"})

    with Client("http://127.0.0.1", "fixture") as c:
        c.http.close()
        c.http = httpx.Client(base_url="http://127.0.0.1", transport=httpx.MockTransport(respond))
        assert c.validate_serving_plan({"project_id": "p"})["state"] == "PlannedNotAdmitted"


@pytest.mark.parametrize("mode", ["inference", "cpu-probe"])
def test_manifest_gang_pinning_and_no_credentials(mode):
    rs = ranks()
    result = compile_group("trial-ns", "trial", "trial-queue", rs, mode=mode)
    assert result["spec"]["startupPolicy"] == "LeaderCreated"
    group = result["spec"]["leaderWorkerTemplate"]
    assert group["size"] == 2 and group["restartPolicy"] == "RecreateGroupOnPodRestart"
    for i, key in enumerate(["leaderTemplate", "workerTemplate"]):
        pod = group[key]["spec"]
        c = pod["containers"][0]
        assert pod["schedulerName"] == "volcano" and not pod["automountServiceAccountToken"]
        assert "nodeName" not in pod  # do not bypass the scheduler
        assert pod["nodeSelector"]["kubernetes.io/hostname"] == rs[i]["node_name"]
        assert c["resources"]["limits"].get("nvidia.com/gpu", "0") == (
            "1" if mode == "inference" else "0"
        )
        if mode == "inference":
            assert c["image"] == IMAGES[rs[i]["architecture"]] and REVISION in c["args"]
            assert "--trust-remote-code" not in c["args"]
    assert "token" not in json.dumps(result) if mode == "cpu-probe" else True


@pytest.mark.parametrize("fault", ["same-node", "same-uid", "image", "arch", "namespace", "mode"])
def test_manifest_rejects_invalid_binding(fault):
    rs = ranks()
    ns, mode = "trial-ns", "cpu-probe"
    if fault == "same-node":
        rs[1]["node_name"] = rs[0]["node_name"]
    if fault == "same-uid":
        rs[1]["node_uid"] = rs[0]["node_uid"]
    if fault == "image":
        rs[0]["probe_image"] = "untrusted:latest"
    if fault == "arch":
        rs[0]["architecture"] = "other"
    if fault == "namespace":
        ns = "other/path"
    if fault == "mode":
        mode = "other"
    with pytest.raises(ValueError):
        compile_group(ns, "trial", "queue", rs, mode=mode)


def fixture_group():
    lws = compile_group("ns", "trial", "queue", ranks(), mode="cpu-probe")
    lws["metadata"].update(uid="lws", generation=1)
    lws["status"] = {"observedGeneration": 1, "readyReplicas": 1}

    def child(uid, kind, owner):
        return {
            "apiVersion": "apps/v1" if kind == "StatefulSet" else "v1",
            "kind": kind,
            "metadata": {
                "uid": uid,
                "name": uid,
                "namespace": "ns",
                "ownerReferences": [
                    {
                        "controller": True,
                        "uid": owner["metadata"]["uid"],
                        "name": owner["metadata"]["name"],
                        "kind": owner["kind"],
                        "apiVersion": owner["apiVersion"],
                    }
                ],
            },
        }

    ss = child("ss", "StatefulSet", lws)
    pods = [child("p" + str(i), "Pod", ss) for i in range(2)]
    for i, p in enumerate(pods):
        p["spec"] = {"nodeName": "n" + str(i)}
        p["status"] = {"phase": "Running", "conditions": [{"type": "Ready", "status": "True"}]}
        p["metadata"]["labels"] = {
            LWS_LABEL: "trial",
            "leaderworkerset.sigs.k8s.io/worker-index": str(i),
            "leaderworkerset.sigs.k8s.io/group-index": "0",
            "leaderworkerset.sigs.k8s.io/template-revision-hash": "rev1",
        }
    return lws, ss, pods


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "owner",
        "kind",
        "namespace",
        "terminating",
        "partial",
        "same-node",
        "cycle",
        "revision",
        "generation",
        "same-rank",
    ],
)
def test_group_readiness_requires_current_identity_chain(fault):
    lws, ss, pods = fixture_group()
    if fault == "owner":
        pods[1]["metadata"]["ownerReferences"][0]["uid"] = "other"
    if fault == "kind":
        pods[1]["metadata"]["ownerReferences"][0]["kind"] = "Job"
    if fault == "namespace":
        pods[1]["metadata"]["namespace"] = "other"
    if fault == "terminating":
        pods[1]["metadata"]["deletionTimestamp"] = "now"
    if fault == "partial":
        pods[1]["status"]["conditions"] = []
    if fault == "same-node":
        pods[1]["spec"]["nodeName"] = "n0"
    if fault == "cycle":
        ss["metadata"]["ownerReferences"] = copy.deepcopy(pods[0]["metadata"]["ownerReferences"])
    if fault == "revision":
        pods[1]["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/template-revision-hash"] = "rev2"
    if fault == "generation":
        lws["metadata"]["generation"] = 2
    if fault == "same-rank":
        pods[1]["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/worker-index"] = "0"
    value = observe(lws, "lws", [ss], pods)
    assert value["state"] == ("GroupReady" if fault is None else "Pending")
    assert not value["endpoint_ready"]
    with pytest.raises(ValueError):
        observe(lws, "new-lws-uid", [ss], pods)


def test_test_stack_limits_and_upstream_input_unchanged():
    spec = importlib.util.spec_from_file_location("prep", ROOT / "scripts/prepare_serving_stack.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows = [
        {
            "kind": "Deployment",
            "metadata": {"name": "example"},
            "spec": {
                "template": {
                    "spec": {
                        "priorityClassName": "system-cluster-critical",
                        "containers": [{"name": "manager", "args": ["--kube-api-qps=2000"]}],
                    }
                }
            },
        },
        {
            "kind": "MutatingWebhookConfiguration",
            "metadata": {"name": "webhook"},
            "webhooks": [{"name": "hook"}],
        },
    ]
    original = copy.deepcopy(rows)
    result = module.customize(rows, "test-node")
    assert rows == original
    pod = result[0]["spec"]["template"]["spec"]
    assert result[0]["spec"]["replicas"] == 1
    assert (
        "priorityClassName" not in pod
        and pod["nodeSelector"]["kubernetes.io/hostname"] == "test-node"
    )
    assert pod["containers"][0]["args"] == ["--kube-api-qps=50"]
    assert result[1]["webhooks"][0]["namespaceSelector"]["matchLabels"] == {
        "gpu-platform.dev/serving-test": "true"
    }


def test_plan_duration_strict_and_lock_consistent():
    lock = json.loads((ROOT / "deploy/serving-stack-lock.json").read_text())
    assert lock["model"]["revision"] == REVISION
    for invalid in [True, 0, 1801, 1.5]:
        with pytest.raises(ValueError):
            plan(uuid4(), invalid)


def test_typed_kubernetes_list_items_omit_repeated_kind_and_api_version():
    lws, ss, pods = fixture_group()
    for item in [ss, *pods]:
        del item["apiVersion"]
        del item["kind"]
    assert observe(lws, "lws", [ss], pods)["state"] == "GroupReady"
    assert "kind" not in ss and "apiVersion" not in pods[0]
    ss["kind"] = "Job"
    with pytest.raises(ValueError, match="list type"):
        observe(lws, "lws", [ss], pods)
