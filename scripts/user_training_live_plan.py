"""Pure reproducible CPU user-training acceptance plan; never contacts a cluster."""

import base64
import hashlib
import json
import zlib
from ipaddress import ip_address
from pathlib import Path

from gpu_platform_contracts.workloads import WorkloadSpec
from training_volcano_scope import manifests
from validate_lws_live import RANKS

ROOT = Path(__file__).resolve().parents[1]
POOL = "33333333-3333-4333-8333-333333333340"
MARKER = "USER_CPU_TRAINING_RESULT "


def program():
    # The real SDK sources are submitted as user argv, not silently installed in the image.
    source = ROOT / "packages/training-sdk/src/gpu_platform_sdk"
    modules = {n: (source / (n + ".py")).read_text() for n in ("spool", "user_reporting")}
    payload = {
        "modules": modules,
        "program": (ROOT / "examples/user-workloads/cpu_training_probe.py").read_text(),
    }
    packed = base64.b64encode(zlib.compress(json.dumps(payload).encode(), 9)).decode()
    bootstrap = """import base64,json,sys,types,zlib
p=json.loads(zlib.decompress(base64.b64decode(''.join(sys.argv[1:]))))
pkg=types.ModuleType('gpu_platform_sdk');pkg.__path__=[];sys.modules[pkg.__name__]=pkg
for name,body in p['modules'].items():
 m=types.ModuleType('gpu_platform_sdk.'+name);sys.modules[m.__name__]=m;exec(compile(body,name+'.py','exec'),m.__dict__)
exec(compile(p['program'],'cpu_training_probe.py','exec'),{'__name__':'__main__'})
"""
    return ["-c", bootstrap, *[packed[i : i + 7000] for i in range(0, len(packed), 7000)]]


def bodies(tag):
    items = [body for body in manifests(tag) if body["kind"] != "NetworkPolicy"]
    for body in items:
        if body["kind"] == "Namespace":
            body["metadata"]["annotations"]["gpu-platform.dev/workload-scope"] = scope_id(tag)
        if body["kind"] == "ResourceQuota":
            body["spec"]["hard"].update(
                {
                    "requests.cpu": "2",
                    "limits.cpu": "2",
                    "requests.memory": "4Gi",
                    "limits.memory": "4Gi",
                    "requests.nvidia.com/gpu": "0",
                }
            )
        if body["kind"] == "Queue":
            body["spec"]["capability"] = {"cpu": "2", "memory": "4Gi", "nvidia.com/gpu": "0"}
        if body["kind"] == "Role" and body["metadata"]["name"] == "gpu-jobs":
            body["rules"] += [
                {
                    "apiGroups": ["networking.k8s.io"],
                    "resources": ["networkpolicies"],
                    "verbs": ["get", "list", "create", "delete"],
                },
                {
                    "apiGroups": [""],
                    "resources": ["serviceaccounts"],
                    "resourceNames": ["workload"],
                    "verbs": ["get"],
                },
            ]
    return items


def scope_id(tag):
    from uuid import NAMESPACE_URL, uuid5

    return str(uuid5(NAMESPACE_URL, "gpu-platform:user-training-cpu:" + tag))


def workload(target):
    if type(target) is not int or target not in (2, 3):
        raise ValueError("two bounded numerical cases only")
    spec = json.loads((ROOT / "examples/user-workloads/training.json").read_text())
    spec.update(
        argv=program(),
        images=[{"architecture": r["architecture"], "reference": r["probe_image"]} for r in RANKS],
        working_directory="/tmp",
        environment=[
            {"name": "TRAINING_TARGET", "value": str(target)},
            {"name": "OMP_NUM_THREADS", "value": "1"},
            {"name": "OPENBLAS_NUM_THREADS", "value": "1"},
        ],
        storage_refs=[],
        secret_refs=[],
        reporting={"mode": "sdk-v1"},
        checkpoint={"mode": "none"},
        max_allocated_seconds=60,
    )
    spec["resources"].update(
        pool_id=POOL,
        nodes=2,
        processes_per_node=1,
        gpu_per_node=0,
        gpu_class=None,
        cpu_millicores_per_node=1000,
        memory_bytes_per_node=2147483648,
    )
    return WorkloadSpec.model_validate(spec).model_dump(mode="json")


def plan(tag):
    body = {
        "contract": "user-training-cpu-acceptance-v1",
        "bootstrap": bodies(tag),
        "workloads": [workload(2), workload(3)],
        "nodes": RANKS,
        "bounds": {
            "gpu": 0,
            "jobs_total": 4,
            "jobs_concurrent": 2,
            "seconds_per_attempt": 60,
            "pvc": 0,
            "image_pull_policy": "Never",
            "host_changes": 0,
        },
        "dns_policy": "observed-service-and-ready-coredns-endpoints-port53-only",
        "storage_acceptance": "blocked-pending-host-prerequisite-and-CSI-validation",
    }
    return {
        "sha256": hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        "body": body,
    }


def results(logs, target):
    rows = []
    for log in logs:
        frames = [
            json.loads(line[len(MARKER) :]) for line in log.splitlines() if line.startswith(MARKER)
        ]
        if len(frames) != 1:
            raise ValueError("exactly one numerical result per source required")
        rows += frames
    if len(rows) != 2 or {r["rank"] for r in rows} != {0, 1}:
        raise ValueError("both node ranks required")
    expected = target * (1 - 0.5**3)
    for row in rows:
        if (
            row.get("world_size") != 2
            or row.get("target") != target
            or row.get("steps") != 3
            or row.get("device") != "cpu"
            or row.get("backend") != "gloo"
            or row.get("expected") != expected
            or type(row.get("weight")) not in (int, float)
            or not abs(row["weight"] - expected) <= 1e-6
        ):
            raise ValueError("unexpected numerical CPU training result")
    return sorted(rows, key=lambda r: r["rank"])


def dns_addresses(service, slices):
    """Bound DNS service/NAT endpoints from authenticated Kubernetes observations."""
    meta = service["metadata"]
    if (
        meta["namespace"] != "kube-system"
        or not slices
        or {
            (p.get("protocol", "TCP"), p["port"])
            for p in service["spec"]["ports"]
            if p["port"] == 53
        }
        != {("TCP", 53), ("UDP", 53)}
    ):
        raise ValueError("DNS service contract mismatch")
    addresses = {str(ip_address(service["spec"]["clusterIP"]))}
    ready: set[str] = set()
    for item in slices:
        m = item["metadata"]
        if (
            m.get("namespace") != meta["namespace"]
            or m.get("labels", {}).get("kubernetes.io/service-name") != meta["name"]
            or not any(
                o.get("kind") == "Service" and o.get("uid") == meta["uid"]
                for o in m.get("ownerReferences", [])
            )
            or item.get("addressType") not in ("IPv4", "IPv6")
        ):
            raise ValueError("DNS endpoint owner mismatch")
        if {
            (p.get("protocol", "TCP"), p.get("port"))
            for p in item.get("ports", [])
            if p.get("port") == 53
        } != {("TCP", 53), ("UDP", 53)}:
            raise ValueError("DNS endpoint port mismatch")
        for endpoint in item.get("endpoints", []):
            if endpoint.get("conditions", {}).get("ready") is True:
                ready.update(str(ip_address(v)) for v in endpoint["addresses"])
    if not ready or len(addresses | ready) > 4:
        raise ValueError("one to four observed DNS addresses required")
    return sorted(addresses | ready)
