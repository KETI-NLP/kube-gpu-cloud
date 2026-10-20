"""Explicit prospective policy diagnostic, not an enrolled source/profile.

Same original 1024 native slots/22 Raw frames; two exact handler hooks and one
unused loader-state map (64 bytes). No new private object/worker lookup map.
"""

from gpu_platform_agent import rm_share_policy_program as program
from gpu_platform_agent.rm_task_lineage_capture import (
    _LargeTaskLineageNative,
    _TaskPageOriginCapture,
    _TaskPageOriginGraph,
)
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace

MODE = "rm-native-task-inherited-policy-diagnostic-1024"


class _PolicyNative(_LargeTaskLineageNative):
    SHARE_POLICY = True


class _PolicyGraph(_TaskPageOriginGraph):
    def _native_type(self):
        return _PolicyNative


class _PolicyTrace(_UVMTrace):
    KERNEL_MODULE = "nvidia"
    NATIVE = _PolicyNative

    def __init__(self, native):
        check(type(native) is self.NATIVE)
        self.native = native
        super().__init__(native.current, thread_bound=True)
        self.pin = native, self.owner, self.cpus

    def _fresh(self):
        super()._fresh()
        check(self.pin == (self.native, self.owner, self.cpus))
        check(type(self.native) is self.NATIVE)
        self.native._fresh()
        check(self.native.owner == self.owner and self.native.cpus == self.cpus)

    def create_threads_map(self):
        return None

    def kinds(self):
        return ("policy-return", "policy-entry")

    def function(self, kind):
        check(kind in self.kinds())
        return program.SYMBOL

    def instructions(self, kind):
        n = self.native
        return program.instructions(
            n.map_fd, n.records_fd, n.active_fd, n.allocation_fd, n.scope, kind
        )


class _PolicyCapture(_TaskPageOriginCapture):
    MODE = MODE

    def __init__(self, current, scope):
        self.policy: _PolicyTrace | None = None
        self.policy_pin: _PolicyTrace | None = None
        super().__init__(current, scope)

    def _graph_type(self):
        return _PolicyGraph

    def _policy_type(self):
        return _PolicyTrace

    def __enter__(self):
        try:
            super().__enter__()
            self.policy = self.policy_pin = self._policy_type()(self.native)
            self.stack.callback(self.policy.close)
            self.policy.__enter__()
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def final_links(self):
        rows = super().final_links()
        if self.policy is not None:
            check(self.policy is self.policy_pin and self.policy.native is self.native)
            rows += self.policy._coverage_rows()
        return rows

    def arm(self):
        check(self.policy is not None and self.policy is self.policy_pin)
        assert self.policy is not None
        self.policy._fresh()
        super().arm()

    def sample(self):
        check(self.policy is not None and self.policy is self.policy_pin)
        assert self.policy is not None
        self.policy._fresh()
        return super().sample()
