"""Disposable signed measurements and synthetic Kubernetes graph, never real GPU acceptance."""

import copy
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from gpu_platform.adapters.lws import LWS_LABEL
from gpu_platform.adapters.lws_runtime import SCOPE, LwsRuntime, manifest
from gpu_platform.adapters.serving_graph import ServingGraphReader
from gpu_platform.adapters.serving_witness import FileWitnessAuthority, IndependentServingWitness
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_invocations import validate_witness
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.serving_witness import DOMAIN
from test_serving_catalog import write_private


def uid():
    return str(uuid4())


def graph_material(group=None, configuration=None):
    now = datetime.now(UTC)
    group = group or {
        "id": uuid4(),
        "lws_uid": uuid4(),
        "deadline": now + timedelta(minutes=5),
        "binding": {
            "namespace": "witness-fixture",
            "namespace_uid": uid(),
            "cluster_uid": uid(),
            "queue": "fixture",
            "scope_id": uid(),
            "ranks": [
                {"node_name": f"rank-{i}", "node_uid": uid(), "architecture": arch}
                for i, arch in enumerate(("amd64", "arm64"))
            ],
        },
    }
    b = group["binding"]
    c = configuration or {
        "profile_id": uid(),
        "group_id": str(group["id"]),
        "lws_uid": str(group["lws_uid"]),
        "cluster_uid": b["cluster_uid"],
        "namespace_uid": b["namespace_uid"],
        "node_uids": [r["node_uid"] for r in b["ranks"]],
        "image_sha256": ["a" * 64, "b" * 64],
        "model": "trial-model",
        "model_sha256": "c" * 64,
        "server": "https://127.0.0.1:443",
        "ca_sha256": "d" * 64,
        "credential_epoch": uid(),
        "credential_sha256": "e" * 64,
    }
    objects = {}
    for ns, ns_uid in (("kube-system", b["cluster_uid"]), (b["namespace"], b["namespace_uid"])):
        objects["/api/v1/namespaces/" + ns] = {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {
                "name": ns,
                "uid": ns_uid,
                "resourceVersion": "1",
                "annotations": {SCOPE: b["scope_id"]},
            },
        }
    for r in b["ranks"]:
        objects["/api/v1/nodes/" + r["node_name"]] = {
            "apiVersion": "v1",
            "kind": "Node",
            "metadata": {
                "name": r["node_name"],
                "uid": r["node_uid"],
                "resourceVersion": "1",
                "labels": {"kubernetes.io/arch": r["architecture"]},
            },
            "status": {
                "conditions": [
                    {"type": "Ready", "status": "True"},
                    *[
                        {"type": k, "status": "False"}
                        for k in ("DiskPressure", "MemoryPressure", "PIDPressure")
                    ],
                ]
            },
        }
    lws = manifest(group)
    lws["metadata"].update(uid=str(group["lws_uid"]), resourceVersion="1", generation=1)
    lws["status"] = {"observedGeneration": 1, "readyReplicas": 1}
    objects[LwsRuntime.path(group) + "/" + lws["metadata"]["name"]] = lws

    def owner(obj):
        return {
            "apiVersion": obj["apiVersion"],
            "kind": obj["kind"],
            "name": obj["metadata"]["name"],
            "uid": obj["metadata"]["uid"],
            "controller": True,
        }

    def child(kind, child_name, parent):
        return {
            "apiVersion": "v1" if kind == "Pod" else "apps/v1",
            "kind": kind,
            "metadata": {
                "uid": uid(),
                "name": child_name,
                "namespace": b["namespace"],
                "resourceVersion": "1",
                "ownerReferences": [owner(parent)],
            },
        }

    leader_set = child("StatefulSet", "leader-set", lws)
    leader = child("Pod", "leader-0", leader_set)
    worker_set = child("StatefulSet", "worker-set", leader)
    worker = child("Pod", "worker-1", worker_set)
    pods = [leader, worker]
    for i, pod in enumerate(pods):
        pod["metadata"]["labels"] = {
            LWS_LABEL: lws["metadata"]["name"],
            "leaderworkerset.sigs.k8s.io/worker-index": str(i),
            "leaderworkerset.sigs.k8s.io/group-index": "0",
            "leaderworkerset.sigs.k8s.io/template-revision-hash": "same-revision",
        }
        template = "leaderTemplate" if i == 0 else "workerTemplate"
        pod["spec"] = copy.deepcopy(lws["spec"]["leaderWorkerTemplate"][template]["spec"])
        pod["spec"]["nodeName"] = b["ranks"][i]["node_name"]
        image_sha = dict(zip(c["node_uids"], c["image_sha256"], strict=True))[
            b["ranks"][i]["node_uid"]
        ]
        pod["status"] = {
            "phase": "Running",
            "conditions": [{"type": "Ready", "status": "True"}],
            "containerStatuses": [
                {
                    "name": "engine",
                    "ready": True,
                    "state": {"running": {"startedAt": now.isoformat()}},
                    "imageID": "docker-pullable://fixture@sha256:" + image_sha,
                    "containerID": "containerd://" + uid(),
                    "restartCount": 0,
                }
            ],
        }
    sets = {
        "apiVersion": "apps/v1",
        "kind": "StatefulSetList",
        "metadata": {},
        "items": [leader_set, worker_set],
    }
    pod_list = {"apiVersion": "v1", "kind": "PodList", "metadata": {}, "items": pods}
    objects["/apis/apps/v1/namespaces/" + b["namespace"] + "/statefulsets?limit=128"] = sets
    objects["/api/v1/namespaces/" + b["namespace"] + "/pods?limit=128"] = pod_list
    calls = []

    def get(path):
        calls.append(path)
        return copy.deepcopy(objects[path])

    return SimpleNamespace(
        group=group,
        c=c,
        objects=objects,
        lws=lws,
        sets=sets,
        pods=pods,
        pod_list=pod_list,
        calls=calls,
        reader=ServingGraphReader(SimpleNamespace(get=get)),
    )


def witness_material(tmp_path, f):
    key = Ed25519PrivateKey.generate()
    authority = {
        "source_id": uid(),
        "epoch": uid(),
        "public_key": key.public_key().public_bytes_raw().hex(),
        "profile_id": f.c["profile_id"],
        "configuration_sha256": digest(f.c),
        "capability_acceptance_sha256": "f" * 64,
        "valid_until": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
    }
    root = {"contract": "serving-witness-authority-v1", "authority": authority}
    path = tmp_path / "witness-root.json"
    write_private(path, canonical(root))
    f.key, f.authority, f.root, f.path = key, authority, root, path
    f.current = FileWitnessAuthority(path)
    f.proofs = []
    f.mutate = lambda body: None
    f.after = lambda: None
    f.domain = DOMAIN

    def attest(challenge):
        snapshot = f.reader(f.c, f.group)
        body = {
            "contract": "serving-live-witness-v1",
            "source_id": authority["source_id"],
            "epoch": authority["epoch"],
            **{k: challenge[k] for k in ("nonce", "configuration_sha256", "graph_sha256")},
            "observed_at": datetime.now(UTC).isoformat(),
            "ranks": [{**r, "model_sha256": f.c["model_sha256"]} for r in snapshot["ranks"]],
        }
        f.mutate(body)
        result = {"body": body, "signature": key.sign(f.domain + canonical(body)).hex()}
        f.proofs.append(copy.deepcopy(result))
        f.after()
        return result

    f.attest = attest
    f.witness = IndependentServingWitness(f.reader, attest, f.current)
    return f


@pytest.fixture
def fixture(tmp_path):
    return witness_material(tmp_path, graph_material())


def test_graph_rank_model_challenge_and_current_authority(fixture):
    f = fixture
    value = f.witness(f.c, f.group)
    assert validate_witness(value, f.group, datetime.now(UTC)) == value
    assert value["pod_uids"] == sorted(p["metadata"]["uid"] for p in f.pods)
    f.witness(f.c, f.group)
    assert f.proofs[0]["body"]["nonce"] != f.proofs[1]["body"]["nonce"]
    assert len(f.calls) == 42  # before, synthetic independent measurement, after; seven reads each


@pytest.mark.parametrize(
    "fault",
    [
        "namespace",
        "scope",
        "node",
        "architecture",
        "pressure",
        "taint",
        "lws",
        "manifest",
        "pagination",
        "remaining",
        "list-type",
        "list-size",
        "duplicate",
        "owner-name",
        "owner-kind",
        "owner-cycle",
        "owner-ambiguous",
        "owner-deleting",
        "orphan",
        "extra-pod",
        "pod-namespace",
        "pod-deleting",
        "rank",
        "node-rank",
        "ready",
        "model-command",
        "image",
        "image-tag",
        "container",
        "sidecar",
        "init",
        "ephemeral",
        "restart",
        "version",
    ],
)
def test_graph_failures_never_reach_runtime_observer(fixture, fault):
    f = fixture
    p = f.pods[1]
    status = p["status"]["containerStatuses"][0]
    node = f.objects["/api/v1/nodes/rank-1"]
    if fault == "namespace":
        f.objects["/api/v1/namespaces/witness-fixture"]["metadata"]["uid"] = uid()
    elif fault == "scope":
        f.objects["/api/v1/namespaces/witness-fixture"]["metadata"]["annotations"][SCOPE] = uid()
    elif fault == "node":
        node["metadata"]["uid"] = uid()
    elif fault == "architecture":
        node["metadata"]["labels"]["kubernetes.io/arch"] = "amd64"
    elif fault == "pressure":
        node["status"]["conditions"][1]["status"] = "True"
    elif fault == "taint":
        node["spec"] = {"taints": [{"key": "blocked"}]}
    elif fault == "lws":
        f.lws["metadata"]["uid"] = uid()
    elif fault == "manifest":
        f.lws["spec"]["replicas"] = 2
    elif fault == "pagination":
        f.pod_list["metadata"]["continue"] = "more"
    elif fault == "remaining":
        f.sets["metadata"]["remainingItemCount"] = 1
    elif fault == "list-type":
        f.pod_list["kind"] = "SecretList"
    elif fault == "list-size":
        f.pod_list["items"] *= 65
    elif fault == "duplicate":
        f.pod_list["items"].append(copy.deepcopy(p))
    elif fault == "owner-name":
        p["metadata"]["ownerReferences"][0]["name"] = "other"
    elif fault == "owner-kind":
        p["metadata"]["ownerReferences"][0]["kind"] = "Pod"
    elif fault == "owner-cycle":
        p["metadata"]["ownerReferences"][0].update(
            uid=p["metadata"]["uid"], name=p["metadata"]["name"], apiVersion="v1", kind="Pod"
        )
    elif fault == "owner-ambiguous":
        extra = copy.deepcopy(p)
        extra["metadata"]["uid"] = uid()
        extra["metadata"]["labels"] = {}
        extra["metadata"]["ownerReferences"] *= 2
        f.pod_list["items"].append(extra)
    elif fault == "owner-deleting":
        f.sets["items"][0]["metadata"]["deletionTimestamp"] = datetime.now(UTC).isoformat()
    elif fault == "orphan":
        p["metadata"]["ownerReferences"][0]["uid"] = uid()
    elif fault == "extra-pod":
        extra = copy.deepcopy(p)
        extra["metadata"]["uid"] = uid()
        f.pod_list["items"].append(extra)
    elif fault == "pod-namespace":
        p["metadata"]["namespace"] = "elsewhere"
    elif fault == "pod-deleting":
        p["metadata"]["deletionTimestamp"] = datetime.now(UTC).isoformat()
    elif fault == "rank":
        p["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/worker-index"] = "0"
    elif fault == "node-rank":
        p["spec"]["nodeName"], f.pods[0]["spec"]["nodeName"] = (
            f.pods[0]["spec"]["nodeName"],
            p["spec"]["nodeName"],
        )
    elif fault == "ready":
        status["ready"] = False
    elif fault == "model-command":
        p["spec"]["containers"][0]["args"] = ["fake-model"]
    elif fault == "image":
        status["imageID"] = "sha256:" + "a" * 64
    elif fault == "image-tag":
        status["imageID"] = "fixture:latest"
    elif fault == "container":
        status["containerID"] = "unknown"
    elif fault == "sidecar":
        p["spec"]["containers"].append({"name": "sidecar"})
    elif fault == "init":
        p["spec"]["initContainers"] = [{"name": "init"}]
    elif fault == "ephemeral":
        p["spec"]["ephemeralContainers"] = [{"name": "debug"}]
    elif fault == "restart":
        status["restartCount"] = True
    elif fault == "version":
        del p["metadata"]["resourceVersion"]
    with pytest.raises(Problem, match="ServingEngineUnverified"):
        f.witness(f.c, f.group)
    assert not f.proofs


@pytest.mark.parametrize(
    "fault",
    [
        "source",
        "epoch",
        "nonce",
        "configuration",
        "graph",
        "model",
        "pod",
        "node",
        "container",
        "restart",
        "image",
        "rank-order",
        "stale",
        "future",
        "signature-domain",
        "unsigned",
    ],
)
def test_runtime_testimony_must_match_independent_measurement(fixture, fault):
    f = fixture

    def mutate(body):
        if fault in {"source", "epoch"}:
            body["source_id" if fault == "source" else "epoch"] = uid()
        elif fault in {"nonce", "configuration", "graph"}:
            body[
                {
                    "nonce": "nonce",
                    "configuration": "configuration_sha256",
                    "graph": "graph_sha256",
                }[fault]
            ] = "0" * 64
        elif fault in {"model", "image"}:
            body["ranks"][1][fault + "_sha256"] = "0" * 64
        elif fault in {"pod", "node"}:
            body["ranks"][1][fault + "_uid"] = uid()
        elif fault == "container":
            body["ranks"][1]["container_id"] = "containerd://other"
        elif fault == "restart":
            body["ranks"][1]["restart_count"] += 1
        elif fault == "rank-order":
            body["ranks"].reverse()
        elif fault in {"stale", "future"}:
            body["observed_at"] = (
                datetime.now(UTC) + timedelta(seconds=-10 if fault == "stale" else 10)
            ).isoformat()

    f.mutate = mutate
    if fault == "signature-domain":
        f.domain = b"gpu-platform:invocation-termination:v1\0"
    if fault == "unsigned":
        f.witness.attest = lambda challenge: {"body": challenge, "signature": "0" * 128}
    with pytest.raises(Problem, match="ServingEngineUnverified"):
        f.witness(f.c, f.group)


@pytest.mark.parametrize(
    "fault",
    ["pod-replaced", "restarted", "ancestor-changed", "root-revoked", "root-rotated", "deadline"],
)
def test_change_during_observation_invalidates_result(fixture, fault):
    f = fixture

    def after():
        if fault == "pod-replaced":
            f.pods[1]["metadata"]["uid"] = uid()
        elif fault == "restarted":
            f.pods[1]["status"]["containerStatuses"][0]["restartCount"] += 1
        elif fault == "ancestor-changed":
            f.sets["items"][0]["metadata"]["resourceVersion"] = "2"
        elif fault == "root-revoked":
            f.path.unlink()
        elif fault == "root-rotated":
            f.root["authority"]["epoch"] = uid()
            write_private(f.path, canonical(f.root))
        elif fault == "deadline":
            f.group["deadline"] = datetime.now(UTC) - timedelta(seconds=1)

    f.after = after
    with pytest.raises(Problem, match="ServingEngineUnverified"):
        f.witness(f.c, f.group)


def test_replay_cannot_refresh_measurement_and_monotonic_budget(fixture, monkeypatch):
    f = fixture
    f.witness(f.c, f.group)
    f.witness.attest = lambda challenge: f.proofs[0]
    with pytest.raises(Problem):
        f.witness(f.c, f.group)
    f.witness.attest = f.attest
    ticks = iter((10.0, 16.0))
    monkeypatch.setattr("gpu_platform.adapters.serving_witness.time.monotonic", lambda: next(ticks))
    with pytest.raises(Problem):
        f.witness(f.c, f.group)


@pytest.mark.parametrize(
    "fault",
    [
        "permissions",
        "symlink",
        "duplicate-json",
        "oversized",
        "expired",
        "wrong-profile",
        "wrong-config",
        "wrong-key",
    ],
)
def test_operator_root_is_explicit_bounded_and_scoped(fixture, fault):
    f = fixture
    if fault == "permissions":
        f.path.chmod(0o644)
    elif fault == "symlink":
        saved = f.path.with_suffix(".saved")
        f.path.rename(saved)
        f.path.symlink_to(saved)
    elif fault == "duplicate-json":
        f.path.write_text('{"contract":"a","contract":"b"}')
    elif fault == "oversized":
        f.path.write_bytes(b"x" * 16385)
    else:
        key, value = {
            "expired": ("valid_until", (datetime.now(UTC) - timedelta(seconds=1)).isoformat()),
            "wrong-profile": ("profile_id", uid()),
            "wrong-config": ("configuration_sha256", "0" * 64),
            "wrong-key": ("public_key", "0" * 64),
        }[fault]
        f.root["authority"][key] = value
        write_private(f.path, canonical(f.root))
        f.witness.current = FileWitnessAuthority(f.path)
    with pytest.raises(Problem):
        f.witness(f.c, f.group)


def test_offline_operator_cli_is_not_runtime_acceptance(fixture):
    f = fixture
    argv = [sys.executable, "-m", "gpu_platform.entrypoints.serving_witness"]
    schema = subprocess.run([*argv, "schema"], text=True, capture_output=True, check=True)
    assert set(json.loads(schema.stdout)) == {"root", "witness"}
    result = subprocess.run(
        [*argv, "review", "--config", str(f.path)], text=True, capture_output=True, check=True
    )
    reviewed = json.loads(result.stdout)
    assert (
        reviewed["runtime_measurement_verified"] is False and reviewed["launch_authority"] is False
    )
    f.path.write_text("private-secret-corrupt-root")
    result = subprocess.run(
        [*argv, "review", "--config", str(f.path)], text=True, capture_output=True
    )
    assert result.returncode == 1 and "private-secret" not in result.stdout + result.stderr
    assert not f.calls


def test_observed_revocation_stays_revoked_after_file_restore(fixture):
    f = fixture
    original = f.path.read_bytes()
    f.path.unlink()
    with pytest.raises(Problem):
        f.witness(f.c, f.group)
    write_private(f.path, original)
    with pytest.raises(Problem):
        f.witness(f.c, f.group)
    # A new instance still requires external operator epoch reconciliation; not anti-rollback.
    f.witness.current = FileWitnessAuthority(f.path)
    assert f.witness(f.c, f.group)["model"] == "trial-model"


def test_concurrent_challenges_do_not_share_nonce_or_result(fixture):
    f = fixture
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: f.witness(f.c, f.group), range(16)))
    assert len(results) == 16 and len({p["body"]["nonce"] for p in f.proofs}) == 16


def test_duplicate_ready_conditions_fail_closed(fixture):
    f = fixture
    f.pods[0]["status"]["conditions"].append({"type": "Ready", "status": "False"})
    with pytest.raises(Problem):
        f.witness(f.c, f.group)
    assert not f.proofs


def test_signed_node_order_maps_images_by_uid_not_rank_position(fixture):
    f = fixture
    f.c["node_uids"].reverse()
    f.c["image_sha256"].reverse()
    f.root["authority"]["configuration_sha256"] = digest(f.c)
    write_private(f.path, canonical(f.root))
    f.witness.current = FileWitnessAuthority(f.path)
    assert f.witness(f.c, f.group)["model"] == "trial-model"


@pytest.mark.parametrize("value", [None, [], {"payload": "x" * (2**20)}])
def test_unbounded_or_malformed_graph_response_is_sanitized(fixture, value):
    f = fixture
    f.reader.upstream.get = lambda path: value
    with pytest.raises(Problem, match="ServingEngineUnverified"):
        f.witness(f.c, f.group)
    assert not f.proofs


def test_oversized_runtime_response_is_sanitized(fixture):
    f = fixture
    f.witness.attest = lambda challenge: {"private": "sensitive" * 2049}
    with pytest.raises(Problem) as error:
        f.witness(f.c, f.group)
    assert "sensitive" not in str(error.value)
