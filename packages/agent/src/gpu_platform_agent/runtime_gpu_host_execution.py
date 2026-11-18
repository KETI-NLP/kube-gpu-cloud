"""Closed original host execution wiring, never an incoming CRI provider.

Reuse original services, source, leases, native inputs and RPC clients. Retain
returned objects before subsequent IO; existing constructors own partial setup.
No auto retry, allocation/fence/Ready inference,
owned cleanup, new source/key/store/accountant or user-selected callback.
"""

import base64
import hashlib
import json
import os
import re
import stat
import threading
from dataclasses import asdict
from datetime import datetime
from urllib.parse import urlsplit

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_allocation as allocation
from gpu_platform_evidence import runtime_gpu_infrastructure as infrastructure_contract
from gpu_platform_evidence.node_observation import sha, shape, uuid
from gpu_platform_evidence.runtime_cri_wire import (
    MAX_WIRE,
    bind_create_template,
    create_opaque,
    create_opaque_policy,
    create_request,
    create_template,
    message,
    sandbox_opaque,
    sandbox_opaque_policy,
    sandbox_request,
)

from gpu_platform_agent.authority_relay import AuthorityRemote, read_token
from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.gpu_device_spec import GPUMap, approved_mounts
from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.pinned_https import literal_address
from gpu_platform_agent.runtime_allocation_source import RuntimeAllocationSource
from gpu_platform_agent.runtime_allocation_source import inputs as source_inputs
from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_gpu_create_rpc import OriginalGPUCreateRPC
from gpu_platform_agent.runtime_gpu_host_inputs import OriginalGPUHostNativeInputs
from gpu_platform_agent.runtime_gpu_infrastructure import OriginalGPUInfrastructure
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_sandbox_cni import OriginalSandboxCNI
from gpu_platform_agent.runtime_sandbox_host_reference import OriginalSandboxHostReferenceCapture
from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval
from gpu_platform_agent.runtime_sandbox_installation import OriginalSandboxInstaller
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxMemberTarget,
)
from gpu_platform_agent.runtime_sandbox_oci import SandboxOCIApproval
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin, OriginalSandboxRPC
from gpu_platform_agent.runtime_sandbox_service import (
    BundleParentPin,
    OriginalSandboxService,
    SandboxServiceLayout,
)
from gpu_platform_agent.runtime_sandbox_user import SandboxUserPolicy
from gpu_platform_agent.scoped_runc import DirectoryPin, path_parts
from gpu_platform_agent.scoped_runtime_guard import aware
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-original-gpu-host-execution/v1"
INFRASTRUCTURE_PROFILE = "gpu-platform-original-gpu-host-execution/v2"
RELEASE_PROFILE = "gpu-platform-original-gpu-host-execution/v3"
OPERATING_PROFILE = "gpu-platform-original-gpu-host-execution/v4"
DEFERRED_CREATE = "current-member-and-approved-opaque-v1"
DEFERRED_RUN = "current-member-and-approved-sandbox-opaque-v1"


class GPUHostExecutionError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalGPUHostExecutionRejected")


def check(value):
    if not value:
        raise GPUHostExecutionError()


def _bytes(value, maximum):
    check(type(value) is str)
    raw = base64.b64decode(value, validate=True)
    check(0 < len(raw) <= maximum and base64.b64encode(raw).decode() == value)
    return raw


def _opaque(value):
    check(type(value) is str)
    raw = base64.b64decode(value, validate=True)
    check(len(raw) <= MAX_WIRE and base64.b64encode(raw).decode() == value)
    return create_opaque_policy(raw)


def _sandbox_opaque(value):
    check(type(value) is str)
    raw = base64.b64decode(value, validate=True)
    check(len(raw) <= MAX_WIRE and base64.b64encode(raw).decode() == value)
    return sandbox_opaque_policy(raw)


def _pin(value, *, parent=False, owner_uid=None):
    shape(value, "device inode owner mode")
    check(all(type(v) is int and v >= 0 for v in value.values()))
    check(
        value["inode"] > 0 and value["owner"] == (os.getuid() if owner_uid is None else owner_uid)
    )
    check(stat.S_ISDIR(value["mode"]))
    if parent:
        return BundleParentPin(**value)
    check(stat.S_IMODE(value["mode"]) == 0o700)
    return DirectoryPin(**value)


def _layout(value, *, owner_uid=None):
    shape(
        value,
        "directory directory_pin source_root source_root_pin launch_root launch_root_pin bundle_root bundle_root_pin",
    )
    fields = {}
    for name in ("directory", "source_root", "launch_root", "bundle_root"):
        path_parts(value[name])
        fields[name] = value[name]
        fields[name + "_pin"] = _pin(
            value[name + "_pin"], parent=name == "bundle_root", owner_uid=owner_uid
        )
    check(
        len({fields[name] for name in ("directory", "source_root", "launch_root", "bundle_root")})
        == 4
    )
    return SandboxServiceLayout(**fields)


def _target(value):
    plan = value["allocation_plan"]
    return SandboxMemberTarget(
        WorkloadBinding.model_validate(value["binding"]),
        plan["group_id"],
        plan["generation"],
        plan["rank"],
        plan["boot_id"],
        plan["pod_uid"],
        datetime.fromisoformat(value["start_before"]),
    )


def _rpc_policy(target, raw):
    return dict(
        sandbox_raw=raw,
        pod_uid=target.pod_uid,
        namespace=target.binding.namespace.name,
        runtime_handler=target.binding.runtime_class.handler,
        uid=target.binding.run_as_user,
        gid=target.binding.run_as_group,
    )


def _rpc_inputs(rpc, *, pod_uid, device_uuids=None, identity_pending=False, owner_uid=None):
    """Pure original RPC policy checks; no member lookup, file or native I/O.

    A caller-selected Pod UID is only a deny-only declaration here. Actual
    central/graph and effect-time checks still bind the original member later.
    """
    try:
        check(type(identity_pending) is bool)
        if identity_pending:
            check(pod_uid is None and "pod_name" not in rpc)
            check(rpc.get("sandbox_mode") == DEFERRED_RUN)
            check(rpc.get("create_mode") == DEFERRED_CREATE)
        deferred = "create_mode" in rpc
        deferred_run = "sandbox_mode" in rpc
        shape(
            rpc,
            "path parent_pin timeout "
            + ("" if identity_pending else "pod_name ")
            + (
                "sandbox_mode sandbox_opaque_base64 "
                if deferred_run
                else "sandbox_request_base64 sandbox_request_sha256 "
            )
            + (
                "create_mode create_opaque_base64"
                if deferred
                else "create_template_base64 create_template_sha256"
            )
            + (" request_custody" if "request_custody" in rpc else "")
            + (" termination_mount" if "termination_mount" in rpc else "")
            + (" native_pod_mounts" if "native_pod_mounts" in rpc else "")
            + (" cdi_annotations" if "cdi_annotations" in rpc else "")
            + (" kubelet_annotations" if "kubelet_annotations" in rpc else ""),
        )
        if "request_custody" in rpc:
            from gpu_platform_agent.runtime_host_cri_custody import PROFILE as CRI_CUSTODY

            check(rpc["request_custody"] == CRI_CUSTODY)
        if deferred_run:
            from gpu_platform_agent.runtime_host_cri_custody import PROFILE as CRI_CUSTODY

            check(rpc["sandbox_mode"] == DEFERRED_RUN and deferred)
            check(rpc.get("request_custody") == CRI_CUSTODY)
            _sandbox_opaque(rpc["sandbox_opaque_base64"])
        if "kubelet_annotations" in rpc:
            from gpu_platform_evidence.runtime_kubelet_annotations import (
                residue as annotation_residue,
            )

            check(deferred_run and deferred)
            approved = _sandbox_opaque(rpc["sandbox_opaque_base64"])
            check(
                annotation_residue(approved, rpc["kubelet_annotations"], approved=True) == approved
            )
        path_parts(rpc["path"])
        check(len(rpc["path"].encode()) <= 107)
        _pin(rpc["parent_pin"], owner_uid=owner_uid)
        check(type(rpc["timeout"]) in {int, float} and 0 < rpc["timeout"] <= 60)
        sandbox_raw = None if deferred_run else _bytes(rpc["sandbox_request_base64"], MAX_WIRE)
        wires = [] if deferred_run else [(sandbox_raw, "sandbox_request_sha256")]
        template_raw = None
        if deferred:
            check(rpc["create_mode"] == DEFERRED_CREATE)
            _opaque(rpc["create_opaque_base64"])
        else:
            template_raw = _bytes(rpc["create_template_base64"], MAX_WIRE)
            wires.append((template_raw, "create_template_sha256"))
        if "termination_mount" in rpc:
            from gpu_platform_agent.runtime_host_cri_custody import PROFILE as CRI_CUSTODY
            from gpu_platform_agent.runtime_termination_mount import approved_residue, residue

            check(deferred and rpc.get("request_custody") == CRI_CUSTODY)
            approved = _opaque(rpc["create_opaque_base64"])
            normalized = (
                approved_residue(approved, rpc["termination_mount"], owner_uid=owner_uid)
                if identity_pending
                else residue(approved, rpc["termination_mount"], pod_uid, approved=True)
            )
            check(normalized == approved)
        if "native_pod_mounts" in rpc:
            from gpu_platform_agent.runtime_pod_mounts import declaration as pod_mounts

            check(deferred_run and deferred and "termination_mount" in rpc)
            pod_mounts(rpc["native_pod_mounts"])
        if "cdi_annotations" in rpc:
            from gpu_platform_agent.runtime_cdi_annotations import declaration as cdi_policy
            from gpu_platform_agent.runtime_host_cri_custody import PROFILE as CRI_CUSTODY

            check(deferred and rpc.get("request_custody") == CRI_CUSTODY)
            cdi_policy(rpc["cdi_annotations"], _opaque(rpc["create_opaque_base64"]), device_uuids)
        for raw, name in wires:
            assert raw is not None
            sha(rpc[name])
            check(hashlib.sha256(raw).hexdigest() == rpc[name])
        if deferred_run and not identity_pending:
            from gpu_platform_agent.runtime_member_graph import name as pod_name

            pod_name(rpc["pod_name"])
        return sandbox_raw, template_raw, deferred_run, deferred
    except Exception:
        raise GPUHostExecutionError() from None


def _independent_inputs(value, *, pod_uid, identity_pending=False, owner_uid=None):
    """Same static checks before member resolution, without a fabricated target.

    Caller supplies a detached, shape-checked declaration/resource plan. This
    opens no file/socket or member/native provider and returns no authority.
    Binding, current graph, lease and effect-time checks remain in inputs/start.
    """
    check(owner_uid is None or identity_pending and type(owner_uid) is int and owner_uid == 0)
    source_inputs(value["source"], owner_uid=owner_uid)
    permission = value["permission"]
    source_inputs(value["source"] | {"transport": permission}, owner_uid=owner_uid)
    source_transport = value["source"]["transport"]
    check(all(permission[n] == source_transport[n] for n in ("server", "ca_file", "ca_sha256")))
    check(permission.get("connect_address") == source_transport.get("connect_address"))
    check(permission["token_file"] != source_transport["token_file"])
    kube = value["kubernetes"]
    shape(
        kube,
        "server ca_file ca_sha256 token_file cluster_uid namespace namespace_uid"
        + (" connect_address" if "connect_address" in kube else ""),
    )
    origin = urlsplit(kube["server"])
    check(
        origin.scheme == "https" and origin.hostname and origin.username is origin.password is None
    )
    check(
        not origin.query
        and not origin.fragment
        and (
            origin.path in {"", "/"}
            or re.fullmatch(r"/k8s/clusters/[a-z0-9][a-z0-9-]{0,62}", origin.path) is not None
        )
    )
    if "connect_address" in kube:
        literal_address(kube["connect_address"])
    check(origin.port is None or 0 < origin.port <= 65535)
    for name in ("ca_file", "token_file"):
        path_parts(kube[name])
    sha(kube["ca_sha256"])
    for name in ("cluster_uid", "namespace_uid"):
        uuid(kube[name])
    native = value["native"]
    shape(native, "binary binary_sha256 root root_pin cri anchor_sha256")
    for name in ("binary", "root"):
        path_parts(native[name])
    for name in ("binary_sha256", "anchor_sha256"):
        sha(native[name])
    _pin(native["root_pin"], owner_uid=owner_uid)
    CRINativeOptions.from_record(native["cri"])
    sandbox, gpu = value["sandbox"], value["gpu"]
    shape(
        sandbox,
        "archive reference cpu_milli memory_bytes user journal_directory key_file options_base64 layout",
    )
    shape(
        gpu,
        "archive runtime_environment mapping mounts journal_directory key_file options_base64 layout",
    )
    layouts = [_layout(m["layout"], owner_uid=owner_uid) for m in (sandbox, gpu)]
    check(
        layouts[0].directory != layouts[1].directory
        and layouts[0].source_root != layouts[1].source_root
        and layouts[0].launch_root != layouts[1].launch_root
    )
    for member in (sandbox, gpu):
        for name in ("archive", "journal_directory", "key_file"):
            path_parts(member[name])
        _bytes(member["options_base64"], 32768)
    check(sandbox["journal_directory"] != gpu["journal_directory"])
    check(type(sandbox["reference"]) is str and "@sha256:" in sandbox["reference"])
    sha(sandbox["reference"].rsplit("@sha256:", 1)[1])
    check(type(sandbox["cpu_milli"]) is int and 1 <= sandbox["cpu_milli"] <= 1000)
    check(
        type(sandbox["memory_bytes"]) is int
        and 4 * 1024**2 <= sandbox["memory_bytes"] <= 256 * 1024**2
    )
    user = sandbox["user"]
    shape(user, "image_user run_as_user run_as_group supplemental_groups")
    check(type(user["supplemental_groups"]) is list)
    SandboxUserPolicy.validate_fields(
        user["image_user"],
        user["run_as_user"],
        user["run_as_group"],
        tuple(user["supplemental_groups"]),
    )
    mapping = GPUMap.from_record(gpu["mapping"])
    mapping.policy(tuple(sorted(value["allocation_plan"]["device_uuids"])))
    check(
        type(gpu["runtime_environment"]) is dict
        and len(canonical(gpu["runtime_environment"])) <= 32768
    )
    from gpu_platform_agent.runtime_device_plugin_environment import controls

    controls(gpu["runtime_environment"])  # Deny invalid controls before writable startup.
    check(
        all(
            type(k) is type(v) is str and "\0" not in k + v
            for k, v in gpu["runtime_environment"].items()
        )
    )
    mounts = gpu["mounts"]
    approved_mounts(mounts, mapping, tuple(sorted(value["allocation_plan"]["device_uuids"])))
    shape(value["network"], "directory directory_pin")
    path_parts(value["network"]["directory"])
    _pin(value["network"]["directory_pin"], parent=True, owner_uid=owner_uid)
    caller = value["caller"]
    shape(caller, "shim_executable_sha256 shim_namespaces caller_executable_sha256 argv_prefix")
    sha(caller["shim_executable_sha256"])
    sha(caller["caller_executable_sha256"])
    check(type(caller["shim_namespaces"]) is list and len(caller["shim_namespaces"]) == 3)
    check(
        all(
            type(pair) is list and len(pair) == 2 and all(type(v) is int and v >= 0 for v in pair)
            for pair in caller["shim_namespaces"]
        )
    )
    check(type(caller["argv_prefix"]) is list and 0 < len(caller["argv_prefix"]) <= 8)
    check(all(type(v) is str and v and "\0" not in v for v in caller["argv_prefix"]))
    majors = value["protected_majors"]
    check(type(majors) is list and majors and all(type(v) is int and 0 < v < 2**32 for v in majors))
    check(majors == sorted(set(majors)))
    rpc = value["rpc"]
    sandbox_raw, template_raw, deferred_run, deferred = _rpc_inputs(
        rpc,
        pod_uid=pod_uid,
        device_uuids=value["allocation_plan"]["device_uuids"],
        identity_pending=identity_pending,
        owner_uid=owner_uid,
    )
    return mapping, sandbox_raw, template_raw, deferred_run, deferred


def inputs(value):
    """Closed complete declaration detached before ANY writable S1/host IO.

    Operator-approved full wire/paths are not semantic authority merely because
    their hash matches. Existing central/program/OCI/device/native gates remain.
    """
    try:
        check(type(value) is dict)
        raw = canonical(value)
        check(len(raw) <= 1048576)
        value = json.loads(raw)
        infrastructure = value.get("profile") in {
            INFRASTRUCTURE_PROFILE,
            RELEASE_PROFILE,
            OPERATING_PROFILE,
        }
        releases = value.get("profile") == RELEASE_PROFILE
        operating = value.get("profile") == OPERATING_PROFILE
        shape(
            value,
            "profile binding allocation_plan start_before source permission kubernetes native sandbox gpu network caller rpc protected_majors"
            + (" infrastructure" if infrastructure else "")
            + (" driver release_sources" if releases else "")
            + (" operating_release" if operating else "")
            + (" target_driver_observation" if "target_driver_observation" in value else "")
            + (" gsp_origin_observation" if "gsp_origin_observation" in value else "")
            + (" rm_history_observation" if "rm_history_observation" in value else "")
            + (" gsp_observer" if "gsp_observer" in value else "")
            + (" observation_control" if "observation_control" in value else "")
            + (" operating_control" if "operating_control" in value else ""),
            # Driver and source identities are trusted startup inputs, never RPC facts.
        )
        check(
            value["profile"]
            in {PROFILE, INFRASTRUCTURE_PROFILE, RELEASE_PROFILE, OPERATING_PROFILE}
        )
        if operating:
            from gpu_platform_agent.runtime_gpu_operating_sources import inputs as operating_inputs

            operating_inputs(value["operating_release"])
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
        from gpu_platform_agent.runtime_gsp_origin import opt_in

        opt_in(value)
        from gpu_platform_agent.runtime_operating_control import opt_in as operating_control

        operating_control(value)
        binding = WorkloadBinding.model_validate(value["binding"])
        plan = allocation.intent_plan(value["allocation_plan"])
        check(
            len(binding.nodes) == 2
            and binding.queue is not None
            and binding.runtime_class is not None
        )
        assert binding.runtime_class is not None
        check(plan["attempt_id"] == str(binding.attempt_id))
        check(plan["node_uid"] == str(binding.nodes[plan["rank"]].uid))
        target = _target(value)
        if releases:
            from gpu_platform_evidence import runtime_gpu_driver as driver_contract

            from gpu_platform_agent.runtime_gpu_release_sources import inputs as release_inputs

            driver_contract.physical_declaration(value["driver"])
            check(value["driver"]["scope"] == asdict(target.scope))
            release_inputs(value["release_sources"])
        if infrastructure:
            infrastructure_contract.declaration(value["infrastructure"])
            check(value["infrastructure"]["scope"] == asdict(target.scope))
            check(
                all(
                    pair[0] in value["protected_majors"]
                    for m in value["infrastructure"]["participants"]
                    for pair in m["devices"]
                )
            )
        check(binding.issued_at <= aware(target.start_before) < binding.deadline)
        mapping, sandbox_raw, template_raw, deferred_run, deferred = _independent_inputs(
            value, pod_uid=target.pod_uid
        )
        kube = value["kubernetes"]
        check(kube["cluster_uid"] == str(binding.cluster_uid))
        check(
            kube["namespace"] == binding.namespace.name
            and kube["namespace_uid"] == str(binding.namespace.uid)
        )
        check(mapping.scope == target.scope)
        user = value["sandbox"]["user"]
        SandboxUserPolicy(
            target.sha256,
            user["image_user"],
            user["run_as_user"],
            user["run_as_group"],
            tuple(user["supplemental_groups"]),
        )
        rpc = value["rpc"]
        if not deferred_run:
            sandbox_request(
                sandbox_raw,
                pod_name=rpc["pod_name"],
                pod_uid=target.pod_uid,
                namespace=binding.namespace.name,
                runtime_handler=binding.runtime_class.handler,
            )
        if not deferred:
            create_template(template_raw, **_rpc_policy(target, sandbox_raw))
        return value
    except Exception:
        raise GPUHostExecutionError() from None


class OriginalGPUHostExecution:
    """One retained original runtime execution, not an alternate authority.

    Constructor opens existing read-only inputs/connection only. start consumes
    one installation attempt and delegates original effects to existing owners.
    Workers may restart on those SAME owners; run/Create/Start are never replayed.
    Whole-owner recovery uses existing signed custody, not this first path.
    """

    def __init__(self, runtime, value, *, prepared_images=None):
        self.source = self.upstream = self.network = self.sandbox_image = None
        self.application_image = None
        self.gpu_producer = None
        self.sandbox_lease = self.gpu_lease = self.preparation = None
        self.sandbox_reference = None
        self.sandbox = self.gpu = self.native_inputs = None
        self.infrastructure = None
        self.driver = self.release_sources = None
        self.sandbox_rpc = self.create_rpc = self.start_rpc = None
        self.sandbox_target = self.application_target = None
        self.rpc_socket = self.created_id = None
        self.materialized_request = self.materialized_template = None
        self.materialized_sandbox = self.pending_sandbox = None
        self.cri_capture = None
        self.observation = None
        self.termination_mount = None
        self.pod_mounts = None
        self.stage = self.stage_pin = "new"
        self.kubelet_ingress = None
        self.pid, self.lock = os.getpid(), threading.Lock()
        self.attempted = self.failed = self.closed = False
        self.retiring = self.retiring_pin = False
        self.attempted_pin = self.failed_pin = self.closed_pin = False
        self.resources = {}
        self.resources_pin: tuple[tuple[str, object], ...] = ()
        self.prepared_images = prepared_images
        if prepared_images is not None:
            from gpu_platform_agent.runtime_kubelet_images import PreparedExecutionImages

            check(type(prepared_images) is PreparedExecutionImages)
            prepared_images.current()
            self._retain("prepared_images", prepared_images)
        with self.lock:
            self._initialize(runtime, value)

    def _retain(self, name, value):
        check(name not in self.resources)
        self.resources[name] = value
        self.resources_pin = tuple(self.resources.items())

    def _resources_current(self):
        check(tuple(self.resources) == tuple(n for n, _ in self.resources_pin))
        for name, original in self.resources_pin:
            check(self.resources[name] is original and getattr(self, name) is original)

    def _initialize(self, runtime, value):
        from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime

        try:
            check(type(runtime) is OriginalGPUHostRuntime)
            self.value = inputs(value)
            self.raw = canonical(self.value)
            self.runtime, self.target = runtime, _target(self.value)
            check(runtime.host.plan.scope == self.target.scope)
            runtime.bind_execution(self)  # Retain before source/image/connection IO.
            if {"observation_control", "operating_control"} & self.value.keys():
                from gpu_platform_agent.runtime_observation_lifetime import (
                    OriginalObservationLifetime,
                )

                operating = "operating_control" in self.value
                self.observation = OriginalObservationLifetime(
                    self.value["operating_control" if operating else "observation_control"],
                    operating=operating,
                )
                self._retain("observation", self.observation)  # BEFORE FD/TLS/partial startup.
                self.observation.open()
            self.source = RuntimeAllocationSource(self.value["source"])
            self._retain("source", self.source)
            check(self.source.box.registered["registration"]["scope"] == asdict(self.target.scope))
            self.upstream = KubernetesHTTPS(self.value["kubernetes"])
            self._retain("upstream", self.upstream)
            s = self.value["sandbox"]
            self.sandbox_image = self._image(
                "sandbox",
                s["archive"],
                s["reference"],
                self.target.binding.nodes[self.target.rank].architecture,
            )
            self._retain("sandbox_image", self.sandbox_image)
            permission = self.value["permission"]
            self.permission_transport = AuthorityRemote(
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
            self._retain("permission_transport", self.permission_transport)
            check(self.permission_transport.token != self.source.remote.token)
            self.remote = RuntimePermissionRemote(
                self.permission_transport, clock=self.source.head_inputs.clock
            )
            self._retain("remote", self.remote)
            self._local()
        except Exception:
            self.failed = self.failed_pin = True
            raise GPUHostExecutionError() from None

    def __repr__(self):
        return "OriginalGPUHostExecution()"

    def _image(self, role, archive, reference, architecture):
        self._resources_current()
        if self.prepared_images is None:
            check("prepared_images" not in self.resources)
            return SandboxImageApproval.from_archive(archive, reference, architecture)
        check(self.resources.get("prepared_images") is self.prepared_images)
        return self.prepared_images.image(role, archive, reference, architecture)

    def _local(self):
        check(self.pid == os.getpid() and not self.closed)
        check(canonical(self.value) == self.raw and self.runtime.execution is self)
        check(self.target.record() == _target(self.value).record())
        check(self.attempted is self.attempted_pin and self.failed is self.failed_pin)
        check(self.closed is self.closed_pin)
        check(self.retiring is self.retiring_pin)
        check(self.stage == self.stage_pin)
        self._resources_current()

    def current(self):
        try:
            self._local()
            check(not self.failed and not self.retiring)
            assert self.source is not None and self.sandbox_image is not None
            self.runtime.current()
            self.source.current()
            self.sandbox_image.current()
            if self.application_image is not None:
                self.application_image.current()
            if self.sandbox is not None:
                self.sandbox.current()
            if self.gpu is not None:
                self.gpu.current()
            if self.infrastructure is not None:
                self.infrastructure.current()
            if self.driver is not None:
                self.driver.current()
            if self.release_sources is not None:
                self.release_sources.current()
            for service in (self.sandbox, self.gpu):
                if service is not None:
                    check(not service.errors)
                    if service.thread is not None:
                        check(service.thread.is_alive())
            if self.observation is not None:
                self.observation.current()
            self._local()
        except Exception:
            raise GPUHostExecutionError() from None

    def _stage(self, stage):
        self.stage = self.stage_pin = stage

    def deferred_create(self):
        return self.value["rpc"].get("create_mode") == DEFERRED_CREATE

    def deferred_run(self):
        return self.value["rpc"].get("sandbox_mode") == DEFERRED_RUN

    def sandbox_wire(self):
        if self.deferred_run():
            return self.materialized_sandbox
        return _bytes(self.value["rpc"]["sandbox_request_base64"], MAX_WIRE)

    def check_deferred_run(self, request):
        """Pure exact member/privilege/residue gate, no incoming policy adoption."""
        check(self.deferred_run())
        runtime = self.target.binding.runtime_class
        check(runtime is not None)
        sandbox_request(
            request,
            pod_name=self.value["rpc"]["pod_name"],
            pod_uid=self.target.pod_uid,
            namespace=self.target.binding.namespace.name,
            runtime_handler=runtime.handler,
        )
        rpc = self.value["rpc"]
        actual = sandbox_opaque(request)
        if "kubelet_annotations" in rpc:
            from gpu_platform_evidence.runtime_kubelet_annotations import residue

            actual = residue(request, rpc["kubelet_annotations"])
        check(actual == _sandbox_opaque(rpc["sandbox_opaque_base64"]))

    def _pending_identity(self, raw):
        from gpu_platform_evidence.runtime_cri_pending import (
            PendingPodConfig,
            PendingPodMetadata,
            PendingSandboxIdentity,
        )

        from gpu_platform_agent.runtime_member_graph import metadata

        check(type(raw) is bytes and self.pending_sandbox is None)
        pod = decode_json(raw, "original pre-Run Pod")
        m = metadata(pod, "v1", "Pod", self.target.binding.namespace.name)
        check(
            m["uid"] == self.target.pod_uid
            and m["name"] == self.value["rpc"]["pod_name"]
            and not m.get("deletionTimestamp")
        )
        labels = m.get("labels", {}) | {
            "io.kubernetes.pod.name": m["name"],
            "io.kubernetes.pod.namespace": m["namespace"],
            "io.kubernetes.pod.uid": m["uid"],
        }
        runtime = self.target.binding.runtime_class
        check(runtime is not None)
        identity = PendingSandboxIdentity(
            PendingPodConfig(
                PendingPodMetadata(m["name"], m["uid"], m["namespace"]),
                tuple(sorted(labels.items())),
                tuple(sorted(m.get("annotations", {}).items())),
            ),
            runtime.handler,
        )
        identity.validate()
        self.pending_sandbox = identity
        self._retain("pending_sandbox", identity)

    def _materialize_sandbox(self, request):
        from gpu_platform_agent.runtime_kubelet_ingress import OriginalKubeletIngress
        from gpu_platform_agent.runtime_member_requests import pod_view, validate_sandbox_request

        check(self.materialized_sandbox is None and self.preparation is not None)
        check(type(self.kubelet_ingress) is OriginalKubeletIngress)
        assert self.preparation is not None and self.kubelet_ingress is not None
        self.kubelet_ingress.current()  # SAME authenticated original transport, before actual effect.
        self.check_deferred_run(request)
        before = self.preparation.before_store(self.value["rpc"]["pod_name"])
        pod = decode_json(before, "original current pre-Run Pod")
        validate_sandbox_request(
            self.target,
            self.preparation.prepared,
            pod,
            request,
            kubelet_annotations=self.value["rpc"].get("kubelet_annotations"),
        )
        after = self.preparation.before_store(self.value["rpc"]["pod_name"])
        check(pod_view(pod) == pod_view(decode_json(after, "original current pre-Run Pod")))
        self.kubelet_ingress.current()
        self.current()
        self.materialized_sandbox = request
        self._retain("materialized_sandbox", request)

    def create_template(self):
        if self.deferred_create():
            return self.materialized_template
        return _bytes(self.value["rpc"]["create_template_base64"], MAX_WIRE)

    def query_scope(self, sandbox_id, container_id):
        """Read routing before Create uses approved image, never invented Create."""
        from gpu_platform_evidence.runtime_cri_queries import QueryScope

        rpc = self.value["rpc"]
        template = self.create_template()
        pending = None
        if self.deferred_create():
            check(self.application_image is not None)
            assert self.application_image is not None
            opaque = message("CreateContainerRequest").FromString(
                _opaque(rpc["create_opaque_base64"])
            )
            request = message("ImageStatusRequest")()
            request.image.CopyFrom(opaque.config.image)
            request.image.image = self.application_image.reference
            pending = request.SerializeToString(deterministic=True)
        return QueryScope(
            self.sandbox_wire(),
            template,
            self.value["sandbox"]["reference"],
            sandbox_id,
            container_id,
            pending,
            self.pending_sandbox if self.sandbox_wire() is None else None,
        )

    def check_deferred_create(self, request):
        """Pure routing/opaque comparison only; current program is checked later."""
        check(self.deferred_create() and self.sandbox_target is not None)
        assert self.sandbox_target is not None
        raw = self.sandbox_wire()
        check(type(raw) is bytes)
        try:
            parsed = create_request(
                request,
                sandbox_id=self.sandbox_target.container_id,
                **_rpc_policy(self.target, raw),
            )
            rpc = self.value["rpc"]
            actual = create_opaque(request)
            if "termination_mount" in rpc:
                from gpu_platform_agent.runtime_termination_mount import residue

                actual = residue(request, rpc["termination_mount"], self.target.pod_uid)
            if "cdi_annotations" in rpc:
                from gpu_platform_agent.runtime_cdi_annotations import residue as cdi_residue

                actual = cdi_residue(
                    actual,
                    rpc["cdi_annotations"],
                    _opaque(rpc["create_opaque_base64"]),
                    self.value["allocation_plan"]["device_uuids"],
                )
            check(actual == _opaque(rpc["create_opaque_base64"]))
            parsed.ClearField("pod_sandbox_id")
            return parsed.SerializeToString(deterministic=True)
        except Exception:
            raise GPUHostExecutionError() from None

    def _materialize_create(self, request, template):
        from gpu_platform_agent.runtime_member_requests import pod_view, validate_requests

        check(self.materialized_request is self.materialized_template is None)
        check(self.preparation is not None and self.application_image is not None)
        assert self.preparation is not None and self.application_image is not None
        rpc = self.value["rpc"]
        before = decode_json(self.preparation.observed_pod(rpc["pod_name"]), "original Run Pod")
        validate_requests(
            self.target,
            self.preparation.prepared,
            before,
            self.sandbox_wire(),
            template,
            self.value["gpu"]["runtime_environment"],
            api=self.preparation.graph.upstream,
            application_image=self.application_image,
            kubelet_annotations=rpc.get("kubelet_annotations"),
        )
        after = decode_json(self.preparation.observed_pod(rpc["pod_name"]), "original Run Pod")
        check(pod_view(before) == pod_view(after))
        self.current()
        if "termination_mount" in rpc:
            from gpu_platform_agent.runtime_kubelet_ingress import OriginalKubeletIngress
            from gpu_platform_agent.runtime_termination_mount import OriginalTerminationMount

            check(type(self.kubelet_ingress) is OriginalKubeletIngress)
            assert self.kubelet_ingress is not None
            check(self.cri_capture is not None)
            self.kubelet_ingress.current()
            self.termination_mount = OriginalTerminationMount(
                rpc["termination_mount"], self.target.pod_uid, request
            )
            self._retain("termination_mount", self.termination_mount)
        self.materialized_request, self.materialized_template = request, template
        self._retain("materialized_request", request)
        self._retain("materialized_template", template)
        if "native_pod_mounts" in rpc:
            from gpu_platform_agent.runtime_pod_mounts import OriginalPodMounts

            self.pod_mounts = OriginalPodMounts(self)
            self._retain("pod_mounts", self.pod_mounts)

    def bind_kubelet_ingress(self, ingress):
        """Bind once before ingress IO; concurrent constructors cannot replace it."""
        from gpu_platform_agent.runtime_kubelet_ingress import OriginalKubeletIngress

        check(self.pid == os.getpid())
        with self.lock:
            self._local()
            check(type(ingress) is OriginalKubeletIngress and ingress.execution is self)
            check(self.stage == "prepared" and not self.failed and self.kubelet_ingress is None)
            self.kubelet_ingress = ingress
            self._retain("kubelet_ingress", ingress)

    def _prepare(self):
        self.current()
        assert self.source is not None and self.sandbox_image is not None
        v, owner = self.value, self.runtime.owner
        check(owner is not None)
        # Fail predictable original-infrastructure loss BEFORE creating any
        # sandbox/member lease, CNI/service or application image side effects.
        # This is still the SAME real runtime owner, not the earlier read-only
        # preparation object or an adopted process. Later policy/native checks
        # continue to recheck these retained original handles independently.
        if v["profile"] in {INFRASTRUCTURE_PROFILE, RELEASE_PROFILE, OPERATING_PROFILE}:
            self.infrastructure = OriginalGPUInfrastructure(
                owner,
                v["infrastructure"],
                kubernetes=self.upstream,
                manager=self.runtime.host.manager,
                node_name=self.target.binding.nodes[self.target.rank].name,
            )
            self._retain("infrastructure", self.infrastructure)
            self.current()
        else:
            check(owner.gpu_infrastructure is None)
        rpc = v["rpc"]
        if "request_custody" in rpc:
            from gpu_platform_agent.runtime_host_cri_custody import OriginalHostCRICapture

            self.cri_capture = OriginalHostCRICapture(self)
            self._retain("cri_capture", self.cri_capture)
        from gpu_platform_agent.runtime_daemon_process import CNI_PROFILES

        check(self.runtime.process.execution_profile in CNI_PROFILES)
        check(rpc["path"] == self.runtime.process.prefix + "/state/containerd.sock")
        check(v["network"]["directory"] == self.runtime.process.prefix + "/state/netns")
        native, s, g, caller = v["native"], v["sandbox"], v["gpu"], v["caller"]
        self.sandbox_lease = owner.member(self.target)
        self._retain("sandbox_lease", self.sandbox_lease)
        self.preparation = OriginalSandboxMemberPreparation(
            self.target,
            self.remote,
            self.upstream,
            creation_lease=self.sandbox_lease,
            current=self.runtime.current,
        )
        self._retain("preparation", self.preparation)
        # Use the original central template, never a request-selected archive
        # reference or a config digest claimed by CRI. Verify before listener
        # readiness/first Run, retaining the SAME image for later RPC checks.
        initial_pod = self.preparation.before_store(rpc["pod_name"])
        if self.deferred_run():
            self._pending_identity(initial_pod)
        reference = self.preparation.prepared.record()["template"]["spec"]["containers"][0]["image"]
        self.application_image = self._image(
            "application",
            g["archive"],
            reference,
            self.target.binding.nodes[self.target.rank].architecture,
        )
        self._retain("application_image", self.application_image)
        self.preparation.before_store(rpc["pod_name"])
        self.network = OriginalSandboxCNI(
            member_sha256=self.target.sha256,
            directory=v["network"]["directory"],
            directory_pin=_pin(v["network"]["directory_pin"], parent=True),
        )
        self._retain("network", self.network)
        user = s["user"]
        user_policy = SandboxUserPolicy(
            self.target.sha256,
            user["image_user"],
            user["run_as_user"],
            user["run_as_group"],
            tuple(user["supplemental_groups"]),
        )
        approval = SandboxOCIApproval(
            self.target.sha256,
            self.sandbox_image.config,
            self.network,
            s["cpu_milli"],
            s["memory_bytes"],
            True,
            deadline_naming="original-cid-v1",
            image_approval=self.sandbox_image,
            user_policy=user_policy,
        )
        installer = OriginalSandboxInstaller(
            owner.creator_identity,
            self.runtime.host.manager.policy,
            native["binary"],
            native["binary_sha256"],
            native["root"],
            _pin(native["root_pin"]),
        )
        common = dict(
            binary=native["binary"],
            binary_sha256=native["binary_sha256"],
            runtime_root=native["root"],
            root_pin=_pin(native["root_pin"]),
            cri=CRINativeOptions.from_record(native["cri"]),
            clock=self.source.head_inputs.clock,
            permission_remote=self.remote,
            deadline_anchor_sha256=native["anchor_sha256"],
        )
        self.sandbox_reference = OriginalSandboxHostReferenceCapture(self.runtime, self.preparation)
        self._retain("sandbox_reference", self.sandbox_reference)
        self.sandbox = OriginalSandboxService(
            factory=common
            | dict(
                creation_lease=self.sandbox_lease,
                preparation=self.preparation,
                current_reader=installer,
                journal_directory=s["journal_directory"],
                key_file=s["key_file"],
                host_reference=self.sandbox_reference,
            ),
            launch=dict(
                archive=s["archive"],
                reference=s["reference"],
                image_config=self.sandbox_image.config,
                expected_spec_sha256=approval,
                network_namespace=self.network,
                cpu_milli=s["cpu_milli"],
                memory_bytes=s["memory_bytes"],
                caller_executable_sha256=caller["caller_executable_sha256"],
                argv_prefix=tuple(caller["argv_prefix"]),
            ),
            layout=_layout(s["layout"]),
            creator=owner.creator,
            daemon_handle=owner.daemon_handle,
            options=_bytes(s["options_base64"], 32768),
            shim_executable_sha256=caller["shim_executable_sha256"],
            shim_namespaces=tuple(tuple(p) for p in caller["shim_namespaces"]),
        )
        self._retain("sandbox", self.sandbox)
        self.gpu_lease = owner.application_plan(
            self.target.binding, v["allocation_plan"], self.target.start_before
        )
        self._retain("gpu_lease", self.gpu_lease)
        ancestor = self.runtime.host.groups["parent"].inspect().inode
        if self.infrastructure is not None:
            policy = self.infrastructure.policy(tuple(v["protected_majors"]), ancestor)
        else:
            policy = DeviceBoundaryPolicy(tuple(v["protected_majors"]), 2, ancestor)
        if v["profile"] == RELEASE_PROFILE:
            from gpu_platform_agent.runtime_gpu_driver import OriginalGPUDriverInventory
            from gpu_platform_agent.runtime_gpu_release_sources import (
                OriginalGPUReleaseSources,
            )

            self.driver = OriginalGPUDriverInventory(
                owner, GPUMap.from_record(g["mapping"]), v["driver"]
            )
            self._retain("driver", self.driver)
            self.release_sources = OriginalGPUReleaseSources(
                owner, self.driver, v["release_sources"]
            )
            self._retain("release_sources", self.release_sources)
        elif v["profile"] == OPERATING_PROFILE:
            from gpu_platform_agent.runtime_gpu_operating_sources import OriginalGPUOperatingSources

            self.release_sources = OriginalGPUOperatingSources(owner, v["operating_release"])
            self._retain("release_sources", self.release_sources)
        self.native_inputs = OriginalGPUHostNativeInputs(
            self.runtime,
            self.gpu_lease,
            binary=native["binary"],
            binary_sha256=native["binary_sha256"],
            root=native["root"],
            root_pin=_pin(native["root_pin"]),
            manager=self.runtime.host.manager.policy,
            allocation_head_inputs=self.source.head_inputs,
        )
        self._retain("native_inputs", self.native_inputs)
        from gpu_platform_agent.runtime_gpu_oci import OriginalGPUOCIApproval

        self.gpu_producer = OriginalGPUOCIApproval(self)
        self._retain("gpu_producer", self.gpu_producer)
        self.gpu = self.runtime.member_service(
            self.target.binding,
            v["allocation_plan"],
            self.target.start_before,
            creation_lease=self.gpu_lease,
            policy=policy,
            native_inputs=self.native_inputs,
            layout=_layout(g["layout"]),
            member_inputs=dict(
                producer=self.gpu_producer,
                factory={k: v for k, v in common.items() if k != "deadline_anchor_sha256"}
                | dict(
                    creation_lease=self.gpu_lease,
                    current_reader=None,
                    journal_directory=g["journal_directory"],
                    key_file=g["key_file"],
                ),
                handoff=dict(
                    creation_lease=self.gpu_lease,
                    gpu_managed=True,
                    mapping=GPUMap.from_record(g["mapping"]),
                    mounts=g["mounts"],
                    network_namespace=self.network,
                    api=self.upstream,
                    anchor_sha256=native["anchor_sha256"],
                ),
                upstream=self.upstream,
                options=_bytes(g["options_base64"], 32768),
                runtime_environment=g["runtime_environment"],
                archive=g["archive"],
                shim_executable_sha256=caller["shim_executable_sha256"],
                shim_namespaces=tuple(tuple(p) for p in caller["shim_namespaces"]),
                caller_executable_sha256=caller["caller_executable_sha256"],
                argv_prefix=tuple(caller["argv_prefix"]),
            ),
        )
        self._retain("gpu", self.gpu)
        self.gpu.install()
        self.sandbox.start()
        self.gpu.start()
        self.current()
        parent = _pin(rpc["parent_pin"])
        self.rpc_socket = DaemonGRPCSocketPin.capture(rpc["path"], parent)
        self._retain("rpc_socket", self.rpc_socket)
        self._stage("prepared")

    def _run_sandbox(self, received_request=None):
        rpc = self.value["rpc"]
        raw = self.sandbox_wire()
        check(type(raw) is bytes)
        self.sandbox_rpc = OriginalSandboxRPC(
            service=self.sandbox,
            pod_name=rpc["pod_name"],
            request=raw,
            request_sha256=hashlib.sha256(raw).hexdigest(),
            container_template=self.create_template(),
            **({"deferred_create": True} if self.deferred_create() else {}),
            runtime_environment=self.value["gpu"]["runtime_environment"],
            application_image=self.application_image,
            **(
                {"kubelet_annotations": rpc["kubelet_annotations"]}
                if "kubelet_annotations" in rpc
                else {}
            ),
            **(
                {"cri_capture": self.cri_capture, "received_request": received_request}
                if self.cri_capture is not None
                else {}
            ),
            path=rpc["path"],
            parent_pin=_pin(rpc["parent_pin"]),
            socket_pin=self.rpc_socket,
            timeout=rpc["timeout"],
        )
        self._retain("sandbox_rpc", self.sandbox_rpc)
        self.sandbox_target = self.sandbox_rpc.run()
        self._retain("sandbox_target", self.sandbox_target)
        self.current()
        self._stage("sandbox")
        return self.sandbox_target

    def _create_container(self, received_request=None):
        assert self.sandbox_target is not None and self.gpu is not None
        rpc = self.value["rpc"]
        raw = self.sandbox_wire()
        check(type(raw) is bytes)
        if self.deferred_create():
            request = self.materialized_request
            check(type(request) is bytes)
            assert request is not None
        else:
            request = bind_create_template(
                _bytes(rpc["create_template_base64"], MAX_WIRE),
                sandbox_id=self.sandbox_target.container_id,
                **_rpc_policy(self.target, raw),
            )
        self.create_rpc = OriginalGPUCreateRPC(
            owner=self.gpu.owner,
            sandbox_id=self.sandbox_target.container_id,
            sandbox_request=raw,
            request=request,
            request_sha256=hashlib.sha256(request).hexdigest(),
            path=rpc["path"],
            parent_pin=_pin(rpc["parent_pin"]),
            socket_pin=self.rpc_socket,
            timeout=rpc["timeout"],
            **(
                {"cri_capture": self.cri_capture, "received_request": received_request}
                if self.cri_capture is not None
                else {}
            ),
        )
        self._retain("create_rpc", self.create_rpc)
        self.created_id = self.create_rpc.run()
        sha(self.created_id)
        self._retain("created_id", self.created_id)
        self.current()
        self._stage("created")
        if self.observation is not None:
            self.observation.start(self.gpu, self.remote)  # SAME first Node, no new Create.
        return self.created_id

    def _start_container(self, received_request=None):
        assert self.create_rpc is not None
        rpc = self.value["rpc"]
        self.start_rpc = self.create_rpc.start(
            timeout=rpc["timeout"],
            **({"received_request": received_request} if self.cri_capture is not None else {}),
        )
        self._retain("start_rpc", self.start_rpc)
        self.application_target = self.start_rpc.run()
        self._retain("application_target", self.application_target)
        self.current()
        self._stage("started")
        return self.application_target  # Routing only, never GPU/native/Ready authority.

    def prepare(self):
        """Prepare SAME original owners/services; do not issue any CRI RPC."""
        check(self.pid == os.getpid())
        with self.lock:
            self._local()
            check(not self.attempted and not self.failed and self.stage == "new")
            self.attempted = self.attempted_pin = True
            try:
                self._prepare()
            except Exception:
                self.failed = self.failed_pin = True
                raise GPUHostExecutionError() from None

    def run_sandbox(self, request, *, received_request=None):
        """Original full declaration OR authenticated current member + approved residue."""
        check(self.pid == os.getpid())
        check(self.cri_capture is not None or received_request is None)
        with self.lock:
            self._local()
            check(not self.failed and self.stage == "prepared")
            check(type(request) is bytes)
            if self.deferred_run():
                self.check_deferred_run(request)
            else:
                check(request == self.sandbox_wire())
            try:
                self.current()
                if self.deferred_run():
                    self._materialize_sandbox(request)
                return self._run_sandbox(received_request)
            except Exception:
                self.failed = self.failed_pin = True
                raise GPUHostExecutionError() from None

    def create_container(self, request, *, received_request=None):
        """Legacy exact template or current program + approved opaque actual Create."""
        check(self.pid == os.getpid())
        check(self.cri_capture is not None or received_request is None)
        with self.lock:
            self._local()
            check(not self.failed and self.stage == "sandbox")
            assert self.sandbox_target is not None
            rpc = self.value["rpc"]
            raw = self.sandbox_wire()
            check(type(raw) is bytes)
            if self.deferred_create():
                template = self.check_deferred_create(request)
            else:
                expected = bind_create_template(
                    _bytes(rpc["create_template_base64"], MAX_WIRE),
                    sandbox_id=self.sandbox_target.container_id,
                    **_rpc_policy(self.target, raw),
                )
                check(type(request) is bytes and request == expected)
            try:
                self.current()
                if self.deferred_create():
                    self._materialize_create(request, template)
                if self.termination_mount is not None:
                    self.termination_mount.current()
                if "native_pod_mounts" in rpc:
                    assert self.pod_mounts is not None
                    self.pod_mounts.current()
                result = self._create_container(received_request)
                if self.termination_mount is not None:
                    self.termination_mount.current()
                if "native_pod_mounts" in rpc:
                    assert self.pod_mounts is not None
                    self.pod_mounts.current()
                return result
            except Exception:
                self.failed = self.failed_pin = True
                raise GPUHostExecutionError() from None

    def start_container(self, request, *, received_request=None):
        """Use the SAME observed Create CID; no new Start policy or receipt."""
        check(self.pid == os.getpid())
        check(self.cri_capture is not None or received_request is None)
        with self.lock:
            self._local()
            check(not self.failed and self.stage == "created")
            expected = message("StartContainerRequest")(container_id=self.created_id)
            check(
                type(request) is bytes and request == expected.SerializeToString(deterministic=True)
            )
            try:
                self.current()
                if self.termination_mount is not None:
                    self.termination_mount.current()
                if "native_pod_mounts" in self.value["rpc"]:
                    assert self.pod_mounts is not None
                    self.pod_mounts.current()
                return self._start_container(received_request)
            except Exception:
                self.failed = self.failed_pin = True
                raise GPUHostExecutionError() from None

    def start(self):
        """Existing atomic installer path delegates to the SAME staged operations."""
        check(self.pid == os.getpid())
        with self.lock:
            self._local()
            check(
                not self.deferred_create()
            )  # No fabricated eager Create from its opaque approval.
            check(not self.attempted and not self.failed and self.stage == "new")
            self.attempted = self.attempted_pin = True
            try:
                self._prepare()
                self._run_sandbox()
                self._create_container()
                return self._start_container()
            except Exception:
                self.failed = self.failed_pin = True
                raise GPUHostExecutionError() from None

    def restart_workers(self):
        """Explicit SAME-owner metadata drain/restart; never replay any RPC."""
        check(self.pid == os.getpid())
        with self.lock:
            self.current()
            check(self.application_target is not None)
            assert self.sandbox is not None and self.gpu is not None
            try:
                self.gpu.stop_worker()
                self.sandbox.stop_worker()
                self.runtime.current()
                assert self.source is not None and self.sandbox_image is not None
                self.source.current()
                self.sandbox_image.current()
                self.sandbox.current()
                self.gpu.current()
                self.sandbox.start()
                self.gpu.start()
                self.current()
            except Exception:
                self.failed = self.failed_pin = True
                raise GPUHostExecutionError() from None

    def status(self):
        self._local()
        return dict(
            profile=PROFILE,
            attempted=self.attempted,
            stage=self.stage,
            failed=self.failed,
            retiring=self.retiring,
            sandbox_receipt_observed=self.sandbox_target is not None,
            application_receipt_observed=self.application_target is not None,
            execution_authority_verified=False,
            physical_release_verified=False,
            settlement_authorized=False,
        )

    def drain_observation(self):
        """Also used by main's failure/finally paths BEFORE daemon/host cleanup."""
        from gpu_platform_agent.runtime_observation_lifetime import OriginalObservationLifetime

        check(self.pid == os.getpid())
        for name, original in self.resources_pin:
            if name == "observation":
                assert isinstance(original, OriginalObservationLifetime)
                original.close()  # SAME retained partial owner, never a replacement.

    def close(self):
        """Drain same workers then close metadata only; never stop native/daemon."""
        check(self.pid == os.getpid())
        with self.lock:
            check(self.closed is self.closed_pin)
            if self.closed:
                return
            self.drain_observation()
            self._resources_current()
            for service in (self.gpu, self.sandbox):
                if service is not None:
                    service.close()
            if self.gpu_lease is not None and "target_driver_observation" in self.value:
                # Metadata restart uses stop_worker, not this terminal cleanup.
                # Close only the SAME retained capture; never synthesize an S1 end.
                for capture in self.gpu_lease.owner.gpu_driver_captures.values():
                    if capture.issuer.creation_lease is self.gpu_lease:
                        capture.close()
            for rpc in (self.start_rpc, self.create_rpc, self.sandbox_rpc):
                if rpc is not None:
                    rpc.close()
            if getattr(self, "pod_mounts", None) is not None:
                assert self.pod_mounts is not None
                self.pod_mounts.close()
            if self.termination_mount is not None:
                self.termination_mount.close()
            if self.network is not None:
                self.network.close()
            infrastructure_failure: BaseException | None = None
            if self.infrastructure is not None:
                try:
                    self.infrastructure.close()
                except BaseException as error:
                    # Its own read-only handles were all attempted exactly
                    # once. Existing workers are already drained above: do
                    # not strand the remaining source/driver metadata solely
                    # because one of those handle closes reported a failure.
                    infrastructure_failure = error
            if self.release_sources is not None:
                self.release_sources.close()
            if self.driver is not None:
                self.driver.close()
            if self.source is not None:
                self.source.close()
            self.closed = self.closed_pin = True
            if infrastructure_failure is not None:
                raise infrastructure_failure
