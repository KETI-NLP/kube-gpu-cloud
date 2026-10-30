"""Original operating return fact, explicitly separate from physical release."""

from datetime import datetime

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_operating_close as close
from gpu_platform_evidence.node_observation import require, shape
from gpu_platform_evidence.operational_release import BASIS, CAPABILITY
from gpu_platform_evidence.release_authority import ZERO, fact
from gpu_platform_evidence.runtime_gpu_deadline_fact import source_policy as _source_policy

PROFILE = "runtime-gpu-operational-release-fact/v1"


def record_id(binding, value):
    return digest({"scope": binding, "kind": "GPUOperationalReleaseFact", "payload": value})


def source_policy(source, binding, opened):
    _source_policy(source, binding, opened, capability=CAPABILITY)


def evidence(closed, receipts, observed_at):
    return {
        "basis": BASIS,
        "released_at": closed["snapshot"]["allocation"]["ended_at"],
        "checked_at": observed_at,
        "allocation_close_sha256": digest(closed),
        **{k + "_sha256": digest(v) for k, v in receipts.items()},
        "execution_ended": True,
        "future_launch_fenced": True,
        "device_ownership_released": True,
        "physical_backing_verified": False,
    }


def validate(value, binding, operations, opened, closed, kernel, previous, *, operating_policy):
    shape(value, "profile source fact kernel_sha256 operating_policy_sha256 end receipts")
    require(value["profile"] == PROFILE and operating_policy is not None)
    source_policy(value["source"], binding, opened)
    require(closed is not None and closed["profile"] == close.PROFILE)
    require(
        value["operating_policy_sha256"]
        == closed["operating_policy_sha256"]
        == digest(operating_policy)
    )
    require(value["source"]["registered"] == operating_policy["release_source"])
    require(value["source"]["session_id"] == operating_policy["release_session_id"])
    require(kernel is not None and value["kernel_sha256"] == digest(kernel))
    close.end(value["end"], binding, operations, opened, kernel)
    expected = close.receipts(binding, operating_policy, operations, opened, closed, value["end"])
    require(value["receipts"] == expected)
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
    require(raw["evidence"] == evidence(closed, expected, raw["observed_at"]))
