"""Two bounded public close hooks over the same original native seal/Raw."""

import ctypes as c
import struct
from pathlib import Path

from gpu_platform_evidence.runtime_gsp_diagnostic import CLOSE_SPAN_MODE as MODE
from gpu_platform_evidence.runtime_gsp_diagnostic import OUTER_CLOSE_MODE

from gpu_platform_agent import rm_close_span_program as program
from gpu_platform_agent.rm_client_context_capture import _ClientContextNative
from gpu_platform_agent.rm_control_queue_capture import _CompactControlQueueCapture
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace


class _CloseSpanTrace(_UVMTrace):
    KERNEL_MODULE = "nvidia"

    def __init__(self, native):
        check(type(self) in {_CloseSpanTrace, _OuterCloseTrace})
        check(type(native) is _ClientContextNative)
        self.native = native
        self.extra_fds: tuple[int, ...] | None = None
        self.extra_pins: tuple[tuple[int, int], ...] | None = None
        super().__init__(native.current, thread_bound=True)
        self.pin = native, self.owner, self.cpus

    def kinds(self):
        return ("destroy-return", "destroy-entry")

    def function(self, kind):
        check(kind in self.kinds())
        return program.OUTER_SYMBOL if type(self) is _OuterCloseTrace else program.SYMBOL

    def _shapes(self):
        check(type(self) in {_CloseSpanTrace, _OuterCloseTrace})
        return program.OUTER_SHAPES if type(self) is _OuterCloseTrace else program.SHAPES

    def _identity(self, fd, shape):
        raw = c.create_string_buffer(88)
        self._bpf(15, struct.pack("=IIQ", fd, 88, c.addressof(raw)))
        values = struct.unpack_from("=6I", raw.raw)
        check((values[0], *values[2:]) == shape and values[1] > 0)
        return fd, values[1]

    def extra_maps(self):
        check(self.extra_fds is self.extra_pins is None)
        self.extra_fds = tuple(
            self._keep(self._bpf(0, struct.pack("=5I", *s))) for s in self._shapes()
        )
        self.extra_pins = self._map_identities()

    def _map_identities(self):
        assert self.extra_fds is not None
        return tuple(
            self._identity(fd, s)
            for fd, s in zip(
                (self.map_fd, self.threads_fd, *self.extra_fds),
                ((2, 4, 64, 1, 0), (1, 8, 8, 64, 0), *self._shapes()),
                strict=True,
            )
        )

    def _fresh(self):
        super()._fresh()
        check(self.pin == (self.native, self.owner, self.cpus))
        self.native._fresh()
        check(type(self.native) is _ClientContextNative)
        check(self.native.owner == self.owner and self.native.cpus == self.cpus)
        if self.extra_pins is not None:
            check(type(self.extra_fds) is tuple and len(self.extra_fds) == 2)
            check(self._map_identities() == self.extra_pins)

    def instructions(self, kind):
        n = self.native
        check(kind in self.kinds() and self.extra_fds is not None)
        check(n.file_maps is not None and n.task_binding is not None)
        assert self.extra_fds is not None
        assert n.file_maps is not None and n.task_binding is not None
        return program.instructions(
            self.threads_fd,
            n.scope,
            (n.map_fd, n.records_fd, n.active_fd),
            n.file_maps,
            self.extra_fds[0],
            self.extra_fds[1],
            n.task_binding[2],
            kind.endswith("return"),
            outer=type(self) is _OuterCloseTrace,
        )

    def read(self, fd, index, size):
        key, data = c.c_uint32(index), c.create_string_buffer(size)
        self._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(data), 0))
        return data.raw


class _CloseSpanCapture(_CompactControlQueueCapture):
    MODE = MODE

    def __init__(self, current, scope):
        self.close_trace: _CloseSpanTrace | None = None
        self.close_pin: _CloseSpanTrace | None = None
        self.close_read_attempted = False
        super().__init__(current, scope)

    def _prepare(self):
        super()._prepare()
        found = []
        with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
            for i, line in enumerate(stream):
                check(i < 2_000_000 and len(line) < 4096)
                fields = line.split()
                if fields and fields[0] == "nvidia_close_callback":
                    found.append(fields[1:])
        check(found == [["[nvidia]"]] and self._current() is None)

    def __enter__(self):
        try:
            super().__enter__()
            trace = _CloseSpanTrace(self.native)
            self.stack.callback(trace.close)
            trace.__enter__()
            self.close_trace = self.close_pin = trace
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def final_links(self):
        rows = super().final_links()
        check(self.close_trace is self.close_pin)
        if self.close_trace is not None:
            check(
                type(self.close_trace) is _CloseSpanTrace and self.close_trace.native is self.native
            )
            rows += [
                dict(r, kind="close-span:" + r["kind"]) for r in self.close_trace._coverage_rows()
            ]
        return rows

    def arm(self):
        check(not self.close_read_attempted and self.close_trace is self.close_pin)
        check(type(self.close_trace) is _CloseSpanTrace)
        assert self.close_trace is not None
        self.close_trace._fresh()
        super().arm()

    def sample(self):
        check(not self.close_read_attempted and not self.closed)
        self.close_read_attempted = True
        trace = self.close_trace
        check(type(trace) is _CloseSpanTrace and trace is self.close_pin)
        assert trace is not None
        trace._fresh()
        check(trace.extra_fds is not None)
        assert trace.extra_fds is not None
        counters, rows = trace.extra_fds
        before = trace.read(counters, 0, 32)
        original, _ = super().sample()
        items = b"".join(trace.read(rows, i, 16) for i in range(program.LIMIT))
        after = trace.read(counters, 0, 32)
        status = dict(original["status"])
        status["stable"] = status["stable"] and before == after
        return dict(
            mode=MODE, frames=(*original["frames"], before + after, items), status=status
        ), self.final_links()


class _OuterCloseTrace(_CloseSpanTrace):
    """Original public file entry/return, including the control-device branch."""


class _OuterCloseCapture(_CloseSpanCapture):
    MODE = OUTER_CLOSE_MODE

    def __init__(self, current, scope):
        self.outer_trace: _OuterCloseTrace | None = None
        self.outer_pin: _OuterCloseTrace | None = None
        self.outer_read_attempted = False
        super().__init__(current, scope)

    def _prepare(self):
        super()._prepare()
        found = []
        with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
            for i, line in enumerate(stream):
                check(i < 2_000_000 and len(line) < 4096)
                fields = line.split()
                if fields and fields[0] == "nvidia_close":
                    found.append(fields[1:])
        check(found == [["[nvidia]"]] and self._current() is None)

    def __enter__(self):
        try:
            super().__enter__()
            trace = _OuterCloseTrace(self.native)
            self.stack.callback(trace.close)
            trace.__enter__()
            self.outer_trace = self.outer_pin = trace
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def final_links(self):
        rows = super().final_links()
        check(self.outer_trace is self.outer_pin)
        if self.outer_trace is not None:
            check(
                type(self.outer_trace) is _OuterCloseTrace
                and self.outer_trace.native is self.native
            )
            rows += [
                dict(r, kind="file-close:" + r["kind"]) for r in self.outer_trace._coverage_rows()
            ]
        return rows

    def arm(self):
        check(not self.outer_read_attempted and self.outer_trace is self.outer_pin)
        check(type(self.outer_trace) is _OuterCloseTrace)
        assert self.outer_trace is not None
        self.outer_trace._fresh()
        super().arm()

    def sample(self):
        check(not self.outer_read_attempted and not self.closed)
        self.outer_read_attempted = True
        trace = self.outer_trace
        check(type(trace) is _OuterCloseTrace and trace is self.outer_pin)
        assert trace is not None
        trace._fresh()
        check(trace.extra_fds is not None)
        assert trace.extra_fds is not None
        counters, rows = trace.extra_fds
        before = trace.read(counters, 0, 32)
        original, _ = super().sample()
        items = b"".join(trace.read(rows, i, 8) for i in range(program.LIMIT))
        after = trace.read(counters, 0, 32)
        status = dict(original["status"])
        status["stable"] = status["stable"] and before == after
        return dict(
            mode=OUTER_CLOSE_MODE,
            frames=(*original["frames"], before + after, items),
            status=status,
        ), self.final_links()
