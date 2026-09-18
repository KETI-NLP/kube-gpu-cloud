"""Bounded opt-in vLLM/LWS GPU acceptance. Default is read-only preflight.

Operator diagnostic only, not product serving admission. Never installs controllers,
clears caches, creates a public endpoint, or treats a harness deadline as GPU release proof.
"""

import argparse
import hashlib
import json
import os
import re
import secrets
import selectors
import signal
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
from gateway_live_scope import CLUSTER_UID, Scope
from gpu_platform.adapters.lws import LABEL, compile_group
from gpu_platform.domain.serving import IMAGES, MODEL, REVISION
from serving_trial_contract import OWNER, completion_proof, model_proof, preflight, ranks_ready
from validate_lws_live import RANKS

ROOT = Path(__file__).resolve().parents[1]


def save(path, value):
    """Durable local journal; credentials and raw engine logs never enter this document."""
    temporary = path.with_suffix(".tmp")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def kubectl(kubeconfig, args, timeout=15):
    result = subprocess.run(
        [
            "kubectl",
            "--kubeconfig",
            str(kubeconfig),
            "--context",
            "local",
            "--request-timeout=10s",
            *args,
        ],
        capture_output=True,
        timeout=timeout,
    )
    if result.returncode or len(result.stdout) > 1048576:
        raise RuntimeError("bounded kubectl diagnostic failed")
    return result.stdout.decode()


def inspect(scope, stack, kubeconfig):
    result = {
        "at": datetime.now(UTC).isoformat(),
        "cluster_uid": scope.call("GET", "/api/v1/namespaces/kube-system")["metadata"]["uid"],
        "nodes": [],
        "controllers": [],
        "active_gpu_pods": [],
        "gpu_processes": [],
    }
    if result["cluster_uid"] != CLUSTER_UID:
        raise ValueError("cluster identity mismatch")
    if not stack.get("ready"):
        raise ValueError("owned ready stack installation record required")
    for item in stack["created"]:
        if item["kind"] == "Deployment":
            obj = scope.call("GET", item["path"])
            result["controllers"].append(
                {
                    "path": item["path"],
                    "uid": obj["metadata"]["uid"],
                    "expected_uid": item["uid"],
                    "generation": obj["metadata"]["generation"],
                    "status": obj.get("status", {}),
                }
            )
    pods = scope.call("GET", "/api/v1/pods")["items"]
    for rank in RANKS:
        node = scope.call("GET", "/api/v1/nodes/" + rank["node_name"])
        stats = scope.call("GET", "/api/v1/nodes/" + rank["node_name"] + "/proxy/stats/summary")
        result["nodes"].append(
            {
                "name": rank["node_name"],
                "uid": node["metadata"]["uid"],
                "architecture": node["status"]["nodeInfo"]["architecture"],
                "conditions": node["status"]["conditions"],
                "unschedulable": node["spec"].get("unschedulable", False),
                "taints": node["spec"].get("taints", []),
                "allocatable": node["status"]["allocatable"],
                "fs": stats["node"].get("fs"),
                "runtime": stats["node"].get("runtime", {}),
                "vllm_image_cached": any(
                    IMAGES[rank["architecture"]] in i["names"]
                    for i in node["status"].get("images", [])
                ),
            }
        )
        plugins = [
            p
            for p in pods
            if p["spec"].get("nodeName") == rank["node_name"]
            and p["metadata"]["labels"].get("app") == "nvidia-device-plugin-daemonset"
            and p["status"].get("phase") == "Running"
        ]
        if len(plugins) != 1:
            result["gpu_processes"].append({"node": rank["node_name"], "checked": False})
        else:
            pod = plugins[0]
            output = kubectl(
                kubeconfig,
                [
                    "-n",
                    pod["metadata"]["namespace"],
                    "exec",
                    pod["metadata"]["name"],
                    "--",
                    "nvidia-smi",
                    "--query-compute-apps=pid",
                    "--format=csv,noheader,nounits",
                ],
            )
            result["gpu_processes"].append(
                {"node": rank["node_name"], "checked": True, "empty": not output.strip()}
            )
    for pod in pods:
        if pod["status"].get("phase") in {"Succeeded", "Failed"}:
            continue
        resources = [
            c.get("resources", {})
            for c in pod["spec"].get("containers", []) + pod["spec"].get("initContainers", [])
        ]
        resources.append(pod["spec"].get("resources", {}))
        if any(
            str(r.get(k, {}).get("nvidia.com/gpu", "0")) != "0"
            for r in resources
            for k in ["requests", "limits"]
        ):
            result["active_gpu_pods"].append(
                {
                    "namespace": pod["metadata"]["namespace"],
                    "name": pod["metadata"]["name"],
                    "uid": pod["metadata"]["uid"],
                }
            )
    return result


def evaluate(snapshot, stack_lock, trial_lock):
    verdict = preflight(snapshot, RANKS, CLUSTER_UID, stack_lock, trial_lock)
    gpu = snapshot.get("gpu_processes", [])
    if (
        len(gpu) != 2
        or {g["node"] for g in gpu} != {r["node_name"] for r in RANKS}
        or any(not g.get("checked") or not g.get("empty") for g in gpu)
    ):
        verdict["reasons"].append("GpuProcessObservationUnavailableOrBusy")
        verdict["ready_for_trial"] = False
    return verdict


def manifests(trial, owner, deadline):
    base = "/api/v1/namespaces/" + trial
    namespace = {
        "apiVersion": "v1",
        "kind": "Namespace",
        "metadata": {
            "name": trial,
            "labels": {"gpu-platform.dev/serving-test": "true"},
            "annotations": {OWNER: owner},
        },
    }
    quota = {
        "apiVersion": "v1",
        "kind": "ResourceQuota",
        "metadata": {"name": "trial", "namespace": trial},
        "spec": {
            "hard": {
                "requests.cpu": "4",
                "requests.memory": "16Gi",
                "requests.nvidia.com/gpu": "2",
                "requests.ephemeral-storage": "8Gi",
                "pods": "6",
            }
        },
    }
    peer = {"podSelector": {"matchLabels": {LABEL: trial}}}
    policy = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicy",
        "metadata": {"name": "isolate", "namespace": trial},
        "spec": {
            "podSelector": {},
            "policyTypes": ["Ingress", "Egress"],
            "ingress": [{"from": [peer]}],
            "egress": [
                {"to": [peer]},
                {
                    "to": [
                        {
                            "namespaceSelector": {
                                "matchLabels": {"kubernetes.io/metadata.name": "kube-system"}
                            }
                        }
                    ],
                    "ports": [{"protocol": p, "port": 53} for p in ["UDP", "TCP"]],
                },
                {
                    "to": [
                        {
                            "ipBlock": {
                                "cidr": "0.0.0.0/0",
                                "except": [
                                    "0.0.0.0/8",
                                    "10.0.0.0/8",
                                    "100.64.0.0/10",
                                    "127.0.0.0/8",
                                    "169.254.0.0/16",
                                    "172.16.0.0/12",
                                    "192.168.0.0/16",
                                    "224.0.0.0/4",
                                    "240.0.0.0/4",
                                ],
                            }
                        }
                    ],
                    "ports": [{"protocol": "TCP", "port": 443}],
                },
            ],
        },
    }
    queue = {
        "apiVersion": "scheduling.volcano.sh/v1beta1",
        "kind": "Queue",
        "metadata": {"name": trial, "annotations": {OWNER: owner}},
        "spec": {
            "weight": 1,
            "reclaimable": False,
            "capability": {"cpu": "4", "memory": "16Gi", "nvidia.com/gpu": "2"},
        },
    }
    lws = compile_group(trial, trial, trial, RANKS)
    from importlib.resources import files

    guard = files("gpu_platform.domain").joinpath("serving_guard.py").read_text()
    for key in ["leaderTemplate", "workerTemplate"]:
        spec = lws["spec"]["leaderWorkerTemplate"][key]["spec"]
        c = spec["containers"][0]
        command = c["command"] + c["args"]
        c["command"] = ["python3", "-u", "-c", guard]
        c["args"] = [str(deadline), *command]
        c["env"].append(
            {"name": "VLLM_HOST_IP", "valueFrom": {"fieldRef": {"fieldPath": "status.podIP"}}}
        )
        # StatefulSet Pod templates reject activeDeadlineSeconds; the absolute guard
        # bounds engine execution across LWS restarts, while cleanup verifies resource removal.
    return [
        ("/api/v1/namespaces", namespace),
        (base + "/resourcequotas", quota),
        ("/apis/networking.k8s.io/v1/namespaces/" + trial + "/networkpolicies", policy),
        ("/apis/scheduling.volcano.sh/v1beta1/queues", queue),
        ("/apis/leaderworkerset.x-k8s.io/v1/namespaces/" + trial + "/leaderworkersets", lws),
    ]


class Journal:
    def __init__(self, scope, path, record):
        self.scope, self.path, self.record = scope, path, record

    def save(self):
        save(self.path, self.record)

    def create(self, path, body):
        target = path + "/" + body["metadata"]["name"]
        if self.scope.admin.get(target.lstrip("/")).status_code != 404:
            raise ValueError("create-only trial resource name is occupied or unverified")
        self.record["uncertain_create"] = {"path": target, "kind": body["kind"]}
        self.save()
        obj = self.scope.call("POST", path, body)
        self.record["created"].append(
            {"path": target, "kind": body["kind"], "uid": obj["metadata"]["uid"]}
        )
        self.record["uncertain_create"] = None
        self.save()
        return obj

    def cleanup(self):
        if not re.fullmatch(r"gp-infer-[a-f0-9]{10}", self.record["trial"]):
            raise ValueError("fixed trial namespace required for cleanup")
        base = "/api/v1/namespaces/" + self.record["trial"]
        queue = "/apis/scheduling.volcano.sh/v1beta1/queues/" + self.record["trial"]
        targets = [x for x in self.record["created"] if x["path"] in {base, queue}]
        targets.sort(key=lambda x: x["path"] != base)
        self.record["cleanup_errors"] = []
        for item in targets:
            try:
                response = self.scope.admin.get(item["path"].lstrip("/"))
                if response.status_code != 404:
                    if (
                        response.status_code != 200
                        or response.json()["metadata"]["uid"] != item["uid"]
                        or response.json()["metadata"].get("annotations", {}).get(OWNER)
                        != self.record["owner"]
                    ):
                        raise ValueError("cleanup ownership changed or unknown")
                    self.scope.call(
                        "DELETE",
                        item["path"],
                        {
                            "apiVersion": "v1",
                            "kind": "DeleteOptions",
                            "preconditions": {"uid": item["uid"]},
                        },
                        allowed=(200, 202, 404),
                    )
                    end = time.monotonic() + 90
                    while time.monotonic() < end:
                        if self.scope.admin.get(item["path"].lstrip("/")).status_code == 404:
                            break
                        time.sleep(1)
                    else:
                        raise TimeoutError("resource removal unverified")
                if item not in self.record["cleanup"]:
                    self.record["cleanup"].append(item)
                self.save()
            except Exception as error:
                self.record["cleanup_errors"].append(
                    {"path": item["path"], "type": type(error).__name__}
                )
                self.save()
                break  # Do not delete Queue while its namespace may still contain workloads.
        uncertain = self.record.get("uncertain_create")
        self.record["cleanup_complete"] = (
            not self.record["cleanup_errors"]
            and all(x in self.record["cleanup"] for x in targets)
            and (
                not uncertain
                or uncertain["path"].startswith(base + "/")
                and any(x["path"] == base for x in self.record["cleanup"])
            )
        )
        self.record["accepted"] = False  # API deletion alone is not GPU return observation.
        self.save()


def finish_cleanup(journal, kubeconfig, stack):
    journal.cleanup()
    record = journal.record
    if record["cleanup_complete"]:
        try:
            snapshot = inspect(journal.scope, stack, kubeconfig)
            verdict = evaluate(
                snapshot,
                json.loads((ROOT / "deploy/serving-stack-lock.json").read_text()),
                json.loads((ROOT / "deploy/serving-trial-lock.json").read_text()),
            )
            # Images remain cached after a trial. Storage preparation is a start gate, not a return proof.
            blockers = [
                r
                for r in verdict["reasons"]
                if r
                not in {
                    "StoragePreparationRequired",
                    "FilesystemObservationUnavailable",
                    "ControllerUnavailable",
                }
            ]
            record["return_observation"] = {
                "verified": not blockers,
                "reasons": blockers,
                "as_of": snapshot["at"],
                "nodes": [{"name": n["name"], "uid": n["uid"]} for n in snapshot["nodes"]],
                "gpu_processes": snapshot["gpu_processes"],
                "active_gpu_pods": snapshot["active_gpu_pods"],
                "exact_allocation_end_known": False,
                "independent_fencing_proof": False,
            }
            record["accepted"] = bool(record["checks_passed"] and not blockers)
        except Exception as error:
            record["return_observation"] = {"verified": False, "error_type": type(error).__name__}
    journal.save()


@contextmanager
def forward(kubeconfig, namespace, pod):
    process = subprocess.Popen(
        [
            "kubectl",
            "--kubeconfig",
            str(kubeconfig),
            "--context",
            "local",
            "-n",
            namespace,
            "port-forward",
            "--address=127.0.0.1",
            "pod/" + pod,
            ":8080",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    selector = selectors.DefaultSelector()
    try:
        selector.register(process.stdout, selectors.EVENT_READ)
        end, output = time.monotonic() + 15, b""
        while time.monotonic() < end and process.poll() is None:
            if not selector.select(0.2):
                continue
            chunk = os.read(process.stdout.fileno(), 4096)
            if not chunk:
                break
            output += chunk
            if len(output) > 8192:
                break
            match = re.search(rb"Forwarding from 127\.0\.0\.1:(\d+) -> 8080", output)
            if match:
                with httpx.Client(
                    base_url="http://127.0.0.1:" + match[1].decode(),
                    timeout=30,
                    trust_env=False,
                    follow_redirects=False,
                ) as client:
                    yield client
                return
        raise RuntimeError("loopback port-forward unavailable")
    finally:
        selector.close()
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        if process.stdout:
            process.stdout.close()


def file_probe(lock):
    return (
        "import hashlib,json,pathlib,importlib.metadata; "
        f'p=pathlib.Path("/cache/hub/models--Qwen--Qwen2.5-0.5B-Instruct/snapshots/{REVISION}"); '
        f"names={list(lock['files'])!r}; "
        'files={n:{"sha256":hashlib.file_digest((p/n).open("rb"),"sha256").hexdigest(),'
        '"bytes":(p/n).stat().st_size} for n in names}; '
        f'print(json.dumps({{"model":{MODEL!r},"revision":{REVISION!r},"files":files,'
        '"vllm_version":importlib.metadata.version("vllm")}))'
    )


def server_validate(scope, stack):
    """Kubernetes schema/admission dry-run only; selected trial-namespace hooks are not exercised."""
    namespace_path = "/api/v1/namespaces/lws-system"
    owned = next(x for x in stack["created"] if x["path"] == namespace_path)
    if scope.call("GET", namespace_path)["metadata"]["uid"] != owned["uid"]:
        raise ValueError("owned validation namespace identity changed")
    trial = "gp-infer-" + uuid4().hex[:10]
    lws = manifests(trial, str(uuid4()), time.time() + 900)[-1][1]
    lws["metadata"]["namespace"] = "lws-system"
    values = [("/apis/leaderworkerset.x-k8s.io/v1/namespaces/lws-system/leaderworkersets", lws)]
    template = lws["spec"]["leaderWorkerTemplate"]
    for i, key in enumerate(["leaderTemplate", "workerTemplate"]):
        body = {
            "apiVersion": "apps/v1",
            "kind": "StatefulSet",
            "metadata": {"name": trial + "-" + str(i), "namespace": "lws-system"},
            "spec": {
                "replicas": 1,
                "serviceName": trial,
                "selector": {"matchLabels": {LABEL: trial}},
                "template": template[key],
            },
        }
        values.append(("/apis/apps/v1/namespaces/lws-system/statefulsets", body))
    result = []
    for path, body in values:
        target = path + "/" + body["metadata"]["name"]
        if scope.admin.get(target.lstrip("/")).status_code != 404:
            raise ValueError("dry-run name occupied or unverified")
        value = scope.call("POST", path + "?dryRun=All&fieldValidation=Strict", body)
        if (
            value.get("kind") != body["kind"]
            or scope.admin.get(target.lstrip("/")).status_code != 404
        ):
            raise ValueError("dry-run response or non-persistence check failed")
        result.append(
            {
                "kind": body["kind"],
                "name": body["metadata"]["name"],
                "persisted": False,
                "submitted_sha256": hashlib.sha256(
                    json.dumps(body, sort_keys=True).encode()
                ).hexdigest(),
            }
        )
    return {"objects": result, "trial_namespace_webhooks_tested": False, "gpu_jobs_started": 0}


def exercise(scope, journal, kubeconfig, lock, deadline, token):
    trial = journal.record["trial"]
    base = "/api/v1/namespaces/" + trial
    lws_path = (
        "/apis/leaderworkerset.x-k8s.io/v1/namespaces/" + trial + "/leaderworkersets/" + trial
    )
    uid = next(x["uid"] for x in journal.record["created"] if x["path"] == lws_path)
    template = manifests(trial, journal.record["owner"], deadline)[-1][1]["spec"][
        "leaderWorkerTemplate"
    ]
    expected_templates = [template["leaderTemplate"], template["workerTemplate"]]

    def current():
        if scope.call("GET", base)["metadata"]["uid"] != journal.record["namespace_uid"]:
            raise ValueError("namespace identity changed")
        for rank in RANKS:
            if (
                scope.call("GET", "/api/v1/nodes/" + rank["node_name"])["metadata"]["uid"]
                != rank["node_uid"]
            ):
                raise ValueError("node identity changed")
        lws = scope.call("GET", lws_path)
        sets = scope.call("GET", "/apis/apps/v1/namespaces/" + trial + "/statefulsets")
        pods = scope.call("GET", base + "/pods")
        if (
            sets.get("kind") != "StatefulSetList"
            or sets.get("apiVersion") != "apps/v1"
            or pods.get("kind") != "PodList"
            or pods.get("apiVersion") != "v1"
        ):
            raise ValueError("typed lists required")
        return ranks_ready(lws, uid, sets["items"], pods["items"], RANKS, expected_templates)

    def await_ready(old=()):
        while time.time() < deadline - 30:
            try:
                value = current()
                if not {p["pod_uid"] for p in value}.intersection(old):
                    return value
            except (ValueError, StopIteration):
                pass
            time.sleep(2)
        raise TimeoutError("engine readiness deadline")

    def verify(identities, stage):
        proofs = []
        for identity in identities:
            logs = kubectl(
                kubeconfig,
                ["-n", trial, "logs", identity["pod"], "-c", "engine", "--limit-bytes=262144"],
            )
            files = json.loads(
                kubectl(
                    kubeconfig,
                    [
                        "-n",
                        trial,
                        "exec",
                        identity["pod"],
                        "-c",
                        "engine",
                        "--",
                        "python3",
                        "-c",
                        file_probe(lock),
                    ],
                    timeout=30,
                )
            )
            proofs.append(model_proof(identity, logs, files, lock))
        with forward(kubeconfig, trial, identities[0]["pod"]) as client:
            for headers in [{}, {"Authorization": "Bearer invalid-trial-token"}]:
                if client.get("/v1/models", headers=headers).status_code != 401:
                    raise ValueError("missing or invalid invocation token must fail")
                denied = client.post(
                    "/v1/completions",
                    headers=headers,
                    json={
                        "model": "trial-model",
                        "prompt": "test",
                        "max_tokens": 1,
                        "stream": False,
                    },
                )
                if denied.status_code != 401:
                    raise ValueError("unauthorized generation must fail")
            auth = {"Authorization": "Bearer " + token}
            models = client.get("/v1/models", headers=auth)
            models.raise_for_status()
            completion = client.post(
                "/v1/completions",
                headers=auth,
                json={
                    "model": "trial-model",
                    "prompt": "The capital of France is",
                    "max_tokens": 8,
                    "temperature": 0,
                    "stream": False,
                },
            )
            completion.raise_for_status()
            request = completion_proof(models.json(), completion.json())
        if current() != identities:
            raise ValueError("rank/container identity changed during inference proof")
        journal.record["stages"].append(
            {
                "name": stage,
                "ranks": proofs,
                "request": request,
                "output_sha256": hashlib.sha256(
                    completion.json()["choices"][0]["text"].encode()
                ).hexdigest(),
                "missing_and_wrong_token_status": {"models": [401, 401], "completions": [401, 401]},
            }
        )
        journal.save()

    identities = await_ready()
    verify(identities, "two-node-model-inference")
    worker = identities[1]
    scope.call(
        "DELETE",
        base + "/pods/" + worker["pod"],
        {"apiVersion": "v1", "kind": "DeleteOptions", "preconditions": {"uid": worker["pod_uid"]}},
    )
    # Observe an actual partial/terminating group; never infer it only from the delete response.
    partial = False
    end = min(deadline - 30, time.time() + 20)
    while time.time() < end:
        try:
            current()
        except (ValueError, StopIteration):
            partial = True
            break
        time.sleep(0.2)
    if not partial:
        raise ValueError("partial-readiness observation missing")
    journal.record["stages"].append(
        {"name": "partial-group-not-ready", "old_uids": [p["pod_uid"] for p in identities]}
    )
    journal.save()
    replaced = await_ready([p["pod_uid"] for p in identities])
    verify(replaced, "recreated-group-model-inference")
    journal.record["checks_passed"] = True
    journal.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--stack-record", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--cleanup-only", action="store_true")
    parser.add_argument("--server-dry-run", action="store_true")
    args = parser.parse_args()
    if sum([args.execute, args.cleanup_only, args.server_dry_run]) > 1:
        parser.error("execution and recovery cleanup are separate actions")
    if not args.cleanup_only:
        args.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    scope = Scope(args.kubeconfig, args.directory)
    path = args.directory / "result.json"
    try:
        stack = json.loads(args.stack_record.read_text())
        if args.cleanup_only:
            record = json.loads(path.read_text())
            if (
                record["cluster_uid"] != CLUSTER_UID
                or scope.call("GET", "/api/v1/namespaces/kube-system")["metadata"]["uid"]
                != CLUSTER_UID
            ):
                raise ValueError("cleanup cluster identity mismatch")
            finish_cleanup(Journal(scope, path, record), args.kubeconfig, stack)
            if not record["cleanup_complete"] or not record.get("return_observation", {}).get(
                "verified"
            ):
                raise RuntimeError("cleanup incomplete; inspect journal")
            return 0
        stack_lock = json.loads((ROOT / "deploy/serving-stack-lock.json").read_text())
        lock = json.loads((ROOT / "deploy/serving-trial-lock.json").read_text())
        snapshot = inspect(scope, stack, args.kubeconfig)
        verdict = evaluate(snapshot, stack_lock, lock)
        save(args.directory / "environment.json", snapshot)
        save(args.directory / "preflight.json", verdict)
        print(json.dumps(verdict), flush=True)
        if args.server_dry_run:
            dry_run = server_validate(scope, stack)
            save(args.directory / "server-dry-run.json", dry_run)
            print(json.dumps(dry_run), flush=True)
        if not args.execute or not verdict["ready_for_trial"]:
            save(
                path,
                {
                    "cluster_uid": CLUSTER_UID,
                    "state": "PreflightOnly" if verdict["ready_for_trial"] else "Blocked",
                    "gpu_jobs_started": 0,
                    "accepted": False,
                    "created": [],
                    "reasons": verdict["reasons"],
                },
            )
            return 2 if args.execute else 0
        trial, owner = "gp-infer-" + uuid4().hex[:10], str(uuid4())
        deadline = time.time() + 900
        record = {
            "cluster_uid": CLUSTER_UID,
            "trial": trial,
            "owner": owner,
            "deadline": deadline,
            "created": [],
            "cleanup": [],
            "stages": [],
            "accepted": False,
            "checks_passed": False,
            "uncertain_create": None,
        }
        journal = Journal(scope, path, record)
        journal.save()

        def interrupted(signum, frame):
            raise SystemExit(128 + signum)

        previous = signal.signal(signal.SIGTERM, interrupted)
        try:
            items = manifests(trial, owner, deadline)
            namespace = journal.create(*items[0])
            record["namespace_uid"] = namespace["metadata"]["uid"]
            journal.save()
            for item in items[1:-1]:
                journal.create(*item)
            token = secrets.token_urlsafe(32)
            journal.create(
                "/api/v1/namespaces/" + trial + "/secrets",
                {
                    "apiVersion": "v1",
                    "kind": "Secret",
                    "metadata": {"name": trial + "-invoke", "namespace": trial},
                    "type": "Opaque",
                    "stringData": {"token": token},
                },
            )
            fresh = inspect(scope, stack, args.kubeconfig)
            fresh_verdict = evaluate(fresh, stack_lock, lock)
            save(args.directory / "before-execution.json", fresh)
            if not fresh_verdict["ready_for_trial"]:
                raise ValueError("execution preflight changed")
            journal.create(*items[-1])
            exercise(scope, journal, args.kubeconfig, lock, deadline, token)
        except BaseException as error:
            record["error_type"] = type(error).__name__
            journal.save()
            raise
        finally:
            try:
                finish_cleanup(journal, args.kubeconfig, stack)
            finally:
                signal.signal(signal.SIGTERM, previous)
        if not record["accepted"]:
            raise RuntimeError("trial did not finish with verified cleanup")
    finally:
        scope.admin.close()


if __name__ == "__main__":
    sys.exit(main())
