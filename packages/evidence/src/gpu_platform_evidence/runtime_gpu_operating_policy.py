"""Prospective operating basis in the ORIGINAL dispatch journal, not release proof.

Replay establishes ordering and immutable source/intent bindings only. It does
not authenticate a live kernel, current permission, return or settlement.
Legacy journals have no implicit operating basis and cannot acquire one late.
"""

from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_authority import registration as allocation_registration
from gpu_platform_evidence.node_observation import require, sha, shape, uuid
from gpu_platform_evidence.operational_release import BASIS, CAPABILITY
from gpu_platform_evidence.release_authority import registration as release_registration
from gpu_platform_evidence.runtime_gpu_allocation import validate_attempt

PROFILE = "runtime-gpu-operating-policy/v1"
KIND = "GPUOperatingPolicy"
STATE = "gpu_operating_policy"


def record_id(binding, value):
    return digest({"scope": binding, "kind": KIND, "policy": value})


def validate(value, binding, journal_key, operations):
    shape(
        value,
        "profile basis target_sha256 intent_sha256 creator_sha256 device_uuids "
        "allocation_source release_source release_session_id release_source_policy_sha256",
    )
    require(value["profile"] == PROFILE and value["basis"] == BASIS)
    # Also excludes uncertain device/native effects and stopped deadline units.
    validate_attempt(
        {k: value[k] for k in ("target_sha256", "intent_sha256", "creator_sha256", "device_uuids")},
        binding,
        operations,
    )
    allocation_registration(value["allocation_source"])
    release_registration(value["release_source"])
    uuid(value["release_session_id"])
    sha(value["release_source_policy_sha256"])
    require(value["release_source_policy_sha256"] != "0" * 64)
    a, r = (value[k]["registration"] for k in ("allocation_source", "release_source"))
    require(r["capabilities"] == [CAPABILITY])
    scope = {k: binding[k] for k in ("cluster_uid", "node_uid", "boot_id")}
    require(a["scope"] == r["scope"] == scope)
    require(all(a[k] != r[k] for k in ("source_id", "principal", "public_key")))
    require(journal_key not in {a["public_key"], r["public_key"]})
    require(a["authority_binding"] == r["authority_binding"])
    require(a["devices"] == r["devices"])
    require(set(value["device_uuids"]) <= set(a["devices"]))


def matches_attempt(policy, attempt):
    require(
        all(
            policy[k] == attempt[k]
            for k in ("target_sha256", "intent_sha256", "creator_sha256", "device_uuids")
        )
    )
