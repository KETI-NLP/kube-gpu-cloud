"""Fresh CENTRAL settlement read, never physical-return or native grant authority."""

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_permissions as permission
from gpu_platform_evidence.node_observation import sha, uuid
from gpu_platform_evidence.runtime_allocation import INTENT, binding_sha256, snapshot_intent

PROFILE = "gpu-platform-runtime-settlement-receipt/v1"
OPERATING_PROFILE = "gpu-platform-runtime-settlement-receipt/operating-v1"
PATH = "/internal/v1/runtime-settlement:read"
# Existing Credit integer/numeric(38) domain, not native machine-word IDs.
CREDIT_MAX = 10**38 - 1
VERIFIED = {
    "central_ledger_recomputed",
    "central_credit_recomputed",
    "current_runtime_sources_verified",
    "current_authority_sources_verified",
    "current_reviewer_authority_verified",
    "audit_chain_present",
}
SNAPSHOT = {
    "schema_version",
    "migration_count",
    "database_snapshot_at",
    "tenant_id",
    "project_id",
    "group_id",
    "attempt_id",
    "settlement_id",
    "lws_uid",
    "usage_candidate_digest",
    "release_candidate_digest",
    "authority_provenance_digest",
    "usage_interval_count",
    "ledger_segment_count",
    "ledger_sha256",
    "credit_charge_microcredits",
    "credit_finalized_microcredits",
    *VERIFIED,
}


def request(value):
    permission.check(
        type(value) is dict and set(value) == {"profile", "nonce", "reference", "settlement_id"}
    )
    permission.check(value["profile"] in {PROFILE, OPERATING_PROFILE})
    uuid(value["nonce"])
    uuid(value["settlement_id"])
    permission.reference(value["reference"])
    permission.check(value["reference"].get("allocation_binding_profile") == INTENT)
    permission.check(len(canonical(value)) <= 8192)
    return value


def response(value, query):
    request(query)
    permission.check(
        type(value) is dict
        and set(value)
        == {
            "profile",
            "request_sha256",
            "target_sha256",
            "custody_sha256",
            "observed_at",
            "permission_current",
            "ownership_current",
            "snapshot",
            "snapshot_sha256",
            "allocation",
            "central_settlement_approved",
            *permission.CEILING,
        }
    )
    ref = query["reference"]
    permission.check(
        value["profile"] == query["profile"] and value["request_sha256"] == digest(query)
    )
    permission.check(
        value["target_sha256"] == ref["target_sha256"]
        and value["custody_sha256"] == ref["custody_sha256"]
    )
    observed = permission.timestamp(value["observed_at"])
    permission.check(
        value["permission_current"]
        is value["ownership_current"]
        is value["central_settlement_approved"]
        is True
    )
    permission.check(all(value[k] is False for k in permission.CEILING))
    snapshot = value["snapshot"]
    permission.check(
        type(snapshot) is dict
        and set(snapshot)
        == (
            SNAPSHOT | {"basis", "physical_backing_verified", "operating_history_sha256"}
            if query["profile"] == OPERATING_PROFILE
            else SNAPSHOT
        )
        and digest(snapshot) == value["snapshot_sha256"]
    )
    if query["profile"] == OPERATING_PROFILE:
        from gpu_platform_evidence.operational_release import BASIS

        permission.check(
            snapshot["basis"] == BASIS and snapshot["physical_backing_verified"] is False
        )
        sha(snapshot["operating_history_sha256"])
    for k in ("tenant_id", "project_id", "group_id", "attempt_id", "settlement_id", "lws_uid"):
        uuid(snapshot[k])
    permission.check(
        snapshot["group_id"] == ref["group_id"]
        and snapshot["attempt_id"] == ref["attempt_id"]
        and snapshot["settlement_id"] == query["settlement_id"]
    )
    permission.check(permission.timestamp(snapshot["database_snapshot_at"]) == observed)
    for k in ("schema_version", "migration_count", "usage_interval_count", "ledger_segment_count"):
        permission.check(type(snapshot[k]) is int and 0 < snapshot[k] < 2**63)
    for k in ("credit_charge_microcredits", "credit_finalized_microcredits"):
        permission.check(type(snapshot[k]) is int and 0 <= snapshot[k] <= CREDIT_MAX)
    permission.check(
        snapshot["credit_charge_microcredits"] == snapshot["credit_finalized_microcredits"]
    )
    for k in VERIFIED:
        permission.check(snapshot[k] is True)
    for k in (
        "usage_candidate_digest",
        "release_candidate_digest",
        "authority_provenance_digest",
        "ledger_sha256",
    ):
        sha(snapshot[k])
    allocation = value["allocation"]
    snapshot_intent(allocation)
    permission.check(
        all(
            allocation[k] == ref[k]
            for k in (
                "allocation_id",
                "group_id",
                "attempt_id",
                "generation",
                "rank",
                "node_uid",
                "boot_id",
                "pod_uid",
                "container_id",
            )
        )
    )
    permission.check(binding_sha256(allocation, INTENT) == ref["allocation_sha256"])
    permission.check(
        permission.timestamp(allocation["started_at"])
        <= permission.timestamp(allocation["ended_at"])
        <= observed
    )
    permission.check(len(canonical(value)) <= 32768)
    return value
