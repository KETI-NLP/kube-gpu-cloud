"""Original allocator Open under existing journal; not return/settlement authority."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_authority import registration, snapshot
from gpu_platform_evidence.node_observation import require, sha, shape
from gpu_platform_evidence.runtime_allocation import intent_sha256, snapshot_intent

PROFILE = "runtime-gpu-allocation-open/v1"


def attempt_id(binding, value):
    return digest({"scope": binding, "kind": "GPUAllocationAttempt", "attempt": digest(value)})


def validate_attempt(value, binding, operations):
    shape(value, "target_sha256 intent_sha256 creator_sha256 device_uuids")
    require(value["target_sha256"] == binding["target_sha256"])
    sha(value["intent_sha256"])
    sha(value["creator_sha256"])
    devices = value["device_uuids"]
    require(type(devices) is list and 0 < len(devices) <= 16)
    require(all(type(v) is str and v.startswith("GPU-") for v in devices))
    require(devices == sorted(set(devices)))
    require(
        not operations.keys()
        & (
            {"device-allow", "device-deny"}
            | {
                "create",
                "start",
                "terminate",
                "kill",
                "delete",
                "deadline-stop-anchor",
                "deadline-stop-timer",
                "deadline-stop-helper",
            }
        )
    )


def record_id(binding, value):
    return digest({"scope": binding, "kind": "GPUAllocationOpen", "open": digest(value)})


def validate(value, binding, operations):
    from gpu_platform_evidence.runtime_dispatch import device_group, device_program

    shape(
        value,
        "profile target_sha256 plan_sha256 intent_sha256 boundary cgroup program registered snapshot",
    )
    require(value["profile"] == PROFILE and value["target_sha256"] == binding["target_sha256"])
    sha(value["plan_sha256"])
    sha(value["intent_sha256"])
    device_group(value["cgroup"])
    device_program(value["program"])
    boundary = value["boundary"]
    shape(boundary, "policy_sha256 root parent program creator_sha256 namespace_inode")
    sha(boundary["policy_sha256"])
    sha(boundary["creator_sha256"])
    for name in ("root", "parent"):
        device_group(boundary[name])
    device_program(boundary["program"])
    require(boundary["root"]["inode"] == 1 and boundary["parent"]["inode"] > 1)
    require(type(boundary["namespace_inode"]) is int and boundary["namespace_inode"] > 0)
    require(
        all(g["owner"] == 0 for g in (boundary["root"], boundary["parent"], value["cgroup"]))
        and boundary["program"]["owner"] == value["program"]["owner"] == 0
    )
    registration(value["registered"])
    snapshot(value["snapshot"], value["registered"])
    raw = value["snapshot"]
    require(raw["sequence"] == 1 and raw["previous_hash"] == "0" * 64)
    require(raw["allocation"]["ended_at"] is None)
    require(raw["observed_at"] == raw["allocation"]["started_at"])
    require(intent_sha256(snapshot_intent(raw["allocation"])) == value["intent_sha256"])
    require(
        value["registered"]["registration"]["scope"]
        == {n: binding[n] for n in ("cluster_uid", "node_uid", "boot_id")}
    )
    owner = operations.get("device-allow", {})
    require(owner.get("exit_code") == 0 and owner["cgroup"] == value["cgroup"])
    require(owner["program"] == value["program"] and owner["plan_sha256"] == value["plan_sha256"])
    require(
        not operations.keys()
        & {
            "create",
            "start",
            "terminate",
            "kill",
            "delete",
            "device-deny",
            "deadline-stop-anchor",
            "deadline-stop-timer",
            "deadline-stop-helper",
        }
    )
