"""Official pre-CID host -> original creator/daemon -> existing GPU installer.

Trusted installation API, not an incoming CRI factory or a GPU current proof.
Retain this SAME session through metadata worker restarts. Never replace a lost
owner, discover a matching child, retry an unknown spawn/stop, or clear claims.
"""

import json
import os
import select
import threading
from contextlib import contextmanager, nullcontext
from dataclasses import asdict
from typing import cast

from gpu_platform_evidence import canonical, digest

from gpu_platform_agent.cgroup_device_link import BpfCgroupDeviceLink
from gpu_platform_agent.cgroup_device_link_pin import OriginalLinkPinPort
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel
from gpu_platform_agent.runtime_creator_lease import OriginalDaemonCreator
from gpu_platform_agent.runtime_daemon_process import (
    CNI_PROFILES,
    OriginalDaemonProcess,
    validate_execution_envelope,
)
from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
from gpu_platform_agent.runtime_gpu_host_daemon import recorded, response
from gpu_platform_agent.runtime_gpu_host_install import OriginalGPUHostInstaller
from gpu_platform_agent.runtime_gpu_host_plan import check
from gpu_platform_agent.runtime_gpu_kernel_custody import preflight_host_fds
from gpu_platform_agent.runtime_gpu_kernel_install import OriginalGPUKernelInstaller
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts

STARTUP_PROFILE = "gpu-platform-original-gpu-host-startup/v2"
EXECUTION_STARTUP_PROFILE = "gpu-platform-original-gpu-host-startup/v3"
BOOTSTRAP_STARTUP_PROFILE = "gpu-platform-original-gpu-host-startup/v4"
STARTUP_STAGES = frozenset(
    {
        "configured",
        "parent",
        "creator",
        "self-custody",
        "creator-handle",
        "daemon-inputs",
        "daemon-intent",
        "daemon-spawn",
        "daemon-response",
        "owner",
        "admission",
        "bind-admission",
        "current",
        "ready",
    }
)


def startup_diagnostic(stage):
    """Closed product stage only: no exception text, traceback, credentials or rights."""
    check(type(stage) is str and stage in STARTUP_STAGES)
    return {"event": "RuntimeGPUHostStartupDiagnostic", "stage": stage, "authority": False}


def _link_pin_inputs(directory, pin, *, current):
    """Original installation input only; no capture, mount, pin or grant."""
    check((directory is None) == (pin is None))
    if directory is None:
        return {}
    path_parts(directory)
    check(type(pin) is DirectoryPin)
    check(all(type(v) is int and v >= 0 for v in pin.__dict__.values()))
    check(pin.inode > 0 and pin.owner == 0 and pin.mode == 0o40700)
    if current:
        with opened(directory, directory=True) as fd:
            pin.matches(fd)
    return dict(link_pin_directory=directory, link_pin_directory_pin=pin)


def _startup_inputs(value):
    """Closed detached installation file; explicit v3 wires original execution.

    v1 keeps its wire and metadata-only default. v2 explicitly carries the
    ORIGINAL provisioned private directory pin; it never discovers/recaptures
    one. Read-only inspection/cleanup can decode it after that mount is lost.
    """
    from gpu_platform_evidence.node_observation import shape

    from gpu_platform_agent.runtime_gpu_host_daemon import request

    # Detach before any journal/manager/filesystem I/O. A caller mutation cannot
    # silently substitute a new declaration after the first validation.
    value = json.loads(canonical(value))
    v4 = type(value) is dict and value.get("profile") == BOOTSTRAP_STARTUP_PROFILE
    v3 = type(value) is dict and value.get("profile") == EXECUTION_STARTUP_PROFILE
    v2 = type(value) is dict and value.get("profile") == STARTUP_PROFILE
    shape(
        value,
        "journal manager daemon"
        + (" profile link_pin" if v2 or v3 or v4 else "")
        + (" execution" if v3 or v4 else "")
        + (" bootstrap_credentials" if v4 else ""),
    )
    if v4:
        from gpu_platform_agent.runtime_gpu_host_bootstrap import declaration, transport_inputs

        shape(value["journal"], "directory attempt_id host_bootstrap")
        path_parts(value["journal"]["directory"])
        from gpu_platform_evidence.node_observation import uuid

        uuid(value["journal"]["attempt_id"])
        bootstrap = declaration(value["journal"]["host_bootstrap"])
        value["journal"]["host_bootstrap"] = bootstrap
        check(all(value[k] == bootstrap[k] for k in ("manager", "daemon", "link_pin")))
        value["bootstrap_credentials"] = transport_inputs(value["bootstrap_credentials"], bootstrap)
    else:
        shape(
            value["journal"],
            "directory registered items attempt_id pilot_target admission_receipt_sha256 admission_expected_subject",
        )
    shape(value["manager"], "manager_sha256 library library_sha256")
    request(value["daemon"])
    options = {}
    if v3 or (v4 and value["execution"] is not None):
        from gpu_platform_agent.runtime_gpu_host_execution import inputs as execution_inputs

        value["execution"] = execution_inputs(value["execution"])
        if v4:
            from gpu_platform_agent.runtime_gpu_host_execution import _target

            bootstrap_target = value["journal"]["host_bootstrap"]["target"]
            scope = asdict(_target(value["execution"]).scope)
            check(
                all(scope[k] == bootstrap_target[k] for k in ("cluster_uid", "node_uid", "boot_id"))
            )
        check(value["daemon"]["execution_profile"] in CNI_PROFILES)
        check(
            value["execution"]["rpc"]["path"]
            == value["daemon"]["prefix"] + "/state/containerd.sock"
        )
        check(
            value["execution"]["network"]["directory"] == value["daemon"]["prefix"] + "/state/netns"
        )
    if v2 or v3 or v4:
        shape(value["link_pin"], "directory directory_pin")
        shape(value["link_pin"]["directory_pin"], "device inode owner mode")
        options = _link_pin_inputs(
            value["link_pin"]["directory"],
            DirectoryPin(**value["link_pin"]["directory_pin"]),
            current=False,
        )
    return value, options


class OriginalGPUHostRuntime:
    def __init__(
        self, host, *, link_pin_directory=None, link_pin_directory_pin=None, native_publisher=None
    ):
        from gpu_platform_agent.runtime_native_fd_custody import OriginalNativePublisher

        check(native_publisher is None or type(native_publisher) is OriginalNativePublisher)
        check(type(host) is OriginalGPUHostInstaller)
        host._current()
        if host.bootstrap is not None:
            check(link_pin_directory_pin is not None)
            check(
                host.bootstrap.declared["link_pin"]
                == {
                    "directory": link_pin_directory,
                    "directory_pin": asdict(link_pin_directory_pin),
                }
            )
        _link_pin_inputs(link_pin_directory, link_pin_directory_pin, current=True)
        # Trusted destination BEFORE member/factory construction. No mount or
        # directory creation here. The exact member binding arrives later.
        self.link_pin_directory, self.link_pin_directory_pin = (
            link_pin_directory,
            link_pin_directory_pin,
        )
        self.host, self.pid, self.lock = host, os.getpid(), threading.RLock()
        self.native_publisher = native_publisher
        self.creator = self.process = self.owner = self.boundary = None
        self.execution = self.execution_pin = None
        self.admission = None
        self.request = None
        self.attempted = self.closed = False
        self.startup_stage = "configured"
        self.process_pin = self.owner_pin = None
        self.pin = (
            host,
            host.plan.sha256,
            host.journal,
            self.pid,
            self.lock,
            link_pin_directory,
            link_pin_directory_pin,
            native_publisher,
        )

    def _local(self):
        check(self.pid == os.getpid() and not self.closed)
        check(
            self.pin
            == (
                self.host,
                self.host.plan.sha256,
                self.host.journal,
                self.pid,
                self.lock,
                self.link_pin_directory,
                self.link_pin_directory_pin,
                self.native_publisher,
            )
        )
        if self.process_pin is not None:
            check(self.process_pin == (self.creator, self.process, canonical(self.request)))
        if self.owner_pin is not None:
            check(self.owner is self.owner_pin)
        check(self.execution is self.execution_pin)

    def bind_execution(self, execution):
        """Retain same trusted frame before its source/image/connection IO."""
        from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution

        with self._guard():
            self._local()
            check(type(execution) is OriginalGPUHostExecution and execution.runtime is self)
            check(self.execution is self.execution_pin is None)
            self.execution = self.execution_pin = execution

    def _state(self):
        self._local()
        return self.host.journal.host_read()["operations"].get("daemon")

    @contextmanager
    def _guard(self):
        check(self.pid == os.getpid())
        # Same creator -> runtime -> host -> original manager order. A source
        # callback already holds creator metadata while RPC waits on it.
        while True:
            owner = self.owner_pin
            with nullcontext() if owner is None else owner.metadata, self.lock:
                # Startup can publish the owner while this worker waits for
                # runtime.lock. Release before taking the newly published
                # metadata lock; never invert creator -> runtime order.
                if owner is not self.owner_pin:
                    continue
                yield
                return

    def _event(self, phase, value=None):
        return self.host.journal.host_daemon_event(
            self.host.plan.record(), self.request, phase, value
        )

    def _publisher_current(self):
        """Deny new effects after loss of the SAME original parent.

        Reuse publication's held manager pidfd/peer. The original SELF move
        binds its custody immediately after the creator response, so this is
        deliberately not the full native publication/admission check. Never
        require a live publisher for original metadata stop/close or Raw recovery, and
        never interpret this check or its failure as native/GPU completion.
        """
        self._local()
        if self.native_publisher is not None:
            check(self.native_publisher.manager_current() is None)
        self._local()

    def start(self, *, self_custody=None, **inputs):
        check(self.pid == os.getpid())  # Before a possibly inherited lock.
        with self.lock:
            self._local()
            if self_custody is not None:
                from gpu_platform_agent.runtime_host_owned_command import _Custody

                check(type(self_custody) is _Custody)
                self_custody.current()
                check(self_custody.actor == self.host.plan.controller)
            check(not self.attempted and self._state() is None)
            self.attempted = True  # Same session cannot silently re-compose after a failure.
            self.startup_stage = "parent"
            self._publisher_current()
            self.host.install("parent")
            self.startup_stage = "creator"
            self._publisher_current()
            self.host.install("creator")
            if self_custody is not None:
                self.startup_stage = "self-custody"
                # Creator may ALREADY have moved this SELF before parent loss.
                # Bind that known response even then; this performs no new move.
                self_custody.place_self(self.host)
            self.startup_stage = "creator-handle"
            self._publisher_current()
            self.creator = self.host.creator_handle(
                **(
                    {"kernel_handle": self_custody.self_placement[1]}
                    if self_custody is not None
                    else {}
                )
            )
            self.startup_stage = "daemon-inputs"
            self._publisher_current()
            self.process = OriginalDaemonProcess(creator=self.creator, **inputs)
            self.request = json.loads(canonical(recorded(self.process)))
            self.process_pin = self.creator, self.process, canonical(self.request)
            self.startup_stage = "daemon-intent"
            if self_custody is not None:
                self_custody.current()
            self._publisher_current()
            check(self._event("HostDaemonIntent") == "IntentDurable")
            self.host._current()  # Fresh peer/view after durable intent, before spawn.
            if self.host.bootstrap is not None:
                self.host.bootstrap.current()
                self.host._current()
            self.startup_stage = "daemon-spawn"
            if self_custody is not None:
                self_custody.current()
            self._publisher_current()
            child = self.process.start()
            self.startup_stage = "daemon-response"
            self.host._current()
            value = json.loads(canonical({"daemon": asdict(child.inspect())}))
            creator = self.host.journal.host_status()["operations"]["creator"]["response"][
                "controller"
            ]
            response(self.host.plan.record(), self.request, creator, value)
            check(self._event("HostDaemonKnown", value) == "ResponseDurable")
            self.startup_stage = "owner"
            self.owner = OriginalDaemonCreator(self.creator, child, self.host.plan.scope)
            self.owner_pin = self.owner
            from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission

            self.startup_stage = "admission"
            self.admission = OriginalGPUHostAdmission(self)
            self.startup_stage = "bind-admission"
            self.owner.bind_host_admission(self.admission)
            self.startup_stage = "current"
            self.current()
            self.startup_stage = "ready"
            return self.owner  # SAME existing creator, never another lock/accountant.

    def current(self):
        with self._guard():
            from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission

            self._local()
            check(self.owner is not None and type(self.admission) is OriginalGPUHostAdmission)
            assert self.owner is not None and self.admission is not None
            check(
                self.admission.runtime is self and self.admission is self.owner.gpu_host_admission
            )
            # Original owner current already invokes this exact runtime's
            # complete host/S1 gate. Do not repeat it before the same call.
            self.owner.current()

    def _admission(self):
        """Called under SAME metadata/runtime locks, no recursive owner.current."""
        self._local()
        self._publisher_current()
        state = self._state()
        check(state is not None and state["response"] is not None and not state["stop_requested"])
        check(self.process is not None and self.owner is not None)
        assert self.process is not None and self.owner is not None
        check(state["request"] == self.request == recorded(self.process))
        self.host.inspect_known("parent")
        self.host.inspect_known("creator")
        self.process.current()
        check(
            state["response"]
            == json.loads(canonical({"daemon": asdict(self.process.daemon_handle.inspect())}))
        )
        check(
            self.owner.creator is self.creator
            and self.owner.daemon_handle is self.process.daemon_handle
        )
        self._publisher_current()  # Earlier live read is not a lease across host/process IO.

    def configure_gpu(self, node, creation_lease, policy, *, kernel=None, bootstrap_sha256=None):
        """Same startup pins -> existing journal/kernel installer -> existing issuer.

        Does not allocate/open/start. Root installation may affect future GPU
        opens, so it still performs the existing permission/identity checks.
        """
        with self._guard():
            self.current()
            assert self.owner is not None
            check(creation_lease.owner is self.owner)
            check(node.handler.native.target.scope == self.host.plan.scope)
            with self.owner.metadata:
                self._retain_reference(node, bootstrap_sha256)
                self._install_boundary(node, creation_lease, policy, kernel=kernel)
                self.current()
                issuer = node.handler.authority.gpu_allocation_issuer
                if issuer is not None:
                    check(
                        type(issuer) is OriginalGPUAllocationIssuer
                        and issuer.creation_lease is creation_lease
                    )
                    check(issuer.custody.host_init is self.host.manager.peer)
                    return issuer
                assert self.boundary is not None
                custody = self.boundary.custody_for(creation_lease)
                return OriginalGPUAllocationIssuer(node, custody)

    def member_plan(
        self,
        binding,
        allocation_plan,
        start_before,
        *,
        creation_lease,
        policy,
        build_member=None,
        native_inputs=None,
        member_inputs=None,
        source_root="/var/lib/gpu-platform/runtime-custody/daemon-supply",
    ):
        """Install the original enrollment plan using a retained pre-CID lease.

        The trusted builder receives lease/runtime/policy BEFORE constructing
        the member and its pinned factory. No new lease/listener/current port,
        RPC-selected input, post-construction mutation or effect retry here.
        """
        from gpu_platform_agent.runtime_daemon_enrollment import OriginalDaemonMemberPlan
        from gpu_platform_agent.runtime_gpu_host_member import OriginalGPUHostMemberBuilder

        with self._guard():
            self.current()
            assert self.owner is not None
            from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease

            check(type(creation_lease) is OriginalGPUPlanCreationLease)
            creation_lease.check_plan(
                binding, allocation_plan, start_before, self.owner.creator, self.owner.daemon_handle
            )
            check((build_member is None) != (member_inputs is None))
            service = creation_lease.gpu_host_member_service
            if service is not None:
                check(build_member is None and member_inputs is not None)
                service.check_plan_inputs(member_inputs)
            if member_inputs is not None:
                from gpu_platform_agent.runtime_gpu_host_assembly import (
                    OriginalGPUHostMemberAssembly,
                )

                check(type(member_inputs) is dict)
                build_member = OriginalGPUHostMemberAssembly(
                    self, creation_lease, policy, native_inputs, **member_inputs
                )
            builder = OriginalGPUHostMemberBuilder(
                self, creation_lease, policy, build_member, native_inputs=native_inputs
            )
            return OriginalDaemonMemberPlan(
                binding,
                allocation_plan,
                start_before,
                build_member=builder,
                creation_lease=creation_lease,
                creator=self.owner.creator,
                daemon_handle=self.owner.daemon_handle,
                source_root=source_root,
                producer=getattr(build_member, "producer", None),
            )

    def member_service(self, binding, allocation_plan, start_before, **inputs):
        """Same installed host/lease, official listener/enrollment lifecycle."""
        from gpu_platform_agent.runtime_gpu_host_service import OriginalGPUHostService

        with self._guard():
            self.current()
            return OriginalGPUHostService(self, binding, allocation_plan, start_before, **inputs)

    def _install_boundary(self, node, creation_lease, policy, *, kernel=None):
        """Caller holds original creator/runtime locks; no member grant yet."""
        self.current()
        check(creation_lease.owner is self.owner)
        check(node.handler.native.target.scope == self.host.plan.scope)
        if self.boundary is None:
            # Reject known unreadable/foreign FD/VMA state BEFORE claiming the
            # irreversible root slot or loading/attaching any kernel program.
            # This is a read-only precheck, never reused as installed custody.
            preflight_host_fds(
                creation_lease,
                self.host.manager.peer,
                self.host.root,
                self.host.groups["parent"],
                policy,
            )
            link_kernel = link_pin_port = None
            if self.link_pin_directory is not None:
                kernel = BpfDeviceKernel() if kernel is None else kernel
                link_kernel = BpfCgroupDeviceLink(kernel)
                link_pin_port = OriginalLinkPinPort(
                    link_kernel,
                    self.link_pin_directory,
                    self.link_pin_directory_pin,
                    digest(node.handler.authority.journal.binding),
                )
            # Keep even after install failure; do not create another root owner.
            self.boundary = OriginalGPUKernelInstaller(
                node,
                creation_lease,
                self.host.manager.peer,
                self.host.root,
                self.host.groups["parent"],
                policy,
                kernel=kernel,
                link_kernel=link_kernel,
                link_pin_port=link_pin_port,
            )
            self.boundary.install()
        else:
            check(policy == self.boundary.policy)
            check(kernel is None or kernel is self.boundary.kernel)
            if node.handler.native.target.sha256 == self.boundary.target.sha256:
                if node is not self.boundary.node:
                    self.boundary.rebind(node)
                self.boundary.install()
        self.current()

    def _retain_reference(self, node, bootstrap_sha256):
        from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
        from gpu_platform_agent.runtime_gpu_host_references import capture

        check(type(self.host.journal) is S1InstallJournal)
        ref = capture(node, bootstrap_sha256)
        self.current()
        check(
            self.host.journal.host_gpu_reference(self.host.plan.record(), ref)
            in {"ReferenceDurable", "AlreadyRecorded"}
        )
        self.current()
        check(capture(node, bootstrap_sha256) == ref)
        root = self.host.journal.host_read()["operations"]["gpu_references"]["response"]["root"]
        check(self.boundary is not None or root == ref)
        if self.boundary is not None:
            check(root["binding"]["target_sha256"] == self.boundary.target.sha256)

    def prepare_native(self, node, creation_lease, policy, *, caller_scope, bootstrap_sha256):
        """Official first native worker: SAME root -> deadline -> original grant.

        Caller/node/bootstrap were authenticated and retained BEFORE these
        effects. No synthetic current flags, new journal or native Create here.
        Every uncertain effect remains in its original signed member history.
        """
        from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
        from gpu_platform_agent.cgroup_device_infrastructure import (
            InfrastructureDeviceBoundaryPolicy,
        )
        from gpu_platform_agent.runtime_cri_peer import CRICallerScope
        from gpu_platform_agent.runtime_gpu_node import GPUNode

        with self._guard():
            check(type(node) is GPUNode and type(caller_scope) is CRICallerScope)
            check(
                type(policy) in {DeviceBoundaryPolicy, InfrastructureDeviceBoundaryPolicy}
                and node.handler.installer.plan.gpu_managed
            )
            check(caller_scope.call.operation == "create")
            check(caller_scope.call.container_id == node.handler.native.target.container_id)
            check(self.owner is not None and self.admission is not None)
            assert self.owner is not None
            check(self.admission is self.owner.gpu_host_admission)
            authority = node.handler.authority
            authority.bind_gpu_host_admission(self.admission)
            caller_scope()
            self.current()
            node.handler.installer.require_gpu_kernel(self, node.handler.original_shim)
            caller_scope()
            self._retain_reference(node, bootstrap_sha256)
            caller_scope()
            self._install_boundary(node, creation_lease, policy)
            for role in ("anchor", "timer"):
                caller_scope()
                self.current()
                node.handler.install_deadline(role)
                caller_scope()
            self.current()
            issuer = self.configure_gpu(
                node, creation_lease, policy, bootstrap_sha256=bootstrap_sha256
            )
            capture = self._prepare_driver_lifecycle(node, issuer)
            from gpu_platform_agent.runtime_gpu_operating_sources import OriginalGPUOperatingSources
            from gpu_platform_agent.runtime_gpu_release_sources import OriginalGPUReleaseSources

            sources = self.owner.gpu_release_sources
            if sources is not None:
                check(type(sources) in {OriginalGPUReleaseSources, OriginalGPUOperatingSources})
                check(sources.owner is self.owner)
                if type(sources) is OriginalGPUOperatingSources:
                    check(capture is None)
                    sources.select(node, bootstrap_sha256)
            issuer.allocate()
            if capture is not None:
                self._prepare_gsp_origin(capture, bootstrap_sha256=bootstrap_sha256)
                capture.retain()
            if sources is not None:
                check(sources is self.owner.gpu_release_sources)
                sources.bind(node, bootstrap_sha256)
            caller_scope()
            self.current()

    def _prepare_driver_lifecycle(self, node, issuer):
        """Closed installation opt-in, before grant, never an RPC-selected provider.

        Caller holds the original runtime/creator/authority lease. Only kernel
        FDs live in a dedicated retained thread, so it cannot invert those locks.
        Missing/failed capture is not replaced after issuer metadata loss.
        """
        from gpu_platform_evidence.runtime_target_driver import PROFILES as TARGET_DRIVERS
        from gpu_platform_evidence.runtime_target_driver import V2, V3, V4, V5, V6

        from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
        from gpu_platform_agent.runtime_target_driver import OriginalTargetDriverLifecycle

        self._local()
        execution = self.execution
        if execution is None:
            return None
        check(type(execution) is OriginalGPUHostExecution and execution.runtime is self)
        execution._local()  # Includes immutable complete declaration SHA/ports.
        profile = execution.value.get("target_driver_observation")
        if profile is None:
            return None
        check(profile in TARGET_DRIVERS)
        check(type(issuer) is OriginalGPUAllocationIssuer and issuer.node is node)
        capture = issuer.driver_lifecycle
        pin_options = {}
        if self.link_pin_directory is not None:
            check(self.boundary is not None and self.boundary.link_pin_port is not None)
            check(
                cast(OriginalGPUKernelInstaller, self.boundary).link_pin_port.directory
                == self.link_pin_directory
            )
            check(
                cast(OriginalGPUKernelInstaller, self.boundary).link_pin_port.directory_pin
                == self.link_pin_directory_pin
            )
            pin_options["trace_pin_port"] = cast(
                OriginalGPUKernelInstaller, self.boundary
            ).link_pin_port
        if capture is None:
            capture = OriginalTargetDriverLifecycle(
                node,
                threaded=True,
                **({"profile": profile} if profile in {V2, V3, V4, V5, V6} else {}),
                **pin_options,
            )
        check(type(capture) is OriginalTargetDriverLifecycle and capture.issuer is issuer)
        check(capture.threaded and not capture.closed and not capture.failed)
        check(capture.profile == profile)
        if pin_options:
            check(capture.trace_pin_port is pin_options["trace_pin_port"])
        capture._current()
        return capture

    def _prepare_gsp_origin(self, capture, *, bootstrap_sha256=None):
        """Same official declaration/actor after durable Open, BEFORE Create.

        This only arms prospective diagnostics. Sampling is an explicit typed
        owner read later, never an eager empty read or repeated state polling.
        """
        from gpu_platform_agent.runtime_gsp_origin import OriginalGSPOriginCapture, opt_in
        from gpu_platform_agent.runtime_target_driver import OriginalTargetDriverLifecycle

        self._local()
        execution = self.execution
        check(execution is not None)
        assert execution is not None
        execution._local()
        if not opt_in(execution.value):
            return None
        check(type(capture) is OriginalTargetDriverLifecycle and capture.threaded)
        diagnostic = capture.gsp_origin
        check(diagnostic is capture.gsp_origin_pin)
        if diagnostic is None:
            diagnostic = OriginalGSPOriginCapture(capture)
            capture.gsp_origin = capture.gsp_origin_pin = (
                diagnostic  # Retain BEFORE partial install.
            )
            if "gsp_observer" in execution.value:
                from gpu_platform_agent.runtime_gsp_observer import OriginalGSPObserverRelay

                check(capture.gsp_relay is capture.gsp_relay_pin is None)
                relay = OriginalGSPObserverRelay(
                    diagnostic.recorder, execution.value["gsp_observer"], bootstrap_sha256
                )
                capture.gsp_relay = capture.gsp_relay_pin = relay
                relay.bind(expected_head=capture.authority.journal.state()["head"])
            diagnostic.start(expected_head=capture.authority.journal.state()["head"])
        check(
            type(diagnostic) is OriginalGSPOriginCapture and diagnostic.recorder.capture is capture
        )
        check(diagnostic.started and not diagnostic.closed)
        if "rm_history_observation" in execution.value:
            from gpu_platform_agent.runtime_rm_history_capture import (
                PROFILE as HISTORY_PROFILE,
            )
            from gpu_platform_agent.runtime_rm_history_capture import (
                PROFILES as HISTORY_PROFILES,
            )
            from gpu_platform_agent.runtime_rm_history_capture import OriginalRMHistoryCapture

            history = capture.rm_history
            selected = execution.value["rm_history_observation"]
            check(type(selected) is str and selected in HISTORY_PROFILES)
            check(history is capture.rm_history_pin)
            if history is None:
                history = (
                    OriginalRMHistoryCapture(capture)
                    if selected == HISTORY_PROFILE
                    else OriginalRMHistoryCapture(capture, profile=selected)
                )
                capture.rm_history = capture.rm_history_pin = history
                history.start(expected_head=capture.authority.journal.state()["head"])
            check(type(history) is OriginalRMHistoryCapture and history.recorder.capture is capture)
            check(history.MODE == HISTORY_PROFILES[selected])
            check(history.started and not history.closed)
            history._current()
            check("end" not in history.recorder._entry(history.MODE))
        if "gsp_observer" in execution.value:
            from gpu_platform_agent.runtime_gsp_observer import OriginalGSPObserverRelay

            check(type(capture.gsp_relay) is OriginalGSPObserverRelay)
            check(capture.gsp_relay is capture.gsp_relay_pin)
            check(capture.gsp_relay.recorder is diagnostic.recorder)
            check(canonical(capture.gsp_relay.value) == canonical(execution.value["gsp_observer"]))
            capture.gsp_relay._owned()
            check(capture.gsp_relay.bound is not None)
            capture.gsp_relay.copy()  # Recheck local files; retain Ready BEFORE native Create.
        diagnostic._current()
        check("end" not in diagnostic.recorder._entry("allocation-request"))
        return diagnostic

    def stop(self, *, timeout=10):
        """Explicit original metadata daemon stop only, no physical GPU return."""
        check(self.pid == os.getpid())
        check(type(timeout) in {int, float} and 0 < timeout <= 60)
        with self._guard():
            self._local()
            check(self.process is not None and self.process.child is not None)
            assert self.process is not None
            mutex = self.lock if self.owner is None else self.owner.metadata
            with mutex:
                if self.owner is not None:
                    check(self.owner.gpu_claims is self.owner.gpu_claims_pin)
                    check(not self.owner.gpu_claims and self.owner.gpu_boundary_installer is None)
                state = self._state()
                check(state is not None)
                if state["exited"]:
                    return state["exit_code"]
                if state["stop_requested"]:
                    # No repeat signal after unknown outcome, only original Popen/pidfd observation.
                    return self._finish_stop()
                origin = None
                if state["response"] is None:
                    check(self.owner is None)
                    self.process._same_child()
                    origin = {
                        "origin_pid": self.process.child.pid,
                        "pidfd_inode": self.process.raw_pin[1],
                    }
                else:
                    # Owned stop is not new admission. PID1/current revocation
                    # must not require a fresh service/source/GPU proof here.
                    check(state["request"] == self.request == recorded(self.process))
                    check(
                        state["response"]
                        == json.loads(canonical({"daemon": asdict(self.process.daemon_policy[1])}))
                    )
                    self.process._same_child()
                check(self._event("HostDaemonStopIntent", origin) == "IntentDurable")
                self.process.stop(timeout=timeout)
                return self._finish_stop()

    def _finish_stop(self):
        check(self.process is not None and self.process.child is not None)
        assert self.process is not None
        self.process._same_child()
        code = self.process.child.poll()
        check(code is not None)
        poll = select.poll()
        poll.register(self.process.raw_pidfd, select.POLLIN)
        check(poll.poll(0))  # Original held pidfd, never a PID lookup/adoption.
        check(
            self._event("HostDaemonExited", {"exit_code": code})
            in {"ResponseDurable", "AlreadyRecorded"}
        )
        return code

    def status(self):
        self._local()
        state = self._state()
        return {
            "plan_sha256": self.host.plan.sha256,
            "daemon_response_retained": state is not None and state["response"] is not None,
            "daemon_exit_retained": state is not None and state["exited"],
            "unknown_request_outcome": self.host.journal.host_read()["unknown_request_outcome"],
            "allocation_authority_verified": False,
            "physical_release_verified": False,
            "settlement_authorized": False,
        }

    def close(self):
        check(self.pid == os.getpid())
        with self._guard():
            if self.closed:
                return
            self._local()
            state = self._state()
            check(
                self.process is None
                or self.process.child is None
                or (state is not None and state["exited"])
            )
            if self.process is not None:
                self.process.close()
            if self.owner is not None:
                self.owner.close()
            if self.creator is not None:
                self.creator.close()
            self.closed = True
            # Borrowed host/journal/manager and actual host units remain retained.


def _journal_inputs(value):
    """Same closed startup -> same S1 arguments for startup AND owned cleanup."""
    args = dict(value["journal"])
    if value.get("profile") == BOOTSTRAP_STARTUP_PROFILE:
        args.update(registered=None, items=None)
    return args


def _validate_launch_envelope(value):
    """Deny-only FIRST preflight; no grant, native current proof or S1 write.

    The metadata child deliberately retains only its CNI capabilities. Its
    parent's original CPU/GPU broker additionally needs the existing native
    admission mask. Checking only the child's profile would consume FIRST
    before the predictable native rejection. Existing launch checks remain.
    """
    from gpu_platform_agent.runtime_daemon_process import execution_capabilities

    validate_execution_envelope(value["daemon"]["execution_profile"])
    if value.get("execution") is not None:
        # Local imports avoid the original current/runtime dependency cycle.
        from gpu_platform_agent.runtime_gpu_current import GPU_ADMISSION_CAPS
        from gpu_platform_agent.runtime_sandbox_current import capabilities

        required = GPU_ADMISSION_CAPS | execution_capabilities(value["daemon"]["execution_profile"])
        check(os.getuid() == os.getgid() == 0)
        check(all(mask & required == required for mask in capabilities()))


def _configured(value, *, readonly, transport_handoff=None):
    """Closed independently supplied installation file, never HTTP/tenant input."""
    from gpu_platform_evidence.allocation_lifecycle import NodeScope

    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
    from gpu_platform_agent.runtime_cri_peer import ShimIdentity
    from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan
    from gpu_platform_agent.scoped_runc import DirectoryPin
    from gpu_platform_agent.systemd_private_manager import (
        PrivateManagerPolicy,
        PrivateSystemdManager,
    )

    value, options = _startup_inputs(value)
    check(
        transport_handoff is None
        or (not readonly and value.get("profile") == BOOTSTRAP_STARTUP_PROFILE)
    )
    # A predictable missing launch capability must not create an S1/header or
    # consume FIRST custody. This is deny-only and the original process still
    # rechecks at launch. Read-only/Owned paths need no NEW launch envelope.
    if not readonly:
        _validate_launch_envelope(value)
    # Bad/replaced provisioned input must not consume/create a writable S1.
    # Inspection and recorded cleanup deliberately do not require a live pin.
    if not readonly and options:
        _link_pin_inputs(
            options["link_pin_directory"], options["link_pin_directory_pin"], current=True
        )
    args = _journal_inputs(value)
    bootstrap = None
    if value.get("profile") == BOOTSTRAP_STARTUP_PROFILE:
        if not readonly:
            from gpu_platform_agent.runtime_gpu_host_bootstrap import OriginalGPUNodeBootstrap

            # Scope/subject/access before even opening the writable host store.
            bootstrap = OriginalGPUNodeBootstrap(
                args["host_bootstrap"],
                value["bootstrap_credentials"],
                **(
                    {"transport_handoff": transport_handoff}
                    if transport_handoff is not None
                    else {}
                ),
            )
    journal = S1InstallJournal(**args, read_only=readonly)
    manager = host = None
    try:
        if readonly:
            return journal, None, None, None
        scope = NodeScope(*(journal.header[k] for k in ("cluster_uid", "node_uid", "boot_id")))
        original, creator = ShimIdentity.inspect_kernel(1), ShimIdentity.inspect_kernel(os.getpid())
        plan = GPUHostPlan(
            scope,
            journal.header["attempt_id"],
            journal.header["manifest_digest"],
            creator,
            original,
        )
        policy = PrivateManagerPolicy(original=original, **value["manager"])
        manager = PrivateSystemdManager(plan, policy)
        host = OriginalGPUHostInstaller(
            journal, manager, **({"bootstrap": bootstrap} if bootstrap is not None else {})
        )
        inputs = dict(value["daemon"])
        inputs["prefix_pin"] = DirectoryPin(**inputs["prefix_pin"])
        return journal, manager, host, inputs
    except BaseException:
        if host is not None:
            host.close()
        if manager is not None:
            manager.close()
        journal.close()
        raise


def main(argv=None):
    """Explicit metadata or execution command; no config imports or discovery.

    v1/v2 supervise original daemon metadata only. Explicit v3 supplies the
    existing services/source/native inputs and original RPCs; routing responses
    are NOT GPU execution/Ready/physical return/settlement authority.
    """
    import signal
    import sys

    from gpu_platform_agent.nri_s1_pilot_admission import _private_json

    argv = sys.argv[1:] if argv is None else argv
    if (
        type(argv) is list
        and len(argv) == 2
        and argv[0] in {"--inspect-kubelet", "--check-kubelet", "--serve-kubelet"}
    ):
        from gpu_platform_agent.runtime_kubelet_command import run as run_kubelet

        return run_kubelet(argv[0], argv[1])
    if (
        type(argv) is list
        and len(argv) == 2
        and argv[0]
        in {
            "--inspect-owned",
            "--check-owned",
            "--cleanup-owned",
            "--detach-owned-root",
            "--stop-owned-parent",
            "--invoke-owned-cri",
            "--serve-owned-native-cri",
            "--serve-owned-kubelet",
        }
    ):
        from gpu_platform_agent.runtime_host_owned_command import run

        return run(argv[0], argv[1])
    if argv == ["--help"]:
        print(
            "gpu_platform_agent.runtime_gpu_host_runtime: --inspect PRIVATE_FILE | --serve PRIVATE_FILE | --inspect-execution PRIVATE_FILE | --serve-execution PRIVATE_FILE | --inspect-bootstrap PRIVATE_FILE | --serve-bootstrap PRIVATE_FILE | --inspect-bootstrap-host PRIVATE_ENVELOPE | --serve-bootstrap-host PRIVATE_ENVELOPE | --inspect-owned PRIVATE_RECOVERY | --check-owned PRIVATE_RECOVERY | --cleanup-owned PRIVATE_RECOVERY | --stop-owned-parent PRIVATE_RECOVERY | --detach-owned-root PRIVATE_RECOVERY | --invoke-owned-cri PRIVATE_RECOVERY | --serve-owned-native-cri PRIVATE_RECOVERY | --serve-owned-kubelet PRIVATE_RECOVERY | --inspect-kubelet PRIVATE_INHERITED | --check-kubelet PRIVATE_FIRST_START | --serve-kubelet PRIVATE_INHERITED; original S1/SELF/PID1; v1/v2 metadata supervision is not GPU authority; explicit v3/v4 original services/RPC; node bootstrap/routing/host environment is not GPU authority; Owned never creates or releases Credit; inherited kubelet startup is not primary installation; parent stop requires original Known creator and complete app cleanup; root detach requires original Known parent stop and is not physical GPU return"
        )
        return 0
    journal = manager = host = runtime = execution = None
    view = None
    previous = {}
    try:
        check(
            type(argv) is list
            and len(argv) == 2
            and argv[0]
            in {
                "--inspect",
                "--serve",
                "--inspect-execution",
                "--serve-execution",
                "--inspect-bootstrap",
                "--serve-bootstrap",
                "--inspect-bootstrap-host",
                "--serve-bootstrap-host",
            }
        )
        host_mode = argv[0].endswith("-host")
        command = argv[0].removesuffix("-host") if host_mode else argv[0]
        execution_mode = command.endswith("-execution")
        bootstrap_mode = command.endswith("-bootstrap")
        private = _private_json(
            argv[1],
            1048576 if execution_mode or bootstrap_mode else 131072,
            "original host startup",
        )
        if host_mode:
            from gpu_platform_agent.runtime_gpu_host_environment import enter
            from gpu_platform_agent.runtime_gpu_host_environment import inputs as environment_inputs

            value, options, policy = environment_inputs(private)
        else:
            value, options = _startup_inputs(private)
        check((value.get("profile") == EXECUTION_STARTUP_PROFILE) is execution_mode)
        check((value.get("profile") == BOOTSTRAP_STARTUP_PROFILE) is bootstrap_mode)
        readonly = command in {"--inspect", "--inspect-execution", "--inspect-bootstrap"}
        if host_mode and not readonly:
            view = enter(value, policy, admission=True)
        journal, manager, host, inputs = _configured(value, readonly=readonly)
        if readonly:
            print(json.dumps(journal.host_status()))
            return 0
        stop = threading.Event()
        for sig in (signal.SIGINT, signal.SIGTERM):
            previous[sig] = signal.signal(sig, lambda *_: stop.set())
        runtime = OriginalGPUHostRuntime(host, **options)
        if view is not None:
            view.current()
        if value.get("profile") == EXECUTION_STARTUP_PROFILE or (
            bootstrap_mode and value["execution"] is not None
        ):
            from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution

            execution = OriginalGPUHostExecution(runtime, value["execution"])
        runtime.start(**inputs)
        if execution is not None:
            execution.start()
        print(
            json.dumps(
                runtime.status() | ({} if execution is None else {"execution": execution.status()})
            ),
            flush=True,
        )
        while not stop.wait(0.2):
            if view is not None:
                view.current()
            runtime.current()
            if execution is not None:
                execution.current()
        if execution is not None:
            execution.close()
        runtime.stop()
        runtime.close()
        return 0
    except Exception as error:
        if runtime is not None and runtime.execution is not None:
            runtime.execution.drain_observation()
        if runtime is not None:
            # Retain BEFORE owned abort mutates lifecycle. This is diagnostic
            # metadata, never a release fact or a substitute for original S1.
            stage = getattr(runtime, "startup_stage", None)
            if type(stage) is str and stage in STARTUP_STAGES:
                try:
                    from gpu_platform_agent.runtime_startup_diagnostic import (
                        census_failure_locations,
                        failure_locations,
                    )

                    diagnostic = startup_diagnostic(stage)
                    locations = failure_locations(error)
                    if locations:
                        diagnostic["fault_locations"] = locations
                    census = census_failure_locations(error)
                    if census:
                        diagnostic["census_failure_locations"] = census
                    os.write(2, canonical(diagnostic) + b"\n")
                except Exception:
                    pass  # Diagnostic delivery must never prevent Owned abort.
        if runtime is not None and runtime.execution is not None:
            execution = runtime.execution  # Even a rejected constructor retains partial originals.
            try:
                execution.close()
            except Exception:
                pass  # Metadata drain failure is not cancellation or physical return.
        # Explicit owned setup abort, never a replacement child or GPU cleanup.
        if (
            runtime is not None
            and runtime.process is not None
            and runtime.process.child is not None
        ):
            try:
                runtime.stop()
                runtime.close()
            except Exception:
                pass  # Retained Unknown, no SIGKILL/adoption/claim release.
        os.write(2, b"RuntimeGPUHostStartupUnavailable\n")
        return 1
    finally:
        try:
            if execution is not None:
                execution.drain_observation()
            for sig, old in previous.items():
                signal.signal(sig, old)
            if execution is not None and not execution.closed:
                try:
                    execution.close()
                except Exception:
                    pass
            if host is not None:
                host.close()
            if manager is not None:
                manager.close()
            if journal is not None:
                journal.close()
        finally:
            # Restore the SAME invoking thread only AFTER original resources
            # and workers close; even a cleanup exception cannot skip restore.
            if view is not None:
                view.__exit__(None, None, None)


if __name__ == "__main__":
    # -m defines this module as __main__. Use the canonical installed module
    # for ALL original runtime objects: admission requires its exact class,
    # not a second identically named class from this entry frame.
    from gpu_platform_agent.runtime_gpu_host_runtime import main as installed_main

    raise SystemExit(installed_main())
