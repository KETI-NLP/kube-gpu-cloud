"""Existing S1 intent/result for one original claim; replay is not live authority."""

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_settlement_receipt as receipt
from gpu_platform_evidence.node_observation import require, sha, shape

PROFILE = "runtime-gpu-claim-release/v1"


def record_id(binding, kind, value):
    require(kind in {"GPUClaimReleaseIntent", "GPUClaimReleaseResult"})
    return digest({"scope": binding, "kind": kind, "payload": value})


def validate_intent(value, binding, opened, closed, deadline, fence, physical):
    shape(value, "profile target_sha256 creator_sha256 close_sha256 facts_sha256 query receipt")
    require(value["profile"] == PROFILE and value["target_sha256"] == binding["target_sha256"])
    require(opened is not None and closed is not None and deadline and fence and physical)
    require(value["creator_sha256"] == opened["boundary"]["creator_sha256"])
    require(value["close_sha256"] == digest(closed))
    require(value["facts_sha256"] == digest([deadline[-1], fence[-1], physical[-1]]))
    query = receipt.request(value["query"])
    receipt.response(value["receipt"], query)
    ref = query["reference"]
    require(ref["target_sha256"] == binding["target_sha256"])
    require(ref["custody_sha256"] == binding["custody_sha256"])
    require(value["receipt"]["allocation"] == closed["snapshot"]["allocation"])
    require(
        all(
            row[-1]["fact"]["allocation"] == value["receipt"]["allocation"]
            for row in (deadline, fence, physical)
        )
    )


def validate_result(value, intent):
    shape(value, "profile intent_sha256")
    require(value["profile"] == PROFILE and intent is not None)
    sha(value["intent_sha256"])
    require(value["intent_sha256"] == digest(intent))
