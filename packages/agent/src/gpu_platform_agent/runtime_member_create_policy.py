"""Bind approved Pod-root paths and optional first-Create metadata, no grant.

The original termination-file class remains responsible for its random leaf.
Other security/device/annotation/log/mount fields stay exact operator policy.
Caller holds the same current central preparation/Pod graph before and after.
"""

from gpu_platform_evidence.node_observation import shape
from gpu_platform_evidence.runtime_cri_wire import create_opaque_policy, message

from gpu_platform_agent.runtime_member_container_metadata import (
    OWNED,
    RECIPE,
    first_create_metadata,
)
from gpu_platform_agent.runtime_member_graph import metadata, projected
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_agent.runtime_termination_mount import declaration as termination_policy

PATHS = {"/tmp": "/volumes/kubernetes.io~empty-dir/scratch", "/etc/hosts": "/etc-hosts"}


def check(value):
    if not value:
        raise ValueError("RuntimeMemberCreatePolicyRejected")


def recipe(value, raw, termination, *, owner_uid=None):
    """Exact known root, predeclared mount options, no field overwrite or I/O."""
    shape(
        value,
        "pods_directory"
        + (" container_metadata" if type(value) is dict and "container_metadata" in value else "")
        + (" program_fields" if type(value) is dict and "program_fields" in value else ""),
    )
    check(value["pods_directory"] == "/var/lib/kubelet/pods")
    if "container_metadata" in value:
        check(value["container_metadata"] == RECIPE)
    policy = termination_policy(termination, owner_uid=owner_uid)
    check(policy["pods_directory"] == value["pods_directory"])
    request = message("CreateContainerRequest").FromString(create_opaque_policy(raw))
    if "container_metadata" in value:
        check(not request.config.log_path and not OWNED.intersection(request.config.annotations))
    mounts = {m.container_path: m for m in request.config.mounts}
    check(len(mounts) == len(request.config.mounts) and PATHS.keys() <= mounts.keys())
    check(all(mounts[path].host_path == "" for path in PATHS))
    # The compiler provides writable scratch and kubelet's writable hosts file.
    # Other flags remain byte-exact policy, not reset from the current Pod.
    check(all(not mounts[path].readonly for path in PATHS))
    if "program_fields" in value:
        from gpu_platform_agent.runtime_member_program_fields import recipe as program_recipe
        from gpu_platform_agent.runtime_program import TLS_ROOT

        program = program_recipe(value["program_fields"])
        selected = [m for p, m in mounts.items() if p == TLS_ROOT or p.startswith(TLS_ROOT + "/")]
        if program["tls_server_name"] is None:
            check(not selected)
        else:
            check(len(selected) == 1 and selected[0].container_path == TLS_ROOT)
            check(selected[0].readonly and not selected[0].host_path)
    return request


def compile_opaque(value, raw, termination, *, target, prepared, pod, pod_name):
    request = recipe(value, raw, termination)
    check(type(target) is SandboxMemberTarget and type(prepared) is PreparedRuntimeMember)
    check(prepared.target_sha256 == target.sha256)
    member = prepared.record()
    check(member["group_id"] == target.group_id)
    check(member["namespace"] == target.binding.namespace.model_dump(mode="json"))
    check(member["node"] == target.binding.nodes[target.rank].model_dump(mode="json"))
    m = metadata(pod, "v1", "Pod", target.binding.namespace.name)
    check(m["name"] == pod_name and m["uid"] == target.pod_uid)
    spec, template = pod["spec"], member["template"]["spec"]
    check(spec["nodeName"] == member["node"]["name"])
    check(not spec.get("hostNetwork") and not spec.get("hostPID") and not spec.get("hostIPC"))
    check(not spec.get("initContainers") and not spec.get("ephemeralContainers"))
    check(not spec.get("hostAliases"))
    check(len(spec["containers"]) == 1 and spec["containers"][0]["name"] == "engine")
    container = spec["containers"][0]
    check(projected(template["containers"][0]["volumeMounts"], container["volumeMounts"]))
    check(projected({"volumes": template["volumes"]}, {"volumes": spec["volumes"]}))
    mounts = [m for m in container["volumeMounts"] if m["mountPath"] == "/tmp"]
    check(len(mounts) == 1 and mounts[0] == {"name": "scratch", "mountPath": "/tmp"})
    check(all(m["mountPath"] != "/etc/hosts" for m in container["volumeMounts"]))
    volumes = [v for v in spec["volumes"] if v["name"] == "scratch"]
    check(len(volumes) == 1 and set(volumes[0]) == {"name", "emptyDir"})
    check(set(volumes[0]["emptyDir"]) == {"medium", "sizeLimit"})
    check(volumes[0]["emptyDir"]["medium"] == "Memory")
    if "container_metadata" in value:
        log, annotations = first_create_metadata(template, spec, m)
        request.config.log_path = log
        request.config.annotations.update(annotations)
    # These are exact comparison paths, not opened objects or host authority.
    for mount in request.config.mounts:
        if mount.container_path in PATHS:
            mount.host_path = (
                value["pods_directory"] + "/" + target.pod_uid + PATHS[mount.container_path]
            )
    if "program_fields" in value:
        from gpu_platform_agent.runtime_member_program_fields import materialize

        fields = materialize(
            value["program_fields"], target=target, prepared=prepared, pod=pod, pod_name=pod_name
        )
        for approved in fields["mounts"]:
            selected = next(
                m for m in request.config.mounts if m.container_path == approved["destination"]
            )
            check(selected.readonly and not selected.host_path)
            selected.host_path = approved["source"]
    return create_opaque_policy(request.SerializeToString(deterministic=True))
