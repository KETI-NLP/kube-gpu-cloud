"""Original CENTRAL program read before native custody exists; never a grant."""

from gpu_platform_contracts.user_serving import UserServingDraft

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_permissions as permission
from gpu_platform_evidence.node_observation import sha, uuid

PROFILE = "gpu-platform-runtime-program-preparation/v1"
PATH = "/internal/v1/runtime-program:read"


def request(value):
    permission.check(
        type(value) is dict
        and set(value) == {"profile", "nonce", "reference", "operation", "phase"}
    )
    permission.check(value["profile"] == PROFILE)
    uuid(value["nonce"])
    ref = value["reference"]
    permission.reference(ref, custody=False)
    permission.check(
        ref.get("allocation_binding_profile") == "intent-v2"
        and ref["spec_sha256"] == "0" * 64
        and not ref.keys() & {"program_intent_sha256", "program_options_sha256"}
    )
    permission.check(value["operation"] == "create" and value["phase"] == "NewAdmission")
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
            "deployment_id",
            "observed_at",
            "draft",
            "program_intent_sha256",
            "program_options_sha256",
            "permission_current",
            "ownership_current",
            *permission.CEILING,
        }
    )
    permission.check(value["profile"] == PROFILE and value["request_sha256"] == digest(query))
    permission.check(value["target_sha256"] == query["reference"]["target_sha256"])
    uuid(value["deployment_id"])
    permission.timestamp(value["observed_at"])
    for name in ("program_intent_sha256", "program_options_sha256"):
        sha(value[name])
    permission.check(type(value["draft"]) is dict and len(canonical(value["draft"])) <= 524288)
    draft = UserServingDraft.model_validate(value["draft"])
    permission.check(draft.model_dump(mode="json") == value["draft"])
    permission.check(
        digest(draft.options.model_dump(mode="json")) == value["program_options_sha256"]
    )
    permission.check(value["permission_current"] is True and value["ownership_current"] is True)
    permission.check(all(value[name] is False for name in permission.CEILING))
    return value
