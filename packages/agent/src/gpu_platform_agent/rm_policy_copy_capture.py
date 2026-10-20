"""Same original native/task/page actor, successful public copy boundary only."""

from gpu_platform_evidence.runtime_gsp_diagnostic import POLICY_COPY_MODE as MODE

from gpu_platform_agent import rm_policy_copy_program as program
from gpu_platform_agent.rm_share_policy_capture import _PolicyCapture, _PolicyNative, _PolicyTrace
from gpu_platform_agent.rm_task_lineage_capture import _TaskPageOriginGraph
from gpu_platform_agent.runtime_rm_cleanup_probe import check


class _CopyPolicyNative(_PolicyNative):
    POLICY_COPY = True


class _CopyPolicyGraph(_TaskPageOriginGraph):
    def _native_type(self):
        return _CopyPolicyNative


class _CopyPolicyTrace(_PolicyTrace):
    NATIVE = _CopyPolicyNative

    def kinds(self):
        return ("policy-copy-return", "policy-copy-entry")

    def function(self, kind):
        check(kind in self.kinds())
        return program.SYMBOL

    def instructions(self, kind):
        n = self.native
        return program.instructions(
            n.map_fd, n.records_fd, n.active_fd, n.allocation_fd, n.scope, kind
        )


class _CopyPolicyCapture(_PolicyCapture):
    MODE = MODE

    def _graph_type(self):
        return _CopyPolicyGraph

    def _policy_type(self):
        return _CopyPolicyTrace
