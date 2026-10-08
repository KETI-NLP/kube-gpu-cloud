"""Deny-only SAME runtime/S1 admission check, never allocation/fence authority."""

import os

from gpu_platform_agent.runtime_gpu_host_plan import check


class OriginalGPUHostAdmission:
    def __init__(self, runtime):
        from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime

        check(type(runtime) is OriginalGPUHostRuntime and runtime.owner is not None)
        self.runtime, self.owner, self.pid = runtime, runtime.owner, os.getpid()
        self.pin = runtime, runtime.owner, runtime.host.plan.sha256, self.pid
        self.current()

    def current(self):
        check(os.getpid() == self.pid)
        check(self.pin == (self.runtime, self.owner, self.runtime.host.plan.sha256, self.pid))
        # The caller already owns SAME creator metadata. Never call owner.current
        # recursively or make a new owner from matching process metadata.
        with self.owner.metadata, self.runtime.lock:
            self.runtime._admission()

    def observer_current(self):
        """Original pre-pin SELF placement, not a new root device exception.

        The existing PID1/S1 path places only the newly launched installer
        BEFORE creator/daemon handles are captured. No move/adoption here.
        Root BPF's existing managed ancestor branch supplies device access;
        this readback alone is not an allocation/fence/return authority.
        """
        check(os.getpid() == self.pid)
        with self.owner.metadata, self.runtime.lock:
            self.owner.current()
            host = self.runtime.host
            check(self.owner.gpu_host_admission is self.owner.gpu_host_admission_pin is self)
            check(self.runtime.owner is self.owner and self.runtime.creator is self.owner.creator)
            check(host.plan.scope == self.owner.scope)
            check(self.owner.creator_identity.cgroup == host.plan.group("creator"))
            check(self.owner.daemon_identity.cgroup == host.plan.group("creator"))
            check(host.groups["parent"].group == host.plan.group("parent"))
            check(host.groups["creator"].group == host.plan.group("creator"))
            host.groups["parent"].inspect()
            host.groups["creator"].inspect()
            self.owner.current()
