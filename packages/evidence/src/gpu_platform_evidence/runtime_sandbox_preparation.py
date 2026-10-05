"""Allocation/CID-free central pause preparation, NEVER native execution rights."""

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_member_preparation as member
from gpu_platform_evidence import runtime_permissions as permission
from gpu_platform_evidence.node_observation import sha, uuid

PROFILE = "gpu-platform-runtime-sandbox-preparation/v1"
TARGET_PROFILE = "gpu-platform-runtime-sandbox-target/v1"
PATH = member.PATH


def reference(value):
    permission.check(
        type(value) is dict
        and set(value)
        == {
            "target_sha256",
            "binding_sha256",
            "group_id",
            "attempt_id",
            "generation",
            "rank",
            "cluster_uid",
            "node_uid",
            "boot_id",
            "pod_uid",
            "start_before",
            "deadline",
        }
    )
    for name in ("target_sha256", "binding_sha256"):
        sha(value[name])
    for name in ("group_id", "attempt_id", "cluster_uid", "node_uid", "boot_id", "pod_uid"):
        uuid(value[name])
    permission.check(type(value["generation"]) is int and 1 <= value["generation"] < 2**63)
    permission.check(type(value["rank"]) is int and value["rank"] in {0, 1})
    permission.check(
        permission.timestamp(value["start_before"]) < permission.timestamp(value["deadline"])
    )
    return value


def request(value):
    permission.check(
        type(value) is dict
        and set(value) == {"profile", "nonce", "reference", "operation", "phase"}
        and value["profile"] == PROFILE
        and value["operation"] == "create"
        and value["phase"] == "NewAdmission"
    )
    uuid(value["nonce"])
    reference(value["reference"])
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
            "binding_sha256",
            "deployment_id",
            "observed_at",
            "member",
            "permission_current",
            "ownership_current",
            *permission.CEILING,
        }
        and value["profile"] == PROFILE
        and value["request_sha256"] == digest(query)
        and value["target_sha256"] == query["reference"]["target_sha256"]
        and value["binding_sha256"] == query["reference"]["binding_sha256"]
    )
    uuid(value["deployment_id"])
    permission.timestamp(value["observed_at"])
    member.validate_member(value["member"], query["reference"])
    permission.check(len(canonical(value)) <= 524288)
    permission.check(value["permission_current"] is True and value["ownership_current"] is True)
    permission.check(all(value[name] is False for name in permission.CEILING))
    return value
