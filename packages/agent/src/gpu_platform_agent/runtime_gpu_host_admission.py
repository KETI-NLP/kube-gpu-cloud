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
