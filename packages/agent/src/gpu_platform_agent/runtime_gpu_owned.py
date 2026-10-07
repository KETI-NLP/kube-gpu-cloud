"""Owned-only cleanup from ORIGINAL GPU member/root custody.

An independently approved root actor is NOT a replacement creator/shim. Signed
bootstrap and original root program/inodes stay fixed; central Owned permission
is composed by the existing bootstrap. A closed exact original host graph may
lend its retained root journal read-only; never discover or copy root history.
No root detach, parent stop, grant, source adoption, Unknown retry or accounting.
"""

import hashlib
import os
from dataclasses import asdict
from threading import RLock

from gpu_platform_evidence import digest

from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_device_link import LinkPin
from gpu_platform_agent.cgroup_device_link_pin import LinkFilePin
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, ProgramPin
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_current import (
    GPUCurrentError,
    GPUNativeInstallation,
    InstalledGPUCurrent,
    check,
)
from gpu_platform_agent.runtime_sandbox_current import OWNED_CAPS, capabilities
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_agent.scoped_runtime_guard import CurrentRuntime
from gpu_platform_agent.systemd_deadline import DeadlinePlan
from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager, thread_namespaces

OWNED_OPERATIONS = frozenset(
    {
        "state",
        "device-deny",
        "terminate",
        "kill",
        "delete",
        "deadline-stop-anchor",
        "deadline-stop-timer",
        "deadline-stop-helper",
    }
)


class OwnedGPUCurrent(InstalledGPUCurrent):
    """Trusted installation port, never an HTTP/CRI request-selected provider.

    Other members require the closed exact retained host graph/root reference.
    Without it only the ORIGINAL root-installing member is supported; absence is rejected,
    not repaired by finding a similarly named cgroup or matching BPF program tag.
    """

    def __init__(self, directory, bootstrap_sha256, *, actor, host_graph=None):
        from gpu_platform_agent.runtime_bootstrap import load, shim_identity

        self.controller = self.manager = self.reader = self.authority = self.native = None
        self.original_controller = self.original_manager = self.host_init = None
        self.root = self.parent = None
        self.original_link = self.link_pin_port = self.link_file_pin = None
        self.host_graph = self.graph_pin = host_graph
        self.owner_pid, self.closed, self.lock = os.getpid(), False, RLock()
        try:
            body, _, native, plan = load(directory, bootstrap_sha256)
            if host_graph is not None:
                from gpu_platform_agent.runtime_gpu_owned_graph import OwnedGPUHostGraph

                check(type(host_graph) is OwnedGPUHostGraph and host_graph.actor == actor)
                host_graph.member(directory, bootstrap_sha256, body)
            check("gpu_native_installation" in body and "gpu_permissions" in body)
            check(type(actor) is ShimIdentity and actor.pid == self.owner_pid)
            check(actor.uid == actor.gid == 0)
            self.installation = GPUNativeInstallation.from_record(
                body["gpu_native_installation"]["installation"]
            )
            self.original_shim = shim_identity(body)
            self.actor = actor
            original = self.installation.manager.original
            check(actor.boot_id == original.boot_id)
            check(actor.namespaces[1:] == original.namespaces[1:])
            self.pin = self._policy()
            self.controller = self.original_controller = KernelProcessHandle(actor)
            self.host_init = KernelProcessHandle(original)
            self.original_init = self.host_init
            self.kernel = BpfDeviceKernel()
            if host_graph is not None and host_graph.link_pin_port is not None:
                self.link_pin_port = host_graph.link_pin_port
                self.kernel = self.link_pin_port.link_port.kernel
            self.kernel_pin = self.kernel
            check(self.descriptor(native, plan) == body["gpu_native_installation"])
            self._access(False)
        except Exception:
            self.close()
            raise GPUCurrentError() from None

    def _policy(self):
        return (
            digest(self.installation.record()),
            self.original_shim,
            self.actor,
            self.owner_pid,
            self.host_graph,
        )

    def _check(self):
        check(not self.closed and self.owner_pid == os.getpid() and self.pin == self._policy())
        check(self.host_graph is self.graph_pin)
        check(self.controller is self.original_controller and self.controller is not None)
        check(self.host_init is self.original_init and self.host_init is not None)
        assert self.controller is not None and self.host_init is not None
        check(self.controller.inspect() == self.actor)
        check(self.host_init.inspect() == self.installation.manager.original)
        check(ShimIdentity.inspect_kernel(os.getpid()) == self.actor)
        check(thread_namespaces() == self.actor.namespaces)

    def _access(self, admission):
        check(not admission)
        super()._access(False)
        mask = OWNED_CAPS | (1 << 21)  # Existing approved SYS_ADMIN for BPF readback.
        check(all(value & mask == mask for value in capabilities()))

    def os_reader(self, plan):
        with self.lock:
            self._check()
            check(type(plan) is DeadlinePlan and plan.gpu_managed and not plan.diagnostic)
            self.installation.target_matches(plan.target)
            if self.manager is None:
                self.manager = PrivateSystemdManager(
                    plan, self.installation.manager, controller=self.actor, worker=None
                )
                self.original_manager = self.manager
                self.reader = self.manager.reader()
                self.os_pin = self.manager, self.reader, self.reader.run, self.reader.boot
            assert self.manager is not None and self.reader is not None
            assert self.original_manager is not None
            check(self.manager is self.original_manager and self.manager.plan.sha256 == plan.sha256)
            check(self.os_pin == (self.manager, self.reader, self.reader.run, self.reader.boot))
            self.manager._current()
            return self.reader

    def bind(self, authority, native, plan):
        # Same journal lock serializes root readback, per-app effects and receipt.
        with authority.lease(native.target, "state"), self.lock:
            self._check()
            check(self.authority is None and authority.current_reader is self)
            check(authority.gpu_recovery_only and native.authority is authority)
            check(authority.gpu_host_admission is authority.gpu_allocation_issuer is None)
            self.os_reader(plan)
            entry = authority.journal.state().get("gpu_kernel_boundary")
            self.root_control_only = (
                self.host_graph is not None and self.host_graph.root_control_only
            )
            self.borrowed_root = (
                self.host_graph is not None and native.target.sha256 != self.host_graph.root_sha256
            )
            if self.borrowed_root:
                check(entry is None)
                entry = self.host_graph.boundary()
                check(entry["ready"] or self.root_control_only)
            elif self.host_graph is not None:
                self.host_graph.validate_boundary(entry)
            check(entry is not None)
            check(entry["program"] is not None or self.root_control_only)
            attempt = entry["attempt"]
            from gpu_platform_evidence.runtime_gpu_boundary import PIN_PROFILE, PROFILE

            # Link-created history requires the explicitly retained original
            # pin port. Program-ID alone (including a legacy reattach) cannot
            # verify its ownership. Volatile link-only history remains denied.
            check(attempt["profile"] in {PROFILE, PIN_PROFILE})
            pinned = attempt["profile"] == PIN_PROFILE
            check(pinned == (self.link_pin_port is not None))
            if pinned:
                assert self.link_pin_port is not None
                check("pin" in entry and "link" in entry)
                check(entry["ready"] or self.root_control_only)
                check(entry["program"] is None or entry["link"]["program"] == entry["program"])
                check(
                    attempt["pin_destination"]
                    == dict(
                        directory=self.link_pin_port.directory,
                        directory_pin=asdict(self.link_pin_port.directory_pin),
                        leaf=self.link_pin_port.leaf,
                    )
                )
            expected_root = (
                native.target.sha256 if self.host_graph is None else self.host_graph.root_sha256
            )
            check(attempt["target_sha256"] == expected_root)
            check(attempt["creator_sha256"] == self.installation.controller.sha256)
            check(attempt["host_init_sha256"] == self.installation.manager.original.sha256)
            parent = attempt["parent_group"]
            check(self.actor.cgroup != parent and not self.actor.cgroup.startswith(parent + "/"))
            check(plan.anchor_group.startswith(parent + "/"))
            self.boundary_sha256 = digest(entry)
            self.boundary_pin = self.boundary_sha256
            self.namespace = attempt["namespace_inode"]
            policy = attempt["policy"]
            self.policy = DeviceBoundaryPolicy(
                tuple(policy["protected_majors"]), policy["ancestor_level"], policy["ancestor_id"]
            )
            check(self.policy.sha256 == attempt["policy_sha256"])
            majors = tuple(
                sorted(
                    {
                        n.major
                        for n in native.gpu_spec.mapping.nodes
                        if n.path.startswith("/dev/nvidia")
                    }
                )
            )
            if self.host_graph is not None:
                check(majors == self.policy.protected_majors)
            original_program = (
                entry["link"]["program"] if self.root_control_only else entry["program"]
            )
            self.program = ProgramPin(**original_program)
            check(self.program.owner == 0)
            check(self.program.tag == hashlib.sha1(self.policy.instructions).hexdigest()[:16])
            check(not self.root_control_only or pinned)
            if self.root_control_only and not entry["ready"]:
                check(not authority.journal.state()["operations"])
            for name, group in (("root", "/"), ("parent", parent)):
                if name == "parent" and self.root_control_only:
                    continue  # Known stop: do NOT inspect/adopt the vanished parent.
                # Signed group records omit gid because the original installer
                # required uid/gid zero. Reopen exact original inode, not adopt.
                identity = CgroupIdentity(**(attempt[name] | {"group": 0}))
                setattr(self, name, CgroupHandle(group, identity))
            self.root_policy = self._root_policy()
            self.authority, self.native, self.plan = authority, native, plan
            self.binding = authority, native, plan, digest(self.descriptor(native, plan))
            self.head = self.head_policy = None
            check(
                authority.gpu_installation_reader is authority.gpu_installation_reader_pin is None
            )
            authority.gpu_installation_reader = authority.gpu_installation_reader_pin = self
            self.check_binding()
            if pinned and not self.borrowed_root:
                assert self.root is not None
                assert self.link_pin_port is not None
                self.link_file_pin = LinkFilePin(**entry["pin"]["file_pin"])

                def original_current():
                    assert self.root is not None
                    self._check()
                    self.check_binding()
                    check(authority.journal.state().get("gpu_kernel_boundary") == entry)
                    self.host_graph.validate_boundary(entry)
                    self.root.inspect()
                    assert self.parent is not None
                    self.parent.inspect()
                    check(os.stat("/proc/thread-self/ns/cgroup").st_ino == self.namespace)

                if not self.root_control_only:
                    self.original_link = self.link_pin_port.restore(
                        self.link_file_pin,
                        self.program,
                        LinkPin(**entry["link"]["link"]),
                        self.root.fd,
                        before_read=original_current,
                    )
            self.root_policy = self._root_policy()
            self._root_current()

    def check_binding(self):
        super().check_binding()
        assert self.authority is not None
        check(self.authority.gpu_recovery_only is self.authority.gpu_mode_pin is True)
        check(self.authority.gpu_host_admission is self.authority.gpu_allocation_issuer is None)
        check(self.kernel is self.kernel_pin)

    def _root_policy(self):
        assert self.root is not None
        return (
            self.root,
            self.root.original,
            self.parent,
            None if self.parent is None else self.parent.original,
            self.policy,
            self.program,
            self.namespace,
            self.link_pin_port,
            self.link_file_pin,
            self.original_link,
            self.root_control_only,
        )

    def _root_current(self):
        self.check_binding()
        assert self.authority is not None and self.root is not None
        check(self.boundary_sha256 == self.boundary_pin)
        entry = self.authority.journal.state().get("gpu_kernel_boundary")
        if self.host_graph is not None:
            self.host_graph.current()
            if self.borrowed_root:
                check(entry is None)
                entry = self.host_graph.boundary()
            self.host_graph.validate_boundary(entry)
        check(entry is not None and digest(entry) == self.boundary_pin)
        if self.root_control_only and not entry["ready"]:
            check(not self.authority.journal.state()["operations"])
        check(self.root_policy == self._root_policy())
        check(os.stat("/proc/thread-self/ns/cgroup").st_ino == self.namespace)
        self.root.inspect()
        if self.root_control_only:
            check(self.parent is None and self.host_graph.root_control_only)
        else:
            assert self.parent is not None
            self.parent.inspect()
        check(self.root.group == "/" and self.root.original.inode == 1)
        if self.parent is not None:
            check(self.parent.group == entry["attempt"]["parent_group"])
        self.kernel.current(self.root.fd, self.program)
        if self.original_link is not None:
            assert self.link_pin_port is not None
            check(self.original_link.program == self.program)
            self.original_link.current()
            self.link_pin_port.current(self.link_file_pin)
        elif self.root_control_only and not self.borrowed_root:
            assert self.link_pin_port is not None
            self.link_pin_port.current(self.link_file_pin)
        self.os_reader(self.plan)
        self._check()  # actor/PID1 after potentially slow kernel/private-bus IO
        check(self.root_policy == self._root_policy())
        self.root.inspect()
        if self.parent is not None:
            self.parent.inspect()
        check(os.stat("/proc/thread-self/ns/cgroup").st_ino == self.namespace)
        final = self.authority.journal.state().get("gpu_kernel_boundary")
        if self.host_graph is not None:
            self.host_graph.current()
            if self.borrowed_root:
                check(final is None)
                final = self.host_graph.boundary()
        check(digest(final) == self.boundary_pin)
        if self.root_control_only and not final["ready"]:
            check(not self.authority.journal.state()["operations"])
        if self.original_link is not None:
            assert self.link_pin_port is not None
            self.original_link.current()
            self.link_pin_port.current(self.link_file_pin)
        self.check_binding()

    def __call__(self, target, operation):
        try:
            check(not self.root_control_only)  # No native/State/deadline/allocation positive.
            check(operation in OWNED_OPERATIONS)
            assert self.authority is not None
            with self.authority.lease(target, operation), self.lock:
                self.installation.target_matches(target)
                self._access(False)
                self._root_current()
                self._access(False)
                self.check_binding()
                return CurrentRuntime(
                    target.sha256, target.scope, True, True, False, False, False, True
                )
        except Exception:
            raise GPUCurrentError() from None

    def close(self):
        check(self.owner_pid == os.getpid())
        with self.lock:
            if self.original_link is not None:
                self.original_link.close()
                self.original_link = None
            for name in ("root", "parent", "original_init"):
                held = getattr(self, name, None)
                if held is not None:
                    held.close()
                    setattr(self, name, None)
            self.host_init = None
            super().close()
