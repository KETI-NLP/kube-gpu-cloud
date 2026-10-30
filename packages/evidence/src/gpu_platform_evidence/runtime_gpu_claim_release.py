"""Existing S1 intent/result for one original claim; replay is not live authority."""

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_settlement_receipt as receipt
from gpu_platform_evidence.node_observation import require, sha, shape

PROFILE = "runtime-gpu-claim-release/v1"
OPERATING_PROFILE = "runtime-gpu-claim-release/operating-v1"


def record_id(binding, kind, value):
    require(kind in {"GPUClaimReleaseIntent", "GPUClaimReleaseResult"})
    return digest({"scope": binding, "kind": kind, "payload": value})


def validate_intent(value, binding, opened, closed, deadline, fence, physical, operating=None):
    shape(value, "profile target_sha256 creator_sha256 close_sha256 facts_sha256 query receipt")
    require(
        value["profile"] in {PROFILE, OPERATING_PROFILE}
        and value["target_sha256"] == binding["target_sha256"]
    )
    require(opened is not None and closed is not None)
    facts: tuple[list, ...]
    if value["profile"] == OPERATING_PROFILE:
        from gpu_platform_evidence.runtime_gpu_operating_close import PROFILE as CLOSE

        require(
            operating and not deadline and not fence and not physical and closed["profile"] == CLOSE
        )
        facts = (operating,)
        expected_profile = receipt.OPERATING_PROFILE
    else:
        require(deadline and fence and physical and not operating)
        facts = (deadline, fence, physical)
        expected_profile = receipt.PROFILE
    require(value["creator_sha256"] == opened["boundary"]["creator_sha256"])
    require(value["close_sha256"] == digest(closed))
    require(value["facts_sha256"] == digest([rows[-1] for rows in facts]))
    query = receipt.request(value["query"])
    require(query["profile"] == expected_profile)
    receipt.response(value["receipt"], query)
    ref = query["reference"]
    require(ref["target_sha256"] == binding["target_sha256"])
    require(ref["custody_sha256"] == binding["custody_sha256"])
    require(value["receipt"]["allocation"] == closed["snapshot"]["allocation"])
    require(all(row[-1]["fact"]["allocation"] == value["receipt"]["allocation"] for row in facts))


def validate_result(value, intent):
    shape(value, "profile intent_sha256")
    require(
        intent is not None
        and value["profile"] == intent["profile"]
        and value["profile"] in {PROFILE, OPERATING_PROFILE}
    )
    sha(value["intent_sha256"])
    require(value["intent_sha256"] == digest(intent))
