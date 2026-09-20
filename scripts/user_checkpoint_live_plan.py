"""Bounded user-program checkpoint acceptance, with no invented storage identities."""

import base64
import hashlib
import json
import zlib
from uuid import NAMESPACE_URL, uuid5

from gpu_platform_contracts.workloads import WorkloadSpec
from plan_volcano_checkpoint import build
from user_training_live_plan import ROOT, bodies, workload


def storage_id(tag):
    return str(uuid5(NAMESPACE_URL, "gpu-platform:user-checkpoint:" + tag))


def program(source_path=None):
    source = ROOT / "packages/training-sdk/src/gpu_platform_sdk"
    payload = {
        "modules": {
            n: (source / (n + ".py")).read_text()
            for n in ("spool", "user_reporting", "user_checkpoint")
        },
        "program": (
            source_path or ROOT / "examples/user-workloads/cpu_checkpoint_probe.py"
        ).read_text(),
    }
    packed = base64.b64encode(zlib.compress(json.dumps(payload).encode(), 9)).decode()
    bootstrap = """import base64,json,sys,types,zlib
p=json.loads(zlib.decompress(base64.b64decode(''.join(sys.argv[1:]))))
pkg=types.ModuleType('gpu_platform_sdk');pkg.__path__=[];sys.modules[pkg.__name__]=pkg
for name,body in p['modules'].items():
 m=types.ModuleType('gpu_platform_sdk.'+name);sys.modules[m.__name__]=m;exec(compile(body,name+'.py','exec'),m.__dict__)
exec(compile(p['program'],'cpu_checkpoint_probe.py','exec'),{'__name__':'__main__'})
"""
    return ["-c", bootstrap, *[packed[i : i + 7000] for i in range(0, len(packed), 7000)]]


def spec(tag, mode):
    if mode not in {"baseline", "save"}:
        raise ValueError("restore must use the API-generated child")
    value = workload(2)
    value["argv"] = program()
    value["environment"] = [
        entry for entry in value["environment"] if entry["name"] != "TRAINING_TARGET"
    ]
    value["environment"].append({"name": "CHECKPOINT_CASE", "value": mode})
    if mode == "save":
        value["storage_refs"] = [
            {
                "storage_id": storage_id(tag),
                "purpose": "checkpoint",
                "mount_path": "/checkpoint",
                "read_only": False,
            }
        ]
        value["checkpoint"] = {"mode": "sdk-v1", "storage_id": storage_id(tag)}
    return WorkloadSpec.model_validate(value).model_dump(mode="json")


def bootstrap(tag):
    items = bodies(tag)
    for item in items:
        if item["kind"] == "ResourceQuota":
            item["spec"]["hard"].update({"persistentvolumeclaims": "2", "requests.storage": "2Gi"})
    return items


def plan(tag):
    body = {
        "contract": "user-checkpoint-cpu-acceptance-v1",
        "tag": tag,
        "bootstrap": bootstrap(tag) + build(tag)["items"][15:],
        "workloads": [spec(tag, "baseline"), spec(tag, "save")],
        "restore": "explicit API child, current admission, remaining lifetime",
        "bounds": {
            "gpu": 0,
            "training_rank_jobs": 6,
            "cpu_storage_probe_jobs": 4,
            "pvc": 2,
            "pvc_bytes_each": 1073741824,
            "database_instances": 1,
            "bootstrap_objects": 21,
            "seconds_per_attempt": 60,
            "host_changes": 0,
            "image_pull_policy": "Never",
        },
    }
    return {
        "body": body,
        "sha256": hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
    }


def results(logs, mode, *, device="cpu", backend="gloo"):
    marker = "USER_CHECKPOINT_RESULT "
    rows = []
    for log in logs:
        found = [
            json.loads(line[len(marker) :]) for line in log.splitlines() if line.startswith(marker)
        ]
        if len(found) != 1:
            raise ValueError("one numerical receipt per rank required")
        rows += found
    if len(rows) != 2 or {r["rank"] for r in rows} != {0, 1}:
        raise ValueError("two distinct ranks required")
    start, stop, weight = (
        (2, 4, 1.875) if mode == "restore" else (0, 2, 1.5) if mode == "save" else (0, 4, 1.875)
    )
    if any(
        r
        != {
            "rank": r["rank"],
            "mode": mode,
            "start": start,
            "stop": stop,
            "weight": weight,
            "device": device,
            "backend": backend,
        }
        for r in rows
    ):
        raise ValueError("unexpected numerical/restore result")
    return sorted(rows, key=lambda r: r["rank"])
