"""Opt-in CPU-only two-node LWS/Volcano acceptance after reviewed stack installation.

Uses cached digest-pinned images, zero GPU requests, a fresh namespace and dedicated queue.
Tests gang capacity wait, two-node readiness, worker loss, full group replacement and cleanup.
The bootstrap operator credential remains in memory; this is not the product serving executor.
"""

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from gateway_live_scope import CLUSTER_UID, Scope, save
from gpu_platform.adapters.lws import compile_group, observe

RANKS = [
    {
        "node_name": "workstation1",
        "node_uid": "cc37d04e-4cc6-4613-b278-7b1f5ee6bea2",
        "architecture": "amd64",
        "probe_image": "nvcr.io/nvidia/pytorch@sha256:4bf906c628d572681a977681765a44a3c1d7e34b39633b7160a84de707608139",
    },
    {
        "node_name": "spark-6bd6",
        "node_uid": "3b7cf6ae-2634-45f6-9296-55f72f24035e",
        "architecture": "arm64",
        "probe_image": "nvcr.io/nvidia/pytorch@sha256:89172d8ef9c4641aacdcddf02c085bf7a736501b443ce2c4e0a660754f67106b",
    },
]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kubeconfig", type=Path, required=True)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--stack-record", type=Path, required=True)
    a = p.parse_args()
    a.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    s = Scope(a.kubeconfig, a.directory)
    trial = "gp-lws-" + uuid4().hex[:10]
    ns, queue = trial, trial
    record = {
        "started_at": datetime.now(UTC).isoformat(),
        "namespace": ns,
        "queue": queue,
        "gpu_requests": 0,
        "created": [],
        "stages": [],
        "cleanup": [],
    }
    output = a.directory / "result.json"
    base = "/api/v1/namespaces/" + ns
    lwsbase = "/apis/leaderworkerset.x-k8s.io/v1/namespaces/" + ns + "/leaderworkersets"
    lwsuid = None

    def stage(name, **values):
        record["stages"].append({"name": name, **values})
        save(output, record)
        print(name, flush=True)

    def create(path, body):
        record["uncertain_create"] = {"path": path, "name": body["metadata"]["name"]}
        save(output, record)
        obj = s.call("POST", path, body)
        record["created"].append(
            {"path": path + "/" + obj["metadata"]["name"], "uid": obj["metadata"]["uid"]}
        )
        record["uncertain_create"] = None
        save(output, record)
        return obj

    def wait(fn, predicate, seconds=90):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            value = fn()
            if predicate(value):
                return value
            time.sleep(1)
        raise TimeoutError("LWS acceptance stage deadline")

    def current():
        lws = s.call("GET", lwsbase + "/" + trial)
        set_list = s.call("GET", "/apis/apps/v1/namespaces/" + ns + "/statefulsets")
        pod_list = s.call("GET", base + "/pods")
        if (
            set_list.get("kind") != "StatefulSetList"
            or set_list.get("apiVersion") != "apps/v1"
            or pod_list.get("kind") != "PodList"
            or pod_list.get("apiVersion") != "v1"
        ):
            raise ValueError("typed list response required")
        sets, pods = set_list["items"], pod_list["items"]
        return observe(lws, lwsuid, sets, pods), pods

    try:
        stack = json.loads(a.stack_record.read_text())
        if (
            not stack.get("ready")
            or s.call("GET", "/api/v1/namespaces/kube-system")["metadata"]["uid"] != CLUSTER_UID
        ):
            raise ValueError("ready owned stack and pinned cluster required")
        for item in stack["created"]:
            if item["kind"] == "Deployment":
                obj = s.call("GET", item["path"])
                if (
                    obj["metadata"]["uid"] != item["uid"]
                    or obj.get("status", {}).get("availableReplicas", 0) < 1
                ):
                    raise ValueError("stack unavailable or identity changed")
        for rank in RANKS:
            node = s.call("GET", "/api/v1/nodes/" + rank["node_name"])
            if (
                node["metadata"]["uid"] != rank["node_uid"]
                or node["status"]["nodeInfo"]["architecture"] != rank["architecture"]
                or node.get("spec", {}).get("unschedulable")
                or node.get("spec", {}).get("taints")
            ):
                raise ValueError("node binding changed")
            if not any(
                c["type"] == "Ready" and c["status"] == "True" for c in node["status"]["conditions"]
            ):
                raise ValueError("node not ready")
            if not any(
                rank["probe_image"] in image["names"] for image in node["status"].get("images", [])
            ):
                raise ValueError("CPU probe image not cached")
        create(
            "/api/v1/namespaces",
            {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {"name": ns, "labels": {"gpu-platform.dev/serving-test": "true"}},
            },
        )
        create(
            base + "/resourcequotas",
            {
                "apiVersion": "v1",
                "kind": "ResourceQuota",
                "metadata": {"name": "trial", "namespace": ns},
                "spec": {
                    "hard": {
                        "requests.cpu": "2",
                        "requests.memory": "2Gi",
                        "requests.nvidia.com/gpu": "0",
                        "pods": "6",
                    }
                },
            },
        )
        create(
            "/apis/networking.k8s.io/v1/namespaces/" + ns + "/networkpolicies",
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": {"name": "isolate", "namespace": ns},
                "spec": {
                    "podSelector": {},
                    "policyTypes": ["Ingress", "Egress"],
                    "ingress": [],
                    "egress": [],
                },
            },
        )
        q = create(
            "/apis/scheduling.volcano.sh/v1beta1/queues",
            {
                "apiVersion": "scheduling.volcano.sh/v1beta1",
                "kind": "Queue",
                "metadata": {"name": queue},
                "spec": {
                    "weight": 1,
                    "reclaimable": False,
                    "capability": {"cpu": "250m", "memory": "512Mi"},
                },
            },
        )
        manifest = compile_group(ns, trial, queue, RANKS, mode="cpu-probe")
        for key in ["leaderTemplate", "workerTemplate"]:
            manifest["spec"]["leaderWorkerTemplate"][key]["spec"]["containers"][0][
                "imagePullPolicy"
            ] = "Never"
        lwsuid = create(lwsbase, manifest)["metadata"]["uid"]
        groups = wait(
            lambda: s.call(
                "GET", "/apis/scheduling.volcano.sh/v1beta1/namespaces/" + ns + "/podgroups"
            )["items"],
            lambda x: len(x) == 1,
        )
        assert groups[0]["spec"]["minMember"] == 2 and groups[0]["spec"]["queue"] == queue
        wait(lambda: s.call("GET", base + "/pods")["items"], lambda x: len(x) == 2)
        for _ in range(10):
            assert all(
                not p["spec"].get("nodeName") for p in s.call("GET", base + "/pods")["items"]
            )
            time.sleep(1)
        stage("insufficient-queue-capacity-no-partial-start", min_member=2, observed_seconds=10)
        path = "/apis/scheduling.volcano.sh/v1beta1/queues/" + queue
        q = s.call("GET", path)
        q["spec"]["capability"]["cpu"] = "1"
        s.call("PUT", path, q)
        value, pods = wait(current, lambda x: x[0]["state"] == "GroupReady")
        old = set(value["pod_uids"])
        stage(
            "two-node-group-ready",
            pod_uids=sorted(old),
            nodes=sorted(p["spec"]["nodeName"] for p in pods),
        )
        worker = next(
            p
            for p in pods
            if p["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/worker-index"] == "1"
        )
        s.call(
            "DELETE",
            base + "/pods/" + worker["metadata"]["name"],
            {
                "apiVersion": "v1",
                "kind": "DeleteOptions",
                "preconditions": {"uid": worker["metadata"]["uid"]},
            },
        )
        value, _ = wait(
            current,
            lambda x: x[0]["state"] == "GroupReady" and not old.intersection(x[0]["pod_uids"]),
        )
        stage(
            "whole-group-recreated-after-worker-loss",
            old_uids=sorted(old),
            new_uids=value["pod_uids"],
        )
        record["accepted"] = True
    except BaseException as error:
        record["error_type"] = type(error).__name__
        raise
    finally:
        # Namespace first removes all workload descendants; queue is deleted only after that.
        targets = [
            x
            for x in record["created"]
            if x["path"] in {base, "/apis/scheduling.volcano.sh/v1beta1/queues/" + queue}
        ]
        for target in targets:
            try:
                s.call(
                    "DELETE",
                    target["path"],
                    {
                        "apiVersion": "v1",
                        "kind": "DeleteOptions",
                        "preconditions": {"uid": target["uid"]},
                    },
                    allowed=(200, 202, 404),
                )
                wait(
                    lambda target=target: s.admin.get(target["path"].lstrip("/")).status_code,
                    lambda v: v == 404,
                    90,
                )
                record["cleanup"].append(target)
            except Exception as error:
                record.setdefault("cleanup_errors", []).append(
                    {"path": target["path"], "error_type": type(error).__name__}
                )
        save(output, record)
        s.admin.close()


if __name__ == "__main__":
    main()
