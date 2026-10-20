"""Same original S1/native seal, prospective Unix private storage generations.

Four additional public open/final-free hooks; no FD number lookup, protected
cleanup hook, global adoption, host installation or physical/accounting grant.
"""

import ctypes as c
import struct

from gpu_platform_evidence.runtime_gsp_diagnostic import UNIX_FILE_MODE as MODE

from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_unix_file_program as program
from gpu_platform_agent.rm_unix_registration_capture import (
    _RegistrationCapture,
    _RegistrationGraph,
    _RegistrationNative,
    _RegistrationTrace,
)
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_export_private import _public_layout
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace


class _UnixFileNative(_RegistrationNative):
    ACTIVE_RECORD_BYTES = 80

    def __init__(self, current, scope):
        self.file_maps: tuple[int, ...] | None = None
        self.file_pin: tuple[tuple[int, int], ...] | None = None
        super().__init__(current, scope)

    def extra_maps(self):
        super().extra_maps()
        check(self.file_maps is self.file_pin is None)
        self.file_maps = tuple(
            self._keep(self._bpf(0, struct.pack("=5I", *s))) for s in program.SHAPES
        )
        self.file_pin = tuple(
            self._identity(fd, s) for fd, s in zip(self.file_maps, program.SHAPES, strict=True)
        )

    def _fresh(self):
        super()._fresh()
        if self.file_maps is not None:
            check(
                tuple(
                    self._identity(fd, s)
                    for fd, s in zip(self.file_maps, program.SHAPES, strict=True)
                )
                == self.file_pin
            )

    def instructions(self, kind):
        check(self.file_maps is not None and self.task_binding is not None)
        return windows.instructions(
            self.map_fd,
            self.records_fd,
            self.active_fd,
            self.scope,
            kind,
            allocation_fd=self.allocation_fd,
            task_binding=self.task_binding,
            task_incarnations=True,
            capacity=1024,
            _typed=True,
            _share_policy=True,
            _policy_copy=True,
            _unix_registration=True,
            _unix_files=self.file_maps,
        )


class _UnixFileGraph(_RegistrationGraph):
    def _native_type(self):
        return _UnixFileNative


class _UnixFilePolicy(_RegistrationTrace):
    NATIVE = _UnixFileNative


class _UnixFileTrace(_UVMTrace):
    KERNEL_MODULE = "nvidia"
    THREAD_VALUE_BYTES = 16
    NATIVE = _UnixFileNative

    def __init__(self, native, event):
        check(type(native) is self.NATIVE and event in program.SYMBOLS)
        self.native, self.event = native, event
        self.symbol = program.SYMBOLS[event]
        super().__init__(native.current, thread_bound=True)
        self.pin = native, event, self.symbol, self.owner, self.cpus

    def kinds(self):
        return (
            ("open-return", "open-entry")
            if self.event == "open"
            else ("destroy-return", "destroy-entry")
        )

    def function(self, kind):
        check(kind in self.kinds())
        return self.symbol

    def _fresh(self):
        super()._fresh()
        check(self.pin == (self.native, self.event, self.symbol, self.owner, self.cpus))
        self.native._fresh()
        check(
            type(self.native) is self.NATIVE
            and self.native.owner == self.owner
            and self.native.cpus == self.cpus
        )

    def instructions(self, kind):
        n = self.native
        check(kind in self.kinds() and n.file_maps is not None and n.task_binding is not None)
        return program.instructions(
            self.threads_fd,
            n.scope,
            (n.map_fd, n.records_fd, n.active_fd),
            n.file_maps,
            n.task_binding,
            self.event,
            kind.endswith("return"),
        )


class _UnixFileCapture(_RegistrationCapture):
    MODE = MODE

    def __init__(self, current, scope):
        self.file_traces: tuple[_UnixFileTrace, ...] = ()
        self.file_traces_pin: tuple[_UnixFileTrace, ...] = ()
        super().__init__(current, scope)

    def _graph_type(self):
        return _UnixFileGraph

    def _policy_type(self):
        return _UnixFilePolicy

    def _file_trace_type(self):
        return _UnixFileTrace

    def _prepare(self):
        super()._prepare()
        check(_public_layout(self._current, unix_file_identity=True) == (184, 24))

    def __enter__(self):
        try:
            super().__enter__()
            values = []
            for event in ("free", "open"):
                trace = self._file_trace_type()(self.native, event)
                self.stack.callback(trace.close)
                trace.__enter__()
                values.append(trace)
            self.file_traces = self.file_traces_pin = tuple(values)
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def final_links(self):
        rows = super().final_links()
        check(self.file_traces == self.file_traces_pin)
        for trace in self.file_traces:
            check(trace.native is self.native)
            rows += [
                dict(r, kind=f"unix-file-{trace.event}:{r['kind']}") for r in trace._coverage_rows()
            ]
        return rows

    def arm(self):
        for trace in self.file_traces:
            trace._fresh()
        check(len(self.file_traces) == 2 and self.file_traces == self.file_traces_pin)
        super().arm()

    def sample(self):
        check(len(self.file_traces) == 2 and self.file_traces == self.file_traces_pin)
        for trace in self.file_traces:
            trace._fresh()
        n = self.native
        assert isinstance(n, _UnixFileNative) and n.file_maps is not None
        _, counters, rows = n.file_maps

        def read(fd, index, size):
            key, data = c.c_uint32(index), c.create_string_buffer(size)
            n._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(data), 0))
            return data.raw

        before = read(counters, 0, 32)
        original, _ = super().sample()
        items = b"".join(read(rows, i, 16) for i in range(program.LIMIT))
        after = read(counters, 0, 32)
        status = dict(original["status"])
        status["stable"] = status["stable"] and before == after
        return dict(
            mode=self.MODE, frames=(*original["frames"], before + after, items), status=status
        ), self.final_links()
