"""Existing original client/task capture plus two public os_mem_copy hooks.

The native seal/callback counter is reused; copy clocks/maps are separate.
No RPC entrypoint probe, offset probe, new source, host install or accountant.
"""

import ctypes as c
import struct
from pathlib import Path

from gpu_platform_evidence.runtime_gsp_diagnostic import CONTROL_COPY_MODE as MODE

from gpu_platform_agent import rm_control_copy_program as program
from gpu_platform_agent.rm_client_context_capture import _ClientContextCapture, _ClientContextNative
from gpu_platform_agent.rm_gsp_call_trace import _targets
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace


def _available(current):
    check(current() is None)
    found = []
    with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
        for i, line in enumerate(stream):
            check(i < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if fields and fields[0] == "os_mem_copy":
                found.append(fields[1:])
    check(found == [["[nvidia]"]])
    check(current() is None)


class _ControlCopyTrace(_UVMTrace):
    KERNEL_MODULE = "nvidia"
    THREAD_VALUE_BYTES = program.PENDING_BYTES
    UNBOUND_BYTES, UNBOUND_LIMIT = program.UNBOUND_BYTES, program.LIMIT

    def __init__(self, native, targets):
        check(type(native) is _ClientContextNative)
        self.native, self.targets = native, targets
        self.rows_fd = self.unbound_fd = self.maps_pin = None
        super().__init__(native.current, thread_bound=True)
        self.pin = native, targets, self.owner, self.cpus

    def kinds(self):
        return ("return", "entry")

    def function(self, kind):
        check(kind in self.kinds())
        return b"os_mem_copy\0"

    def extra_maps(self):
        check(self.rows_fd is self.unbound_fd is self.maps_pin is None)
        self.rows_fd = self._keep(
            self._bpf(0, struct.pack("=5I", 2, 4, program.RECORD_BYTES, program.LIMIT, 0))
        )
        self.unbound_fd = self._keep(
            self._bpf(0, struct.pack("=5I", 2, 4, self.UNBOUND_BYTES, self.UNBOUND_LIMIT, 0))
        )
        self.maps_pin = self._map_identities()

    def _identity(self, fd, shape):
        raw = c.create_string_buffer(88)
        self._bpf(15, struct.pack("=IIQ", fd, 88, c.addressof(raw)))
        values = struct.unpack_from("=6I", raw.raw)
        check((values[0], *values[2:]) == shape and values[1] > 0)
        return fd, values[1]

    def _map_identities(self):
        return tuple(
            self._identity(fd, shape)
            for fd, shape in (
                (self.map_fd, (2, 4, 64, 1, 0)),
                (self.threads_fd, (1, 8, program.PENDING_BYTES, 64, 0)),
                (self.rows_fd, (2, 4, program.RECORD_BYTES, program.LIMIT, 0)),
                (self.unbound_fd, (2, 4, self.UNBOUND_BYTES, self.UNBOUND_LIMIT, 0)),
            )
        )

    def _fresh(self):
        super()._fresh()
        self.native._fresh()
        check(self.pin == (self.native, self.targets, self.owner, self.cpus))
        check(self.native.owner == self.owner and self.native.cpus == self.cpus)
        if self.maps_pin is not None:
            check(self._map_identities() == self.maps_pin)

    def instructions(self, kind):
        n = self.native
        check(
            n.task_binding is not None and self.rows_fd is not None and self.unbound_fd is not None
        )
        return program.instructions(
            n.scope,
            (n.map_fd, n.records_fd, n.active_fd),
            n.task_binding,
            self.map_fd,
            self.rows_fd,
            self.threads_fd,
            self.unbound_fd,
            self.targets,
            kind,
        )

    def initial_state(self):
        return bytes(64)

    def read(self, fd, index, size):
        key, raw = c.c_uint32(index), c.create_string_buffer(size)
        self._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(raw), 0))
        return raw.raw

    def state(self):
        self._fresh()
        return self.read(self.map_fd, 0, 64)


class _ControlCopyCapture(_ClientContextCapture):
    MODE = MODE

    def __init__(self, current, scope):
        self.copy_read_attempted = False
        self.copy_trace: _ControlCopyTrace | None = None
        self.copy_pin: _ControlCopyTrace | None = None
        self.targets = None
        super().__init__(current, scope)

    def _prepare(self):
        super()._prepare()
        # Exact module/symbol qualification BEFORE the inherited 41 hook effects.
        self.targets = _targets(self._current)
        _available(self._current)

    def _copy_type(self):
        from gpu_platform_agent.rm_close_free_trace import _CloseFreeCapture, _CloseFreeQueueTrace

        if type(self) is _CloseFreeCapture:
            from gpu_platform_evidence.runtime_gsp_diagnostic import OUTER_CLOSE_MODE

            check(self.MODE == OUTER_CLOSE_MODE)
            return _CloseFreeQueueTrace
        if type(self) is _ControlCopyCapture and self.MODE == MODE:
            return _ControlCopyTrace
        from gpu_platform_agent.rm_close_span_capture import _CloseSpanCapture, _OuterCloseCapture
        from gpu_platform_agent.rm_control_queue_capture import MODE as QUEUE_MODE
        from gpu_platform_agent.rm_control_queue_capture import (
            _CompactControlQueueCapture,
            _CompactControlQueueTrace,
            _ControlQueueCapture,
            _ControlQueueTrace,
        )

        if type(self) in {_CompactControlQueueCapture, _CloseSpanCapture, _OuterCloseCapture}:
            from gpu_platform_evidence.runtime_gsp_diagnostic import (
                CLOSE_SPAN_MODE,
                CONTROL_QUEUE_COMPACT_MODE,
                OUTER_CLOSE_MODE,
            )

            check(
                self.MODE
                == (
                    OUTER_CLOSE_MODE
                    if type(self) is _OuterCloseCapture
                    else CLOSE_SPAN_MODE
                    if type(self) is _CloseSpanCapture
                    else CONTROL_QUEUE_COMPACT_MODE
                )
            )
            return _CompactControlQueueTrace
        check(type(self) is _ControlQueueCapture and self.MODE == QUEUE_MODE)
        return _ControlQueueTrace

    def _new_copy_trace(self):
        return _ControlCopyTrace(self.native, self.targets)

    def __enter__(self):
        try:
            super().__enter__()
            trace = self._new_copy_trace()
            check(type(trace) is self._copy_type())
            self.stack.callback(trace.close)
            trace.__enter__()
            self.copy_trace = self.copy_pin = trace
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def final_links(self):
        rows = super().final_links()
        check(self.copy_trace is self.copy_pin)
        if self.copy_trace is not None:
            check(
                type(self.copy_trace) is self._copy_type()
                and self.copy_trace.native is self.native
                and self.copy_trace.targets is self.targets
            )
            rows += [
                dict(row, kind="control-copy:" + row["kind"])
                for row in self.copy_trace._coverage_rows()
            ]
        return rows

    def arm(self):
        check(not self.copy_read_attempted)
        check(type(self.copy_trace) is self._copy_type() and self.copy_trace is self.copy_pin)
        assert self.copy_trace is not None
        self.copy_trace._fresh()
        super().arm()

    def sample(self):
        check(not self.copy_read_attempted and not self.closed)
        self.copy_read_attempted = True
        check(type(self.copy_trace) is self._copy_type() and self.copy_trace is self.copy_pin)
        assert self.copy_trace is not None
        trace = self.copy_trace
        trace._fresh()
        before = trace.read(trace.map_fd, 0, 64)
        original, _ = super().sample()
        # Keep full fixed safe tables, including partial/orphan rows, BEFORE
        # semantic parsing. Current loss after reads belongs to original S1.
        raw = b"".join(
            trace.read(trace.rows_fd, i, program.RECORD_BYTES) for i in range(program.LIMIT)
        )
        unbound = b"".join(
            trace.read(trace.unbound_fd, i, trace.UNBOUND_BYTES) for i in range(trace.UNBOUND_LIMIT)
        )
        after = trace.read(trace.map_fd, 0, 64)
        status = dict(original["status"])
        status["stable"] = status["stable"] and before == after
        return dict(
            mode=self.MODE,
            frames=(*original["frames"], before + after, raw, unbound),
            status=status,
        ), self.final_links()
