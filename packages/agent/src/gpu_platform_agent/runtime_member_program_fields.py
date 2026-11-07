"""Explicit actual-member LWS/TLS recipe, never incoming CRI or native authority.

Caller MUST bracket this pure materialization with the original central current
preparation and actual Pod/LWS owner graph. No Secret GET/bytes, IO or new grant.
"""

import json
from uuid import UUID

from gpu_platform_contracts.serving_gateway import TLS_ROOT
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import shape

from gpu_platform_agent.runtime_member_graph import metadata, projected
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_program import TLS_NAMES, leader_tls_environment, leader_tls_mount
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget

PROFILE = "runtime-actual-member-program-fields/v1"
LWS_NAMES = frozenset({"LWS_LEADER_ADDRESS", "LWS_WORKER_INDEX", "LWS_GROUP_SIZE"})


def check(value):
    if not value:
        raise ValueError("RuntimeMemberProgramFieldsRejected")


def recipe(value):
    value = json.loads(canonical(value))
    shape(value, "profile tls_server_name")
    check(value["profile"] == PROFILE)
    if value["tls_server_name"] is not None:
        leader_tls_environment(value["tls_server_name"])
    return value


def independent(value):
    """No fake future values or overwritten policy; ordinary inputs stay closed."""
    policy = recipe(value["create_member_fields"]["program_fields"])
    gpu = value["gpu"]
    check(not (LWS_NAMES | TLS_NAMES) & gpu["runtime_environment"].keys())
    for mount in gpu["mounts"]:
        check(
            mount["destination"] != TLS_ROOT and not mount["destination"].startswith(TLS_ROOT + "/")
        )
        check("/volumes/kubernetes.io~secret/serving-tls" not in mount["source"])
    return policy


def materialize(value, *, target, prepared, pod, pod_name):
    """Only the exact approved template + already graph-verified actual Pod.

    Ordinal group0/two ranks use the existing compiler's shared headless Service.
    No Kubernetes expansions, Secret resolution, extra env or mount adoption.
    """
    policy = recipe(value)
    check(type(target) is SandboxMemberTarget and type(prepared) is PreparedRuntimeMember)
    check(len(target.binding.nodes) == 2)
    check(prepared.target_sha256 == target.sha256)
    member = prepared.record()
    check(member["group_id"] == target.group_id)
    check(member["namespace"] == target.binding.namespace.model_dump(mode="json"))
    check(member["node"] == target.binding.nodes[target.rank].model_dump(mode="json"))
    check(digest(member["template"]) == member["template_sha256"])
    m = metadata(pod, "v1", "Pod", target.binding.namespace.name)
    check(m["name"] == pod_name and m["uid"] == target.pod_uid)
    spec, template = pod["spec"], member["template"]["spec"]
    check(spec["nodeName"] == member["node"]["name"])
    check(len(spec["containers"]) == len(template["containers"]) == 1)
    actual, approved = spec["containers"][0], template["containers"][0]
    check(actual["name"] == approved["name"] == "engine")
    expected = {}
    for item in approved.get("env", []):
        check(item["name"] not in expected and item["name"] not in LWS_NAMES)
        expected[item["name"]] = item
    tls = (
        {}
        if policy["tls_server_name"] is None
        else leader_tls_environment(policy["tls_server_name"])
    )
    check(not tls or target.rank == 0)
    check({k for k in expected if k in TLS_NAMES} == tls.keys())
    check(all(expected[k] == {"name": k, "value": v} for k, v in tls.items()))
    env = {}
    for item in actual.get("env", []):
        name = item["name"]
        check(name not in env)
        env[name] = item
        check(name in LWS_NAMES or name in expected and item == expected[name])
    check(env.keys() == expected.keys() | LWS_NAMES)
    lws = "gp-group-" + UUID(target.group_id).hex
    fields = dict(
        LWS_LEADER_ADDRESS=lws + "-0." + lws + "." + target.binding.namespace.name,
        LWS_WORKER_INDEX=str(target.rank),
        LWS_GROUP_SIZE="2",
    )
    check(all(env[k] == {"name": k, "value": v} for k, v in fields.items()))
    check(projected(template.get("volumes", []), spec.get("volumes", []), ("volumes",)))
    check(projected(approved.get("volumeMounts", []), actual.get("volumeMounts", [])))
    volume = [v for v in template.get("volumes", []) if v["name"] == "serving-tls"]
    mounts = [
        v
        for v in approved.get("volumeMounts", [])
        if v["mountPath"] == TLS_ROOT
        or v["mountPath"].startswith(TLS_ROOT + "/")
        or v["name"] == "serving-tls"
    ]
    if tls:
        check(mounts == [dict(name="serving-tls", mountPath=TLS_ROOT, readOnly=True)])
        check(len(volume) == 1 and set(volume[0]) == {"name", "secret"})
        secret = volume[0]["secret"]
        check(set(secret) == {"secretName", "optional", "defaultMode", "items"})
        check(type(secret["secretName"]) is str and bool(secret["secretName"]))
        check(
            secret["optional"] is False
            and type(secret["defaultMode"]) is int
            and secret["defaultMode"] == 0o440
        )
        check(secret["items"] == [dict(key=k, path=k) for k in ("tls.crt", "tls.key", "ca.crt")])
    else:
        check(not mounts and not volume)
    return dict(environment=fields | tls, mounts=[leader_tls_mount(target.pod_uid)] if tls else [])
