"""Explicit RPC hooks on the SAME original task/window/descriptor maps.

Availability is a prerequisite, not permission to bypass an unlisted entrypoint.
The current Spark profile does not advertise this target; reject BEFORE loading
any of the inherited 41 hooks. No automatic weaker capture is substituted.
"""

from pathlib import Path

from gpu_platform_evidence.runtime_gsp_diagnostic import FIRMWARE_CONTROL_MODE as MODE

from gpu_platform_agent import rm_firmware_control_program as program
from gpu_platform_agent.rm_client_context_capture import (
    _ClientContextCapture,
    _ClientContextGraph,
    _ClientContextNative,
    _ClientContextPolicy,
    _ClientFileTrace,
    _ClientTrace,
)
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace


def _available(current):
    check(current() is None)
    expected = program.SYMBOL[:-1].decode("ascii")
    found = []
    with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
        for index, line in enumerate(stream):
            check(index < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if fields and fields[0] == expected:
                found.append(fields[1:])
    check(found == [["[nvidia]"]])
    check(current() is None)


class _FirmwareNative(_ClientContextNative):
    FIRMWARE_CONTROL = True


class _FirmwareGraph(_ClientContextGraph):
    def _native_type(self):
        return _FirmwareNative


class _FirmwarePolicy(_ClientContextPolicy):
    NATIVE = _FirmwareNative


class _FirmwareFile(_ClientFileTrace):
    NATIVE = _FirmwareNative


class _FirmwareContext(_ClientTrace):
    NATIVE = _FirmwareNative


class _FirmwareTrace(_UVMTrace):
    KERNEL_MODULE = "nvidia"
    THREAD_VALUE_BYTES = 32

    def __init__(self, native):
        check(type(native) is _FirmwareNative)
        self.native = native
        super().__init__(native.current, thread_bound=True)
        self.pin = native, self.owner, self.cpus

    def kinds(self):
        return ("return", "entry")

    def function(self, kind):
        check(kind in self.kinds())
        return program.SYMBOL

    def _fresh(self):
        super()._fresh()
        self.native._fresh()
        check(self.pin == (self.native, self.owner, self.cpus))
        check(self.native.owner == self.owner and self.native.cpus == self.cpus)

    def instructions(self, kind):
        n = self.native
        check(n.task_binding is not None and n.allocation_fd is not None)
        return program.instructions(
            n.scope,
            (n.map_fd, n.records_fd, n.active_fd),
            n.task_binding,
            n.allocation_fd,
            self.threads_fd,
            kind,
        )


class _FirmwareControlCapture(_ClientContextCapture):
    MODE = MODE

    def __init__(self, current, scope):
        self.rpc_trace: _FirmwareTrace | None = None
        self.rpc_trace_pin: _FirmwareTrace | None = None
        super().__init__(current, scope)

    def _graph_type(self):
        return _FirmwareGraph

    def _policy_type(self):
        return _FirmwarePolicy

    def _file_trace_type(self):
        return _FirmwareFile

    def _context_trace_type(self):
        return _FirmwareContext

    def _prepare(self):
        # Recheck with the inherited ORIGINAL process handle, before any BPF.
        _available(self._current)
        super()._prepare()

    def __enter__(self):
        self._owned()
        check(not self.started and not self.closed)
        try:
            _available(self.upstream)
            super().__enter__()
            trace = _FirmwareTrace(self.native)
            self.stack.callback(trace.close)
            trace.__enter__()
            self.rpc_trace = self.rpc_trace_pin = trace
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def final_links(self):
        rows = super().final_links()
        check(self.rpc_trace is self.rpc_trace_pin)
        if self.rpc_trace is not None:
            check(type(self.rpc_trace) is _FirmwareTrace and self.rpc_trace.native is self.native)
            rows += [
                dict(r, kind="firmware-control:" + r["kind"])
                for r in self.rpc_trace._coverage_rows()
            ]
        return rows

    def arm(self):
        check(type(self.rpc_trace) is _FirmwareTrace and self.rpc_trace is self.rpc_trace_pin)
        assert self.rpc_trace is not None
        self.rpc_trace._fresh()
        super().arm()

    def sample(self):
        check(type(self.rpc_trace) is _FirmwareTrace and self.rpc_trace is self.rpc_trace_pin)
        assert self.rpc_trace is not None
        self.rpc_trace._fresh()
        return super().sample()
