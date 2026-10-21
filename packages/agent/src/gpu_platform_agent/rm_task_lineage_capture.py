"""Same original wake hook, immutable initiator edges; no new authority."""

import ctypes as c
import struct

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    PAGE_GUARD_MODE,
    TASK_LINEAGE_LARGE_MODE,
    TASK_LINEAGE_MODE,
    TASK_PAGE_MODE,
)

from gpu_platform_agent.rm_task_file_capture import (
    _TaskFileCapture,
    _TaskFileNative,
    _TaskFileTrace,
    _TaskGraph,
)
from gpu_platform_agent.runtime_rm_cleanup_probe import check


class _TaskLineageNative(_TaskFileNative):
    MAP_SHAPES = ((1, 16, 16, 256, 0), (2, 4, 24, 256, 0), (2, 4, 4, 256, 0))
    LINEAGE = True

    def _fresh(self):
        super()._fresh()
        check(self.LINEAGE is True)


class _LineageGraph(_TaskGraph):
    def _native_type(self):
        return _TaskLineageNative


class _TaskLineageCapture(_TaskFileCapture):
    MODE = TASK_LINEAGE_MODE
    TASK_ROW_BYTES = 24

    def _owned(self):
        super()._owned()
        from gpu_platform_evidence.runtime_gsp_diagnostic import OUTER_CLOSE_MODE, ROOT_FREE_MODE

        from gpu_platform_agent.rm_client_context_capture import MODE as CLIENT_MODE
        from gpu_platform_agent.rm_client_context_capture import _ClientContextCapture
        from gpu_platform_agent.rm_close_free_trace import _CloseFreeCapture
        from gpu_platform_agent.rm_close_span_capture import MODE as CLOSE_SPAN_MODE
        from gpu_platform_agent.rm_close_span_capture import _CloseSpanCapture, _OuterCloseCapture
        from gpu_platform_agent.rm_control_copy_capture import MODE as CONTROL_COPY_MODE
        from gpu_platform_agent.rm_control_copy_capture import _ControlCopyCapture
        from gpu_platform_agent.rm_control_queue_capture import (
            COMPACT_MODE,
            _CompactControlQueueCapture,
            _ControlQueueCapture,
        )
        from gpu_platform_agent.rm_control_queue_capture import MODE as CONTROL_QUEUE_MODE
        from gpu_platform_agent.rm_firmware_control_capture import MODE as FIRMWARE_MODE
        from gpu_platform_agent.rm_firmware_control_capture import _FirmwareControlCapture
        from gpu_platform_agent.rm_policy_copy_capture import MODE as COPY_MODE
        from gpu_platform_agent.rm_policy_copy_capture import _CopyPolicyCapture
        from gpu_platform_agent.rm_root_free_capture import _RootFreeCapture
        from gpu_platform_agent.rm_share_policy_capture import MODE as POLICY_MODE
        from gpu_platform_agent.rm_share_policy_capture import _PolicyCapture
        from gpu_platform_agent.rm_unix_file_capture import MODE as UNIX_FILE_MODE
        from gpu_platform_agent.rm_unix_file_capture import _UnixFileCapture
        from gpu_platform_agent.rm_unix_registration_capture import MODE as REGISTRATION_MODE
        from gpu_platform_agent.rm_unix_registration_capture import _RegistrationCapture

        check(
            (type(self), self.MODE)
            in {
                (_TaskLineageCapture, TASK_LINEAGE_MODE),
                (_LargeTaskLineageCapture, TASK_LINEAGE_LARGE_MODE),
                (_PageGuardLineageCapture, TASK_LINEAGE_LARGE_MODE),
                (_NativePageGuardLineageCapture, TASK_LINEAGE_LARGE_MODE),
                (_PageGuardS1Capture, PAGE_GUARD_MODE),
                (_TaskPageOriginCapture, TASK_PAGE_MODE),
                (_PolicyCapture, POLICY_MODE),
                (_CopyPolicyCapture, COPY_MODE),
                (_RegistrationCapture, REGISTRATION_MODE),
                (_UnixFileCapture, UNIX_FILE_MODE),
                (_ClientContextCapture, CLIENT_MODE),
                (_ControlCopyCapture, CONTROL_COPY_MODE),
                (_ControlQueueCapture, CONTROL_QUEUE_MODE),
                (_CompactControlQueueCapture, COMPACT_MODE),
                (_CloseSpanCapture, CLOSE_SPAN_MODE),
                (_OuterCloseCapture, OUTER_CLOSE_MODE),
                (_CloseFreeCapture, OUTER_CLOSE_MODE),
                (_RootFreeCapture, ROOT_FREE_MODE),
                (_FirmwareControlCapture, FIRMWARE_MODE),
            }
        )
        check(self.TASK_ROW_BYTES == 24)

    def _graph_type(self):
        return _LineageGraph

    def boundary(self, *, init_pid=None):
        """Only an original observed birth, while caller holds SAME init pidfd.

        The initial main task must occur exactly once in the pre-cut rows.
        PID reuse is ambiguous, never resolved by rounding proc start ticks.
        This is a diagnostic lineage root, not a whole process-birth proof.
        """
        check(type(init_pid) is int and 1 < init_pid < 2**31)
        before = super().boundary()
        check(self.birth is not None and self.native.task_binding is not None)
        assert self.birth is not None and self.native.task_binding is not None
        rows = self.native.task_binding[1]
        matches = []
        for index in range(before["task_count"]):
            key, data = c.c_uint32(index), c.create_string_buffer(self.TASK_ROW_BYTES)
            self.birth._bpf(
                1, struct.pack("=IIQQQ", rows, 0, c.addressof(key), c.addressof(data), 0)
            )
            worker, started, parent = struct.unpack("<3Q", data.raw)
            check(0 <= parent < index + 1 and started > 0)
            check(0 < worker >> 32 < 2**31 - 1 and 0 < worker & 0xFFFFFFFF < 2**31 - 1)
            if worker == init_pid << 32 | init_pid:
                matches.append(dict(ordinal=index + 1, worker=worker, start_boottime_ns=started))
        check(super().boundary() == before and len(matches) == 1)
        self._current()
        return dict(before, origin_task=matches[0])


class _LargeTaskLineageNative(_TaskLineageNative):
    CAPACITY = 1024
    MAP_SHAPES = ((1, 16, 16, 256, 0), (2, 4, 24, 256, 0), (2, 4, 4, 1024, 0))


class _LargeLineageGraph(_LineageGraph):
    def _native_type(self):
        return _LargeTaskLineageNative


class _LargeTaskFileTrace(_TaskFileTrace):
    SHAPES = (*_TaskFileTrace.SHAPES[:3], (2, 4, 8, 1024, 0), *_TaskFileTrace.SHAPES[4:])


class _LargeTaskLineageCapture(_TaskLineageCapture):
    """Explicit fixed 1024 calls, SAME 256 tasks/1024 resource generations/hooks."""

    MODE = TASK_LINEAGE_LARGE_MODE

    def _graph_type(self):
        return _LargeLineageGraph

    def _trace_type(self):
        return _LargeTaskFileTrace


class _PageGuardGraph(_LargeLineageGraph):
    def __init__(self, current, scope, *, compact=False):
        check(compact is True)
        super().__init__(current, scope, compact=True, guard_pages=True)


class _PageGuardLineageCapture(_LargeTaskLineageCapture):
    """Diagnostic ONLY: same 20-frame capture plus two separately retained maps.

    Not registered in product PROFILES/wire: a consumer must durably retain
    native Raw AND these two byte tables before calling the pure diagnostic.
    The ordinary typed decoder still rejects every original error unchanged.
    """

    def _graph_type(self):
        return _PageGuardGraph

    def page_guard_raw(self):
        self._owned()
        check(self.task_read_attempted and self.graph.guard_rows is not None)
        return self.graph.guard_rows


class _NativePageGuardGraph(_LargeLineageGraph):
    def __init__(self, current, scope, *, compact=False):
        check(compact is True)
        super().__init__(current, scope, compact=True, guard_pages=True, native_page_sites=True)


class _NativePageGuardLineageCapture(_PageGuardLineageCapture):
    """Explicit v2 private diagnostic; original v1 64-row Raw stays unchanged."""

    def _graph_type(self):
        return _NativePageGuardGraph


class _PageGuardS1Capture(_NativePageGuardLineageCapture):
    """Same original S1/actor, native Raw and both tables retained together."""

    MODE = PAGE_GUARD_MODE

    def sample(self):
        original, links = super().sample()
        return dict(original, frames=(*original["frames"], *self.page_guard_raw())), links


class _TaskPageOriginGraph(_LargeLineageGraph):
    def __init__(self, current, scope, *, compact=False):
        check(compact is True)
        super().__init__(
            current,
            scope,
            compact=True,
            guard_pages=True,
            native_page_sites=True,
            task_page_origins=True,
        )


class _TaskPageOriginCapture(_PageGuardS1Capture):
    MODE = TASK_PAGE_MODE

    def _graph_type(self):
        return _TaskPageOriginGraph
