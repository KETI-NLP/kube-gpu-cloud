"""Closed live original launch-fence fact; never a physical-return witness."""

from datetime import datetime

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import require, sha, shape
from gpu_platform_evidence.release_authority import ZERO, fact
from gpu_platform_evidence.runtime_gpu_allocation import CLOSE_PROFILE
from gpu_platform_evidence.runtime_gpu_deadline_fact import armed_readback
from gpu_platform_evidence.runtime_gpu_deadline_fact import source_policy as _source_policy

PROFILE = "runtime-gpu-launch-fence-fact/v1"


def source_policy(source, binding, opened):
    _source_policy(source, binding, opened, capability="launch_fence")


def record_id(binding, value):
    return digest({"scope": binding, "kind": "GPULaunchFenceFact", "payload": value})


def fence_id(binding, opened, closed, kernel, proof):
    return digest(
        {
            "scope": binding,
            "profile": PROFILE,
            "allocation_id": closed["snapshot"]["allocation"]["allocation_id"],
            "generation": closed["snapshot"]["allocation"]["generation"],
            "boundary": opened["boundary"],
            "deny_program": proof["deny_program"],
            "anchor_sha256": proof["anchor_sha256"],
            "kernel_sha256": digest(kernel),
        }
    )


def validate(value, binding, operations, opened, closed, kernel, previous):
    shape(value, "profile source fact kernel_sha256 readback fence")
    require(value["profile"] == PROFILE)
    source_policy(value["source"], binding, opened)
    require(closed is not None and closed["profile"] == CLOSE_PROFILE and kernel is not None)
    raw = value["fact"]
    fact(raw, value["source"]["registered"])
    require(raw["session_id"] == value["source"]["session_id"])
    require(raw["allocation"] == closed["snapshot"]["allocation"])
    require(raw["sequence"] == (1 if previous is None else previous["fact"]["sequence"] + 1))
    require(raw["previous_hash"] == (ZERO if previous is None else digest(previous["fact"])))
    if previous is not None:
        require(value["source"] == previous["source"])
        require(
            datetime.fromisoformat(raw["observed_at"])
            > datetime.fromisoformat(previous["fact"]["observed_at"])
        )
    deadline = armed_readback(value, binding, operations, kernel)
    require(datetime.fromisoformat(raw["observed_at"]) < deadline)
    proof = value["fence"]
    shape(
        proof,
        "boundary deny_program anchor_invocation anchor_sha256 census_sha256 tasks_examined fds_examined",
    )
    require(proof["boundary"] == opened["boundary"])
    deny = operations["device-deny"]
    require(deny["exit_code"] == 0 and deny["cgroup"] == opened["cgroup"])
    require(deny["plan_sha256"] == kernel["plan_sha256"])
    require(proof["deny_program"] == deny["program"] and proof["deny_program"]["owner"] == 0)
    require(proof["anchor_invocation"] == kernel["service_invocation"])
    require(proof["anchor_sha256"] == digest(kernel))
    sha(proof["census_sha256"])
    require(type(proof["tasks_examined"]) is int and 1 <= proof["tasks_examined"] <= 65536)
    require(type(proof["fds_examined"]) is int and 0 <= proof["fds_examined"] <= 1048576)
    require(
        raw["evidence"]
        == {
            "fence_id": fence_id(binding, opened, closed, kernel, proof),
            "fenced_at": raw["observed_at"],
            "effective_until": deadline.isoformat(),
            "future_launch_fenced": True,
        }
    )
