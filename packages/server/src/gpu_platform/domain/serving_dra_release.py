"""DRA driver-signed GPU return settlement contract and pure candidate assessment."""

from datetime import datetime, timedelta

from gpu_platform_evidence import digest

from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import (
    require,
    requires_nvidia_metering,
    sha,
    shape,
    timestamp,
    uuid,
)
from gpu_platform.domain.serving_observation_bridge import RAW_KEYS, _sha

KIND = "serving-dra-release"
BASIS = "dra-driver-signed-unprepare-v1"


def release(body, challenge, source, now):
    """Validate a release-publisher attestation backed by signed DRA Unprepare proofs."""
    shape(
        body,
        "schema_version kind basis challenge_hash source_id source_revision "
        "observed_at controller ranks",
    )
    require(type(body["schema_version"]) is int and body["schema_version"] == 1)
    require(body["kind"] == KIND and body["basis"] == BASIS)
    require(body["challenge_hash"] == challenge["body_hash"], "ServingChallengeMismatch")
    require(
        body["source_id"] == str(source["id"])
        and type(body["source_revision"]) is int
        and body["source_revision"] == source["revision"]
    )
    observed = timestamp(body["observed_at"])
    require(
        now < challenge["expires_at"]
        and challenge["created_at"] <= observed <= now + timedelta(seconds=1),
        "ServingEvidenceExpired",
    )
    expected = challenge["body"]
    controller = body["controller"]
    shape(controller, "cluster_uid namespace_uid lws_uid api_absent checked_at snapshot_sha256")
    require(
        all(controller[k] == expected[k] for k in ("cluster_uid", "namespace_uid", "lws_uid")),
        "ServingEvidenceScopeMismatch",
    )
    require(controller["api_absent"] is True)
    earliest = max(challenge["created_at"], timestamp(expected["report_observed_at"]))
    require(earliest <= timestamp(controller["checked_at"]) <= observed)
    sha(controller["snapshot_sha256"])
    ranks = body["ranks"]
    require(type(ranks) is list and len(ranks) == 2)
    seen = set()
    for row in ranks:
        shape(
            row,
            "rank node_uid pod_uid container_id claim_uid device_uuid released_at checked_at "
            "journal_epoch journal_sequence opening_sha256 terminal_sha256 "
            "dra_unprepared_verified claim_deallocated",
        )
        rank = row["rank"]
        require(type(rank) is int and rank in {0, 1} and rank not in seen)
        seen.add(rank)
        old = next(r for r in expected["allocations"] if r["rank"] == rank)
        require(
            all(row[k] == old[k] for k in ("node_uid", "pod_uid", "container_id")),
            "ServingEvidenceScopeMismatch",
        )
        uuid(row["claim_uid"])
        require(isinstance(row["device_uuid"], str) and 4 <= len(row["device_uuid"]) <= 128)
        require(row["released_at"] == old["ended_at"], "ServingReleaseTimeChanged")
        require(timestamp(row["released_at"]) <= timestamp(row["checked_at"]))
        require(earliest <= timestamp(row["checked_at"]) <= observed)
        require(
            row["dra_unprepared_verified"] is True and row["claim_deallocated"] is True,
            "ServingReleaseUnverified",
        )
        uuid(row["journal_epoch"])
        require(row["journal_epoch"] == row["claim_uid"])
        require(type(row["journal_sequence"]) is int and row["journal_sequence"] == 2)
        sha(row["opening_sha256"])
        sha(row["terminal_sha256"])
    return observed


def _ineligible(group, settlement, reasons, provenance=()):
    return {
        "contract": "user-serving-release-bridge-v1",
        "basis": BASIS,
        "group_id": str(group["id"]),
        "settlement_id": str(settlement["id"]),
        "state": "Ineligible",
        "reason_codes": list(dict.fromkeys(reasons)),
        "provenance": list(provenance),
        "release_projection": None,
        "accounting_eligible": False,
        "release_verified": False,
        "settlement_authorized": False,
    }


def dra_release_candidate_assessment(
    group,
    settlement,
    publisher,
    body,
    usage_assessment,
    allocations,
    dra_returns,
    *,
    now,
):
    """Cross-check signed DRA Prepare+Unprepare returns against pinned usage and settlement."""
    try:
        release(
            body,
            settlement,
            {"id": publisher["source_id"], "revision": publisher["revision"]},
            now,
        )
    except (Problem, KeyError, TypeError, ValueError):
        return _ineligible(group, settlement, ["DRAReleaseBodyInvalid"])

    reasons = []
    provenance = []
    runtime = (group.get("binding") or {}).get("user_runtime") or {}
    if not requires_nvidia_metering(runtime) or not (
        (runtime.get("scope_resource_budget") or {}).get("claim_template")
    ):
        reasons.append("DRAScopeRequired")
    if group.get("state") != "ApiAbsent":
        reasons.append("GroupNotApiAbsent")
    if not isinstance(now, datetime) or now.utcoffset() != timedelta(0):
        reasons.append("ReleaseWindowInvalid")

    if (
        type(usage_assessment) is not dict
        or usage_assessment.get("state") != "EligibleForMeteringValidation"
        or usage_assessment.get("accounting_eligible") is not False
        or usage_assessment.get("release_verified") is not False
        or usage_assessment.get("usage_projection", {}).get("body_hash")
        != settlement["body"]["report_hash"]
    ):
        reasons.append("CurrentUsageCandidateIneligible")
        if type(usage_assessment) is dict:
            reasons.extend(
                "CurrentUsage:" + str(code) for code in usage_assessment.get("reason_codes", [])
            )
    else:
        provenance.extend(usage_assessment["provenance"])

    if (
        type(publisher) is not dict
        or publisher.get("source_id") != body.get("source_id")
        or publisher.get("revision") != body.get("source_revision")
        or publisher.get("kind") != "release"
        or publisher.get("current") is not True
    ):
        reasons.append("ReleasePublisherMismatch")

    runtime_sources = (
        usage_assessment.get("current_runtime_sources", [])
        if type(usage_assessment) is dict
        else []
    )
    if len(runtime_sources) != 2 or {row.get("rank") for row in runtime_sources} != {0, 1}:
        reasons.append("CurrentRuntimeSourceCoverageIncomplete")

    allocation_by_rank = {}
    for row in allocations if type(allocations) is list else ():
        rank = row.get("rank") if type(row) is dict else None
        if rank in allocation_by_rank:
            reasons.append(f"AllocationDuplicate:{rank}")
        elif rank in {0, 1}:
            allocation_by_rank[rank] = row
        else:
            reasons.append("AllocationRankInvalid")
    if set(allocation_by_rank) != {0, 1}:
        reasons.append("AllocationCoverageIncomplete")

    return_by_rank = {}
    for row in dra_returns if type(dra_returns) is list else ():
        rank = row.get("rank") if type(row) is dict else None
        if rank in return_by_rank:
            reasons.append(f"DRAReturnDuplicate:{rank}")
        elif rank in {0, 1}:
            return_by_rank[rank] = row
        else:
            reasons.append("DRAReturnRankInvalid")
    if set(return_by_rank) != {0, 1}:
        reasons.append("DRAReturnCoverageIncomplete")

    body_ranks = {row["rank"]: row for row in body["ranks"]}
    identities = [
        (publisher.get("source_id"), publisher.get("principal"), publisher.get("public_key"))
    ]
    for source in runtime_sources:
        identities.append(
            (source.get("source_id"), source.get("principal"), source.get("public_key"))
        )

    dra_keys = []
    claim_uids = []
    device_uuids = []
    for rank in (0, 1):
        allocation = allocation_by_rank.get(rank)
        returned = return_by_rank.get(rank)
        body_row = body_ranks.get(rank)
        if allocation is None or returned is None or body_row is None:
            continue
        source = returned.get("source")
        raw = returned.get("raw")
        if type(source) is not dict or type(raw) is not dict or set(raw) != RAW_KEYS:
            reasons.append(f"DRAReturnSourceInvalid:{rank}")
            continue
        identities.append(
            (source.get("source_id"), source.get("principal"), source.get("public_key"))
        )
        dra_key = returned.get("dra_public_key")
        if not _sha(dra_key):
            reasons.append(f"DRADriverKeyInvalid:{rank}")
        else:
            dra_keys.append(dra_key)
        claim_uids.append(returned.get("claim_uid"))
        device_uuids.append(returned.get("device_uuid"))
        expected_container = "containerd://" + str(returned.get("container_id", ""))
        if (
            returned.get("node_uid") != allocation.get("node_uid")
            or returned.get("pod_uid") != allocation.get("pod_uid")
            or returned.get("container_id") != allocation.get("container_id")
            or returned.get("ended_at") != allocation.get("ended_at")
            or returned.get("ended_at") is None
            or returned.get("node_uid") != body_row["node_uid"]
            or returned.get("pod_uid") != body_row["pod_uid"]
            or expected_container != body_row["container_id"]
            or returned.get("claim_uid") != body_row["claim_uid"]
            or returned.get("device_uuid") != body_row["device_uuid"]
            or returned.get("ended_at") != body_row["released_at"]
            or returned.get("session_id") != body_row["journal_epoch"]
            or returned.get("sequence") != 2
            or returned.get("opening_hash") != body_row["opening_sha256"]
            or returned.get("terminal_hash") != body_row["terminal_sha256"]
            or raw.get("raw_hash") != returned.get("terminal_hash")
            or raw.get("session_id") != returned.get("session_id")
            or raw.get("sequence") != 2
            or allocation.get("raw", {}).get("raw_hash") != returned.get("terminal_hash")
        ):
            reasons.append(f"DRAReturnMismatch:{rank}")
        provenance.append(
            {
                "kind": "dra_signed_unprepare",
                "rank": rank,
                "allocation_id": allocation.get("allocation_id"),
                "generation": allocation.get("generation"),
                "claim_uid": returned.get("claim_uid"),
                "device_uuid": returned.get("device_uuid"),
                "opening_hash": returned.get("opening_hash"),
                "terminal_hash": returned.get("terminal_hash"),
                "dra_public_key": dra_key,
                "source_id": source.get("source_id"),
                **raw,
            }
        )

    if len(set(claim_uids)) != 2 or len(set(device_uuids)) != 2:
        reasons.append("DRAReturnIdentityNotDistinct")
    if len(set(dra_keys)) != 2:
        reasons.append("DRADriverKeyNotDistinct")
    if any(
        len({identity[index] for identity in identities}) != len(identities) for index in range(3)
    ):
        reasons.append("IndependentSourceIdentityMissing")
    if any(key in {identity[2] for identity in identities} for key in dra_keys):
        reasons.append("IndependentDRADriverKeyRequired")

    if reasons:
        return _ineligible(group, settlement, reasons, provenance)

    projection = {"body": body, "body_hash": digest(body)}
    return {
        "contract": "user-serving-release-bridge-v1",
        "basis": BASIS,
        "group_id": str(group["id"]),
        "settlement_id": str(settlement["id"]),
        "state": "EligibleForSettlementReview",
        "reason_codes": [],
        "provenance": provenance,
        "release_projection": projection,
        "provenance_digest": digest(provenance),
        "review_handoff": {
            "service": "ServingMeteringService",
            "action": "attest_then_decide",
            "challenge_hash": settlement["body_hash"],
            "source_id": publisher["source_id"],
            "source_revision": publisher["revision"],
            "signature_required": True,
            "current_authority_recheck_required": True,
            "independent_reviewer_required": True,
            "atomic_existing_settlement_required": True,
        },
        "accounting_eligible": False,
        "release_verified": False,
        "settlement_authorized": False,
    }
