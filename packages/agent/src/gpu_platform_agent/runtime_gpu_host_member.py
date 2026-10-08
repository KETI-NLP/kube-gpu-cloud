"""Trusted enrollment composition with the SAME host/creator/member resources.

This only supplies typed installation inputs. It does not invent a builder,
current/driver provider, lease, source, allocation, fence or cleanup authority.
Retain the builder after any uncertain call; never re-compose its resources.
"""

import os

from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_device_infrastructure import InfrastructureDeviceBoundaryPolicy
from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease
from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission
from gpu_platform_agent.runtime_gpu_host_plan import check


def validate_factory(target, handoff, factory, creator):
    """Before member publication; never modify identity-pinned member maps."""
    from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime

    check(type(handoff) is dict and type(factory) is dict)
    from gpu_platform_agent.runtime_gpu_host_inputs import OriginalGPUHostNativeInputs

    inputs = factory.get("gpu_native_inputs")
    check(type(inputs) is OriginalGPUHostNativeInputs)
    inputs.check_factory(target, factory)
    check(handoff.get("gpu_managed") is True)
    runtime, policy = factory.get("gpu_host_runtime"), factory.get("gpu_kernel_policy")
    check(
        type(runtime) is OriginalGPUHostRuntime
        and type(policy) in {DeviceBoundaryPolicy, InfrastructureDeviceBoundaryPolicy}
    )
    lease = factory.get("creation_lease")
    check(type(lease) is OriginalGPUPlanCreationLease)
    check(handoff.get("creation_lease") is lease and lease.owner is runtime.owner)
    _current(runtime, lease)
    check(creator is runtime.owner.creator and target.scope == runtime.host.plan.scope)
    check(policy.ancestor_level == 2)
    check(policy.ancestor_id == runtime.host.groups["parent"].inspect().inode)
    check(factory.get("gpu_host_runtime") is runtime and factory.get("gpu_kernel_policy") is policy)
    check(factory.get("creation_lease") is lease and handoff.get("creation_lease") is lease)
    check(handoff.get("gpu_managed") is True)  # Recheck after original provider I/O.
    check(factory.get("gpu_native_inputs") is inputs)
    inputs.check_factory(target, factory)


def _current(runtime, lease):
    """The same lease checks its owner/host once; never a positive shortcut."""
    runtime._local()
    check(lease.owner is runtime.owner)
    gate = runtime.admission
    check(type(gate) is OriginalGPUHostAdmission and gate.runtime is runtime)
    check(gate is lease.owner.gpu_host_admission)
    lease.current()  # Original plan, owner and COMPLETE host/S1 admission.
    runtime._local()
    check(gate is runtime.admission is lease.owner.gpu_host_admission)


class OriginalGPUHostMemberBuilder:
    def __init__(self, runtime, creation_lease, policy, build_member, *, native_inputs):
        from gpu_platform_agent.runtime_gpu_host_inputs import OriginalGPUHostNativeInputs
        from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime

        check(type(runtime) is OriginalGPUHostRuntime)
        check(type(creation_lease) is OriginalGPUPlanCreationLease)
        check(
            type(policy) in {DeviceBoundaryPolicy, InfrastructureDeviceBoundaryPolicy}
            and callable(build_member)
        )
        check(type(native_inputs) is OriginalGPUHostNativeInputs)
        check(native_inputs.runtime is runtime and native_inputs.lease is creation_lease)
        self.native_inputs = native_inputs
        self.runtime, self.lease, self.policy, self.builder = (
            runtime,
            creation_lease,
            policy,
            build_member,
        )
        self.pid = os.getpid()
        self.pin = runtime, creation_lease, policy, build_member, self.pid, native_inputs
        self.attempted = False
        self.member = self.source = None
        self.current()
        creation_lease.bind_host_member_builder(self)

    def _local(self):
        check(self.pid == os.getpid())  # Before the original, possibly inherited lock.
        check(
            self.pin
            == (self.runtime, self.lease, self.policy, self.builder, self.pid, self.native_inputs)
        )
        self.native_inputs.current()
        check(self.policy is self.pin[2])

    def current(self):
        self._local()
        with self.lease.owner.metadata:
            self._local()
            check(self.lease.gpu_host_member_builder in {None, self})
            _current(self.runtime, self.lease)
            check(self.policy.ancestor_level == 2)
            check(self.policy.ancestor_id == self.runtime.host.groups["parent"].inspect().inode)
            self._local()  # Recheck after original host/lease/parent I/O.

    def __call__(self, target, intent):
        from gpu_platform_agent.runtime_daemon_supply import (
            OriginalDaemonMember,
            OriginalDaemonOwner,
        )

        self._local()
        with self.lease.owner.metadata:
            check(not self.attempted)
            self.current()
            self.lease._target(target)  # Original store must already bind this exact CID.
            self.attempted = True  # BEFORE installation builder I/O, never reset on failure.
            self.member, self.source = self.builder(
                target,
                intent,
                creation_lease=self.lease,
                gpu_host_runtime=self.runtime,
                gpu_kernel_policy=self.policy,
                gpu_native_inputs=self.native_inputs,
            )
            # Retain returned original resources BEFORE validation. A rejected
            # result must not trigger another builder or speculative cleanup.
            self.current()
            check(type(self.member) is OriginalDaemonMember)
            check(type(self.source) is OriginalDaemonOwner and self.source.member is self.member)
            check(
                self.member.target == target and self.member.creator is self.runtime.owner.creator
            )
            check(self.source.daemon_handle is self.runtime.owner.daemon_handle)
            check(self.member.factory.get("gpu_host_runtime") is self.runtime)
            check(self.member.factory.get("gpu_kernel_policy") is self.policy)
            check(self.member.factory.get("creation_lease") is self.lease)
            check(self.member.factory.get("gpu_native_inputs") is self.native_inputs)
            validate_factory(target, self.member.handoff, self.member.factory, self.member.creator)
            self._local()
            return self.member, self.source
