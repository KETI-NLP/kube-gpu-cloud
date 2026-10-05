"""Closed CENTRAL policy snapshots, NEVER native allocation/fence/release facts."""

from datetime import UTC, datetime

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, uuid

PROFILE = "gpu-platform-runtime-permission-check/v1"
SANDBOX_PROFILE = "gpu-platform-runtime-sandbox-permission-check/v1"
SANDBOX_EXECUTION_PROFILE = "gpu-platform-runtime-sandbox-execution/v1"
SANDBOX_OPERATIONS = frozenset(
    {
        "create",
        "start",
        "terminate",
        "kill",
        "delete",
        "state",
        "deadline-anchor",
        "deadline-timer",
        "deadline-helper",
        "deadline-stop-anchor",
        "deadline-stop-timer",
        "deadline-stop-helper",
    }
)
OPERATIONS = frozenset(
    {
        "create",
        "start",
        "terminate",
        "kill",
        "delete",
        "state",
        "device-allow",
        "device-deny",
        "deadline-anchor",
        "deadline-timer",
        "deadline-helper",
        "deadline-stop-anchor",
        "deadline-stop-timer",
        "deadline-stop-helper",
    }
)
ADMISSION = frozenset({"create", "start", "device-allow", "deadline-anchor", "deadline-timer"})
CEILING = {
    "allocation_authority_verified": False,
    "independent_deadline_verified": False,
    "physical_release_verified": False,
    "settlement_authorized": False,
    "accounting_eligible": False,
    "execution_enabled": False,
}


def check(value):
    if not value:
        raise ValueError("RuntimePermissionContractRejected")


def timestamp(value):
    check(type(value) is str and len(value) <= 40)
    dt = datetime.fromisoformat(value)
    check(dt.tzinfo is not None and dt.utcoffset() is not None)
    return dt.astimezone(UTC)


def reference(value, *, custody=True):
    program = {"program_intent_sha256", "program_options_sha256"}
    check(type(value) is dict)
    extended = bool(value.keys() & program)
    planned = "allocation_binding_profile" in value
    if planned:
        check(
            type(value["allocation_binding_profile"]) is str
            and value["allocation_binding_profile"] == "intent-v2"
        )
    check(
        type(value) is dict
        and set(value)
        == {
            "target_sha256",
            "binding_sha256",
            "group_id",
            "attempt_id",
            "allocation_id",
            "generation",
            "rank",
            "cluster_uid",
            "node_uid",
            "boot_id",
            "pod_uid",
            "container_id",
            "spec_sha256",
            "allocation_sha256",
            "start_before",
            "deadline",
        }
        | ({"custody_sha256"} if custody else set())
        | (program if extended else set())
        | ({"allocation_binding_profile"} if planned else set())
    )
    if extended:
        for name in program:
            sha(value[name])
    for name in [
        "target_sha256",
        "binding_sha256",
        "container_id",
        "spec_sha256",
        "allocation_sha256",
    ]:
        sha(value[name])
    if custody:
        sha(value["custody_sha256"])
    for name in [
        "group_id",
        "attempt_id",
        "allocation_id",
        "cluster_uid",
        "node_uid",
        "boot_id",
        "pod_uid",
    ]:
        uuid(value[name])
    check(type(value["generation"]) is int and 1 <= value["generation"] < 2**63)
    check(type(value["rank"]) is int and value["rank"] in {0, 1})
    check(timestamp(value["start_before"]) < timestamp(value["deadline"]))
    return value


def request(value):
    check(
        type(value) is dict
        and set(value) == {"profile", "nonce", "reference", "operation", "phase"}
    )
    check(value["profile"] in {PROFILE, SANDBOX_PROFILE})
    uuid(value["nonce"])
    sandbox = value["profile"] == SANDBOX_PROFILE
    (sandbox_reference if sandbox else reference)(value["reference"])
    check(type(value["operation"]) is str and value["operation"] in OPERATIONS)
    check(not sandbox or value["operation"] in SANDBOX_OPERATIONS)
    check(value["phase"] in {"NewAdmission", "Owned"})
    check(value["phase"] != "NewAdmission" or value["operation"] in ADMISSION)
    check(len(canonical(value)) <= 8192)
    return value


def response(value, query):
    request(query)
    check(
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
            *CEILING,
        }
    )
    check(value["profile"] == query["profile"] and value["request_sha256"] == digest(query))
    check(value["target_sha256"] == query["reference"]["target_sha256"])
    check(value["custody_sha256"] == query["reference"]["custody_sha256"])
    timestamp(value["observed_at"])
    check(value["permission_current"] is True and value["ownership_current"] is True)
    check(all(value[name] is False for name in CEILING))
    return value


def sandbox_reference(value):
    """Exact CPU execution identity; no allocation or pre-CID routing alias.

    Receipt/OCI/policy digests are bound, not proved by the central reader. The
    original native provider must still establish ownership/source/deadline.
    """
    from gpu_platform_evidence import runtime_sandbox_preparation as preparation

    execution = {
        "member_sha256",
        "receipt_sha256",
        "container_id",
        "spec_sha256",
        "policy_sha256",
        "custody_sha256",
    }
    check(type(value) is dict and execution <= value.keys())
    member = {k: v for k, v in value.items() if k not in execution}
    member["target_sha256"] = value["member_sha256"]
    preparation.reference(member)  # Also rejects GPU fields, options and extra keys.
    for name in execution | {"target_sha256"}:
        sha(value[name])
    return value
