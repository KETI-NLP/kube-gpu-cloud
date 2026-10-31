"""Concrete installation composition, not an incoming callback or authority.

Uses the SAME installed listeners, host/creator lease and central preparation.
No source/key/journal creation, endpoint discovery, native effect or accountant.
Retain this object and its partial originals after failure; never rebuild them.
"""

import os
import socket

from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_allocation as allocation
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.runtime_cri_origin import ShimOrigin
from gpu_platform_agent.runtime_cri_transport import SocketPin
from gpu_platform_agent.runtime_daemon_endpoint import OriginalDaemonEndpointReceipt
from gpu_platform_agent.runtime_daemon_supply import OriginalDaemonMember, OriginalDaemonOwner
from gpu_platform_agent.runtime_gpu_host_inputs import OriginalGPUHostNativeInputs
from gpu_platform_agent.runtime_gpu_host_plan import check
from gpu_platform_agent.runtime_member_graph import OriginalMemberGraph
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_sandbox_service import BundleParentPin
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts
from gpu_platform_agent.strict_json import decode_json


def _snapshot(value):
    """Type-exact values and retained original ports, never external equality.

    The opaque value is retained after its identity discriminator so its id
    cannot be recycled. Equal-but-distinct ports never get an __eq__ call.
    This is only an input pin: each original port still checks its own current.
    """
    if type(value) is dict:
        check(all(type(k) is str for k in value))
        return dict, tuple(sorted((k, _snapshot(v)) for k, v in value.items()))
    if type(value) in {tuple, list}:
        return type(value), tuple(_snapshot(v) for v in value)
    if type(value) in {type(None), bool, int, float, str, bytes}:
        return type(value), value
    return "original", id(value), value


class OriginalGPUHostMemberAssembly:
    def __init__(
        self,
        runtime,
        creation_lease,
        policy,
        native_inputs,
        *,
        factory,
        handoff,
        upstream,
        options,
        runtime_environment,
        archive,
        bundle_root,
        bundle_root_pin,
        shim_executable_sha256,
        shim_namespaces,
        caller_executable_sha256,
        argv_prefix,
        native_port,
        launch_port,
        source_port,
        launch_root,
        launch_root_pin,
        group_origin=None,
        producer=None,
    ):
        from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
        from gpu_platform_agent.cgroup_device_infrastructure import (
            InfrastructureDeviceBoundaryPolicy,
        )
        from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease
        from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime

        check(type(runtime) is OriginalGPUHostRuntime)
        from gpu_platform_agent.runtime_gpu_oci import OriginalGPUOCIApproval

        check(producer is None or type(producer) is OriginalGPUOCIApproval)
        if producer is not None:
            producer.current()
            check(producer.execution.gpu_lease is creation_lease)
        self.producer = producer
        check(type(creation_lease) is OriginalGPUPlanCreationLease)
        check(type(policy) in {DeviceBoundaryPolicy, InfrastructureDeviceBoundaryPolicy})
        check(type(native_inputs) is OriginalGPUHostNativeInputs)
        check(native_inputs.runtime is runtime and native_inputs.lease is creation_lease)
        check(type(factory) is type(handoff) is dict)
        check(factory.get("creation_lease") is handoff.get("creation_lease") is creation_lease)
        check(
            not handoff.keys()
            & {"directory", "directory_pin", "allocation", "program", "image", "pod_mounts"}
        )
        check(handoff.get("gpu_managed") is True)
        check("network_membership" not in handoff)  # Only SAME graph below may supply it.
        check(not factory.keys() & {"gpu_host_runtime", "gpu_kernel_policy", "gpu_native_inputs"})
        check(factory.get("os_reader") is None)
        check(type(factory.get("permission_remote")) is RuntimePermissionRemote)
        check(type(upstream) is KubernetesHTTPS)
        check(type(options) is bytes and 0 < len(options) <= 32768)
        for path in (archive, bundle_root, launch_root):
            path_parts(path)
        check(type(bundle_root_pin) in {BundleParentPin, DirectoryPin})
        check(type(launch_root_pin) is DirectoryPin)
        sha(shim_executable_sha256)
        sha(caller_executable_sha256)
        check(type(shim_namespaces) is tuple and len(shim_namespaces) == 3)
        check(all(type(p) is tuple and len(p) == 2 for p in shim_namespaces))
        check(all(type(v) is int and v >= 0 for p in shim_namespaces for v in p))
        check(type(argv_prefix) is tuple and bool(argv_prefix))
        check(all(type(v) is str and v and "\0" not in v for v in argv_prefix))
        check(group_origin is None or type(group_origin) is ShimOrigin)
        self.runtime, self.lease, self.policy, self.native_inputs = (
            runtime,
            creation_lease,
            policy,
            native_inputs,
        )
        self.factory, self.handoff = dict(factory), dict(handoff)
        self.upstream, self.remote = upstream, factory["permission_remote"]
        self.options, self.environment = options, canonical(runtime_environment)
        check(type(runtime_environment) is dict)
        self.archive, self.bundle_root, self.bundle_root_pin = archive, bundle_root, bundle_root_pin
        self.shim_sha, self.shim_namespaces = shim_executable_sha256, shim_namespaces
        self.caller_sha, self.argv_prefix = caller_executable_sha256, argv_prefix
        self.ports = native_port, launch_port, source_port
        check(all(type(port) is tuple and len(port) == 4 for port in self.ports))
        check(len({port[1] for port in self.ports}) == 3)
        check(len({id(port[0]) for port in self.ports}) == 3)
        self.launch_root, self.launch_root_pin, self.origin = (
            launch_root,
            launch_root_pin,
            group_origin,
        )
        self.launch_leaf = DirectoryPin.capture(launch_root + "/k8s.io")
        self.pid = os.getpid()
        self.pin = self._policy()
        self.attempted = False
        self.attempted_pin = False
        self.prepared = self.graph = self.endpoint = self.member = self.source = None
        self.metadata_current = self.metadata_current_pin = None
        self.current()

    def __repr__(self):
        return "OriginalGPUHostMemberAssembly()"

    def _policy(self):
        value = _snapshot(
            (
                self.runtime,
                self.lease,
                self.policy,
                self.native_inputs,
                self.factory,
                self.handoff,
                self.upstream,
                self.remote,
                self.upstream.config,
                self.remote.transport,
                self.remote.transport.http,
                self.remote.clock,
                self.remote.transport.server,
                self.remote.transport.kind,
                self.options,
                self.environment,
                self.archive,
                self.bundle_root,
                self.bundle_root_pin,
                self.shim_sha,
                self.shim_namespaces,
                self.caller_sha,
                self.argv_prefix,
                self.ports,
                self.launch_root,
                self.launch_root_pin,
                self.launch_leaf,
                self.origin,
                self.pid,
            )
        )
        return value if self.producer is None else (value, self.producer, self.producer.identity())

    def current(self):
        check(self.pid == os.getpid())  # Before an inherited original creator lock.
        check(self.pin == self._policy())
        check(self.attempted is self.attempted_pin)
        check(self.metadata_current is self.metadata_current_pin)
        if self.metadata_current is not None:
            self.metadata_current._local()  # No recursive current/central polling.
        self.lease.current()  # Same COMPLETE host admission AND original lease loss latch.
        self.runtime._local()
        check(self.lease.owner is self.runtime.owner)
        self.native_inputs.current()
        for path, pin in (
            (self.bundle_root, self.bundle_root_pin),
            (self.launch_root, self.launch_root_pin),
            (self.launch_root + "/k8s.io", self.launch_leaf),
        ):
            with opened(path, directory=True) as fd:
                pin.matches(fd)
        for port in self.ports:
            check(type(port) is tuple and len(port) == 4)
            listener, path, parent, pin = port
            check(type(listener) is socket.socket and type(parent) is DirectoryPin)
            check(type(pin) is SocketPin)
            path_parts(path)
            check(listener.getsockname() == path and not listener.getblocking())
            check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
            with opened(path.rsplit("/", 1)[0], directory=True) as fd:
                parent.matches(fd)
                pin.matches(fd, path.rsplit("/", 1)[-1])
        if self.origin is not None:
            self.origin.current()
        check(self.pin == self._policy())  # Do not adopt substitutions during I/O.

    def __call__(self, target, intent, **host_inputs):
        check(self.pid == os.getpid())
        with self.lease.owner.metadata:
            self.current()
            check(not self.attempted)
            check(
                host_inputs
                == dict(
                    creation_lease=self.lease,
                    gpu_host_runtime=self.runtime,
                    gpu_kernel_policy=self.policy,
                    gpu_native_inputs=self.native_inputs,
                )
            )
            self.lease._target(target)
            intent = decode_json(canonical(intent), "original allocation intent")
            check(allocation.intent_sha256(intent) == target.allocation_sha256)
            self.attempted = self.attempted_pin = True  # BEFORE central I/O; never reset.
            self.prepared = self.remote.prepare_member(target, current=self.current)
            self.graph = OriginalMemberGraph(target, self.prepared, self.upstream)
            from gpu_platform_agent.runtime_sandbox_cni import OriginalSandboxCNI

            handoff = self.handoff
            if self.producer is not None:
                plan = self.lease.gpu_host_member_service.plan
                handoff = handoff | {
                    "expected_spec_sha256": self.producer.expected_spec(
                        plan, target, handoff.get("expected_spec_sha256")
                    )
                }
                handoff = handoff | self.producer.mount_inputs(target, self.handoff["mounts"])
            if type(handoff.get("network_namespace")) is OriginalSandboxCNI:
                handoff = handoff | {"network_membership": self.graph}
            bundle = self.bundle_root + "/" + target.container_id
            self.endpoint = OriginalDaemonEndpointReceipt(
                "k8s.io",
                target,
                bundle,
                boot_id=target.boot_id,
                executable_sha256=self.shim_sha,
                namespaces=self.shim_namespaces,
            )
            native, launch, source = self.ports
            factory = self.factory | host_inputs
            if factory.get("current_reader") is None:
                from gpu_platform_agent.runtime_gpu_host_metadata import (
                    OriginalGPUHostMetadataCurrent,
                )

                self.metadata_current = OriginalGPUHostMetadataCurrent(self, target)
                self.metadata_current_pin = self.metadata_current
                factory["current_reader"] = self.metadata_current
            self.member = OriginalDaemonMember(
                "k8s.io",
                target=target,
                options=self.options,
                endpoint_reader=self.endpoint,
                membership=self.graph,
                handoff=handoff
                | {"directory": bundle, "allocation": decode_json(canonical(intent), "intent")},
                factory=factory,
                runtime_environment=decode_json(self.environment, "runtime environment"),
                archive=self.archive,
                caller_executable_sha256=self.caller_sha,
                argv_prefix=self.argv_prefix,
                native_listener=native[0],
                native_path=native[1],
                native_parent_pin=native[2],
                native_socket_pin=native[3],
                launch_listener=launch[0],
                launch_path=launch[1],
                launch_parent_pin=launch[2],
                launch_socket_pin=launch[3],
                launch_root=self.launch_root,
                creator=self.runtime.owner.creator,
                group_origin=self.origin,
            )
            self.source = OriginalDaemonOwner(
                self.member, *source, daemon_handle=self.runtime.owner.daemon_handle
            )
            self.current()
            return self.member, self.source
