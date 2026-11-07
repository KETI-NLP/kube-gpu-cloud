"""Closed installer recipe -> actual admitted member residue, never a Run.

Only member identity/log/QoS strings, central template annotations and explicitly
opted-in closed LWS/Volcano diagnostic metadata are derived. Independent
DNS/security/resources/mount/runtime policy is unchanged.
Caller MUST hold the same verified central preparation/Pod graph before/after;
this pure compiler grants no current/native/allocation/fence/return authority.
"""

import re
from uuid import UUID

from gpu_platform_evidence.node_observation import shape
from gpu_platform_evidence.runtime_cri_wire import message, sandbox_opaque_policy

from gpu_platform_agent.runtime_member_graph import metadata, projected
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_pod_quantity import quantity
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget

CENTRAL = frozenset({"gpu-platform.dev/revision", "gpu-platform.dev/deadline"})
CONTROLLER_PROFILE = "gpu-platform-lws-volcano-sandbox-metadata/v1"
LWS = "leaderworkerset.sigs.k8s.io/"
CONTROLLER = frozenset({LWS + "size", LWS + "leader-name", "scheduling.k8s.io/group-name"})


def check(value):
    if not value:
        raise ValueError("RuntimeMemberSandboxPolicyRejected")


def recipe(value, raw):
    """No placeholders, selected Pod fields, incoming bytes, I/O or new profile."""
    shape(
        value,
        "pod_log_root cgroup_driver"
        + (
            " controller_metadata" if type(value) is dict and "controller_metadata" in value else ""
        ),
    )
    check(value["pod_log_root"] == "/var/log/pods" and value["cgroup_driver"] == "systemd")
    if "controller_metadata" in value:
        check(value["controller_metadata"] == CONTROLLER_PROFILE)
    request = message("RunPodSandboxRequest").FromString(sandbox_opaque_policy(raw))
    config = request.config
    check(not config.labels and not config.hostname and not config.log_directory)
    check(not config.linux.cgroup_parent)
    check(not CENTRAL.intersection(config.annotations))
    if "controller_metadata" in value:
        check(not CONTROLLER.intersection(config.annotations))
    return request


def controller_annotations(target, metadata, pod_name):
    """Closed two-rank ordinal diagnostics from the already verified Pod graph.

    The revision is a bounded current controller label, NOT a policy/permission
    digest or approval. Exact before/after Pod and original owner-chain checks
    stay in member resolution. No extra annotation is ignored or adopted.
    """
    check(type(target) is SandboxMemberTarget and type(metadata) is dict)
    labels, annotations = metadata.get("labels", {}), metadata.get("annotations", {})
    lws = "gp-group-" + UUID(target.group_id).hex
    leader = lws + "-0"
    check(pod_name == (leader if target.rank == 0 else leader + "-1"))
    check(labels.get(LWS + "name") == lws)
    check(labels.get(LWS + "group-index") == "0")
    check(labels.get(LWS + "worker-index") == str(target.rank))
    revision = labels.get(LWS + "template-revision-hash")
    check(
        type(revision) is str
        and re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", revision) is not None
    )
    expected = {LWS + "size": "2", "scheduling.k8s.io/group-name": leader + "-" + revision}
    if target.rank == 1:
        expected[LWS + "leader-name"] = leader
    check({k: v for k, v in annotations.items() if k in CONTROLLER} == expected)
    return expected


def compile_opaque(value, raw, *, target, prepared, pod, pod_name):
    """Actual central/graph inputs only, kept outside all received CRI bytes."""
    request = recipe(value, raw)
    check(type(target) is SandboxMemberTarget and type(prepared) is PreparedRuntimeMember)
    check(prepared.target_sha256 == target.sha256)
    member = prepared.record()
    check(member["group_id"] == target.group_id)
    check(member["namespace"] == target.binding.namespace.model_dump(mode="json"))
    check(member["node"] == target.binding.nodes[target.rank].model_dump(mode="json"))
    m = metadata(pod, "v1", "Pod", target.binding.namespace.name)
    check(m["name"] == pod_name and m["uid"] == target.pod_uid)
    check(len(pod_name.encode()) <= 63)
    spec, template = pod["spec"], member["template"]
    check(spec["nodeName"] == member["node"]["name"])
    check(not spec.get("initContainers") and not spec.get("ephemeralContainers"))
    check(not spec.get("resources"))  # Original compiler uses per-container Guaranteed QoS.
    for key in ("hostNetwork", "hostPID", "hostIPC", "shareProcessNamespace", "setHostnameAsFQDN"):
        check(spec.get(key, False) is False)
    check(spec.get("hostname", pod_name) == pod_name)
    check(len(spec["containers"]) == 1 and spec["containers"][0]["name"] == "engine")
    resources = spec["containers"][0]["resources"]
    check(
        projected(
            template["spec"]["containers"][0]["resources"],
            resources,
            ("containers", 0, "resources"),
        )
    )
    for key in ("cpu", "memory"):
        check(0 < quantity(resources["requests"][key]) == quantity(resources["limits"][key]))
    labels = template["metadata"]["labels"]
    check(labels["gpu-platform.dev/group-attempt"] == target.group_id)
    check(labels["gpu-platform.dev/role"] == ("leader" if target.rank == 0 else "worker"))
    check(projected(labels, m["labels"]))
    central = template["metadata"]["annotations"]
    check(set(central) == CENTRAL)
    check(central["gpu-platform.dev/revision"] == target.binding.revision_sha256)
    check(central["gpu-platform.dev/deadline"] == target.binding.deadline.isoformat())
    # Only these two independently central-checked annotations are derived.
    # Arbitrary API/runtime annotations cannot approve themselves here.
    from gpu_platform_evidence.runtime_kubelet_annotations import PROFILE, api_annotations

    expected = dict(request.config.annotations) | central
    if "controller_metadata" in value:
        expected.update(controller_annotations(target, m, pod_name))
    check(api_annotations(m.get("annotations", {}), {"profile": PROFILE}) == expected)
    request.config.annotations.update(expected)
    identity = {
        "io.kubernetes.pod.name": pod_name,
        "io.kubernetes.pod.namespace": target.binding.namespace.name,
        "io.kubernetes.pod.uid": target.pod_uid,
    }
    request.config.labels.update(m["labels"] | identity)
    request.config.hostname = pod_name
    request.config.log_directory = (
        value["pod_log_root"]
        + "/"
        + target.binding.namespace.name
        + "_"
        + pod_name
        + "_"
        + target.pod_uid
    )
    request.config.linux.cgroup_parent = (
        "/kubepods.slice/kubepods-pod" + target.pod_uid.replace("-", "_") + ".slice"
    )
    return sandbox_opaque_policy(request.SerializeToString(deterministic=True))
