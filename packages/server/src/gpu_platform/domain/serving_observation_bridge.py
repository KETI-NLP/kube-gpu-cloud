"""Safe O3 gate for runtime-only links; it never fabricates accounting evidence."""

REQUIRED_EVIDENCE = (
    "allocation_authority",
    "runtime_events",
    "launch_fence",
    "independent_deadline",
    "physical_release",
    "accounting_publish",
)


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
