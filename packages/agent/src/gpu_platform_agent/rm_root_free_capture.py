"""Explicit original native/task/file/Root/close/Free S1 profile, fixed capacities.

The separate control/queue diagnostic profile is unchanged. This declared
capture collects its whole original provenance into one bounded Raw; no old
Raw is projected, normalized, completed with zeros or silently truncated.
"""

import struct
from pathlib import Path

from gpu_platform_evidence.runtime_gsp_diagnostic import ROOT_FREE_MODE as MODE

from gpu_platform_agent import rm_close_free_program as program
from gpu_platform_agent.gsp_reply_recognition_trace import _targets as receipt_targets
from gpu_platform_agent.rm_client_context_capture import _ClientContextCapture
from gpu_platform_agent.rm_close_span_capture import _CloseSpanTrace, _OuterCloseTrace
from gpu_platform_agent.rm_control_copy_capture import _available, _ControlCopyTrace
from gpu_platform_agent.rm_gsp_call_trace import _targets
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace


class _RootFreeTrace(_ControlCopyTrace):
    THREAD_VALUE_BYTES = 32

    def __init__(self, capture):
        check(type(self) is _RootFreeTrace and type(capture) is _RootFreeCapture)
        self.capture = capture
        self.closes = (capture.outer_trace, capture.close_trace)
        self.receipt_targets = self.receipt_pin = capture.receipt_targets
        self.receipts_fd = self.counter_fd = self.identities_fd = None
        self.read_attempted = False
        super().__init__(capture.native, capture.targets)

    def kinds(self):
        return ("return", "entry", "receipt")

    def function(self, kind):
        check(kind in self.kinds())
        return b"os_get_system_time\0" if kind == "receipt" else b"os_mem_copy\0"

    def extra_maps(self):
        check(
            self.rows_fd
            is self.receipts_fd
            is self.counter_fd
            is self.identities_fd
            is self.maps_pin
            is None
        )
        names = ("rows_fd", "receipts_fd", "counter_fd", "identities_fd")
        shapes = (
            (2, 4, program.ROW_BYTES, program.LIMIT, 0),
            (2, 4, 24, 128, 0),
            (2, 4, 8, 1, 0),
            (1, 8, 8, 128, 0),
        )
        for name, shape in zip(names, shapes, strict=True):
            setattr(self, name, self._keep(self._bpf(0, struct.pack("=5I", *shape))))
        self.maps_pin = self._map_identities()

    def _map_identities(self):
        return tuple(
            self._identity(fd, shape)
            for fd, shape in (
                (self.map_fd, (2, 4, 64, 1, 0)),
                (self.threads_fd, (1, 8, 32, 64, 0)),
                (self.rows_fd, (2, 4, program.ROW_BYTES, program.LIMIT, 0)),
                (self.receipts_fd, (2, 4, 24, 128, 0)),
                (self.counter_fd, (2, 4, 8, 1, 0)),
                (self.identities_fd, (1, 8, 8, 128, 0)),
            )
        )

    def _fresh(self):
        _UVMTrace._fresh(self)
        self.native._fresh()
        c = self.capture
        check(type(c) is _RootFreeCapture and not c.closed and c.native is self.native)
        check(self.pin == (self.native, self.targets, self.owner, self.cpus))
        check(
            self.targets is c.targets
            and self.receipt_targets is self.receipt_pin is c.receipt_targets
        )
        check(self.closes == (c.outer_trace, c.close_trace))
        check(type(c.outer_trace) is _OuterCloseTrace and c.outer_trace is c.outer_pin)
        check(type(c.close_trace) is _CloseSpanTrace and c.close_trace is c.close_pin)
        for t in (self.native, *self.closes):
            t._fresh()
            check(t.owner == self.owner and t.cpus == self.cpus)
        if self.maps_pin is not None:
            check(self._map_identities() == self.maps_pin)

    def instructions(self, kind):
        n = self.native
        check(n.task_binding is not None)
        assert n.task_binding is not None
        return program.instructions(
            n.scope,
            (n.map_fd, n.records_fd, n.active_fd),
            n.task_binding[2],
            tuple(t.threads_fd for t in self.closes),
            (self.counter_fd, self.identities_fd),
            self.map_fd,
            self.rows_fd,
            self.threads_fd,
            self.receipts_fd,
            self.targets,
            self.receipt_targets,
            kind,
        )

    def sample_free(self):
        check(not self.read_attempted)
        self.read_attempted = True
        self._fresh()
        native_before = self.native._map()
        check(
            struct.unpack_from("<Q", native_before, 8)[0] == 2
            and struct.unpack_from("<Q", native_before, 32)[0] == 0
        )
        before = self.read(self.map_fd, 0, 64)
        rows = b"".join(self.read(self.rows_fd, i, 224) for i in range(384))
        receipts = b"".join(self.read(self.receipts_fd, i, 24) for i in range(128))
        after = self.read(self.map_fd, 0, 64)
        self._fresh()
        check(self.native._map() == native_before)
        return before + after, rows, receipts


class _RootFreeCapture(_ClientContextCapture):
    MODE = MODE

    def __init__(self, current, scope, *, client_storage=False):
        self.close_trace = self.close_pin = self.outer_trace = self.outer_pin = None
        self.free_trace = self.free_pin = None
        self.root_read_attempted = False
        self.targets = self.receipt_targets = None
        if client_storage is not False:
            super().__init__(current, scope, client_storage=client_storage)
        else:
            super().__init__(current, scope)

    def _prepare(self):
        super()._prepare()
        self.targets = _targets(self._current)
        self.receipt_targets = receipt_targets(self._current)
        _available(self._current)
        expected = {"nvidia_close", "nvidia_close_callback", "os_get_system_time"}
        found: dict[str, list[list[str]]] = {k: [] for k in expected}
        with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
            for i, line in enumerate(stream):
                check(i < 2_000_000 and len(line) < 4096)
                fields = line.split()
                if fields and fields[0] in found:
                    found[fields[0]].append(fields[1:])
        check(all(v == [["[nvidia]"]] for v in found.values()) and self._current() is None)

    def __enter__(self):
        try:
            super().__enter__()
            for name, cls in (("close", _CloseSpanTrace), ("outer", _OuterCloseTrace)):
                t = cls(self.native)
                self.stack.callback(t.close)
                t.__enter__()
                setattr(self, name + "_trace", t)
                setattr(self, name + "_pin", t)
            free = _RootFreeTrace(self)
            self.stack.callback(free.close)
            free.__enter__()
            self.free_trace = self.free_pin = free
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def final_links(self):
        rows = super().final_links()
        for name, cls, prefix in (
            ("close", _CloseSpanTrace, "close-span:"),
            ("outer", _OuterCloseTrace, "file-close:"),
            ("free", _RootFreeTrace, "root-free:"),
        ):
            t = getattr(self, name + "_trace")
            check(t is getattr(self, name + "_pin"))
            if t is not None:
                check(type(t) is cls and t.native is self.native)
                rows += [dict(r, kind=prefix + r["kind"]) for r in t._coverage_rows()]
        return rows

    def arm(self):
        check(not self.root_read_attempted)
        for name, cls in (
            ("close", _CloseSpanTrace),
            ("outer", _OuterCloseTrace),
            ("free", _RootFreeTrace),
        ):
            t = getattr(self, name + "_trace")
            check(type(t) is cls and t is getattr(self, name + "_pin"))
            t._fresh()
        super().arm()

    def sample(self):
        check(not self.root_read_attempted and not self.closed)
        self.root_read_attempted = True
        originals = []
        for name, cls, width in (("close", _CloseSpanTrace, 16), ("outer", _OuterCloseTrace, 8)):
            t = getattr(self, name + "_trace")
            check(type(t) is cls and t is getattr(self, name + "_pin"))
            t._fresh()
            check(t.extra_fds is not None)
            assert t.extra_fds is not None
            state, rows = t.extra_fds
            originals.append((t, state, rows, width, t.read(state, 0, 32)))
        t = self.free_trace
        check(type(t) is _RootFreeTrace and t is self.free_pin)
        assert t is not None
        raw, _ = super().sample()
        frames = list(raw["frames"])
        status = dict(raw["status"])
        for trace, state, rows, width, before in originals:
            values = b"".join(trace.read(rows, i, width) for i in range(64))
            after = trace.read(state, 0, 32)
            frames.extend((before + after, values))
            status["stable"] = status["stable"] and before == after
        extra = t.sample_free()
        frames.extend(extra)
        status["stable"] = status["stable"] and extra[0][:64] == extra[0][64:]
        return dict(mode=MODE, frames=tuple(frames), status=status), self.final_links()
