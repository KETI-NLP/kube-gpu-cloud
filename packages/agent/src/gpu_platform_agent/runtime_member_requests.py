"""Deny-only central template/current Pod -> original full CRI request check.

No packet compiler, secret output, placeholder CID, owner, allocation/fence,
source, provider, journal or accounting. Existing native/program gates remain.
"""

from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_wire import create_template, sandbox_request

from gpu_platform_agent.runtime_device_plugin_environment import controls
from gpu_platform_agent.runtime_member_graph import metadata, projected
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_pod_quantity import quantity
from gpu_platform_agent.runtime_provision import pod_literal, resolved_member_environment
from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget


class RuntimeMemberRequestError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalMemberRequestRejected")


def check(value):
    if not value:
        raise RuntimeMemberRequestError()


def pod_view(pod):
    """All request-relevant metadata/spec; no status/resourceVersion grant."""
    m = pod["metadata"]
    return canonical(
        {
            "metadata": {
                key: m.get(key)
                for key in (
                    "name",
                    "namespace",
                    "uid",
                    "labels",
                    "annotations",
                    "ownerReferences",
                    "deletionTimestamp",
                    "deletionGracePeriodSeconds",
                )
            },
            "spec": pod["spec"],
        }
    )


def validate_sandbox_request(target, prepared, pod, sandbox_raw, *, kubelet_annotations=None):
    """Same central/current Pod projection BEFORE CPU Run; no future Create.

    Caller holds the original graph/creation lease and independently validates
    the application image. This is not program approval for a later GPU Create.
    """
    try:
        check(type(target) is SandboxMemberTarget and type(prepared) is PreparedRuntimeMember)
        check(prepared.target_sha256 == target.sha256)
        member = prepared.record()
        check(member["group_id"] == target.group_id)
        check(member["namespace"] == target.binding.namespace.model_dump(mode="json"))
        check(member["node"] == target.binding.nodes[target.rank].model_dump(mode="json"))
        m = metadata(pod, "v1", "Pod", target.binding.namespace.name)
        check(m["uid"] == target.pod_uid and not m.get("deletionTimestamp"))
        spec, expected = pod["spec"], member["template"]["spec"]
        check(spec["nodeName"] == member["node"]["name"])
        check(len(spec["containers"]) == len(expected["containers"]) == 1)
        container, approved = spec["containers"][0], expected["containers"][0]
        check(container["name"] == approved["name"] == "engine")
        for key in (
            "image",
            "command",
            "args",
            "workingDir",
            "resources",
            "securityContext",
            "volumeMounts",
        ):
            check(
                projected(
                    {"containers": [{key: approved[key]}]}, {"containers": [{key: container[key]}]}
                )
            )
        check(spec.get("enableServiceLinks") is False and not container.get("envFrom"))
        runtime = target.binding.runtime_class
        check(runtime is not None)
        sandbox = sandbox_request(
            sandbox_raw,
            pod_name=m["name"],
            pod_uid=target.pod_uid,
            namespace=target.binding.namespace.name,
            runtime_handler=runtime.handler,
        )
        identity = {
            "io.kubernetes.pod.name": m["name"],
            "io.kubernetes.pod.namespace": m["namespace"],
            "io.kubernetes.pod.uid": m["uid"],
        }
        check(dict(sandbox.config.labels) == m.get("labels", {}) | identity)
        annotations, current = dict(sandbox.config.annotations), m.get("annotations", {})
        if kubelet_annotations is not None:
            from gpu_platform_evidence.runtime_kubelet_annotations import (
                api_annotations,
                runtime_annotations,
            )

            annotations = runtime_annotations(annotations, kubelet_annotations)
            current = api_annotations(current, kubelet_annotations)
        check(annotations == current)
        return member, m, spec, expected, container, approved, runtime, sandbox, identity
    except Exception:
        raise RuntimeMemberRequestError() from None


def validate_requests(
    target,
    prepared,
    pod,
    sandbox_raw,
    template_raw,
    runtime_environment,
    *,
    api,
    application_image=None,
    kubelet_annotations=None,
):
    """Only AFTER the SAME original graph/preparation validates this Pod.

    Runtime-only opaque fields remain independently operator-approved exact
    full wire; this does not derive them, rewrite requests, or grant native IO.
    """
    try:
        member, m, spec, expected, container, approved, runtime, sandbox, identity = (
            validate_sandbox_request(
                target, prepared, pod, sandbox_raw, kubelet_annotations=kubelet_annotations
            )
        )
        create = create_template(
            template_raw,
            sandbox_raw=sandbox_raw,
            pod_uid=target.pod_uid,
            namespace=target.binding.namespace.name,
            runtime_handler=runtime.handler,
            uid=target.binding.run_as_user,
            gid=target.binding.run_as_group,
        )
        config = create.config
        check(dict(config.labels) == identity | {"io.kubernetes.container.name": "engine"})
        reference = container["image"]
        # Kubelet supplies the resolved runtime ID separately from the user's
        # reference. Neither CRI field is image/content authority on its own.
        check(config.image.user_specified_image in {"", reference})
        if application_image is not None:
            check(type(application_image) is SandboxImageApproval)
            application_image.current()
            check(application_image.reference == reference)
            check(application_image.architecture == member["node"]["architecture"])
        if config.image.image != reference:
            check(application_image is not None)
            check(config.image.user_specified_image == reference)
            check(config.image.image == "sha256:" + application_image.config_sha256)
        check(list(config.command) == [pod_literal(v) for v in container["command"]])
        check(list(config.args) == [pod_literal(v) for v in container["args"]])
        check(config.working_dir == container["workingDir"])
        security = spec["securityContext"] | container["securityContext"]
        check(security["runAsUser"] == target.binding.run_as_user)
        check(security["runAsGroup"] == target.binding.run_as_group)
        check(security.get("privileged", False) is False)
        check(
            security.get("allowPrivilegeEscalation") is False
            and security.get("readOnlyRootFilesystem") is True
        )
        check(security.get("capabilities") == {"drop": ["ALL"]})
        check(list(config.linux.security_context.capabilities.drop_capabilities) == ["ALL"])
        resources = container["resources"]
        for kind in ("requests", "limits"):
            check(resources[kind].keys() == approved["resources"][kind].keys())
        check(resources["requests"].keys() == resources["limits"].keys())
        check(
            all(
                quantity(resources["requests"][k]) == quantity(resources["limits"][k])
                for k in resources["limits"]
            )
        )
        cpu, memory = (
            quantity(resources["limits"]["cpu"]) * 1000,
            quantity(resources["limits"]["memory"]),
        )
        check(cpu.denominator == memory.denominator == 1 and cpu > 0 and memory > 0)
        check(
            config.linux.resources.cpu_period == 100000
            and config.linux.resources.cpu_quota == int(cpu) * 100
        )
        check(config.linux.resources.memory_limit_in_bytes == int(memory))
        env = resolved_member_environment(api, target, container)
        check(type(runtime_environment) is dict)
        for key in ("LWS_LEADER_ADDRESS", "LWS_WORKER_INDEX", "LWS_GROUP_SIZE"):
            check(key in env and env[key] == runtime_environment[key])
        check(env["LWS_WORKER_INDEX"] == str(target.rank) and env["LWS_GROUP_SIZE"] == "2")
        from gpu_platform_agent.runtime_program import tls_environment

        check(
            tls_environment(env, target.rank) == tls_environment(runtime_environment, target.rank)
        )
        # Exact trusted manager inputs also enter ServingProgram/OCI. Never
        # infer controls from this request or overwrite centrally approved env.
        declared_controls = controls(runtime_environment)
        check(not env.keys() & declared_controls.keys())
        env = env | declared_controls
        received = {v.key: v.value for v in config.envs}
        check(len(received) == len(config.envs) and received == env)
        mounts = {v.container_path: v for v in config.mounts}
        check(len(mounts) == len(config.mounts))
        declared = {v["mountPath"]: v for v in container["volumeMounts"]}
        check(len(declared) == len(container["volumeMounts"]))
        runtime_mounts = {
            "/etc/hosts",
            "/etc/hostname",
            "/etc/resolv.conf",
            container.get("terminationMessagePath", "/dev/termination-log"),
        }
        check(declared.keys() <= mounts.keys() <= declared.keys() | runtime_mounts)
        for path, mount in declared.items():
            check(type(mount.get("readOnly", False)) is bool)
            check(mounts[path].readonly is mount.get("readOnly", False))
        # Host path/content, DNS/CNI, device/image/final OCI and opaque runtime
        # annotations stay original operator/native checks, never metadata proof.
    except Exception:
        raise RuntimeMemberRequestError() from None
