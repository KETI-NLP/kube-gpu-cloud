"""Central original LWS/rank preparation; no Ready/CID or native authority."""

from gpu_platform_contracts.workload_bindings import (
    NodeBinding,
    ObjectRef,
    ServingRuntimeClassBinding,
)

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_permissions as permission
from gpu_platform_evidence import runtime_program_preparation as program
from gpu_platform_evidence.node_observation import sha, uuid

PROFILE = "gpu-platform-runtime-member-preparation/v1"
PATH = "/internal/v1/runtime-member:read"


def request(value):
    permission.check(type(value) is dict and value.get("profile") == PROFILE)
    program.request({**value, "profile": program.PROFILE})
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
    )
    permission.check(value["profile"] == PROFILE and value["request_sha256"] == digest(query))
    ref = query["reference"]
    permission.check(value["target_sha256"] == ref["target_sha256"])
    permission.check(value["binding_sha256"] == ref["binding_sha256"])
    uuid(value["deployment_id"])
    permission.timestamp(value["observed_at"])
    validate_member(value["member"], ref)
    permission.check(len(canonical(value)) <= 524288)
    permission.check(value["permission_current"] is True and value["ownership_current"] is True)
    permission.check(all(value[name] is False for name in permission.CEILING))
    return value


def validate_member(member, ref):
    """Same approved LWS/node/template identity for app and independent pause reads."""
    permission.check(
        type(member) is dict
        and set(member)
        == {
            "group_id",
            "lws_uid",
            "namespace",
            "node",
            "runtime_class",
            "template",
            "template_sha256",
        }
    )
    permission.check(member["group_id"] == ref["group_id"])
    uuid(member["lws_uid"])
    namespace = ObjectRef.model_validate(member["namespace"])
    node = NodeBinding.model_validate(member["node"])
    permission.check(namespace.model_dump(mode="json") == member["namespace"])
    permission.check(node.model_dump(mode="json") == member["node"])
    permission.check(node.rank == ref["rank"] and str(node.uid) == ref["node_uid"])
    runtime = member["runtime_class"]
    if runtime is not None:
        permission.check(
            ServingRuntimeClassBinding.model_validate(runtime).model_dump(mode="json") == runtime
        )
    template = member["template"]
    permission.check(type(template) is dict and set(template) == {"metadata", "spec"})
    permission.check(type(template["metadata"]) is dict and type(template["spec"]) is dict)
    sha(member["template_sha256"])
    permission.check(digest(template) == member["template_sha256"])
    return member
