"""Original installed GPU member service, not a native/current authority.

Same host/lease/central assembly. Own only four new private metadata listeners;
retain partial attempts and immutable records, never discover, unlink or rebind.
Worker restart reuses this service. Whole creator loss needs signed recovery.
"""

import os
import socket
import stat
import threading
import time
from dataclasses import asdict

from gpu_platform_evidence import canonical

from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_device_infrastructure import InfrastructureDeviceBoundaryPolicy
from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease
from gpu_platform_agent.runtime_cri_transport import PROFILE, SocketPin
from gpu_platform_agent.runtime_daemon_enrollment import (
    OriginalDaemonEnrollmentOwner,
    OriginalDaemonMemberPlan,
)
from gpu_platform_agent.runtime_gpu_host_assembly import OriginalGPUHostMemberAssembly, _snapshot
from gpu_platform_agent.runtime_gpu_host_inputs import OriginalGPUHostNativeInputs
from gpu_platform_agent.runtime_gpu_host_plan import check
from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
from gpu_platform_agent.runtime_sandbox_service import SandboxServiceLayout
from gpu_platform_agent.scoped_runc import DirectoryPin, opened


class OriginalGPUHostService:
    def __init__(
        self,
        runtime,
        binding,
        allocation_plan,
        start_before,
        *,
        creation_lease,
        policy,
        native_inputs,
        member_inputs,
        layout,
    ):
        check(type(runtime) is OriginalGPUHostRuntime)
        check(type(policy) in {DeviceBoundaryPolicy, InfrastructureDeviceBoundaryPolicy})
        check(type(creation_lease) is OriginalGPUPlanCreationLease)
        check(type(native_inputs) is OriginalGPUHostNativeInputs)
        check(native_inputs.runtime is runtime and native_inputs.lease is creation_lease)
        check(type(layout) is SandboxServiceLayout and type(member_inputs) is dict)
        required = {
            "factory",
            "handoff",
            "upstream",
            "options",
            "runtime_environment",
            "archive",
            "shim_executable_sha256",
            "shim_namespaces",
            "caller_executable_sha256",
            "argv_prefix",
        }
        check(required <= member_inputs.keys() <= required | {"group_origin", "producer"})
        if "producer" in member_inputs:
            from gpu_platform_agent.runtime_gpu_oci import OriginalGPUOCIApproval

            check(type(member_inputs["producer"]) is OriginalGPUOCIApproval)
            member_inputs["producer"].current()
            check(member_inputs["producer"].execution.gpu_lease is creation_lease)
        check(member_inputs["factory"]["creation_lease"] is creation_lease)
        check(member_inputs["handoff"]["creation_lease"] is creation_lease)
        check(member_inputs["handoff"].get("gpu_managed") is True)
        check(
            len({layout.directory, layout.source_root, layout.launch_root, layout.bundle_root}) == 4
        )
        creation_lease.check_plan(
            binding,
            allocation_plan,
            start_before,
            runtime.owner.creator,
            runtime.owner.daemon_handle,
        )
        check(creation_lease.gpu_host_member_builder is None)
        self.runtime, self.lease, self.policy, self.native_inputs = (
            runtime,
            creation_lease,
            policy,
            native_inputs,
        )
        self.binding, self.allocation_plan, self.start_before = (
            binding,
            allocation_plan,
            start_before,
        )
        self.inputs, self.layout, self.pid = dict(member_inputs), layout, os.getpid()
        self.directories = tuple(
            (getattr(layout, n), getattr(layout, n + "_pin"))
            for n in ("directory", "source_root", "launch_root", "bundle_root")
        ) + tuple(
            (p, DirectoryPin.capture(p))
            for p in (
                layout.source_root + "/k8s.io",
                layout.source_root + "/enrollment",
                layout.source_root + "/enrollment/k8s.io",
                layout.launch_root + "/k8s.io",
            )
        )
        self.pin = self._policy()
        self.ports: dict[str, tuple[socket.socket, str, DirectoryPin, SocketPin]] = {}
        self.port_pin = _snapshot(self.ports)
        self.plan: OriginalDaemonMemberPlan | None = None
        self.owner: OriginalDaemonEnrollmentOwner | None = None
        self.assembly: OriginalGPUHostMemberAssembly | None = None
        self.composition_pin = self._composition()
        self.attempted = self.attempted_pin = self.installed = self.closed = False
        self._install_thread = self._install_thread_pin = None
        self.lock, self.stop = threading.RLock(), threading.Event()
        self.thread = None
        self.errors = []
        self.current()
        creation_lease.bind_host_member_service(self)  # Same lease before ANY listener I/O.

    def __repr__(self):
        return "OriginalGPUHostService()"

    def _policy(self):
        return _snapshot(
            (
                self.runtime,
                self.lease,
                self.policy,
                self.native_inputs,
                self.binding,
                canonical(self.binding.model_dump(mode="json")),
                self.allocation_plan,
                self.start_before,
                self.inputs,
                self.layout,
                self.directories,
                tuple((path, asdict(pin)) for path, pin in self.directories),
                self.pid,
            )
        )

    def _composition(self):
        return _snapshot((self.plan, self.owner, self.assembly))

    def _local(self):
        # Also used by original lease current: do not gate signed owned cleanup
        # on an open metadata worker/listener. No recursive lease/host polling.
        check(self.pid == os.getpid() and self.pin == self._policy())
        check(self.attempted is self.attempted_pin)
        check(self._install_thread is self._install_thread_pin)
        check(self.port_pin == _snapshot(self.ports))
        check(self.composition_pin == self._composition())

    def current(self):
        self._local()  # Before inherited locks or file/peer IO.
        check(not self.closed)
        self.lease.current()
        self.runtime._local()
        self.native_inputs.current()
        check(self.lease.owner is self.runtime.owner)
        check(self.policy.ancestor_level == 2)
        check(self.policy.ancestor_id == self.runtime.host.groups["parent"].inspect().inode)
        check(self.lease.gpu_host_member_service in {None, self})
        for path, pin in self.directories:
            with opened(path, directory=True) as fd:
                pin.matches(fd)
                info = os.fstat(fd)
                check(info.st_uid == os.getuid() and info.st_gid == os.getgid())
                if type(pin) is DirectoryPin:
                    check(stat.S_IMODE(info.st_mode) == 0o700)
        for listener, path, parent, pin in self.ports.values():
            check(listener.getsockname() == path and not listener.getblocking())
            check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
            with opened(self.layout.directory, directory=True) as fd:
                parent.matches(fd)
                pin.matches(fd, path.rsplit("/", 1)[-1])
        self._local()

    def _listen(self, name):
        self.current()
        path = self.layout.directory + "/" + name
        check(len(path.encode()) <= 107)
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        try:
            listener.bind(path)  # Reject any existing inode; preserve partial attempts.
            before = os.stat(path, follow_symlinks=False)
            check(stat.S_ISSOCK(before.st_mode) and before.st_uid == os.getuid())
            os.chmod(path, 0o600, follow_symlinks=False)
            after = os.stat(path, follow_symlinks=False)
            check((before.st_dev, before.st_ino) == (after.st_dev, after.st_ino))
            listener.listen(8)
            listener.setblocking(False)
            self.ports[name] = (listener, path, self.layout.directory_pin, SocketPin.capture(path))
            self.port_pin = _snapshot(self.ports)
            self.current()
        except BaseException:
            if name not in self.ports:
                listener.close()  # New unpublished FD only; original socket inode remains.
            raise

    def _member_inputs(self):
        return self.inputs | dict(
            native_port=self.ports["native"],
            launch_port=self.ports["launch"],
            source_port=self.ports["source"],
            launch_root=self.layout.launch_root,
            launch_root_pin=self.layout.launch_root_pin,
            bundle_root=self.layout.bundle_root,
            bundle_root_pin=self.layout.bundle_root_pin,
        )

    def check_plan_inputs(self, inputs):
        """Only this original installation thread may compose its one builder."""
        self.current()
        check(self._install_thread == threading.get_ident())
        check(self.attempted and not self.installed and self.plan is None)
        check(set(self.ports) == {"native", "launch", "source", "enroll"})
        check(_snapshot(inputs) == _snapshot(self._member_inputs()))

    def install(self):
        check(self.pid == os.getpid())
        with self.lock:
            self.current()
            check(not self.attempted and not self.installed)
            self.attempted = self.attempted_pin = True
            self._install_thread = self._install_thread_pin = threading.get_ident()
            try:
                self._install()
            finally:
                self._install_thread = self._install_thread_pin = None

    def _install(self):
        for name in ("native", "launch", "source", "enroll"):
            self._listen(name)
        self.plan = self.runtime.member_plan(
            self.binding,
            self.allocation_plan,
            self.start_before,
            creation_lease=self.lease,
            policy=self.policy,
            native_inputs=self.native_inputs,
            member_inputs=self._member_inputs(),
            source_root=self.layout.source_root,
        )
        assert self.plan is not None
        self.assembly = self.plan.builder.builder
        self.composition_pin = self._composition()
        check(type(self.assembly) is OriginalGPUHostMemberAssembly)
        self.owner = OriginalDaemonEnrollmentOwner(self.plan, *self.ports["enroll"])
        self.composition_pin = self._composition()
        self.current()
        self.installed = True

    def client_record(self):
        self.current()
        check(self.installed)
        _, path, parent, pin = self.ports["native"]
        return dict(
            profile=PROFILE,
            socket_path=path,
            parent_pin=asdict(parent),
            socket_pin=asdict(pin),
            peer_uid=pin.owner,
            peer_gid=pin.group,
        )

    def _observation_node(self):
        """Resolve only the retained first-Create graph; no CID/path adoption."""
        from gpu_platform_agent.runtime_cri_control import PreCreateControl
        from gpu_platform_agent.runtime_cri_peer import CRIFirstCreateAuthorizer, CRIShimAuthorizer
        from gpu_platform_agent.runtime_daemon_supply import (
            OriginalDaemonMember,
            OriginalDaemonOwner,
        )
        from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
        from gpu_platform_agent.runtime_gpu_node import GPUNode

        self.current()  # No service/execution lock: creator metadata comes first.
        check(self.installed and self.plan is not None and self.assembly is not None)
        check(self.owner is not None and self.owner.plan is self.plan)
        plan, assembly = self.plan, self.assembly
        assert plan is not None and assembly is not None
        check(type(plan) is OriginalDaemonMemberPlan)
        check(type(assembly) is OriginalGPUHostMemberAssembly)
        member = plan.member
        check(type(member) is OriginalDaemonMember and assembly.member is member)
        assert member is not None
        check(plan.target is member.target and assembly.lease is self.lease)
        check(plan.source is assembly.source and plan.source is not None)
        assert member is not None and plan.source is not None
        check(type(plan.source) is OriginalDaemonOwner)
        check(plan.source.member is member and plan.creation_lease is self.lease)
        check(member.factory["creation_lease"] is self.lease)
        control = member.control
        check(type(control) is PreCreateControl and control.target is member.target)
        control._current()
        first = control.first
        check(type(first) is CRIFirstCreateAuthorizer and first.target is member.target)
        first._current()
        check(first.creation_lease is self.lease and first.bound is not None)
        node = first.node
        check(
            type(node) is GPUNode
            and node.handler.native.target.container_id == member.target.container_id
        )
        check(
            type(first.bound) is CRIShimAuthorizer
            and first.bound.permissions is node.handler.authority.current_reader
        )
        issuer = node.handler.authority.gpu_allocation_issuer
        check(type(issuer) is OriginalGPUAllocationIssuer and issuer.creation_lease is self.lease)
        check(issuer.node is node and issuer.creation_lease.owner is self.runtime.owner)
        return node, (plan, assembly, member, plan.source, control, first, first.bound, issuer)

    def _operating_control_current(self, node, context):
        from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
        from gpu_platform_agent.runtime_gpu_operating_sources import OriginalGPUOperatingSources
        from gpu_platform_agent.runtime_operating_control import opt_in

        execution = self.runtime.execution
        check(type(execution) is OriginalGPUHostExecution)
        execution._local()
        check(execution.gpu is self and opt_in(execution.value))
        retained = execution.observation
        check(retained is not None and retained.operating and retained.context is context)
        check(retained.value == execution.value["operating_control"])
        retained.current(
            allow_draining=True
        )  # Finish accepted requests before close, not cancellation.
        source = self.lease.owner.gpu_release_sources
        check(type(source) is OriginalGPUOperatingSources and source.owner is self.lease.owner)
        issuer = node.handler.authority.gpu_allocation_issuer
        check(issuer.driver_lifecycle is None and issuer.operating_policy is not None)
        check(issuer.operating_policy is issuer._operating_policy_pin)
        check(source.source is issuer.operating_policy.source)
        check(
            canonical(node.handler.authority.journal.state()["gpu_operating_policy"])
            == issuer.operating_policy.raw
        )
        # This is original composition, not a new admission/source-live gate on
        # stopping an Owned lifetime. Each existing native/producer/claim path
        # still performs its own current rights/source/receipt checks.

    def observation_control(self, context, *, authorize, operating=False):
        """Bind existing private mTLS to this service's ORIGINAL retained Node.

        Installation supplies TLS/current-peer authorization and owns accepted
        connections. The default remains observation-only. Explicit original
        v4 control adds only its bounded end/raw/claim operations, never launch
        or physical authority. No listener, discovery, replay or cleanup gate.
        """
        from gpu_platform_agent.runtime_control_transport import (
            OBSERVATION_REFERENCE,
            RuntimeControlServer,
        )

        check(self.pid == os.getpid() and callable(authorize) and type(operating) is bool)
        from gpu_platform_agent.runtime_operating_control import OPERATIONS

        allowed = (
            OPERATIONS
            if operating
            else {OBSERVATION_REFERENCE, "rm-history-finish-exited", "observation-flush"}
        )
        with self.lease.owner.metadata:
            node, original = self._observation_node()
            if operating:
                self._operating_control_current(node, context)

        def current_peer(peer, target, custody, operation):
            # RuntimeControlServer already holds SAME creator metadata -> S1.
            # Never borrow service.lock/execution.lock in this callback.
            check(operation in allowed)
            current_node, current = self._observation_node()
            check(
                current_node is node and all(a is b for a, b in zip(current, original, strict=True))
            )
            if operating:
                self._operating_control_current(node, context)
            check(authorize(peer, target, custody, operation) is None)
            after_node, after = self._observation_node()
            check(after_node is node and all(a is b for a, b in zip(after, original, strict=True)))
            if operating:
                self._operating_control_current(node, context)

        return RuntimeControlServer(node, context, authorize=current_peer)

    def observation_owner(self, listener, context, *, authorize, workers=4, operating=False):
        """Use the existing bounded scheduler, retaining only a socket duplicate.

        The installer owns the already-listening nonblocking TCP socket/TLS
        context/current-peer scope and original service lifetime. Stop/drain
        this owner before closing that service; never infer native/GPU return.
        """
        from gpu_platform_agent.runtime_control_owner import RuntimeControlOwner

        return RuntimeControlOwner(
            listener,
            self.observation_control(context, authorize=authorize, operating=operating),
            workers=workers,
        )

    def _serve(self):
        try:
            assert self.owner is not None
            self.owner.run(self.stop)
        except Exception:
            self.errors.append(True)  # No private exception text retained.

    def start(self):
        check(self.pid == os.getpid())
        with self.lock:
            self.current()
            check(self.installed and self.owner is not None and not self.errors)
            assert self.owner is not None
            check(self.thread is None or not self.thread.is_alive())
            self.owner.publish()  # Existing immutable enrollment record and CAS.
            self.stop.clear()
            self.thread = threading.Thread(target=self._serve)
            self.thread.start()
            until = time.monotonic() + 5
            while not self.owner.accept_ready.is_set():
                check(self.thread.is_alive() and not self.errors and time.monotonic() < until)
                self.stop.wait(0.001)  # Observation timeout never cancels accepted work.

    def stop_worker(self):
        check(self.pid == os.getpid())
        with self.lock:
            self.stop.set()
            if self.thread is not None:
                self.thread.join()  # Drain same original work, no timeout/retry/kill.

    def close(self):
        check(self.pid == os.getpid())
        with self.lock:
            if self.closed:
                return
            self.stop_worker()
            if self.owner is not None:
                self.owner.close()
            if self.plan is not None:
                self.plan.close()
            if self.assembly is not None and self.assembly.member is not None:
                self.assembly.member.close()  # Original partial metadata, no native cancellation.
            for port in self.ports.values():
                port[0].close()
            self.closed = True  # Never unlink records, release GPU/hold or close borrowed host.
