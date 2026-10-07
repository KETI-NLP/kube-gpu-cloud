"""Single original root attach in the existing creator/journal; no adoption.

Trusted installation inputs only, not controller JSON. The original parent and
creator MUST already be installed/placed. Existing FDs/context/DMA survive this
hook; this is neither allocation, fence nor physical return. The opt-in original
link mode retains its SAME object FD; no legacy retrofit, link discovery, retry,
new ownership store/key, or replacement creator can resolve an uncertain effect.
"""

import hashlib
import os
from dataclasses import asdict

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_boundary as contract
from gpu_platform_evidence.node_observation import public_key

from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_device_link import BpfCgroupDeviceLink
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, ProgramPin
from gpu_platform_agent.runtime_creator_lease import (
    OriginalGPUCreationLease,
    OriginalGPUPlanCreationLease,
)
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_gpu_kernel_custody import (
    OriginalGPUKernelCustody,
    group_record,
    original_handles,
)
from gpu_platform_agent.runtime_gpu_node import GPUNode
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle
from gpu_platform_agent.scoped_runtime_guard import aware, validate_current


class GPUKernelInstallError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUKernelInstallRejected")


def check(value):
    if not value:
        raise GPUKernelInstallError()


class OriginalGPUKernelInstaller:
    """Retain this SAME owner/installer/root/parent/init through worker restarts."""

    def __init__(
        self,
        node,
        creation_lease,
        host_init,
        root,
        parent,
        policy,
        *,
        kernel=None,
        link_kernel=None,
    ):
        try:
            check(type(node) is GPUNode)
            check(type(creation_lease) in {OriginalGPUCreationLease, OriginalGPUPlanCreationLease})
            check(
                type(host_init) is KernelProcessHandle
                and type(root) is type(parent) is CgroupHandle
            )
            check(type(policy) is DeviceBoundaryPolicy)
            self.node, self.lease = node, creation_lease
            self.host_init, self.root, self.parent, self.policy = host_init, root, parent, policy
            self.kernel = BpfDeviceKernel() if kernel is None else kernel
            check(type(self.kernel) is BpfDeviceKernel)
            check(
                link_kernel is None
                or (type(link_kernel) is BpfCgroupDeviceLink and link_kernel.kernel is self.kernel)
            )
            self.link_kernel, self.original_link = link_kernel, None
            self.pid = os.getpid()
            self.init_identity = host_init.inspect()
            self.namespace = os.stat("/proc/thread-self/ns/cgroup").st_ino
            self.target = node.handler.native.target
            self.plan_sha256 = node.handler.installer.plan.sha256
            self.journal_claim = self._journal_claim(node)
            self.pin = (
                creation_lease,
                host_init,
                self.init_identity,
                root,
                root.original,
                parent,
                parent.original,
                policy,
                self.kernel,
                self.link_kernel,
                self.pid,
                self.namespace,
                self.target,
                self.plan_sha256,
                self.journal_claim,
            )
            self.attempted = False
            with creation_lease.owner.metadata:
                check(creation_lease.owner.gpu_boundary_installer is None)
                creation_lease.current()
                self._identities(registered=False)
                check(node.handler.authority.journal.state().get("gpu_kernel_boundary") is None)
                # Deny-only slot is retained even after failure/close. No new
                # member journal/installer may retry an unknown node-root hook.
                creation_lease.owner.gpu_boundary_installer = self
        except Exception:
            raise GPUKernelInstallError() from None

    @staticmethod
    def _journal_claim(node):
        journal = node.handler.authority.journal
        return (str(journal.directory), digest(journal.binding), public_key(journal.key))

    def _identities(self, *, registered=True):
        check(os.getpid() == self.pid)
        check(
            self.pin
            == (
                self.lease,
                self.host_init,
                self.init_identity,
                self.root,
                self.root.original,
                self.parent,
                self.parent.original,
                self.policy,
                self.kernel,
                self.link_kernel,
                self.pid,
                self.namespace,
                self.target,
                self.plan_sha256,
                self.journal_claim,
            )
        )
        if registered:
            check(self.lease.owner.gpu_boundary_installer is self)
        self.lease._target(self.target)
        original_handles(
            self.lease,
            self.host_init,
            self.init_identity,
            self.root,
            self.parent,
            self.policy,
            self.namespace,
            owner_only=True,
        )
        self.node._binding(self.target.sha256, self.node.custody_sha256)
        check(self._journal_claim(self.node) == self.journal_claim)
        plan = self.node.handler.installer.plan
        check(plan.gpu_managed and plan.sha256 == self.plan_sha256)
        check(plan.anchor_group.startswith(self.parent.group + "/"))
        majors = tuple(
            sorted(
                {
                    n.major
                    for n in self.node.handler.native.gpu_spec.mapping.nodes
                    if n.path.startswith("/dev/nvidia")
                }
            )
        )
        check(majors == self.policy.protected_majors)

    def _permission(self, *, admission, lower=None):
        current = self.node.handler.authority.current_reader(self.target, "state")
        now = aware(self.node.handler.clock())
        validate_current(current, self.target, launch=False, now=now)
        check(current.scope == self.target.scope)
        if admission:
            check(lower is None or now >= lower)
            check(
                self.target.binding.issued_at
                <= now
                < min(
                    self.target.start_before,
                    self.target.binding.expires_at,
                    self.target.binding.deadline,
                )
            )
        return now

    def _attempt(self):
        owner = self.lease.owner
        return {
            "profile": contract.PROFILE if self.link_kernel is None else contract.LINK_PROFILE,
            "target_sha256": self.target.sha256,
            "creator_sha256": owner.creator_identity.sha256,
            "daemon_sha256": owner.daemon_identity.sha256,
            "host_init_sha256": self.init_identity.sha256,
            "namespace_inode": self.namespace,
            "parent_group": self.parent.group,
            "policy": {
                **asdict(self.policy),
                "protected_majors": list(self.policy.protected_majors),
            },
            "policy_sha256": self.policy.sha256,
            "root": group_record(self.root.original),
            "parent": group_record(self.parent.original),
        }

    def _append(self, kind, payload):
        journal = self.node.handler.authority.journal
        journal.append(kind, contract.record_id(journal.binding, kind, payload), payload)

    def _original_program(self, entry):
        check(entry["attempt"] == self._attempt() and entry["program"] is not None)
        pin = ProgramPin(**entry["program"])
        if self.link_kernel is not None:
            # SAME retained FD only. Whole-owner loss cannot discover/adopt a
            # link ID, retrofit a legacy attach or retry an uncertain create.
            check(self.original_link is not None and "link" in entry)
            assert self.original_link is not None
            check(self.original_link.port is self.link_kernel)
            check(asdict(self.original_link.program) == entry["link"]["program"])
            check(asdict(self.original_link.current()) == entry["link"]["link"])
        else:
            check("link" not in entry)
        check(pin.owner == 0 and pin.tag == hashlib.sha1(self.policy.instructions).hexdigest()[:16])
        self.kernel.current(self.root.fd, pin)
        self._identities()
        return pin

    def install(self):
        try:
            # SAME creator -> SAME target journal order, including readback.
            with self.lease.owner.metadata, self.node.handler.authority.mutex:
                self._identities()
                began = self._permission(admission=False)
                entry = self.node.handler.authority.journal.state().get("gpu_kernel_boundary")
                if entry is not None:
                    # Only a DURABLE original program may complete a lost Ready.
                    # No program record = unknown effect, never query/adopt/retry.
                    pin = self._original_program(entry)
                    self._permission(admission=False)
                    if not entry["ready"]:
                        self._append(
                            "GPUKernelReady",
                            {"attempt_sha256": digest(entry["attempt"]), "program": asdict(pin)},
                        )
                    return self._result(invoked=False)
                check(not self.attempted)
                self.lease.current()
                now = self._permission(admission=True, lower=began)
                attempt = self._attempt()
                self.attempted = True  # survives failed intent/response in SAME owner
                self._append("GPUKernelAttempt", attempt)

                def before_effect():
                    self.lease.current()
                    self._identities()
                    self._permission(admission=True, lower=now)

                before_effect()
                with self.kernel.loaded(self.policy) as (fd, pin):
                    check(
                        pin.owner == 0
                        and pin.tag == hashlib.sha1(self.policy.instructions).hexdigest()[:16]
                    )
                    if self.link_kernel is None:
                        self.kernel.attach(self.root.fd, fd, before_effect=before_effect)
                    else:
                        check(self.original_link is None)
                        self.original_link = self.link_kernel.create(
                            self.root.fd, fd, before_effect=before_effect
                        )
                        self._append(
                            "GPUKernelLink",
                            {
                                "attempt_sha256": digest(attempt),
                                "program": asdict(pin),
                                "link": asdict(self.original_link.current()),
                            },
                        )
                    payload = {"attempt_sha256": digest(attempt), "program": asdict(pin)}
                    self._append("GPUKernelProgram", payload)
                    self.kernel.current(self.root.fd, pin)
                    self._identities()
                    self._permission(admission=False)
                    self._append("GPUKernelReady", payload)
                return self._result(invoked=True)
        except Exception:
            raise GPUKernelInstallError() from None

    def _result(self, *, invoked):
        return {
            "contract": contract.PROFILE if self.link_kernel is None else contract.LINK_PROFILE,
            "target_sha256": self.target.sha256,
            "native_invoked": invoked,
            "allocation_authority_verified": False,
            "independent_deadline_verified": False,
            "execution_enabled": False,
            "accounting_eligible": False,
            "physical_release_verified": False,
            "settlement_authorized": False,
        }

    def rebind(self, node):
        """Same retained installer/handles; restore ONLY its original journal."""
        try:
            with self.lease.owner.metadata:
                check(type(node) is GPUNode and self._journal_claim(node) == self.journal_claim)
                check(self.node.handler.authority.closed)
                previous, self.node = self.node, node
                try:
                    self._identities()
                except BaseException:
                    self.node = previous
                    raise
        except Exception:
            raise GPUKernelInstallError() from None

    def custody_for(self, creation_lease):
        """Supply original installed handles, not a discovered current program."""
        try:
            with self.lease.owner.metadata, self.node.handler.authority.mutex:
                check(
                    type(creation_lease) in {OriginalGPUCreationLease, OriginalGPUPlanCreationLease}
                )
                check(creation_lease.owner is self.lease.owner)
                self._identities()
                entry = self.node.handler.authority.journal.state().get("gpu_kernel_boundary")
                check(entry is not None and entry["ready"])
                pin = self._original_program(entry)
                return OriginalGPUKernelCustody(
                    creation_lease,
                    self.host_init,
                    self.root,
                    self.parent,
                    self.policy,
                    pin,
                    kernel=self.kernel,
                    original_link=self.original_link,
                )
        except Exception:
            raise GPUKernelInstallError() from None
