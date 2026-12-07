"""Author independent operating templates; never rebase a retained packet.

Pure explicit facts -> the existing member compiler and pair preparation. No
discovery, token/TLS issuance, native owner, source registration or accountant.
Current admission must still establish original custody and authority.
"""

import base64
import json
from uuid import UUID

from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_daemon_process import image_store_config
from gpu_platform_agent.runtime_device_plugin_environment import independent_environment
from gpu_platform_agent.runtime_host_cri_custody import PROFILE as CRI_CUSTODY
from gpu_platform_agent.runtime_member_compile import prepare_template
from gpu_platform_agent.runtime_member_sandbox_policy import CONTROLLER_PROFILE
from gpu_platform_contracts.planning import plan_workload
from gpu_platform_contracts.serving_gateway import TLS_ROOT
from gpu_platform_contracts.serving_placements import ServingPlacementProfile
from gpu_platform_contracts.user_serving import UserServingDraft
from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import shape
from gpu_platform_evidence.runtime_cri_policy import guaranteed_resources, user_kubelet_fields

from scripts import prepare_original_native_inputs as preparation
from scripts import prepare_runtime_native_mounts as compute
from scripts.runtime_original_native_frame import selected_primary_socket

PROFILE = "gpu-platform-original-native-template-authoring/v1"
SCOPED_INPUT = "gpu-platform-native-scope-input/v1"


def check(value):
    if not value:
        raise ValueError("OriginalNativeTemplateAuthoringRejected")


def bind_reviewed_attempts(source, request, allocations):
    """Join installation inputs to one two-node request before compiling a new pair."""
    value = json.loads(canonical(source))
    preparation.public_only(value)
    observations = value.pop("cri_socket_observations", None)
    shape(value, "profile rows nodes")
    shape(request, "deployment_id scope_id cluster_uid namespace_uid nodes attempts")
    check(value["profile"] == SCOPED_INPUT and len(value["rows"]) == len(value["nodes"]) == 2)
    check({row["name"] for row in value["rows"]} == set(value["nodes"]))
    if observations is not None:
        check(type(observations) is dict and set(observations) == set(value["nodes"]))
        for field in ("pod_uid", "job_uid"):
            ids = [item[field] for item in observations.values()]
            check(len(set(ids)) == 2 and all(str(UUID(v)) == v for v in ids))
    node_ids = {node["target"]["node_uid"] for node in value["nodes"].values()}
    check(
        len(node_ids) == 2
        and node_ids == set(request["nodes"]) == set(request["attempts"]) == set(allocations)
    )
    ids = [*request["attempts"].values(), *allocations.values()]
    check(len(set(request["attempts"].values())) == 2)
    check(all(isinstance(i, str) and str(UUID(i)) == i for i in ids))
    for row in value["rows"]:
        node = value["nodes"][row["name"]]
        target = node["target"]
        uid = target["node_uid"]
        runtime = node["placement"]["runtime"]
        check(node["placement"]["deployment_id"] == request["deployment_id"])
        check(runtime["scope_id"] == request["scope_id"])
        check(runtime["cluster_uid"] == target["cluster_uid"] == request["cluster_uid"])
        check(
            runtime["namespace"]["uid"] == target["trial_namespace_uid"] == request["namespace_uid"]
        )
        check(row["name"] == target["node"] and request["nodes"][uid] == target["boot_id"])
        if observations is not None:
            observation = observations[row["name"]]
            shape(observation, "attempt_id node_uid boot_id pin pod_uid job_uid")
            check(observation["node_uid"] == uid and observation["boot_id"] == target["boot_id"])
            check(observation["attempt_id"] == request["attempts"][uid])
            first = node["first"]
            check(first["primary_endpoint"] == "/run/k3s/containerd/containerd.sock")
            selection = selected_primary_socket(
                dict(
                    primary_endpoint=first["primary_endpoint"], primary_path_pin=observation["pin"]
                )
            )
            first["primary_path_pin"] = selection["pin"]
        check(
            node["native"]["server"] == target["server"]
            and node["native"]["ca_sha256"] == target["ca_sha256"]
        )
        check("template" not in node and "allocation_id" not in node["authoring"])
        for part in (row["expected"], row["plan"], node):
            check("attempt_id" not in part)
            part["attempt_id"] = request["attempts"][uid]
        node["authoring"]["allocation_id"] = allocations[uid]
    value["profile"] = PROFILE
    return value


def author_node(value, *, observed_at, remote_root=False, node_owned=False):
    """Replace the absent template with a newly authored six-key document.

    All layout, files, images, source/session, producer and infrastructure facts
    are independent inputs. No incoming template/member/CRI policy is accepted.
    The allocation-plan UUID is only the existing unreserved local plan ID;
    no Group, Pod, reservation, lease, key or source identity is generated.
    """
    value = json.loads(canonical(value))
    preparation.public_only(value)
    check(type(value) is dict and "template" not in value)
    authored = value.pop("authoring")
    shape(
        authored,
        "draft allocation_id compute_policy plugin_flags infrastructure native_binary pods_directory pods_directory_pin sandbox_limits",
    )
    profile = ServingPlacementProfile.model_validate(value["placement"])
    runtime = profile.runtime.model_dump(mode="json")
    draft = UserServingDraft.model_validate(authored["draft"])
    spec = draft.spec.model_dump(mode="json")
    check(str(draft.spec.project_id) == str(profile.project_id))
    check(str(draft.spec.resources.pool_id) == str(profile.pool_id))
    check(plan_workload(draft.spec)["revision_sha256"] == runtime["revision_sha256"])
    first, inputs, target = value["first"], value["template_inputs"], value["target"]
    shape(inputs["resources"], "independent_facts")
    shape(
        inputs["kubelet_facts"],
        "version thermal_throttle_cpus cluster_dns cluster_domain host_searches selinux_enabled",
    )
    shape(authored["native_binary"], "path sha256")
    prefix, stage = first["prefix"], inputs["template_stage"]
    check(stage == prefix + "/state/first-input-policy")
    nodes = [n for n in runtime["nodes"] if n["uid"] == target["node_uid"]]
    check(len(nodes) == 1)
    node = nodes[0]
    check(node["architecture"] == target["architecture"])
    cpu, memory, gpu = (
        spec["resources"][k]
        for k in ("cpu_millicores_per_node", "memory_bytes_per_node", "gpu_per_node")
    )
    policy = authored["compute_policy"]
    check(policy["architecture"] == node["architecture"])
    check(policy["shm_size_bytes"] <= memory)
    mounts = compute.mounts(policy)  # Existing closed library/device policy.
    mapping = policy["mapping"]
    devices = [g[0] for g in mapping["gpus"]]
    check(gpu == len(devices) == 1)
    allocation_id = authored["allocation_id"]
    check(str(UUID(allocation_id)) == allocation_id)
    image, pause = inputs["application_image"], inputs["pause"]
    images = [i for i in spec["images"] if i["architecture"] == node["architecture"]]
    check(len(images) == 1 and image["reference"] == images[0]["reference"])
    check(image["architecture"] == pause["architecture"] == node["architecture"])
    check(pause["run_as_user"] == runtime["run_as_user"])
    check(pause["run_as_group"] == runtime["run_as_group"])
    resources = guaranteed_resources(cpu, memory, inputs["resources"]["independent_facts"])
    fields = user_kubelet_fields(
        inputs["kubelet_facts"]
        | dict(
            run_as_user=runtime["run_as_user"],
            run_as_group=runtime["run_as_group"],
            namespace=runtime["namespace"]["name"],
        )
    )
    layout = inputs["existing_runtime_layout"]

    def service(kind):
        directory = prefix + "/state/" + kind
        names = dict(
            directory=directory + "/ports",
            source_root=directory + "/sources",
            launch_root=directory + "/launches",
            bundle_root=directory + "/bundles",
        )
        return names | {key + "_pin": layout[path] for key, path in names.items()}

    source = inputs["source_inputs"]["allocation"]["source"]
    tls = profile.gateway.tls_server_name if profile.gateway and node["rank"] == 0 else None
    cdi = [dict(name="k8s.device-plugin.nvidia.com/gpu=" + devices[0])]
    cdi_policy: dict[str, str | bool] = dict(
        key_prefix="cdi.k8s.io/nvidia-device-plugin_",
        qualified_prefix="k8s.device-plugin.nvidia.com/gpu=",
    )
    if node["architecture"] == "arm64":
        cdi.append(dict(name="k8s.device-plugin.nvidia.com/mofed=all"))
        cdi_policy["mofed_metadata_only"] = True
    limits = authored["sandbox_limits"]
    shape(limits, "cpu_milli memory_bytes")
    execution = dict(
        profile="gpu-platform-current-member-host-execution/v1",
        bound_profile="gpu-platform-original-gpu-host-execution/v4",
        allocation_plan=dict(
            allocation_id=allocation_id, device_uuids=devices, gpu=gpu, cpu=cpu, memory=memory
        ),
        source=source,
        permission=source["transport"] | dict(token_file=stage + "/operator.token"),
        kubernetes=value["native"]
        | dict(
            ca_file=stage + "/kube-ca.pem",
            token_file=stage + "/kube.token",
            cluster_uid=runtime["cluster_uid"],
            namespace=runtime["namespace"]["name"],
            namespace_uid=runtime["namespace"]["uid"],
        ),
        native=dict(
            binary=authored["native_binary"]["path"],
            binary_sha256=authored["native_binary"]["sha256"],
            root=first["native_root"]["path"],
            root_pin=first["native_root"]["pin"],
            cri=CRINativeOptions(prefix + "/native", no_new_keyring=True, no_pivot=True).record(),
            anchor_sha256=first["files"]["anchor"]["sha256"],
        ),
        sandbox=dict(
            archive=pause["archive"],
            reference=pause["reference"],
            **limits,
            user={
                k: pause[k]
                for k in ("image_user", "run_as_user", "run_as_group", "supplemental_groups")
            },
            journal_directory=prefix + "/state/journal/sandbox",
            key_file=value["keys"]["keys"]["sandbox"]["path"],
            options_base64="",
            layout=service("sandbox"),
        ),
        gpu=dict(
            archive=image["archive"],
            runtime_environment=independent_environment(authored["plugin_flags"]),
            mapping=mapping,
            mounts=mounts,
            journal_directory=prefix + "/state/journal/gpu",
            key_file=value["keys"]["keys"]["gpu"]["path"],
            options_base64="",
            layout=service("gpu"),
        ),
        network=dict(
            directory=prefix + "/state/netns", directory_pin=layout[prefix + "/state/netns"]
        ),
        caller=first["caller"] | dict(shim_namespaces=first["original_manager"]["namespaces"]),
        rpc=dict(
            path=prefix + "/state/containerd.sock",
            parent_pin=layout[prefix + "/state"],
            timeout=30,
            sandbox_mode="current-member-and-approved-sandbox-opaque-v1",
            sandbox_opaque_base64="",
            create_mode="current-member-and-approved-opaque-v1",
            create_opaque_base64="",
            request_custody=CRI_CUSTODY,
            termination_mount=dict(
                profile="gpu-platform-current-kubelet-termination-file/v1",
                pods_directory=authored["pods_directory"],
                pods_directory_pin=authored["pods_directory_pin"],
            ),
            native_pod_mounts=dict(
                profile="runtime-original-pod-native-mounts/v1",
                daemon_root=inputs["image_store"]["root"],
                daemon_root_pin=inputs["image_store"]["root_pin"],
            ),
            cdi_annotations=cdi_policy,
            kubelet_annotations=dict(profile="gpu-platform-kubelet-api-local-annotations/v1"),
        ),
        protected_majors=sorted(
            {n["major"] for n in mapping["nodes"] if n["path"].startswith("/dev/nvidia")}
        ),
        infrastructure=authored["infrastructure"],
        operating_release=dict(
            profile="runtime-gpu-original-operating-source/v1",
            **inputs["source_inputs"]["operational_release"],
        ),
        sandbox_member_fields=dict(
            pod_log_root="/var/log/pods",
            cgroup_driver="systemd",
            controller_metadata=CONTROLLER_PROFILE,
        ),
        create_member_fields=dict(
            pods_directory=authored["pods_directory"],
            container_metadata="kubelet-v1.35",
            program_fields=dict(
                profile="runtime-actual-member-program-fields/v1", tls_server_name=tls
            ),
        ),
    )
    create = dict(
        linux=dict(resources=resources["create"], security_context=fields["create_security"]),
        mounts=fields["mounts"] + ([dict(container_path=TLS_ROOT, readonly=True)] if tls else []),
        CDI_devices=cdi,
    )
    raw = base64.b64decode(inputs["static_runtime_config_base64"], validate=True)
    document = dict(
        execution=execution,
        sandbox_config=dict(
            linux=dict(resources=resources["sandbox"], security_context=fields["sandbox_security"]),
            dns_config=fields["dns_config"],
        ),
        create_config=create,
        runtime_config_base64=base64.b64encode(
            image_store_config(raw, prefix, inputs["image_store"]["root"])
        ).decode(),
        prefix=prefix,
        handler=preparation.preparation_handler(runtime, node_owned=node_owned),
    )
    value["template"] = prepare_template(document, remote_root=remote_root)
    preparation.assemble_node(
        value, observed_at=observed_at, remote_root=remote_root, node_owned=node_owned
    )
    return value


def author_pair(value, *, observed_at, remote_root=False, host_relay=False, starter_subject=None):
    value = json.loads(canonical(value))
    shape(value, "profile rows nodes")
    check(value["profile"] == PROFILE)
    result = dict(
        profile=preparation.PROFILE,
        rows=value["rows"],
        nodes={
            name: author_node(
                node,
                observed_at=observed_at,
                remote_root=remote_root,
                node_owned=host_relay and starter_subject is not None,
            )
            for name, node in value["nodes"].items()
        },
    )
    preparation.assemble_pair(
        result,
        observed_at=observed_at,
        remote_root=remote_root,
        host_relay=host_relay,
        starter_subject=starter_subject,
    )
    return result
