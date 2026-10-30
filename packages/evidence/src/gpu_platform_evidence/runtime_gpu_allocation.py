"""Original allocator Open under existing journal; not return/settlement authority."""

from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_authority import registration, snapshot
from gpu_platform_evidence.node_observation import require, sha, shape
from gpu_platform_evidence.runtime_allocation import intent_sha256, snapshot_intent

PROFILE = "runtime-gpu-allocation-open/v1"
CLOSE_PROFILE = "runtime-gpu-allocation-close/v1"
RETIRED_PROFILE = "runtime-gpu-allocation-retired/v1"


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


def close_record_id(binding, value):
    return digest({"scope": binding, "kind": "GPUAllocationClose", "close": digest(value)})


def close_prerequisites(operations, *, retired=False):
    """Recorded outcomes are prerequisites, not kernel/end or return authority."""
    require(all(entry["exit_code"] is not None for entry in operations.values()))
    require(type(retired) is bool)
    if not retired:
        require(operations.get("device-deny", {}).get("exit_code") == 0)
        require("deadline-stop-anchor" not in operations)
    if operations.keys() & {"create", "start", "terminate", "kill", "delete"}:
        require(all(operations.get(op, {}).get("exit_code") == 0 for op in ("kill", "delete")))


def validate_close(value, binding, operations, opened, previous):

    from gpu_platform_evidence.runtime_dispatch import device_program

    fields = "profile target_sha256 open_sha256 proof registered snapshot"
    witnessed = type(value) is dict and "driver_witness" in value
    shape(value, fields + (" driver_witness" if witnessed else ""))
    require(value["profile"] in {CLOSE_PROFILE, RETIRED_PROFILE})
    retired = value["profile"] == RETIRED_PROFILE
    require(value["target_sha256"] == binding["target_sha256"])
    require(value["open_sha256"] == digest(opened))
    if witnessed:
        from gpu_platform_evidence.runtime_gpu_driver import preclose_witness

        preclose_witness(value["driver_witness"], binding, opened)
    close_prerequisites(operations, retired=retired)
    proof = value["proof"]
    shape(
        proof,
        "boundary deny_program anchor_invocation anchor_sha256 census_sha256 tasks_examined fds_examined"
        + (" original_anchor anchor_exit member_end" if retired else ""),
    )
    require(proof["boundary"] == opened["boundary"])
    if retired:
        retired_proof(proof, binding, operations, opened)
    else:
        device_program(proof["deny_program"])
        require(proof["deny_program"] == operations["device-deny"]["program"])
    require(proof["anchor_invocation"] == operations["deadline-anchor"]["invocations"]["anchor"])
    sha(proof["anchor_sha256"])
    sha(proof["census_sha256"])
    require(type(proof["tasks_examined"]) is int and 1 <= proof["tasks_examined"] <= 65536)
    require(type(proof["fds_examined"]) is int and 0 <= proof["fds_examined"] <= 1048576)
    close_snapshot(value, opened, previous)


def close_snapshot(value, opened, previous):
    """Unchanged original allocation stream; no end/return inference here."""
    from datetime import datetime

    require(value["registered"] == opened["registered"])
    snapshot(value["snapshot"], value["registered"])
    raw = value["snapshot"]
    require(raw["session_id"] == previous["session_id"])
    require(raw["sequence"] == previous["sequence"] + 1)
    require(raw["previous_hash"] == digest(previous))
    require(raw["allocation"]["ended_at"] == raw["observed_at"])
    require(
        datetime.fromisoformat(raw["observed_at"])
        >= datetime.fromisoformat(previous["observed_at"])
    )
    require(previous["allocation"] == opened["snapshot"]["allocation"])
    require(
        {k: v for k, v in raw["allocation"].items() if k != "ended_at"}
        == {k: v for k, v in previous["allocation"].items() if k != "ended_at"}
    )


def retired_proof(proof, binding, operations, opened):
    from gpu_platform_evidence import runtime_gpu_deadline_kernel as kernel
    from gpu_platform_evidence.allocation_authority import number
    from gpu_platform_evidence.runtime_dispatch import device_program

    original = proof["original_anchor"]
    (kernel.snapshot if original.get("profile") == kernel.PROFILE else kernel.anchor_snapshot)(
        original
    )
    require(original["target_sha256"] == binding["target_sha256"])
    require(original["anchor"]["boot_id"] == binding["boot_id"])
    require(original["plan_sha256"] == operations["deadline-anchor"]["plan_sha256"])
    require(original["service_invocation"] == proof["anchor_invocation"])
    require(digest(original) == proof["anchor_sha256"])
    end = proof["member_end"]
    shape(end, "state identity")
    require(end["state"] in {"Retired", "Empty"} and end["identity"] == original["cgroup"])
    require({k: v for k, v in end["identity"].items() if k != "group"} == opened["cgroup"])
    exited = proof["anchor_exit"]
    shape(exited, "profile original_sha256 device inode mode exited")
    require(exited["profile"] == "original-pidfd-exit/v1" and exited["exited"] is True)
    require(
        exited["original_sha256"]
        == digest({"profile": "runtime-cri-shim-incarnation/v1", **original["anchor"]})
    )
    for k in ("device", "inode", "mode"):
        number(exited[k], 1 if k == "inode" else 0, 2**64 - 1)
    if end["state"] == "Retired":
        require(proof["deny_program"] is None)
    else:
        require(operations.get("device-deny", {}).get("exit_code") == 0)
        device_program(proof["deny_program"])
        require(proof["deny_program"] == operations["device-deny"]["program"])
