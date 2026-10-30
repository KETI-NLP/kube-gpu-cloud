"""Pure exact release-candidate composition; never settles or releases resources."""

from datetime import UTC, datetime, timedelta

from gpu_platform_evidence import digest

from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import timestamp
from gpu_platform.domain.serving_observation_bridge import (
    RAW_KEYS,
    _raw_reasons,
    _sha,
    _source_reasons,
)

CAPABILITIES = ("launch_fence", "independent_deadline", "physical_release")


def _not_after(left, right):
    try:
        return timestamp(left) <= timestamp(right)
    except (TypeError, ValueError, Problem):
        return False


def _ineligible(group, settlement, reasons, provenance=()):
    return {
        "contract": "user-serving-release-bridge-v1",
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


def release_candidate_assessment(
    group,
    settlement,
    publisher,
    body,
    usage_assessment,
    allocations,
    facts,
    *,
    now,
    accepted_profiles,
):
    return _assessment(
        group,
        settlement,
        publisher,
        body,
        usage_assessment,
        allocations,
        facts,
        now=now,
        accepted_profiles=accepted_profiles,
        capabilities=CAPABILITIES,
        histories=None,
    )


def operating_candidate_assessment(
    group, settlement, publisher, body, usage_assessment, allocations, facts, histories, *, now
):
    from gpu_platform.domain.serving_operating_release import release

    try:
        release(
            body, settlement, {"id": publisher["source_id"], "revision": publisher["revision"]}, now
        )
    except (Problem, KeyError, TypeError, ValueError):
        return _ineligible(group, settlement, ["OperatingReleaseBodyInvalid"])
    return _assessment(
        group,
        settlement,
        publisher,
        body,
        usage_assessment,
        allocations,
        facts,
        now=now,
        accepted_profiles={"operational_release": frozenset({"operational-release-v1"})},
        capabilities=("operational_release",),
        histories=histories,
    )


def _operating_reasons(history, row, release_rank, allocation):
    from gpu_platform_evidence.operational_release import evidence

    from gpu_platform.domain.serving_operating_release import HASHES

    try:
        evidence(row["evidence"], allocation, row["observed_at"])
        expected = {
            **row["evidence"],
            **{k: history[k] for k in HASHES if k not in row["evidence"]},
        }
        if (
            history["allocation"] != allocation
            or history["fact"]["allocation"] != allocation
            or history["fact"]["evidence"] != row["evidence"]
            or digest(history["fact"]) != row["raw"]["raw_hash"]
            or any(release_rank[k] != expected[k] for k in HASHES)
            or any(
                release_rank[k] != row["evidence"][k]
                for k in (
                    "released_at",
                    "checked_at",
                    "execution_ended",
                    "future_launch_fenced",
                    "device_ownership_released",
                )
            )
            or release_rank["journal_epoch"] != row["raw"]["session_id"]
            or release_rank["journal_sequence"] != row["raw"]["sequence"]
            or release_rank["journal_sha256"] != row["raw"]["raw_hash"]
        ):
            return ["OperatingOriginalHistoryMismatch"]
    except (KeyError, ValueError, TypeError):
        return ["OperatingOriginalHistoryMismatch"]
    return []


def _assessment(
    group,
    settlement,
    publisher,
    body,
    usage_assessment,
    allocations,
    facts,
    *,
    now,
    accepted_profiles,
    capabilities,
    histories,
):
    reasons = []
    provenance = []
    if (
        type(accepted_profiles) is not dict
        or set(accepted_profiles) != set(capabilities)
        or any(type(value) is not frozenset or not value for value in accepted_profiles.values())
    ):
        return _ineligible(group, settlement, ["AcceptedProfilePolicyInvalid"])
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
    if not isinstance(now, datetime) or now.utcoffset() != timedelta(0):
        reasons.append("ReleaseWindowInvalid")
    try:
        cluster_uid = group["binding"]["cluster_uid"]
        deadline = group["deadline"].astimezone(UTC).isoformat()
        rank_nodes = {index: row["node_uid"] for index, row in enumerate(group["binding"]["ranks"])}
    except (KeyError, TypeError, AttributeError):
        return _ineligible(group, settlement, [*reasons, "GroupContextInvalid"], provenance)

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

    fact_by_key = {}
    for row in facts if type(facts) is list else ():
        try:
            capability = row["capability"]
            rank = row["allocation"]["rank"]
        except (KeyError, TypeError):
            reasons.append("ReleaseFactShapeInvalid")
            continue
        key = capability, rank
        if capability not in capabilities or rank not in {0, 1}:
            reasons.append("ReleaseFactScopeInvalid")
        elif key in fact_by_key:
            reasons.append(f"ReleaseFactDuplicate:{capability}:{rank}")
        else:
            fact_by_key[key] = row
    expected_keys = {(capability, rank) for capability in capabilities for rank in (0, 1)}
    if set(fact_by_key) != expected_keys:
        reasons.append("ReleaseFactCoverageIncomplete")

    body_ranks = (
        {
            row.get("rank"): row
            for row in body.get("ranks", [])
            if type(row) is dict and row.get("rank") in {0, 1}
        }
        if type(body) is dict
        else {}
    )
    if set(body_ranks) != {0, 1}:
        reasons.append("ReleaseBodyCoverageIncomplete")
    publisher_identity = (
        (
            publisher.get("source_id"),
            publisher.get("principal"),
            publisher.get("public_key"),
        )
        if type(publisher) is dict
        else (None, None, None)
    )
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
    identities = [publisher_identity]
    history_by_rank = {}
    if histories is not None:
        for history in histories:
            rank = history.get("rank")
            if type(rank) is not int or rank not in {0, 1} or rank in history_by_rank:
                reasons.append("OperatingHistoryCoverageIncomplete")
            else:
                history_by_rank[rank] = history
        if set(history_by_rank) != {0, 1}:
            reasons.append("OperatingHistoryCoverageIncomplete")
    bindings = set()
    native_bindings: dict[int, set[str]] = {0: set(), 1: set()}
    if len(runtime_sources) != 2 or {row.get("rank") for row in runtime_sources} != {0, 1}:
        reasons.append("CurrentRuntimeSourceCoverageIncomplete")
    for source in runtime_sources:
        identities.append(
            (source.get("source_id"), source.get("principal"), source.get("public_key"))
        )
        if type(source.get("authority_binding")) is str:
            bindings.add(source["authority_binding"])
    for rank in (0, 1):
        allocation = allocation_by_rank.get(rank)
        if allocation is None:
            continue
        authority = allocation.get("source") if type(allocation) is dict else None
        if type(authority) is dict:
            identities.append(
                (
                    authority.get("source_id"),
                    authority.get("principal"),
                    authority.get("public_key"),
                )
            )
            if type(authority.get("authority_binding")) is str:
                bindings.add(authority["authority_binding"])
                native_bindings[rank].add(authority["authority_binding"])
        expected_allocation = {
            key: value for key, value in allocation.items() if key not in {"source", "raw"}
        }
        for capability in capabilities:
            row = fact_by_key.get((capability, rank))
            if row is None:
                continue
            source = row.get("source")
            raw = row.get("raw")
            raw_view = raw if type(raw) is dict else {}
            reasons.extend(
                _source_reasons(
                    source,
                    capability,
                    accepted_profiles,
                    cluster_uid=cluster_uid,
                    node_uid=rank_nodes.get(rank),
                )
            )
            if type(source) is dict:
                identities.append(
                    (
                        source.get("source_id"),
                        source.get("principal"),
                        source.get("public_key"),
                    )
                )
                if type(source.get("authority_binding")) is str:
                    bindings.add(source["authority_binding"])
                    native_bindings[rank].add(source["authority_binding"])
                if type(authority) is not dict or source.get("scope") != authority.get("scope"):
                    reasons.append(f"ReleaseAuthorityScopeMismatch:{capability}:{rank}")
            reasons.extend(_raw_reasons(raw, rank, source if type(source) is dict else {}))
            if type(row) is not dict or set(row) != {
                "capability",
                "allocation",
                "evidence",
                "observed_at",
                "source",
                "raw",
            }:
                reasons.append(f"ReleaseFactShapeInvalid:{capability}:{rank}")
                continue
            if row["allocation"] != expected_allocation:
                reasons.append(f"ReleaseAllocationMismatch:{capability}:{rank}")
            try:
                observed = timestamp(row["observed_at"])
                created = timestamp(source["created_at"])
                if not settlement["created_at"] <= observed <= now + timedelta(seconds=1):
                    reasons.append(f"ReleaseFactNotFresh:{capability}:{rank}")
                if observed > timestamp(body["observed_at"]):
                    reasons.append(f"ReleaseFactAfterPublisher:{capability}:{rank}")
                event_time = timestamp(
                    row["evidence"][
                        "fenced_at"
                        if capability == "launch_fence"
                        else "verified_at"
                        if capability == "independent_deadline"
                        else "checked_at"
                    ]
                )
                if created > event_time or event_time > observed:
                    reasons.append(f"ReleaseSourceCreatedLate:{capability}:{rank}")
            except (KeyError, TypeError, ValueError, Problem):
                reasons.append(f"ReleaseFactTimeInvalid:{capability}:{rank}")
            evidence = row["evidence"]
            release_rank = body_ranks.get(rank, {})
            if capability == "launch_fence":
                if (
                    type(evidence) is not dict
                    or evidence.get("future_launch_fenced") is not True
                    or evidence.get("effective_until") != deadline
                    or not _not_after(evidence.get("fenced_at"), release_rank.get("checked_at"))
                    or release_rank.get("future_launch_fenced") is not True
                ):
                    reasons.append(f"LaunchFenceMismatch:{rank}")
            elif capability == "independent_deadline":
                if (
                    type(evidence) is not dict
                    or evidence.get("deadline_at") != deadline
                    or evidence.get("deadline_verified") is not True
                ):
                    reasons.append(f"IndependentDeadlineMismatch:{rank}")
            elif capability == "operational_release":
                reasons.extend(
                    _operating_reasons(
                        history_by_rank.get(rank, {}), row, release_rank, expected_allocation
                    )
                )
            else:
                if (
                    type(evidence) is not dict
                    or evidence.get("released_at") != release_rank.get("released_at")
                    or evidence.get("checked_at") != release_rank.get("checked_at")
                    or any(
                        evidence.get(name) is not True
                        for name in (
                            "allocation_absent",
                            "process_absent",
                            "all_allocations_enumerated",
                            "witness_accepted",
                        )
                    )
                    or any(
                        release_rank.get(name) is not True
                        for name in (
                            "allocation_absent",
                            "process_absent",
                            "all_allocations_enumerated",
                        )
                    )
                    or release_rank.get("journal_epoch") != raw_view.get("session_id")
                    or release_rank.get("journal_sequence") != raw_view.get("sequence")
                    or release_rank.get("journal_sha256") != raw_view.get("raw_hash")
                ):
                    reasons.append(f"PhysicalReleaseMismatch:{rank}")
            provenance.append(
                {
                    "kind": capability,
                    "rank": rank,
                    "allocation_id": expected_allocation.get("allocation_id"),
                    "generation": expected_allocation.get("generation"),
                    "source_id": source.get("source_id") if type(source) is dict else None,
                    **(raw if type(raw) is dict and set(raw) == RAW_KEYS else {}),
                }
            )

    if any(len(values) != 1 for values in native_bindings.values()):
        reasons.append("AuthorityBindingMismatch")
    if len(bindings) != 1:
        # Original NRI observation binding is distinct from native bootstrap.
        # Repository pins it from the immutable link and checks its registered
        # digest/epoch/head against the original usage provenance in this UoW.
        if any(
            source.get("source_authority_binding") != source.get("authority_binding")
            or not _sha(source.get("source_authority_binding"))
            for source in runtime_sources
        ):
            reasons.append("AuthorityBindingMismatch")
    if any(
        len({identity[index] for identity in identities}) != len(identities) for index in range(3)
    ):
        reasons.append("IndependentSourceIdentityMissing")
    if histories is not None:
        keys = [row.get("journal_key") for row in histories]
        targets = [row.get("target_sha256") for row in histories]
        if (
            len(keys) != 2
            or len(set(keys)) != 2
            or not all(_sha(k) for k in keys)
            or any(k in {identity[2] for identity in identities} for k in keys)
            or len(set(targets)) != 2
        ):
            reasons.append("IndependentOperatingHistoryMissing")
    if reasons:
        return _ineligible(group, settlement, reasons, provenance)
    projection = {"body": body, "body_hash": digest(body)}
    return {
        "contract": "user-serving-release-bridge-v1",
        **(
            {
                "basis": body["basis"],
                "physical_backing_verified": False,
                "operating_history": [
                    {
                        k: h[k]
                        for k in (
                            "rank",
                            "target_sha256",
                            "pin_sha256",
                            "operating_policy_sha256",
                            "operating_journal_sha256",
                            "journal_key",
                        )
                    }
                    for h in sorted(histories, key=lambda r: r["rank"])
                ],
            }
            if histories is not None
            else {}
        ),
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
