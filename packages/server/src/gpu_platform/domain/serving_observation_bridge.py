"""Safe O3 gates; projections still require the existing metering service."""

import re
from datetime import datetime, timedelta
from uuid import UUID

from gpu_platform_evidence import digest

from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_metering import context, timestamp, usage

REQUIRED_EVIDENCE = (
    "allocation_authority",
    "runtime_events",
    "launch_fence",
    "independent_deadline",
    "physical_release",
    "accounting_publish",
)

SOURCE_KEYS = {
    "source_id",
    "epoch",
    "revision",
    "profile",
    "principal",
    "public_key",
    "authority_binding",
    "capabilities",
    "current",
    "revoked",
    "scope",
    "created_at",
}
PUBLISHER_KEYS = {
    "source_id",
    "revision",
    "contract",
    "kind",
    "principal",
    "public_key",
    "current",
    "created_at",
}
RAW_KEYS = {
    "source_id",
    "source_epoch",
    "source_revision",
    "registration_digest",
    "session_id",
    "sequence",
    "raw_hash",
    "envelope_hash",
    "head_hash",
    "receipt_hash",
    "decision",
    "signature_verified",
    "current_head",
}
ALLOCATION_KEYS = {
    "rank",
    "allocation_id",
    "generation",
    "group_id",
    "attempt_id",
    "node_uid",
    "boot_id",
    "pod_uid",
    "container_id",
    "device_uuids",
    "gpu",
    "cpu",
    "memory",
    "started_at",
    "ended_at",
    "source",
    "raw",
}


def _uuid(value):
    try:
        return type(value) is str and str(UUID(value)) == value
    except (ValueError, TypeError, AttributeError):
        return False


def _sha(value):
    return type(value) is str and re.fullmatch("[a-f0-9]{64}", value) is not None


def _source_reasons(source, capability, accepted_profiles, *, cluster_uid, node_uid):
    reasons = []
    if type(source) is not dict or set(source) != SOURCE_KEYS:
        return [f"SourceShapeInvalid:{capability}"]
    if not _uuid(source["source_id"]) or not _uuid(source["epoch"]):
        reasons.append(f"SourceIdentityInvalid:{capability}")
    if type(source["revision"]) is not int or source["revision"] <= 0:
        reasons.append(f"SourceRevisionInvalid:{capability}")
    if type(source["profile"]) is not str or source["profile"] not in accepted_profiles.get(
        capability, frozenset()
    ):
        reasons.append(f"SourceProfileNotAccepted:{capability}")
    if source["capabilities"] != [capability]:
        reasons.append(f"SourceCapabilityInvalid:{capability}")
    if source["current"] is not True or source["revoked"] is not False:
        reasons.append(f"SourceNotCurrent:{capability}")
    if (
        type(source["principal"]) is not str
        or not source["principal"]
        or len(source["principal"]) > 256
        or not _sha(source["public_key"])
        or not _sha(source["authority_binding"])
    ):
        reasons.append(f"SourcePrincipalInvalid:{capability}")
    scope = source["scope"]
    if (
        type(scope) is not dict
        or set(scope) != {"cluster_uid", "node_uid", "boot_id"}
        or scope["cluster_uid"] != cluster_uid
        or scope["node_uid"] != node_uid
        or (node_uid is not None and not _uuid(scope["boot_id"]))
        or (node_uid is None and scope["boot_id"] is not None)
    ):
        reasons.append(f"SourceScopeMismatch:{capability}")
    try:
        timestamp(source["created_at"])
    except Problem:
        reasons.append(f"SourceTimeInvalid:{capability}")
    return reasons


def _raw_reasons(raw, rank, source):
    if type(raw) is not dict or set(raw) != RAW_KEYS:
        return [f"RawProvenanceInvalid:{rank}"]
    if (
        not _uuid(raw["session_id"])
        or raw["source_id"] != source.get("source_id")
        or raw["source_epoch"] != source.get("epoch")
        or raw["source_revision"] != source.get("revision")
        or type(raw["sequence"]) is not int
        or raw["sequence"] <= 0
        or not all(
            _sha(raw[key])
            for key in (
                "registration_digest",
                "raw_hash",
                "envelope_hash",
                "head_hash",
                "receipt_hash",
            )
        )
        or raw["decision"] != "Accepted"
        or raw["signature_verified"] is not True
        or raw["current_head"] is not True
    ):
        return [f"RawProvenanceInvalid:{rank}"]
    return []


def _publisher_reasons(source):
    reasons = []
    if type(source) is not dict or set(source) != PUBLISHER_KEYS:
        return ["PublisherShapeInvalid"]
    if not _uuid(source["source_id"]):
        reasons.append("PublisherIdentityInvalid")
    if type(source["revision"]) is not int or source["revision"] <= 0:
        reasons.append("PublisherRevisionInvalid")
    if source["contract"] != "serving-node-journal-v1" or source["kind"] != "usage":
        reasons.append("PublisherContractInvalid")
    if (
        type(source["principal"]) is not str
        or not source["principal"]
        or len(source["principal"]) > 256
        or not _sha(source["public_key"])
    ):
        reasons.append("PublisherPrincipalInvalid")
    if source["current"] is not True:
        reasons.append("PublisherNotCurrent")
    try:
        timestamp(source["created_at"])
    except Problem:
        reasons.append("PublisherTimeInvalid")
    return reasons


def _ineligible(group, reasons, provenance=()):
    return {
        "contract": "user-serving-observation-bridge-v2",
        "group_id": str(group["id"]),
        "attempt_id": str(group["attempt_id"]),
        "state": "Ineligible",
        "reason_codes": list(dict.fromkeys(reasons)),
        "provenance": list(provenance),
        "usage_projection": None,
        "release_projection": None,
        "metering_handoff": None,
        "accounting_eligible": False,
        "release_verified": False,
    }


def runtime_only_assessment(group, links):
    """Explain why v1 NRI links cannot become usage or release reports."""
    by_rank = {link["body"]["rank"]: link for link in links}
    reasons = []
    provenance = []
    observed_capabilities = set()
    for rank in (0, 1):
        link = by_rank.get(rank)
        if link is None:
            reasons.append(f"RankLinkMissing:{rank}")
            continue
        body = link["body"]
        observed_capabilities.update(body["source_capabilities"])
        if link["current_state"] != "RecentReceipt":
            reasons.append(f"ObservationNotCurrent:{rank}:{link['current_state']}")
        if body["allocation_generation"] is None:
            reasons.append(f"AllocationGenerationMissing:{rank}")
        provenance.append(
            {
                "link_id": link["id"],
                "rank": rank,
                "source_id": body["source_id"],
                "source_epoch": body["source_epoch"],
                "source_revision": body["source_revision"],
                "session_id": body["session_id"],
                "sequence": body["sequence"],
                "head_sequence_at_link": body["head_sequence_at_link"],
                "batch_hash": body["batch_hash"],
                "pod_uid": body["pod_uid"],
                "container_id": body["container_id"],
                "current_state": link["current_state"],
            }
        )
    missing = [cap for cap in REQUIRED_EVIDENCE if cap not in observed_capabilities]
    reasons.extend("CapabilityMissing:" + cap for cap in missing)
    reasons.append("RuntimeProjectionCannotProveRelease")
    return {
        "contract": "user-serving-observation-bridge-v1",
        "group_id": str(group["id"]),
        "attempt_id": str(group["attempt_id"]),
        "state": "Ineligible",
        "reason_codes": list(dict.fromkeys(reasons)),
        "required_evidence": list(REQUIRED_EVIDENCE),
        "observed_capabilities": sorted(observed_capabilities),
        "provenance": provenance,
        "usage_projection": None,
        "release_projection": None,
        "accounting_eligible": False,
        "release_verified": False,
    }


def usage_candidate_assessment(
    group,
    links,
    bundle,
    *,
    expected_resources,
    current_graph,
    previous,
    earliest,
    now,
    accepted_profiles,
):
    """Project an exact candidate that must still pass ``ServingMeteringService.report``.

    ``accepted_profiles`` and source snapshots are trusted adapter inputs.  This
    function is intentionally not an API: synthetic callers can test composition,
    but cannot grant a live profile or write accounting state.
    """
    reasons = []
    provenance = []
    if (
        type(bundle) is not dict
        or set(bundle)
        != {"contract", "runtime_sources", "allocations", "publisher", "metering_body"}
        or bundle.get("contract") != "user-serving-o3-usage-candidate-v1"
    ):
        return _ineligible(group, ["CandidateShapeInvalid"])
    if (
        type(accepted_profiles) is not dict
        or set(accepted_profiles) != {"runtime_events", "allocation_authority"}
        or any(type(value) is not frozenset or not value for value in accepted_profiles.values())
    ):
        return _ineligible(group, ["AcceptedProfilePolicyInvalid"])
    try:
        cluster_uid = group["binding"]["cluster_uid"]
        rank_bindings = group["binding"]["ranks"]
        group_context = context(group)
        if not _uuid(cluster_uid) or type(rank_bindings) is not list or len(rank_bindings) != 2:
            raise ValueError("invalid group binding")
    except (KeyError, TypeError, IndexError, ValueError, Problem):
        return _ineligible(group, ["GroupContextInvalid"])

    resources_valid = (
        type(expected_resources) is dict
        and set(expected_resources) == {"gpu", "cpu", "memory"}
        and all(type(value) is int and value >= 0 for value in expected_resources.values())
        and expected_resources["cpu"] > 0
        and expected_resources["memory"] > 0
    )
    if not resources_valid:
        reasons.append("ResourcePlanInvalid")
    resources_view = expected_resources if type(expected_resources) is dict else {}
    if (
        type(current_graph) is not set
        or len(current_graph) != 2
        or not all(_uuid(value) for value in current_graph)
    ):
        reasons.append("CurrentPodGraphInvalid")
    if (
        not isinstance(earliest, datetime)
        or not isinstance(now, datetime)
        or earliest.utcoffset() != timedelta(0)
        or now.utcoffset() != timedelta(0)
        or earliest > now
    ):
        reasons.append("MeteringWindowInvalid")

    by_rank = {}
    for link in links if type(links) is list else ():
        try:
            rank = link["body"]["rank"]
        except (KeyError, TypeError):
            reasons.append("RuntimeLinkShapeInvalid")
            continue
        if type(rank) is not int or rank not in {0, 1}:
            reasons.append("RuntimeLinkRankInvalid")
            continue
        if rank in by_rank:
            reasons.append(f"RuntimeLinkDuplicate:{rank}")
        by_rank[rank] = link
    runtime_sources = {}
    for row in bundle["runtime_sources"] if type(bundle["runtime_sources"]) is list else ():
        if type(row) is not dict or set(row) != {"rank", "source"}:
            reasons.append("RuntimeSourceShapeInvalid")
            continue
        rank = row["rank"]
        if type(rank) is not int or rank not in {0, 1}:
            reasons.append("RuntimeSourceRankInvalid")
            continue
        if rank in runtime_sources:
            reasons.append(f"RuntimeSourceDuplicate:{rank}")
        runtime_sources[rank] = row["source"]

    allocations = {}
    for row in bundle["allocations"] if type(bundle["allocations"]) is list else ():
        if type(row) is not dict or set(row) != ALLOCATION_KEYS:
            reasons.append("AllocationShapeInvalid")
            continue
        rank = row["rank"]
        if type(rank) is not int or rank not in {0, 1}:
            reasons.append("AllocationRankInvalid")
            continue
        if rank in allocations:
            reasons.append(f"AllocationDuplicate:{rank}")
        allocations[rank] = row

    body = bundle["metering_body"]
    report_ranks = {}
    if type(body) is dict and type(body.get("ranks")) is list:
        for row in body["ranks"]:
            if type(row) is dict and type(row.get("rank")) is int:
                if row["rank"] in report_ranks:
                    reasons.append(f"MeteringRankDuplicate:{row['rank']}")
                report_ranks[row["rank"]] = row
    else:
        reasons.append("MeteringBodyInvalid")

    if set(by_rank) != {0, 1}:
        reasons.append("RuntimeLinkCoverageIncomplete")
    if set(runtime_sources) != {0, 1}:
        reasons.append("RuntimeSourceCoverageIncomplete")
    if set(allocations) != {0, 1}:
        reasons.append("AllocationCoverageIncomplete")
    if set(report_ranks) != {0, 1}:
        reasons.append("MeteringRankCoverageIncomplete")

    identities = []
    for rank in (0, 1):
        if rank not in by_rank or rank not in runtime_sources or rank not in allocations:
            continue
        link = by_rank[rank]
        link_body = link["body"]
        source_value = runtime_sources[rank]
        try:
            expected_node = rank_bindings[rank]["node_uid"]
        except (KeyError, TypeError, IndexError):
            reasons.append(f"GroupRankBindingInvalid:{rank}")
            continue
        reasons.extend(
            _source_reasons(
                source_value,
                "runtime_events",
                accepted_profiles,
                cluster_uid=cluster_uid,
                node_uid=expected_node,
            )
        )
        source = source_value if type(source_value) is dict else {}
        source_scope_value = source.get("scope")
        source_scope = source_scope_value if type(source_scope_value) is dict else {}
        if (
            link.get("current_state") != "RecentReceipt"
            or link_body.get("group_id") != str(group["id"])
            or link_body.get("attempt_id") != str(group["attempt_id"])
            or link_body.get("context_hash") != group_context
            or link_body.get("source_id") != source.get("source_id")
            or link_body.get("source_epoch") != source.get("epoch")
            or link_body.get("source_revision") != source.get("revision")
            or link_body.get("source_capabilities") != ["runtime_events"]
            or link_body.get("cluster_uid") != cluster_uid
            or link_body.get("node_uid") != expected_node
            or link_body.get("boot_id") != source_scope.get("boot_id")
            or (
                "source_authority_binding" in link_body
                and link_body["source_authority_binding"] != source.get("authority_binding")
            )
        ):
            reasons.append(f"RuntimeLinkMismatch:{rank}")
        if (
            not _uuid(link.get("id"))
            or not _uuid(link_body.get("session_id"))
            or type(link_body.get("sequence")) is not int
            or link_body.get("sequence") <= 0
            or type(link_body.get("head_sequence_at_link")) is not int
            or link_body.get("head_sequence_at_link") < link_body.get("sequence")
            or not _uuid(link_body.get("pod_uid"))
            or re.fullmatch("[a-f0-9]{64}", str(link_body.get("container_id"))) is None
            or not all(
                _sha(link_body.get(key))
                for key in (
                    "batch_hash",
                    "envelope_hash",
                    "registration_digest",
                    "head_hash_at_link",
                )
            )
        ):
            reasons.append(f"RuntimeRawProvenanceInvalid:{rank}")
        provenance.append(
            {
                "kind": "runtime",
                "rank": rank,
                "link_id": link.get("id"),
                "source_id": link_body.get("source_id"),
                "session_id": link_body.get("session_id"),
                "sequence": link_body.get("sequence"),
                "batch_hash": link_body.get("batch_hash"),
                "envelope_hash": link_body.get("envelope_hash"),
                "registration_digest": link_body.get("registration_digest"),
                "head_sequence": link_body.get("head_sequence_at_link"),
                "head_hash": link_body.get("head_hash_at_link"),
            }
        )

        allocation = allocations[rank]
        authority_value = allocation["source"]
        reasons.extend(
            _source_reasons(
                authority_value,
                "allocation_authority",
                accepted_profiles,
                cluster_uid=cluster_uid,
                node_uid=expected_node,
            )
        )
        authority = authority_value if type(authority_value) is dict else {}
        authority_scope_value = authority.get("scope")
        authority_scope = authority_scope_value if type(authority_scope_value) is dict else {}
        reasons.extend(_raw_reasons(allocation["raw"], rank, authority))
        try:
            if timestamp(authority["created_at"]) > timestamp(allocation["started_at"]):
                reasons.append(f"AllocationSourceCreatedLate:{rank}")
        except (KeyError, TypeError, Problem):
            reasons.append(f"AllocationTimeInvalid:{rank}")
        devices = allocation["device_uuids"]
        if (
            not _uuid(allocation["allocation_id"])
            or type(allocation["generation"]) is not int
            or allocation["generation"] <= 0
            or allocation["group_id"] != str(group["id"])
            or allocation["attempt_id"] != str(group["attempt_id"])
            or allocation["node_uid"] != expected_node
            or allocation["boot_id"] != authority_scope.get("boot_id")
            or allocation["boot_id"] != source_scope.get("boot_id")
            or allocation["pod_uid"] != link_body.get("pod_uid")
            or allocation["container_id"] != link_body.get("container_id")
            or type(devices) is not list
            or len(devices) != resources_view.get("gpu")
            or not all(
                type(device) is str and device.startswith("GPU-") and _uuid(device[4:])
                for device in devices
            )
            or len(set(devices)) != len(devices)
            or any(allocation.get(key) != value for key, value in resources_view.items())
        ):
            reasons.append(f"AllocationIdentityMismatch:{rank}")
        if rank in report_ranks:
            report = report_ranks[rank]
            expected_container = "containerd://" + str(link_body.get("container_id"))
            if (
                report.get("node_uid") != allocation["node_uid"]
                or report.get("pod_uid") != allocation["pod_uid"]
                or report.get("container_id") != expected_container
                or any(report.get(key) != value for key, value in resources_view.items())
                or report.get("started_at") != allocation["started_at"]
                or report.get("ended_at") != allocation["ended_at"]
            ):
                reasons.append(f"MeteringAllocationMismatch:{rank}")
        identities.append(
            tuple(
                authority.get(key) if type(authority.get(key)) is str else None
                for key in ("source_id", "principal", "public_key")
            )
        )
        raw = allocation["raw"] if type(allocation["raw"]) is dict else {}
        provenance.append(
            {
                "kind": "allocation",
                "rank": rank,
                "allocation_id": allocation["allocation_id"],
                "generation": allocation["generation"],
                "source_id": authority.get("source_id"),
                **raw,
            }
        )
        identities.append(
            tuple(
                source.get(key) if type(source.get(key)) is str else None
                for key in ("source_id", "principal", "public_key")
            )
        )

    publisher_value = bundle["publisher"]
    reasons.extend(_publisher_reasons(publisher_value))
    publisher = publisher_value if type(publisher_value) is dict else {}
    if type(body) is dict and (
        body.get("source_id") != publisher.get("source_id")
        or body.get("source_revision") != publisher.get("revision")
    ):
        reasons.append("PublisherMismatch")
    identities.append(
        tuple(
            publisher.get(key) if type(publisher.get(key)) is str else None
            for key in ("source_id", "principal", "public_key")
        )
    )
    if any(
        len({identity[index] for identity in identities}) != len(identities) for index in range(3)
    ):
        reasons.append("IndependentSourceIdentityMissing")
    authority_bindings = {
        source.get("authority_binding")
        for source in [
            *runtime_sources.values(),
            *(row["source"] for row in allocations.values()),
        ]
        if type(source) is dict and type(source.get("authority_binding")) is str
    }
    if len(authority_bindings) != 1:
        # NRI hashes its exact live observation binding; native allocation
        # hashes the original node bootstrap. Those are DIFFERENT domains.
        # Their signed group/attempt/rank/node/boot/Pod/CID join above remains
        # exact. Require the original immutable NRI link pin in this layout;
        # never turn a caller-selected cross-domain digest into a join grant.
        for rank in (0, 1):
            runtime = runtime_sources.get(rank, {})
            link = by_rank.get(rank, {}).get("body", {})
            if not _sha(runtime.get("authority_binding")) or link.get(
                "source_authority_binding"
            ) != runtime.get("authority_binding"):
                reasons.append("AuthorityBindingMismatch")

    if not reasons:
        try:
            projected, observed = usage(
                body,
                group,
                {
                    "id": publisher["source_id"],
                    "revision": publisher["revision"],
                    "created_at": timestamp(publisher["created_at"]),
                },
                previous,
                current_graph,
                earliest,
                now,
                expected_resources,
            )
            if len(projected) != 2 or observed > now:
                reasons.append("MeteringProjectionInvalid")
        except Problem as error:
            reasons.append("MeteringContract:" + error.code)
        except (KeyError, TypeError, ValueError):
            reasons.append("MeteringContractInvalid")
    if reasons:
        return _ineligible(group, reasons, provenance)

    body_hash = digest(body)
    provenance_digest = digest(provenance)
    return {
        "contract": "user-serving-observation-bridge-v2",
        "group_id": str(group["id"]),
        "attempt_id": str(group["attempt_id"]),
        "state": "EligibleForMeteringValidation",
        "reason_codes": [],
        "provenance": provenance,
        "usage_projection": {
            "body": body,
            "body_hash": body_hash,
            "provenance_digest": provenance_digest,
        },
        "release_projection": None,
        "metering_handoff": {
            "service": "ServingMeteringService",
            "action": "report",
            "source_id": publisher["source_id"],
            "source_revision": publisher["revision"],
            "body_hash": body_hash,
            "signature_required": True,
            "current_authority_recheck_required": True,
            "atomic_accounting_and_audit_required": True,
        },
        # Only ServingMeteringService can change this after signature/currentness/UoW checks.
        "accounting_eligible": False,
        "release_verified": False,
    }
