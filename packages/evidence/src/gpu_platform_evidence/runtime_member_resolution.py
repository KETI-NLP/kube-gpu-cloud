"""Current central member selection; neither Pod/boot proof nor a native grant."""

from gpu_platform_contracts.workload_bindings import WorkloadBinding

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_permissions as permission
from gpu_platform_evidence import runtime_sandbox_preparation as sandbox
from gpu_platform_evidence.node_observation import uuid

PROFILE = "gpu-platform-runtime-member-resolution/v1"
PATH = sandbox.PATH
SELECTOR_FIELDS = "group_id cluster_uid node_uid boot_id pod_uid rank".split()
TARGET_FIELDS = "profile binding group_id generation rank boot_id pod_uid start_before".split()


def selector(value):
    permission.check(type(value) is dict and set(value) == set(SELECTOR_FIELDS))
    for key in SELECTOR_FIELDS[:-1]:
        uuid(value[key])
    permission.check(type(value["rank"]) is int and value["rank"] in {0, 1})
    return value


def request(value):
    permission.check(type(value) is dict and value.get("profile") == PROFILE)
    permission.check(set(value) == {"profile", "nonce", "reference", "operation", "phase"})
    permission.check(value["operation"] == "create" and value["phase"] == "NewAdmission")
    uuid(value["nonce"])
    selector(value["reference"])
    permission.check(len(canonical(value)) <= 8192)
    return value


def bound_query(query, target):
    """Validate central canonical binding before entering the existing reader."""
    request(query)
    permission.check(type(target) is dict and set(target) == set(TARGET_FIELDS))
    permission.check(target["profile"] == sandbox.TARGET_PROFILE)
    b = WorkloadBinding.model_validate(target["binding"])
    permission.check(b.model_dump(mode="json") == target["binding"])
    permission.check(len(b.nodes) == 2 and b.queue is not None and b.runtime_class is not None)
    s = query["reference"]
    permission.check(
        all(target[key] == s[key] for key in ("group_id", "rank", "boot_id", "pod_uid"))
    )
    permission.check(str(b.cluster_uid) == s["cluster_uid"])
    permission.check(str(b.nodes[s["rank"]].uid) == s["node_uid"])
    start = permission.timestamp(target["start_before"])
    permission.check(start.isoformat() == target["start_before"])
    permission.check(b.issued_at <= start < b.deadline)
    result = {
        **query,
        "profile": sandbox.PROFILE,
        "reference": {
            **s,
            "target_sha256": digest(target),
            "binding_sha256": digest(target["binding"]),
            "attempt_id": str(b.attempt_id),
            "generation": target["generation"],
            "start_before": target["start_before"],
            "deadline": b.deadline.isoformat(),
        },
    }
    sandbox.request(result)
    return result


def response(value, query):
    request(query)
    permission.check(type(value) is dict and "target" in value)
    bound = bound_query(query, value["target"])
    permission.check(
        value.get("profile") == PROFILE and value.get("request_sha256") == digest(query)
    )
    sandbox.response(
        {
            **{k: v for k, v in value.items() if k != "target"},
            "profile": sandbox.PROFILE,
            "request_sha256": digest(bound),
        },
        bound,
    )
    b = value["target"]["binding"]
    member = value["member"]
    permission.check(member["namespace"] == b["namespace"])
    permission.check(member["node"] == b["nodes"][query["reference"]["rank"]])
    permission.check(member["runtime_class"] == b["runtime_class"])
    permission.check(len(canonical(value)) <= 524288)
    return value
