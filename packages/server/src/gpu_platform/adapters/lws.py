"""Pure LWS manifest compiler and UID-chain observation, independent of cluster credentials."""

import re
from typing import Any
from uuid import UUID

from gpu_platform.domain.serving import IMAGES, MODEL, REVISION

LABEL = "gpu-platform.dev/serving-trial"
LWS_LABEL = "leaderworkerset.sigs.k8s.io/name"


def name(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", value
    ):
        raise ValueError("invalid DNS label")
    return value


def compile_group(namespace, trial, queue, ranks, *, mode="inference"):
    """Operator-bound input only; this artifact is not a user execution authorization."""
    namespace, trial, queue = name(namespace), name(trial), name(queue)
    if mode not in {"inference", "cpu-probe"} or len(ranks) != 2:
        raise ValueError("exactly two ranks required")
    if len({r["node_name"] for r in ranks}) != 2 or len({r["node_uid"] for r in ranks}) != 2:
        raise ValueError("distinct pinned nodes required")
    templates = []
    for index, rank in enumerate(ranks):
        name(rank["node_name"])
        UUID(rank["node_uid"])
        if rank["architecture"] not in IMAGES:
            raise ValueError("unsupported architecture")
        if mode == "inference":
            image = IMAGES[rank["architecture"]]
            command = ["vllm", "serve", MODEL]
            args = [
                "--revision",
                REVISION,
                "--tokenizer-revision",
                REVISION,
                "--served-model-name",
                "trial-model",
                "--dtype",
                "float16",
                "--tensor-parallel-size",
                "1",
                "--pipeline-parallel-size",
                "2",
                "--distributed-executor-backend",
                "mp",
                "--nnodes",
                "2",
                "--node-rank",
                str(index),
                "--master-addr",
                "$(LWS_LEADER_ADDRESS)",
                "--master-port",
                "29501",
                "--max-model-len",
                "512",
                "--max-num-seqs",
                "2",
                "--gpu-memory-utilization",
                "0.25",
                "--enforce-eager",
            ]
            args += ["--host", "0.0.0.0", "--port", "8080"] if index == 0 else ["--headless"]
            resources = {
                "cpu": "2",
                "memory": "8Gi",
                "nvidia.com/gpu": "1",
                "ephemeral-storage": "4Gi",
            }
        else:
            image = rank["probe_image"]
            if not re.fullmatch(r"[a-zA-Z0-9./_-]+@sha256:[a-f0-9]{64}", image):
                raise ValueError("probe image must be digest-pinned")
            command = ["python", "-u", "-c"]
            args = [
                "import http.server,json,os; "
                "print(json.dumps({'probe':'lws-cpu','rank':os.environ['LWS_WORKER_INDEX']}),flush=True); "
                "http.server.HTTPServer(('0.0.0.0',8080),http.server.SimpleHTTPRequestHandler).serve_forever()"
            ]
            resources = {"cpu": "250m", "memory": "256Mi"}
        container: dict[str, Any] = {
            "name": "engine",
            "image": image,
            "imagePullPolicy": "IfNotPresent",
            "command": command,
            "args": args,
            "resources": {"requests": resources.copy(), "limits": resources.copy()},
            "securityContext": {
                "allowPrivilegeEscalation": False,
                "capabilities": {"drop": ["ALL"]},
            },
            "env": [
                {"name": "HF_HOME", "value": "/cache"},
                {"name": "VLLM_NO_USAGE_STATS", "value": "1"},
            ],
            "volumeMounts": [
                {"name": "cache", "mountPath": "/cache"},
                {"name": "dshm", "mountPath": "/dev/shm"},
            ],
        }
        if mode == "inference" and index == 0:
            container["env"].append(
                {
                    "name": "VLLM_API_KEY",
                    "valueFrom": {"secretKeyRef": {"name": trial + "-invoke", "key": "token"}},
                }
            )
        if index == 0 or mode == "cpu-probe":
            container["readinessProbe"] = {"tcpSocket": {"port": 8080}, "periodSeconds": 2}
        templates.append(
            {
                "metadata": {
                    "labels": {
                        LABEL: trial,
                        "gpu-platform.dev/role": "leader" if index == 0 else "worker",
                    }
                },
                "spec": {
                    "schedulerName": "volcano",
                    "automountServiceAccountToken": False,
                    "nodeSelector": {
                        "kubernetes.io/hostname": rank["node_name"],
                        "kubernetes.io/arch": rank["architecture"],
                    },
                    "terminationGracePeriodSeconds": 10,
                    "securityContext": {"seccompProfile": {"type": "RuntimeDefault"}},
                    "containers": [container],
                    "volumes": [
                        {"name": "cache", "emptyDir": {"sizeLimit": "2Gi"}},
                        {"name": "dshm", "emptyDir": {"medium": "Memory", "sizeLimit": "1Gi"}},
                    ],
                },
            }
        )
    return {
        "apiVersion": "leaderworkerset.x-k8s.io/v1",
        "kind": "LeaderWorkerSet",
        "metadata": {
            "namespace": namespace,
            "name": trial,
            "labels": {LABEL: trial},
            "annotations": {"scheduling.volcano.sh/queue-name": queue},
        },
        "spec": {
            "replicas": 1,
            "startupPolicy": "LeaderCreated",
            "leaderWorkerTemplate": {
                "size": 2,
                "restartPolicy": "RecreateGroupOnPodRestart",
                "leaderTemplate": templates[0],
                "workerTemplate": templates[1],
            },
        },
    }


def observe(lws, expected_uid, statefulsets, pods):
    """Conservative structural readiness, never an inference endpoint health assertion."""

    def typed(items, api_version, kind):
        # These inputs come from the fixed typed StatefulSetList/PodList endpoints.
        # Kubernetes omits repeated item type metadata; explicit conflicting values fail closed.
        result = []
        for item in items:
            if item.get("apiVersion", api_version) != api_version or item.get("kind", kind) != kind:
                raise ValueError("object list type mismatch")
            result.append({"apiVersion": api_version, "kind": kind, **item})
        return result

    statefulsets = typed(statefulsets, "apps/v1", "StatefulSet")
    pods = typed(pods, "v1", "Pod")
    if lws["metadata"]["uid"] != expected_uid:
        raise ValueError("LWS UID changed")
    namespace = lws["metadata"]["namespace"]
    objects = {v["metadata"]["uid"]: v for v in [lws, *statefulsets, *pods]}

    def owned(obj):
        seen = set()
        while obj["metadata"]["uid"] != expected_uid:
            uid = obj["metadata"]["uid"]
            if uid in seen or obj["metadata"].get("namespace") != namespace:
                return False
            seen.add(uid)
            owners = [
                o for o in obj["metadata"].get("ownerReferences", []) if o.get("controller") is True
            ]
            if len(owners) != 1 or owners[0]["uid"] not in objects:
                return False
            owner = owners[0]
            parent = objects[owner["uid"]]
            if (
                any(owner[k] != parent[k] for k in ["apiVersion", "kind"])
                or owner["name"] != parent["metadata"]["name"]
            ):
                return False
            obj = parent
        return True

    bound = [p for p in pods if owned(p)]
    live = [p for p in bound if not p["metadata"].get("deletionTimestamp")]
    nodes = {p.get("spec", {}).get("nodeName") for p in live}
    labels = [p["metadata"].get("labels", {}) for p in live]
    prefix = "leaderworkerset.sigs.k8s.io/"
    spec, status = lws.get("spec", {}), lws.get("status", {})
    ready = (
        spec.get("replicas") == 1
        and spec.get("leaderWorkerTemplate", {}).get("size") == 2
        and status.get("observedGeneration") == lws["metadata"].get("generation")
        and status.get("readyReplicas") == 1
        and {v.get(prefix + "worker-index") for v in labels} == {"0", "1"}
        and all(
            v.get(prefix + "group-index") == "0" and v.get(LWS_LABEL) == lws["metadata"]["name"]
            for v in labels
        )
        and len({v.get(prefix + "template-revision-hash") for v in labels}) == 1
        and all(v.get(prefix + "template-revision-hash") for v in labels)
        and len(live) == 2
        and len(nodes) == 2
        and None not in nodes
        and all(
            p.get("status", {}).get("phase") == "Running"
            and any(
                c.get("type") == "Ready" and c.get("status") == "True"
                for c in p["status"].get("conditions", [])
            )
            for p in live
        )
    )
    return {
        "state": "GroupReady" if ready else "Pending",
        "pod_uids": sorted(p["metadata"]["uid"] for p in bound),
        "endpoint_ready": False,
    }
