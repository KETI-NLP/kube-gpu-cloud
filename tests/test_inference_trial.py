import copy
import json
import os
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from gpu_platform.domain.serving import IMAGES, MODEL, REVISION
from test_serving_plans import fixture_group

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import serving_trial_contract as contract  # noqa: E402
import validate_inference_live as live  # noqa: E402

STACK = json.loads((ROOT / "deploy/serving-stack-lock.json").read_text())
LOCK = json.loads((ROOT / "deploy/serving-trial-lock.json").read_text())
TRIAL = "gp-infer-0123456789"
OWNER = "test-owner"


def snapshot():
    now = datetime.now(UTC).isoformat()
    return {
        "at": now,
        "cluster_uid": live.CLUSTER_UID,
        "active_gpu_pods": [],
        "gpu_processes": [
            {"node": r["node_name"], "checked": True, "empty": True} for r in live.RANKS
        ],
        "controllers": [
            {
                "path": "controller-" + str(i),
                "uid": str(i),
                "expected_uid": str(i),
                "generation": 2,
                "status": {"availableReplicas": 1, "updatedReplicas": 1, "observedGeneration": 2},
            }
            for i in range(4)
        ],
        "nodes": [
            {
                "name": r["node_name"],
                "uid": r["node_uid"],
                "architecture": r["architecture"],
                "conditions": [
                    {"type": c, "status": "True" if c == "Ready" else "False"}
                    for c in ["Ready", "DiskPressure", "MemoryPressure", "PIDPressure"]
                ],
                "unschedulable": False,
                "taints": [],
                "allocatable": {"nvidia.com/gpu": "1"},
                "fs": {"time": now, "availableBytes": 100 * 2**30},
                "runtime": {"imageFs": {"time": now, "availableBytes": 100 * 2**30}},
            }
            for r in live.RANKS
        ],
    }


def group(deadline, suffix=""):
    lws, ss, pods = fixture_group()
    lws["metadata"].update(name=TRIAL, namespace=TRIAL)
    ss["metadata"]["namespace"] = TRIAL
    ss["metadata"]["ownerReferences"][0]["name"] = TRIAL
    compiled = live.manifests(TRIAL, OWNER, deadline)[-1][1]
    template = compiled["spec"]["leaderWorkerTemplate"]
    templates = [template["leaderTemplate"], template["workerTemplate"]]
    for i, (p, rank) in enumerate(zip(pods, live.RANKS, strict=True)):
        p["metadata"].update(namespace=TRIAL, uid="p" + str(i) + suffix)
        p["metadata"]["labels"][
            contract.LWS_LABEL
            if hasattr(contract, "LWS_LABEL")
            else "leaderworkerset.sigs.k8s.io/name"
        ] = TRIAL
        p["spec"] = copy.deepcopy(templates[i]["spec"]) | {"nodeName": rank["node_name"]}
        p["status"]["containerStatuses"] = [
            {
                "name": "engine",
                "ready": True,
                "restartCount": 0,
                "state": {"running": {"startedAt": "2026-09-18T00:00:00Z"}},
                "imageID": "docker-pullable://" + IMAGES[rank["architecture"]],
                "containerID": "containerd://container-" + str(i) + suffix,
            }
        ]
    return lws, ss, pods, templates


def test_fresh_preflight_and_capacity_formula():
    result = live.evaluate(snapshot(), STACK, LOCK)
    assert result["ready_for_trial"] and not result["execution_authorization"]
    assert result["storage"][0]["required_bytes"] == 42324851836
    assert not result["uncompressed_image_size_measured"]


@pytest.mark.parametrize(
    "fault",
    [
        "stale",
        "future",
        "cluster",
        "node",
        "arch",
        "pressure",
        "cordon",
        "taint",
        "gpu-shape",
        "controller-uid",
        "controller-generation",
        "controller-count",
        "fs-stale",
        "fs-unknown",
        "disk",
        "busy-pod",
        "busy-process",
        "unknown-process",
        "missing-node",
    ],
)
def test_preflight_blocks_unknown_stale_capacity_or_identity(fault):
    s = snapshot()
    n = s["nodes"][0]
    if fault == "stale":
        s["at"] = (datetime.now(UTC) - timedelta(seconds=61)).isoformat()
    elif fault == "future":
        s["at"] = (datetime.now(UTC) + timedelta(seconds=61)).isoformat()
    elif fault == "cluster":
        s["cluster_uid"] = "changed"
    elif fault == "node":
        n["uid"] = "changed"
    elif fault == "arch":
        n["architecture"] = "arm64"
    elif fault == "pressure":
        n["conditions"][1]["status"] = "True"
    elif fault == "cordon":
        n["unschedulable"] = True
    elif fault == "taint":
        n["taints"] = [{"key": "reserved"}]
    elif fault == "gpu-shape":
        n["allocatable"]["nvidia.com/gpu"] = "0"
    elif fault == "controller-uid":
        s["controllers"][0]["uid"] = "changed"
    elif fault == "controller-generation":
        s["controllers"][0]["status"]["observedGeneration"] = 1
    elif fault == "controller-count":
        s["controllers"].pop()
    elif fault == "fs-stale":
        n["fs"]["time"] = (datetime.now(UTC) - timedelta(seconds=121)).isoformat()
    elif fault == "fs-unknown":
        n["fs"] = None
    elif fault == "disk":
        n["runtime"]["imageFs"]["availableBytes"] = 42324851835
    elif fault == "busy-pod":
        s["active_gpu_pods"] = [{}]
    elif fault == "busy-process":
        s["gpu_processes"][0]["empty"] = False
    elif fault == "unknown-process":
        s["gpu_processes"][0]["checked"] = False
    elif fault == "missing-node":
        s["nodes"].pop()
    assert not live.evaluate(s, STACK, LOCK)["ready_for_trial"]


@pytest.mark.parametrize(
    "fault",
    [
        "uid",
        "terminating",
        "partial",
        "extra",
        "node",
        "image",
        "image-prefix",
        "restart",
        "container",
        "command",
        "env",
        "gpu",
        "scheduler",
        "service-account",
        "host-network",
        "init-container",
    ],
)
def test_rank_evidence_requires_current_exact_containers(fault):
    lws, ss, pods, templates = group(time.time() + 60)
    p = pods[1]
    if fault == "uid":
        lws["metadata"]["uid"] = "replaced"
    elif fault == "terminating":
        p["metadata"]["deletionTimestamp"] = "now"
    elif fault == "partial":
        p["status"]["conditions"] = []
    elif fault == "extra":
        pods.append(copy.deepcopy(p))
    elif fault == "node":
        p["spec"]["nodeName"] = "wrong"
    elif fault == "image":
        p["status"]["containerStatuses"][0]["imageID"] = "sha256:" + "a" * 64
    elif fault == "image-prefix":
        p["status"]["containerStatuses"][0]["imageID"] += "junk"
    elif fault == "restart":
        p["status"]["containerStatuses"][0]["restartCount"] = 1
    elif fault == "container":
        p["status"]["containerStatuses"][0]["containerID"] = ""
    elif fault == "command":
        p["spec"]["containers"][0]["args"].append("--revision=other")
    elif fault == "env":
        p["spec"]["containers"][0]["env"] = []
    elif fault == "gpu":
        p["spec"]["containers"][0]["resources"]["requests"]["nvidia.com/gpu"] = "0"
    elif fault == "scheduler":
        p["spec"]["schedulerName"] = "default-scheduler"
    elif fault == "service-account":
        p["spec"]["automountServiceAccountToken"] = True
    elif fault == "host-network":
        p["spec"]["hostNetwork"] = True
    elif fault == "init-container":
        p["spec"]["initContainers"] = [{"name": "other", "image": "untrusted"}]
    with pytest.raises(ValueError):
        contract.ranks_ready(lws, "lws", [ss], pods, live.RANKS, templates)


def files():
    return {
        "model": MODEL,
        "revision": REVISION,
        "files": copy.deepcopy(LOCK["files"]),
        "vllm_version": "0.29.0",
    }


def logs(rank):
    return f"INFO rank {rank} in world size 2 is assigned as DP rank 0, PP rank {rank}, PCP rank 0, TP rank 0, EP rank N/A, EPLB rank N/A"


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "wrong-rank",
        "independent-replicas",
        "conflict",
        "revision",
        "weights",
        "version",
        "missing-tokenizer",
    ],
)
def test_model_proof_requires_distributed_ranks_and_all_files(fault):
    lws, ss, pods, templates = group(time.time() + 60)
    identity = contract.ranks_ready(lws, "lws", [ss], pods, live.RANKS, templates)[1]
    log, f = logs(1), files()
    if fault == "wrong-rank":
        log = logs(0)
    elif fault == "independent-replicas":
        log = log.replace("world size 2", "world size 1")
    elif fault == "conflict":
        log += "\n" + logs(0)
    elif fault == "revision":
        f["revision"] = "changed"
    elif fault == "weights":
        f["files"]["model.safetensors"]["sha256"] = "changed"
    elif fault == "version":
        f["vllm_version"] = "0.28.0"
    elif fault == "missing-tokenizer":
        del f["files"]["tokenizer.json"]
    if fault:
        with pytest.raises(ValueError):
            contract.model_proof(identity, log, f, LOCK)
    else:
        assert contract.model_proof(identity, log, f, LOCK)["pp_rank"] == 1


def response():
    return {
        "model": "trial-model",
        "choices": [{"text": " Paris.", "finish_reason": "length"}],
        "usage": {"completion_tokens": 8},
    }


@pytest.mark.parametrize(
    "fault", [None, "model", "empty", "unbounded", "bool", "unfinished", "no-model-list"]
)
def test_authenticated_request_proof_needs_real_bounded_completion(fault):
    models, value = {"data": [{"id": "trial-model"}]}, response()
    if fault == "model":
        value["model"] = "different"
    elif fault == "empty":
        value["choices"][0]["text"] = ""
    elif fault == "unbounded":
        value["usage"]["completion_tokens"] = 99
    elif fault == "bool":
        value["usage"]["completion_tokens"] = True
    elif fault == "unfinished":
        value["choices"][0]["finish_reason"] = None
    elif fault == "no-model-list":
        models["data"] = []
    if fault:
        with pytest.raises(ValueError):
            contract.completion_proof(models, value)
    else:
        assert contract.completion_proof(models, value)["completion_tokens"] == 8


class Scope:
    def __init__(self):
        self.objects, self.calls = {}, []
        self.admin = SimpleNamespace(get=self.get)
        self.fail_delete = False

    def get(self, path):
        path = "/" + path.lstrip("/")
        self.calls.append(("GET", path))
        return (
            httpx.Response(200, json=self.objects[path])
            if path in self.objects
            else httpx.Response(404)
        )

    def call(self, method, path, body=None, allowed=()):
        self.calls.append((method, path))
        if method == "POST":
            obj = copy.deepcopy(body)
            obj["metadata"]["uid"] = "uid-" + body["kind"]
            self.objects[path + "/" + body["metadata"]["name"]] = obj
            return obj
        if method == "DELETE":
            if self.fail_delete:
                raise RuntimeError("API unavailable")
            assert body["preconditions"]["uid"] == self.objects[path]["metadata"]["uid"]
            del self.objects[path]
            return {}
        return self.objects[path]


def journal(tmp_path):
    record = {
        "trial": TRIAL,
        "owner": OWNER,
        "created": [],
        "cleanup": [],
        "stages": [],
        "checks_passed": True,
        "accepted": False,
        "uncertain_create": None,
    }
    return live.Journal(Scope(), tmp_path / "journal.json", record)


def create_parents(j):
    items = live.manifests(TRIAL, OWNER, time.time() + 60)
    j.create(*items[0])
    j.create(*items[3])


def test_create_journal_and_cleanup_are_uid_owned_and_durable(tmp_path, monkeypatch):
    j = journal(tmp_path)
    create_parents(j)
    assert len(json.loads(j.path.read_text())["created"]) == 2
    assert os.stat(j.path).st_mode & 0o777 == 0o600
    monkeypatch.setattr(live, "inspect", lambda *args: snapshot())
    live.finish_cleanup(j, Path("unused"), {})
    assert j.record["accepted"] and j.record["cleanup_complete"] and not j.scope.objects
    live.finish_cleanup(j, Path("unused"), {})  # recovered cleanup is idempotent
    assert j.record["accepted"]


@pytest.mark.parametrize(
    "fault", ["uid", "owner", "unavailable", "uncertain-create", "foreign-name"]
)
def test_cleanup_never_accepts_or_deletes_other_ownership(tmp_path, fault):
    j = journal(tmp_path)
    create_parents(j)
    base = "/api/v1/namespaces/" + TRIAL
    if fault == "uid":
        j.scope.objects[base]["metadata"]["uid"] = "replacement"
    elif fault == "owner":
        j.scope.objects[base]["metadata"]["annotations"][live.OWNER] = "other"
    elif fault == "unavailable":
        j.scope.fail_delete = True
    elif fault == "uncertain-create":
        j.record["uncertain_create"] = {"path": base, "kind": "Namespace"}
    else:
        j.record["trial"] = "default"
    if fault == "foreign-name":
        with pytest.raises(ValueError):
            j.cleanup()
    else:
        j.cleanup()
    assert not j.record["accepted"]
    if fault != "uncertain-create":
        assert "/apis/scheduling.volcano.sh/v1beta1/queues/" + TRIAL in j.scope.objects


def test_create_response_loss_is_not_retried_or_adopted(tmp_path, monkeypatch):
    j = journal(tmp_path)

    def uncertain(*args, **kwargs):
        raise TimeoutError("ambiguous write")

    monkeypatch.setattr(j.scope, "call", uncertain)
    with pytest.raises(TimeoutError):
        j.create(*live.manifests(TRIAL, OWNER, time.time() + 60)[0])
    j.cleanup()
    assert j.record["uncertain_create"]["kind"] == "Namespace"
    assert not j.record["cleanup_complete"] and not j.record["accepted"]


def test_manifest_has_bounded_process_and_no_public_endpoint_or_credentials():
    deadline = time.time() + 60
    items = live.manifests(TRIAL, OWNER, deadline)
    assert [v["kind"] for _, v in items] == [
        "Namespace",
        "ResourceQuota",
        "NetworkPolicy",
        "Queue",
        "LeaderWorkerSet",
    ]
    assert items[1][1]["spec"]["hard"]["requests.nvidia.com/gpu"] == "2"
    for key in ["leaderTemplate", "workerTemplate"]:
        pod = items[-1][1]["spec"]["leaderWorkerTemplate"][key]["spec"]
        c = pod["containers"][0]
        assert "activeDeadlineSeconds" not in pod and not pod["automountServiceAccountToken"]
        assert c["args"][0] == str(deadline) and "start_new_session=True" in c["command"][-1]
        assert pod["schedulerName"] == "volcano" and "nodeName" not in pod
    assert "NodePort" not in json.dumps(items) and "LoadBalancer" not in json.dumps(items)


@pytest.mark.parametrize("mode", ["expired", "deadline", "normal", "sigterm"])
def test_process_guard_stops_child_or_declines_expired_start(tmp_path, mode):
    marker = tmp_path / "started"
    command = [
        sys.executable,
        str(ROOT / "scripts/probes/serving_guard.py"),
        str(time.time() + (-1 if mode == "expired" else 1.5 if mode == "deadline" else 20)),
        sys.executable,
        "-c",
        f"from pathlib import Path; import time; Path({str(marker)!r}).touch(); time.sleep({0 if mode == 'normal' else 60})",
    ]
    if mode == "sigterm":
        p = subprocess.Popen(command)
        try:
            end = time.monotonic() + 3
            while not marker.exists() and time.monotonic() < end:
                time.sleep(0.02)
            assert marker.exists()
            p.terminate()
            assert p.wait(timeout=5) == 143
        finally:
            if p.poll() is None:
                p.kill()
                p.wait(timeout=5)
    else:
        result = subprocess.run(command, timeout=5)
        assert result.returncode == (0 if mode == "normal" else 124)
        assert marker.exists() == (mode != "expired")


@pytest.mark.parametrize("execute", [False, True])
def test_blocked_preflight_never_calls_create_even_with_execute(tmp_path, monkeypatch, execute):
    scope = Scope()
    monkeypatch.setattr(live, "Scope", lambda *args: scope)
    monkeypatch.setattr(scope.admin, "close", lambda: None, raising=False)
    s = snapshot()
    s["nodes"][0]["fs"]["availableBytes"] = 1
    monkeypatch.setattr(live, "inspect", lambda *args: s)
    stack = tmp_path / "stack.json"
    stack.write_text("{}")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "trial",
            "--kubeconfig",
            "unused",
            "--stack-record",
            str(stack),
            "--directory",
            str(tmp_path / "run"),
            *(["--execute"] if execute else []),
        ],
    )
    assert live.main() == (2 if execute else 0)
    assert scope.calls == []
    result = json.loads((tmp_path / "run/result.json").read_text())
    assert result["created"] == [] and result["gpu_jobs_started"] == 0 and not result["accepted"]


class RuntimeScope(Scope):
    def __init__(self, deadline):
        super().__init__()
        self.deadline, self.partial = deadline, 0
        self.lws, self.ss, self.pods, _ = group(deadline)
        self.lws["metadata"]["uid"] = "uid-LeaderWorkerSet"
        self.ss["metadata"]["ownerReferences"][0]["uid"] = "uid-LeaderWorkerSet"

    def call(self, method, path, body=None, allowed=()):
        if method == "GET":
            if path.startswith("/api/v1/nodes/"):
                rank = next(r for r in live.RANKS if r["node_name"] == path.rsplit("/", 1)[1])
                return {"metadata": {"uid": rank["node_uid"]}}
            if path.endswith("/leaderworkersets/" + TRIAL):
                return self.lws
            if path.endswith("/statefulsets"):
                return {"apiVersion": "apps/v1", "kind": "StatefulSetList", "items": [self.ss]}
            if path.endswith("/pods"):
                pods = copy.deepcopy(self.pods)
                if self.partial:
                    pods[1]["status"]["conditions"] = []
                    self.partial -= 1
                return {"apiVersion": "v1", "kind": "PodList", "items": pods}
        if method == "DELETE" and "/pods/" in path:
            assert body["preconditions"]["uid"] == self.pods[1]["metadata"]["uid"]
            _, _, self.pods, _ = group(self.deadline, "-new")
            self.partial = 1
            return {}
        result = super().call(method, path, body, allowed)
        if method == "DELETE" and path == "/api/v1/namespaces/" + TRIAL:
            for key in list(self.objects):
                if "/namespaces/" + TRIAL + "/" in key:
                    del self.objects[key]
        return result


@pytest.mark.parametrize("fault", [None, "auth", "container-change"])
def test_full_diagnostic_flow_requires_both_generations_and_cleanup(tmp_path, monkeypatch, fault):
    deadline = time.time() + 60
    j = journal(tmp_path)
    j.record["checks_passed"] = False
    j.scope = RuntimeScope(deadline)
    items = live.manifests(TRIAL, OWNER, deadline)
    ns = j.create(*items[0])
    j.record["namespace_uid"] = ns["metadata"]["uid"]
    j.create(*items[3])
    j.create(*items[-1])

    def diagnostic(kubeconfig, args, timeout=15):
        if "logs" in args:
            return logs(int(args[args.index("logs") + 1][-1]))
        return json.dumps(files())

    monkeypatch.setattr(live, "kubectl", diagnostic)

    def reply(request):
        if request.headers.get("authorization") != "Bearer correct":
            return httpx.Response(200 if fault == "auth" else 401, json={})
        if request.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "trial-model"}]})
        if fault == "container-change":
            j.scope.pods[0]["status"]["containerStatuses"][0]["containerID"] += "-changed"
        return httpx.Response(200, json=response())

    @contextmanager
    def forward(*args):
        with httpx.Client(
            base_url="http://127.0.0.1", transport=httpx.MockTransport(reply)
        ) as client:
            yield client

    monkeypatch.setattr(live, "forward", forward)
    try:
        if fault:
            with pytest.raises(ValueError):
                live.exercise(j.scope, j, Path("unused"), LOCK, deadline, "correct")
        else:
            live.exercise(j.scope, j, Path("unused"), LOCK, deadline, "correct")
    finally:
        monkeypatch.setattr(live, "inspect", lambda *args: snapshot())
        live.finish_cleanup(j, Path("unused"), {})
    assert j.record["cleanup_complete"]
    assert j.record["accepted"] == (fault is None)
    if not fault:
        assert [s["name"] for s in j.record["stages"]] == [
            "two-node-model-inference",
            "partial-group-not-ready",
            "recreated-group-model-inference",
        ]
        first, last = j.record["stages"][0]["ranks"], j.record["stages"][2]["ranks"]
        assert not {r["pod_uid"] for r in first}.intersection(r["pod_uid"] for r in last)
        assert {r["pp_rank"] for r in last} == {0, 1}


@pytest.mark.parametrize("fault", [None, "persisted", "namespace"])
def test_server_dry_run_checks_owned_namespace_and_no_persistence(fault):
    s = Scope()
    ns = "/api/v1/namespaces/lws-system"
    s.objects[ns] = {"metadata": {"uid": "changed" if fault == "namespace" else "owned"}}
    original = s.call

    def call(method, path, body=None, allowed=()):
        if method == "POST":
            assert "?dryRun=All&fieldValidation=Strict" in path
            if fault == "persisted":
                s.objects[path.split("?")[0] + "/" + body["metadata"]["name"]] = body
            return body
        return original(method, path, body, allowed)

    s.call = call
    stack = {"created": [{"path": ns, "uid": "owned"}]}
    if fault:
        with pytest.raises(ValueError):
            live.server_validate(s, stack)
    else:
        result = live.server_validate(s, stack)
        assert len(result["objects"]) == 3 and not result["trial_namespace_webhooks_tested"]
        assert list(s.objects) == [ns]


@pytest.mark.parametrize("fault", ["busy", "unknown", "api", "node"])
def test_api_cleanup_without_current_gpu_return_observation_is_not_acceptance(
    tmp_path, monkeypatch, fault
):
    j = journal(tmp_path)
    create_parents(j)
    s = snapshot()
    if fault == "busy":
        s["gpu_processes"][0]["empty"] = False
    elif fault == "unknown":
        s["gpu_processes"][0]["checked"] = False
    elif fault == "node":
        s["nodes"][0]["uid"] = "replaced"

    def observe(*args):
        if fault == "api":
            raise RuntimeError("API unavailable")
        return s

    monkeypatch.setattr(live, "inspect", observe)
    live.finish_cleanup(j, Path("unused"), {})
    assert j.record["cleanup_complete"] and not j.record["accepted"]
    assert not j.record["return_observation"]["verified"]
