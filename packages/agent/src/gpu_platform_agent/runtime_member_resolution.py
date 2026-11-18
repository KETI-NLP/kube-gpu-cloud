"""Resolve current admitted values before the official first host startup.

No discovery, journal, source enrollment, native grant or accounting mutation.
Pod/node/boot selectors remain independently checked by the existing owners.
"""

import base64
import json
import os
from dataclasses import asdict

from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_allocation as allocation
from gpu_platform_evidence import runtime_member_resolution as contract
from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_host_execution import (
    DEFERRED_CREATE,
    DEFERRED_RUN,
    INFRASTRUCTURE_PROFILE,
    OPERATING_PROFILE,
    RELEASE_PROFILE,
    _independent_inputs,
    check,
    inputs,
)
from gpu_platform_agent.runtime_gpu_host_execution import (
    PROFILE as EXECUTION_PROFILE,
)
from gpu_platform_agent.runtime_member_graph import OriginalMemberGraph
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote, permission_origin

PROFILE = "gpu-platform-current-member-host-execution/v1"
PLAN_FIELDS = "allocation_id device_uuids gpu cpu memory"


def declaration(value):
    return _declaration(value, identity_pending=False)


def independent_declaration(value, *, remote_root=False):
    """Deny-only preparation without selector/Pod name; no runtime accepts this.

    No member lookup, generated/future identity, binding/attempt/time or IO.
    Completing with an actual selector still uses the original declaration and
    all central/graph/effect-time checks. Bound/Owned decoders are unchanged.
    """
    check(type(remote_root) is bool)
    return _declaration(value, identity_pending=True, owner_uid=0 if remote_root else None)


def _declaration(value, *, identity_pending, owner_uid=None):
    value = json.loads(canonical(value))
    check(type(value) is dict and len(canonical(value)) <= 1048576)
    check(value.get("profile") == PROFILE)
    bound = value["bound_profile"]
    check(bound in {EXECUTION_PROFILE, INFRASTRUCTURE_PROFILE, RELEASE_PROFILE, OPERATING_PROFILE})
    shape(
        value,
        "profile bound_profile allocation_plan source permission kubernetes native sandbox gpu network caller rpc protected_majors"
        + ("" if identity_pending else " member_selector")
        + (
            " infrastructure"
            if bound in {INFRASTRUCTURE_PROFILE, RELEASE_PROFILE, OPERATING_PROFILE}
            else ""
        )
        + (" driver release_sources" if bound == RELEASE_PROFILE else "")
        + (" operating_release" if bound == OPERATING_PROFILE else "")
        + (" sandbox_member_fields" if "sandbox_member_fields" in value else "")
        + (" create_member_fields" if "create_member_fields" in value else "")
        + (" target_driver_observation" if "target_driver_observation" in value else "")
        + (" gsp_origin_observation" if "gsp_origin_observation" in value else "")
        + (" rm_history_observation" if "rm_history_observation" in value else "")
        + (" gsp_observer" if "gsp_observer" in value else "")
        + (" observation_control" if "observation_control" in value else "")
        + (" operating_control" if "operating_control" in value else ""),
        # The only optional authoring recipe resolves before writable startup.
        # Full bound execution never accepts this field.
    )
    if bound == OPERATING_PROFILE:
        from gpu_platform_agent.runtime_gpu_operating_sources import inputs as operating_inputs

        operating_inputs(value["operating_release"], owner_uid=owner_uid)
        # Same closed v4 declaration as bound execution; no physical-mode
        # fallback or optional observation hooks during independent authoring.
        check(
            not any(
                k in value
                for k in (
                    "target_driver_observation",
                    "gsp_origin_observation",
                    "rm_history_observation",
                    "gsp_observer",
                    "observation_control",
                )
            )
        )
    if "target_driver_observation" in value:
        from gpu_platform_evidence.runtime_target_driver import PROFILES as TARGET_DRIVERS

        check(
            type(value["target_driver_observation"]) is str
            and value["target_driver_observation"] in TARGET_DRIVERS
        )
    if not identity_pending:
        contract.selector(value["member_selector"])
    from gpu_platform_agent.runtime_gsp_origin import opt_in

    opt_in(value)
    from gpu_platform_agent.runtime_operating_control import opt_in as operating_control

    operating_control(value)
    shape(value["allocation_plan"], PLAN_FIELDS)
    allocation.resource_plan(value["allocation_plan"])
    rpc = value["rpc"]
    check(rpc.get("sandbox_mode") == DEFERRED_RUN and rpc.get("create_mode") == DEFERRED_CREATE)
    from gpu_platform_agent.runtime_host_cri_custody import PROFILE as CUSTODY_PROFILE

    check(rpc.get("request_custody") == CUSTODY_PROFILE)
    mapping, *_ = (
        _independent_inputs(value, pod_uid=None, identity_pending=True, owner_uid=owner_uid)
        if identity_pending
        else _independent_inputs(value, pod_uid=value["member_selector"]["pod_uid"])
    )
    # SAME original caller predicate only for NEW member resolution. Keep the
    # shared bound/Owned decoder unchanged: metadata recovery is not admission.
    from gpu_platform_agent.runtime_cri_peer import _caller_policy

    caller = value["caller"]
    _caller_policy(caller["caller_executable_sha256"], tuple(caller["argv_prefix"]))
    if "sandbox_member_fields" in value:
        from gpu_platform_evidence.runtime_kubelet_annotations import policy as annotation_policy

        from gpu_platform_agent.runtime_member_sandbox_policy import recipe

        annotation_policy(rpc.get("kubelet_annotations"))
        recipe(value["sandbox_member_fields"], base64.b64decode(rpc["sandbox_opaque_base64"]))
    if "create_member_fields" in value:
        from gpu_platform_agent.runtime_member_create_policy import recipe as create_recipe

        create_recipe(
            value["create_member_fields"],
            base64.b64decode(rpc["create_opaque_base64"]),
            rpc.get("termination_mount"),
            owner_uid=owner_uid,
        )
        if "program_fields" in value["create_member_fields"]:
            from gpu_platform_agent.runtime_member_program_fields import independent

            independent(value)
    scope = asdict(mapping.scope)
    if not identity_pending:
        selector = value["member_selector"]
        check(scope == {key: selector[key] for key in scope})
    check(value["kubernetes"]["cluster_uid"] == scope["cluster_uid"])
    if bound in {INFRASTRUCTURE_PROFILE, RELEASE_PROFILE, OPERATING_PROFILE}:
        from gpu_platform_evidence.runtime_gpu_infrastructure import declaration as participants

        participants(value["infrastructure"])
        check(value["infrastructure"]["scope"] == scope)
        check(
            all(
                pair[0] in value["protected_majors"]
                for member in value["infrastructure"]["participants"]
                for pair in member["devices"]
            )
        )
    if bound == RELEASE_PROFILE:
        from gpu_platform_evidence.runtime_gpu_driver import declaration as driver

        from gpu_platform_agent.runtime_gpu_release_sources import inputs as release_inputs

        driver(value["driver"])
        check(value["driver"]["scope"] == scope)
        release_inputs(value["release_sources"])
    permission = value["permission"]
    shape(
        permission,
        "server token_file ca_file ca_sha256"
        + (" connect_address" if "connect_address" in permission else ""),
    )
    permission_origin(permission["server"])
    check(permission["server"].startswith("https://"))
    sha(permission["ca_sha256"])
    source = value["source"]["transport"]
    check(all(permission[key] == source[key] for key in ("server", "ca_file", "ca_sha256")))
    check(permission.get("connect_address") == source.get("connect_address"))
    check(permission["token_file"] != source["token_file"])
    return value


def bind_execution(value, remote, *, current):
    """Legacy exact policy, or explicitly approved actual-member field recipe.

    Resolve the closed recipe before writable startup, never from incoming CRI.
    Independent runtime fields stay immutable; all existing admission gates stay.
    """
    value = declaration(value)
    check(type(remote) is RuntimePermissionRemote and callable(current))
    target, prepared = remote.resolve_member(value["member_selector"], current=current)
    bound = {
        key: item
        for key, item in value.items()
        if key
        not in {
            "profile",
            "bound_profile",
            "member_selector",
            "allocation_plan",
            "sandbox_member_fields",
            "create_member_fields",
        }
    }
    bound.update(
        profile=value["bound_profile"],
        binding=target.binding.model_dump(mode="json"),
        start_before=target.start_before.isoformat(),
        allocation_plan={
            **value["allocation_plan"],
            "group_id": target.group_id,
            "attempt_id": str(target.binding.attempt_id),
            "generation": target.generation,
            "rank": target.rank,
            "node_uid": target.scope.node_uid,
            "boot_id": target.boot_id,
            "pod_uid": target.pod_uid,
        },
    )
    result = inputs(bound)
    current()
    # Point-in-time identity review before host effects, not a creation lease.
    # Original execution preparation repeats central/graph/native checks under
    # its actual creator lease later. No synthetic receipt or CID is accepted.
    upstream = KubernetesHTTPS(result["kubernetes"])
    graph = OriginalMemberGraph(target, prepared, upstream)
    before = graph.before_store(result["rpc"]["pod_name"])
    current()
    fresh = remote.prepare_member(target, current=current)
    check(fresh == prepared)
    after = graph.before_store(result["rpc"]["pod_name"])
    current()
    if "sandbox_member_fields" in value or "create_member_fields" in value:
        from gpu_platform_agent.runtime_member_requests import pod_view

        pod = json.loads(before)
        check(pod_view(pod) == pod_view(json.loads(after)))
        member_fields = dict(
            target=target, prepared=fresh, pod=pod, pod_name=result["rpc"]["pod_name"]
        )
        program_fields = value.get("create_member_fields", {}).get("program_fields")
        if program_fields is not None:
            from gpu_platform_agent.runtime_member_program_fields import materialize

            fields = materialize(program_fields, **member_fields)
            result["gpu"]["runtime_environment"].update(fields["environment"])
            result["gpu"]["mounts"].extend(fields["mounts"])
        if "sandbox_member_fields" in value:
            from gpu_platform_agent.runtime_member_sandbox_policy import compile_opaque

            raw = compile_opaque(
                value["sandbox_member_fields"],
                base64.b64decode(result["rpc"]["sandbox_opaque_base64"]),
                **member_fields,
            )
            result["rpc"]["sandbox_opaque_base64"] = base64.b64encode(raw).decode()
        if "create_member_fields" in value:
            from gpu_platform_agent.runtime_member_create_policy import (
                compile_opaque as create_opaque,
            )

            raw = create_opaque(
                value["create_member_fields"],
                base64.b64decode(result["rpc"]["create_opaque_base64"]),
                result["rpc"]["termination_mount"],
                **member_fields,
            )
            result["rpc"]["create_opaque_base64"] = base64.b64encode(raw).decode()
        current()
        result = inputs(result)
        if program_fields is not None:
            check(remote.prepare_member(target, current=current) == fresh)
            check(
                pod_view(pod) == pod_view(json.loads(graph.before_store(result["rpc"]["pod_name"])))
            )
            current()
    return result


def resolve_startup(raw, custody, command):
    """Official whole command prelude. All resolution precedes writable host I/O.

    Legacy inspection/startup is unchanged. Unresolved inspection is denied:
    offline metadata inspection never silently sends operator credentials.
    """
    from gpu_platform_agent.authority_relay import AuthorityRemote, read_token
    from gpu_platform_agent.runtime_gpu_host_environment import PROFILE as HOST_PROFILE
    from gpu_platform_agent.runtime_gpu_host_plan import identity
    from gpu_platform_agent.runtime_host_owned_command import _Custody

    check(type(custody) is _Custody)
    value = json.loads(canonical(raw))
    startup = value.get("startup", {})
    host_view = startup.get("profile") == HOST_PROFILE
    if host_view:
        startup = startup.get("startup", {})
    execution = startup.get("execution")
    if type(execution) is not dict or execution.get("profile") != PROFILE:
        return value
    check(command in {"--serve-kubelet", "--check-kubelet", "activate-checked"})
    execution = declaration(execution)
    # Hold the actual pre-entry SELF incarnation. Host cgroup-view entry may
    # legitimately change its visible cgroup path; the official command still
    # requires the FULL declared actor after that approved entry, before S1.
    original = ShimIdentity.inspect_kernel(os.getpid())
    declared = identity(value["actor"])
    keys = set(asdict(original)) - ({"cgroup"} if host_view else set())
    check(all(getattr(original, k) == getattr(declared, k) for k in keys))
    check(execution["member_selector"]["boot_id"] == original.boot_id)
    with KernelProcessHandle(original) as handle:

        def current():
            custody.current()
            check(handle.inspect() == original)

        permission = execution["permission"]
        kube = execution["kubernetes"]
        for config in (permission, kube):
            custody.retain(config["token_file"], 16384)
            custody.retain(config["ca_file"], 1048576, private=False)
        current()
        remote = RuntimePermissionRemote(
            AuthorityRemote(
                "allocation",
                permission["server"],
                read_token(permission["token_file"]),
                ca_file=permission["ca_file"],
                ca_sha256=permission["ca_sha256"],
                **(
                    {"connect_address": permission["connect_address"]}
                    if "connect_address" in permission
                    else {}
                ),
            )
        )
        startup["execution"] = bind_execution(execution, remote, current=current)
        current()
    return value
