"""Closed original ALL-driver/end witness bytes; replay is NOT live authority.

Only the concrete retained-original producer may observe these proofs. A
signature, fixture, Pod disappearance or raw ACK cannot authorize settlement.
"""

from datetime import datetime

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_driver as driver
from gpu_platform_evidence.node_observation import require, sha, shape
from gpu_platform_evidence.release_authority import ZERO, fact
from gpu_platform_evidence.runtime_gpu_allocation import (
    CLOSE_PROFILE,
    RETIRED_PROFILE,
    retired_proof,
)
from gpu_platform_evidence.runtime_gpu_deadline_fact import source_policy as _source_policy

LEGACY_PROFILE = "runtime-gpu-physical-release-fact/v1"
PROFILE = "runtime-gpu-physical-release-fact/v2"


def source_policy(source, binding, opened):
    _source_policy(source, binding, opened, capability="physical_release")


def record_id(binding, value):
    return digest({"scope": binding, "kind": "GPUPhysicalReleaseFact", "payload": value})


def validate(value, binding, operations, opened, closed, kernel, previous):
    shape(value, "profile source fact kernel_sha256 end driver infrastructure")
    require(value["profile"] in {PROFILE, LEGACY_PROFILE})
    source_policy(value["source"], binding, opened)
    require(closed is not None and closed["profile"] in {CLOSE_PROFILE, RETIRED_PROFILE})
    require(kernel is not None and kernel["target_sha256"] == binding["target_sha256"])
    require(value["kernel_sha256"] == digest(kernel))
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
    proof = value["end"]
    fields = "boundary deny_program anchor_invocation anchor_sha256 census_sha256 tasks_examined fds_examined"
    shape(
        proof,
        fields
        + (
            " original_anchor anchor_exit member_end"
            if closed["profile"] == RETIRED_PROFILE
            else ""
        ),
    )
    require(proof["boundary"] == opened["boundary"])
    require(proof["anchor_invocation"] == kernel["service_invocation"])
    require(proof["anchor_sha256"] == digest(kernel))
    sha(proof["census_sha256"])
    require(type(proof["tasks_examined"]) is int and 1 <= proof["tasks_examined"] <= 65536)
    require(type(proof["fds_examined"]) is int and 0 <= proof["fds_examined"] <= 1048576)
    if closed["profile"] == RETIRED_PROFILE:
        require(proof["original_anchor"] == kernel)
        retired_proof(proof, binding, operations, opened)
    else:
        deny = operations["device-deny"]
        require(deny["exit_code"] == 0 and deny["cgroup"] == opened["cgroup"])
        require(deny["plan_sha256"] == kernel["plan_sha256"])
        require(proof["deny_program"] == deny["program"] and deny["program"]["owner"] == 0)
        require("deadline-stop-anchor" not in operations)
    inventory = value["driver"]
    driver.quiescent(
        inventory, value["infrastructure"], creator_sha256=inventory["observer_sha256"]
    )
    require(
        inventory["declaration"]["scope"]
        == {k: binding[k] for k in ("cluster_uid", "node_uid", "boot_id")}
    )
    require(set(raw["allocation"]["device_uuids"]) <= {d["uuid"] for d in inventory["devices"]})
    if value["profile"] == PROFILE:
        # Legacy signed history remains replayable, not new native authority.
        witness = closed.get("driver_witness")
        driver.preclose_witness(witness, binding, opened)
        driver.same_preclose_driver(witness, inventory, value["infrastructure"])
    require(
        raw["evidence"]
        == {
            "released_at": raw["allocation"]["ended_at"],
            "checked_at": raw["observed_at"],
            "allocation_absent": True,
            "process_absent": True,
            "all_allocations_enumerated": True,
            "witness_accepted": True,
        }
    )
