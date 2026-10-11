"""Closed installer recipe -> actual admitted member residue, never a Run.

Only member identity/log/QoS strings and two central template annotations are
derived. Independent DNS/security/resources/mount/runtime policy is unchanged.
Caller MUST hold the same verified central preparation/Pod graph before/after;
this pure compiler grants no current/native/allocation/fence/return authority.
"""

from gpu_platform_evidence.node_observation import shape
from gpu_platform_evidence.runtime_cri_wire import message, sandbox_opaque_policy

from gpu_platform_agent.runtime_member_graph import metadata, projected
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_pod_quantity import quantity
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget

CENTRAL = frozenset({"gpu-platform.dev/revision", "gpu-platform.dev/deadline"})


def check(value):
    if not value:
        raise ValueError("RuntimeMemberSandboxPolicyRejected")


def recipe(value, raw):
    """No placeholders, selected Pod fields, incoming bytes, I/O or new profile."""
    shape(value, "pod_log_root cgroup_driver")
    check(value == {"pod_log_root": "/var/log/pods", "cgroup_driver": "systemd"})
    request = message("RunPodSandboxRequest").FromString(sandbox_opaque_policy(raw))
    config = request.config
    check(not config.labels and not config.hostname and not config.log_directory)
    check(not config.linux.cgroup_parent)
    check(not CENTRAL.intersection(config.annotations))
    return request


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
    check(projected(template["spec"]["containers"][0]["resources"], resources))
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
    check(api_annotations(m.get("annotations", {}), {"profile": PROFILE}) == expected)
    request.config.annotations.update(central)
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
