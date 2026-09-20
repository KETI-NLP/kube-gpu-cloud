"""Two one-GPU user ranks, no image download, bounded checkpoint lineage."""

import hashlib
import json

from gpu_platform_contracts.workloads import WorkloadSpec
from user_checkpoint_live_plan import ROOT, bootstrap, program
from user_checkpoint_live_plan import plan as cpu_plan
from user_checkpoint_live_plan import spec as cpu_spec


def gpu_bootstrap(tag):
    items = bootstrap(tag)
    for body in items:
        if body["kind"] == "ResourceQuota":
            body["spec"]["hard"].update(
                {
                    "requests.cpu": "4",
                    "limits.cpu": "4",
                    "requests.memory": "8Gi",
                    "limits.memory": "8Gi",
                    "requests.nvidia.com/gpu": "2",
                }
            )
        if body["kind"] == "Queue":
            body["spec"]["capability"] = {"cpu": "4", "memory": "8Gi", "nvidia.com/gpu": "2"}
    return items


def spec(tag, mode):
    value = cpu_spec(tag, mode)
    value["argv"] = program(ROOT / "examples/user-workloads/gpu_checkpoint_probe.py")
    value["resources"].update(
        gpu_per_node=1,
        gpu_class="nvidia-full",
        cpu_millicores_per_node=2000,
        memory_bytes_per_node=4294967296,
    )
    value["environment"] += [
        {"name": key, "value": val}
        for key, val in {
            "NCCL_IB_DISABLE": "1",
            "NCCL_P2P_DISABLE": "1",
            "NCCL_DEBUG": "WARN",
        }.items()
    ]
    return WorkloadSpec.model_validate(value).model_dump(mode="json")


def plan(tag):
    body = cpu_plan(tag)["body"]
    body["contract"] = "user-checkpoint-gpu-acceptance-v1"
    body["bootstrap"] = gpu_bootstrap(tag) + body["bootstrap"][14:]
    body["workloads"] = [spec(tag, "baseline"), spec(tag, "save")]
    body["bounds"]["gpu"] = 2
    body["gpu_checks"] = (
        "current worker UID/allocatable/request sum and nvidia-smi no compute processes"
    )
    body["accounting"] = "GPU-ms + CPU-millicore-ms/1000 microcredits; memory zero test price"
    return {
        "body": body,
        "sha256": hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
    }
