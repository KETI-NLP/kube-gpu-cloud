"""P1-O3 usage candidate projection reuses the existing metering contract."""

import copy
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform.domain.serving_metering import ZERO, context
from gpu_platform.domain.serving_observation_bridge import usage_candidate_assessment


def uid():
    return str(uuid4())


def source(capability, profile, cluster_uid, node_uid, boot_id, marker, created_at):
    return {
        "source_id": uid(),
        "epoch": uid(),
        "revision": 1,
        "profile": profile,
        "principal": f"independent-{capability}-{marker}",
        "public_key": marker * 64,
        "authority_binding": "a" * 64,
        "capabilities": [capability],
        "current": True,
        "revoked": False,
        "scope": {
            "cluster_uid": cluster_uid,
            "node_uid": node_uid,
            "boot_id": boot_id,
        },
        "created_at": created_at.isoformat(),
    }


def fixture():
    now = datetime(2026, 9, 23, 12, 0, tzinfo=UTC)
    start = now - timedelta(minutes=2)
    earliest = start - timedelta(minutes=1)
    cluster_uid = uid()
    group = {
        "id": uid(),
        "workload_id": uid(),
        "attempt_id": uid(),
        "lws_uid": uid(),
        "binding": {
            "cluster_uid": cluster_uid,
            "namespace": "user-serving",
            "ranks": [{"node_uid": uid()}, {"node_uid": uid()}],
        },
        "compiled_manifest": {"apiVersion": "leaderworkerset.x-k8s.io/v1"},
    }
    resources = {"gpu": 1, "cpu": 250, "memory": 268435456}
    profiles = {
        "runtime_events": frozenset({"nri-observation-v2"}),
        "allocation_authority": frozenset({"test-live-allocation-v1"}),
    }
    links = []
    runtime_sources = []
    allocations = []
    report_ranks = []
    graph = set()
    for rank in (0, 1):
        node_uid = group["binding"]["ranks"][rank]["node_uid"]
        boot_id = uid()
        pod_uid = uid()
        container_id = str(rank + 1) * 64
        runtime = source(
            "runtime_events",
            "nri-observation-v2",
            cluster_uid,
            node_uid,
            boot_id,
            str(rank + 1),
            earliest,
        )
        authority = source(
            "allocation_authority",
            "test-live-allocation-v1",
            cluster_uid,
            node_uid,
            boot_id,
            str(rank + 3),
            earliest,
        )
        link = {
            "id": uid(),
            "current_state": "RecentReceipt",
            "body": {
                "rank": rank,
                "group_id": group["id"],
                "attempt_id": group["attempt_id"],
                "context_hash": context(group),
                "source_id": runtime["source_id"],
                "source_epoch": runtime["epoch"],
                "source_revision": runtime["revision"],
                "source_capabilities": ["runtime_events"],
                "cluster_uid": cluster_uid,
                "node_uid": node_uid,
                "boot_id": boot_id,
                "pod_uid": pod_uid,
                "container_id": container_id,
                "session_id": uid(),
                "sequence": 2,
                "head_sequence_at_link": 3,
                "batch_hash": str(rank + 6) * 64,
                "envelope_hash": "a" * 64,
                "registration_digest": "e" * 64,
                "head_hash_at_link": str(rank + 8) * 64,
            },
        }
        allocation = {
            "rank": rank,
            "allocation_id": uid(),
            "generation": 1,
            "group_id": group["id"],
            "attempt_id": group["attempt_id"],
            "node_uid": node_uid,
            "boot_id": boot_id,
            "pod_uid": pod_uid,
            "container_id": container_id,
            "device_uuids": ["GPU-" + uid()],
            **resources,
            "started_at": start.isoformat(),
            "ended_at": None,
            "source": authority,
            "raw": {
                "source_id": authority["source_id"],
                "source_epoch": authority["epoch"],
                "source_revision": authority["revision"],
                "registration_digest": "9" * 64,
                "session_id": uid(),
                "sequence": 4,
                "raw_hash": "b" * 64,
                "envelope_hash": "8" * 64,
                "head_hash": "c" * 64,
                "receipt_hash": "d" * 64,
                "decision": "Accepted",
                "signature_verified": True,
                "current_head": True,
            },
        }
        links.append(link)
        runtime_sources.append({"rank": rank, "source": runtime})
        allocations.append(allocation)
        report_ranks.append(
            {
                "rank": rank,
                "node_uid": node_uid,
                "pod_uid": pod_uid,
                "container_id": "containerd://" + container_id,
                **resources,
                "started_at": start.isoformat(),
                "ended_at": None,
            }
        )
        graph.add(pod_uid)
    publisher = {
        "source_id": uid(),
        "revision": 1,
        "contract": "serving-node-journal-v1",
        "kind": "usage",
        "principal": "independent-accounting-publisher",
        "public_key": "f" * 64,
        "current": True,
        "created_at": earliest.isoformat(),
    }
    body = {
        "schema_version": 1,
        "kind": "serving-usage",
        "group_id": group["id"],
        "source_id": publisher["source_id"],
        "source_revision": publisher["revision"],
        "sequence": 1,
        "previous_hash": ZERO,
        "context_hash": context(group),
        "observed_at": now.isoformat(),
        "ranks": report_ranks,
    }
    bundle = {
        "contract": "user-serving-o3-usage-candidate-v1",
        "runtime_sources": runtime_sources,
        "allocations": allocations,
        "publisher": publisher,
        "metering_body": body,
    }
    kwargs = {
        "expected_resources": resources,
        "current_graph": graph,
        "previous": None,
        "earliest": earliest,
        "now": now,
        "accepted_profiles": profiles,
    }
    return group, links, bundle, kwargs


def assess(values):
    group, links, bundle, kwargs = values
    return usage_candidate_assessment(group, links, bundle, **kwargs)


def test_exact_candidate_targets_existing_metering_without_granting_accounting():
    values = fixture()
    before = copy.deepcopy(values)
    result = assess(values)
    group, _links, bundle, _kwargs = values
    assert result["state"] == "EligibleForMeteringValidation"
    assert result["reason_codes"] == []
    assert result["usage_projection"]["body"] == bundle["metering_body"]
    assert result["usage_projection"]["body"]["ranks"][0]["ended_at"] is None
    assert result["release_projection"] is None
    assert result["metering_handoff"] == {
        "service": "ServingMeteringService",
        "action": "report",
        "source_id": bundle["publisher"]["source_id"],
        "source_revision": 1,
        "body_hash": result["usage_projection"]["body_hash"],
        "signature_required": True,
        "current_authority_recheck_required": True,
        "atomic_accounting_and_audit_required": True,
    }
    assert result["group_id"] == group["id"]
    assert len(result["provenance"]) == 4
    assert result["accounting_eligible"] is False
    assert result["release_verified"] is False
    assert values == before


@pytest.mark.parametrize(
    "fault,reason",
    [
        ("rank-link", "RuntimeLinkCoverageIncomplete"),
        ("stale-link", "RuntimeLinkMismatch:1"),
        ("allocation-pod", "AllocationIdentityMismatch:0"),
        ("resource", "AllocationIdentityMismatch:0"),
        ("ended-at", "MeteringAllocationMismatch:0"),
        ("source-current", "SourceNotCurrent:allocation_authority"),
        ("source-late", "AllocationSourceCreatedLate:0"),
        ("profile", "SourceProfileNotAccepted:allocation_authority"),
        ("raw", "RawProvenanceInvalid:0"),
        ("raw-signature", "RawProvenanceInvalid:0"),
        ("raw-head", "RawProvenanceInvalid:0"),
        ("raw-decision", "RawProvenanceInvalid:0"),
        ("raw-source", "RawProvenanceInvalid:0"),
        ("graph", "CurrentPodGraphInvalid"),
        ("publisher", "PublisherMismatch"),
        ("independence", "IndependentSourceIdentityMissing"),
        ("binding", "AuthorityBindingMismatch"),
    ],
)
def test_mismatch_never_produces_a_report_or_handoff(fault, reason):
    values = fixture()
    group, links, bundle, kwargs = values
    if fault == "rank-link":
        links.pop()
    elif fault == "stale-link":
        links[1]["current_state"] = "Gap"
    elif fault == "allocation-pod":
        bundle["allocations"][0]["pod_uid"] = uid()
    elif fault == "resource":
        bundle["allocations"][0]["gpu"] = 2
    elif fault == "ended-at":
        bundle["allocations"][0]["ended_at"] = kwargs["now"].isoformat()
    elif fault == "source-current":
        bundle["allocations"][0]["source"]["current"] = False
    elif fault == "source-late":
        bundle["allocations"][0]["source"]["created_at"] = kwargs["now"].isoformat()
    elif fault == "profile":
        bundle["allocations"][0]["source"]["profile"] = "fixture-authority-v2"
    elif fault == "raw":
        bundle["allocations"][0]["raw"]["head_hash"] = "not-a-hash"
    elif fault == "raw-signature":
        bundle["allocations"][0]["raw"]["signature_verified"] = False
    elif fault == "raw-head":
        bundle["allocations"][0]["raw"]["current_head"] = False
    elif fault == "raw-decision":
        bundle["allocations"][0]["raw"]["decision"] = "Gap"
    elif fault == "raw-source":
        bundle["allocations"][0]["raw"]["source_revision"] = 2
    elif fault == "graph":
        kwargs["current_graph"].pop()
    elif fault == "publisher":
        bundle["metering_body"]["source_id"] = uid()
    elif fault == "independence":
        bundle["publisher"]["principal"] = bundle["allocations"][0]["source"]["principal"]
    else:
        bundle["allocations"][1]["source"]["authority_binding"] = "e" * 64
    result = usage_candidate_assessment(group, links, bundle, **kwargs)
    assert result["state"] == "Ineligible"
    assert reason in result["reason_codes"]
    assert result["usage_projection"] is None
    assert result["release_projection"] is None
    assert result["metering_handoff"] is None
    assert result["accounting_eligible"] is False


def test_existing_metering_sequence_and_time_contract_is_reused():
    group, links, bundle, kwargs = fixture()
    bundle["metering_body"]["sequence"] = 2
    result = usage_candidate_assessment(group, links, bundle, **kwargs)
    assert "MeteringContract:ServingEvidenceSequenceGap" in result["reason_codes"]
    assert result["usage_projection"] is None

    group, links, bundle, kwargs = fixture()
    future = kwargs["now"] + timedelta(seconds=2)
    bundle["metering_body"]["observed_at"] = future.isoformat()
    result = usage_candidate_assessment(group, links, bundle, **kwargs)
    assert "MeteringContract:ServingEvidenceInvalid" in result["reason_codes"]
    assert result["usage_projection"] is None


def test_profile_policy_is_injected_and_cannot_be_empty_or_mutable():
    group, links, bundle, kwargs = fixture()
    kwargs["accepted_profiles"] = {
        "runtime_events": {"nri-observation-v2"},
        "allocation_authority": frozenset({"test-live-allocation-v1"}),
    }
    result = usage_candidate_assessment(group, links, bundle, **kwargs)
    assert result["reason_codes"] == ["AcceptedProfilePolicyInvalid"]
    assert result["usage_projection"] is None


@pytest.mark.parametrize("field", ["runtime_sources", "allocations", "publisher"])
def test_malformed_trusted_snapshot_is_ineligible_not_an_exception(field):
    group, links, bundle, kwargs = fixture()
    bundle[field] = "invalid"
    result = usage_candidate_assessment(group, links, bundle, **kwargs)
    assert result["state"] == "Ineligible"
    assert result["usage_projection"] is None


@pytest.mark.parametrize(
    "fault",
    [
        "rank",
        "identity",
        "profile",
        "scope",
        "raw-shape",
        "devices",
        "resources",
        "naive-time",
    ],
)
def test_nested_malformed_values_are_ineligible_not_an_exception(fault):
    group, links, bundle, kwargs = fixture()
    if fault == "rank":
        bundle["allocations"][0]["rank"] = []
    elif fault == "identity":
        bundle["publisher"]["principal"] = []
    elif fault == "profile":
        bundle["publisher"]["profile"] = []
    elif fault == "scope":
        bundle["runtime_sources"][0]["source"]["scope"] = []
    elif fault == "raw-shape":
        bundle["allocations"][0]["raw"] = []
    elif fault == "devices":
        bundle["allocations"][0]["device_uuids"] = [[]]
    elif fault == "resources":
        kwargs["expected_resources"] = "invalid"
    else:
        kwargs["now"] = kwargs["now"].replace(tzinfo=None)
    result = usage_candidate_assessment(group, links, bundle, **kwargs)
    assert result["state"] == "Ineligible"
    assert result["usage_projection"] is None
    assert result["metering_handoff"] is None
