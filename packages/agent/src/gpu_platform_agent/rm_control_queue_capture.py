"""Same original native capture, MQI copy/receipt and global transition guard."""

import struct
from pathlib import Path

from gpu_platform_evidence.runtime_gsp_diagnostic import CONTROL_QUEUE_COMPACT_MODE as COMPACT_MODE
from gpu_platform_evidence.runtime_gsp_diagnostic import CONTROL_QUEUE_MODE as MODE

from gpu_platform_agent import gsp_queue_window as window
from gpu_platform_agent import rm_control_copy_program as copy
from gpu_platform_agent import rm_control_queue_program as program
from gpu_platform_agent.gsp_queue_window_trace import _targets as window_targets
from gpu_platform_agent.gsp_reply_recognition_trace import _targets as receipt_targets
from gpu_platform_agent.rm_control_copy_capture import _ControlCopyCapture, _ControlCopyTrace
from gpu_platform_agent.runtime_rm_cleanup_probe import check


class _ControlQueueTrace(_ControlCopyTrace):
    COMPACT = False
    UNBOUND_BYTES, UNBOUND_LIMIT = program.UNBOUND_BYTES, program.UNBOUND_LIMIT
    SHAPES = (
        (2, 4, 8, 1, 0),
        (1, 8, 8, 128, 0),
        (2, 4, 4, copy.LIMIT, 0),
        (2, 4, 32, 1, 0),
        (2, 4, 32, 1, 0),
        (2, 4, program.RECEIPT_BYTES, program.RECEIPT_LIMIT, 0),
    )

    def __init__(self, native, targets, receipt, lifetime):
        self.receipt_targets, self.window_targets = receipt, lifetime
        self.extra_fds = self.extra_pins = None
        self.targets_pin = receipt, lifetime
        self.layout_pin = self.COMPACT, self.UNBOUND_BYTES, self.UNBOUND_LIMIT
        super().__init__(native, targets)

    def kinds(self):
        return (*super().kinds(), "recognition-entry", "queue-memset", "queue-free")

    def function(self, kind):
        names = {
            "recognition-entry": b"os_get_system_time\0",
            "queue-memset": b"os_mem_set\0",
            "queue-free": b"os_free_mem\0",
        }
        return names[kind] if kind in names else super().function(kind)

    def extra_maps(self):
        super().extra_maps()
        check(self.extra_fds is self.extra_pins is None)
        fds = tuple(self._keep(self._bpf(0, struct.pack("=5I", *shape))) for shape in self.SHAPES)
        self.extra_fds = fds
        self.extra_pins = tuple(
            self._identity(fd, shape) for fd, shape in zip(fds, self.SHAPES, strict=True)
        )

    def _fresh(self):
        super()._fresh()
        check(self.layout_pin == (self.COMPACT, self.UNBOUND_BYTES, self.UNBOUND_LIMIT))
        check(self.targets_pin == (self.receipt_targets, self.window_targets))
        if self.extra_pins is not None:
            check(type(self.extra_fds) is tuple and len(self.extra_fds) == 6)
            assert self.extra_fds is not None
            check(
                tuple(
                    self._identity(fd, shape)
                    for fd, shape in zip(self.extra_fds, self.SHAPES, strict=True)
                )
                == self.extra_pins
            )

    def instructions(self, kind):
        n = self.native
        check(self.extra_fds is not None and n.task_binding is not None)
        assert self.extra_fds is not None
        counter, identities, qids, guard, state, records = self.extra_fds
        native = (n.map_fd, n.records_fd, n.active_fd)
        if kind in {"entry", "return"}:
            return copy.instructions(
                n.scope,
                native,
                n.task_binding,
                self.map_fd,
                self.rows_fd,
                self.threads_fd,
                self.unbound_fd,
                self.targets,
                kind,
                queues=(counter, identities, qids),
                compact=self.COMPACT,
            )
        if kind == "recognition-entry":
            return program.receipt(
                n.scope,
                native,
                n.task_binding,
                self.map_fd,
                self.unbound_fd,
                identities,
                state,
                records,
                self.receipt_targets,
                compact=self.COMPACT,
            )
        return window.instructions(n.map_fd, guard, n.scope, self.window_targets, kind)


class _CompactControlQueueTrace(_ControlQueueTrace):
    COMPACT = True
    UNBOUND_BYTES, UNBOUND_LIMIT = program.COMPACT_UNBOUND_BYTES, program.COMPACT_UNBOUND_LIMIT


class _ControlQueueCapture(_ControlCopyCapture):
    MODE = MODE

    def __init__(self, current, scope):
        self.queue_read_attempted = False
        super().__init__(current, scope)

    def arm(self):
        check(not self.queue_read_attempted)
        super().arm()

    def _prepare(self):
        super()._prepare()
        self.receipt_targets = receipt_targets(self._current)
        self.window_targets = window_targets(self._current)
        found = []
        with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
            for i, line in enumerate(stream):
                check(i < 2_000_000 and len(line) < 4096)
                fields = line.split()
                if fields and fields[0] == "os_get_system_time":
                    found.append(fields[1:])
        check(found == [["[nvidia]"]] and self._current() is None)

    def _new_copy_trace(self):
        return self._copy_type()(
            self.native, self.targets, self.receipt_targets, self.window_targets
        )

    def final_links(self):
        rows = super().final_links()
        if self.copy_trace is not None:
            for row in rows[43:]:
                row["kind"] = row["kind"].replace("control-copy:", "control-queue:")
        return rows

    def sample(self):
        check(not self.queue_read_attempted and not self.closed)
        self.queue_read_attempted = True
        trace = self.copy_trace
        check(type(trace) is self._copy_type() and trace is self.copy_pin)
        assert isinstance(trace, _ControlQueueTrace) and trace.extra_fds is not None
        trace._fresh()
        counter, _, qids, guard, state, receipts = trace.extra_fds
        a = trace.read(counter, 0, 8)
        w = trace.read(guard, 0, 32)
        r = trace.read(state, 0, 32)
        original, _ = super().sample()
        qraw = b"".join(trace.read(qids, i, 4) for i in range(copy.LIMIT))
        rraw = b"".join(
            trace.read(receipts, i, program.RECEIPT_BYTES) for i in range(program.RECEIPT_LIMIT)
        )
        z = trace.read(counter, 0, 8)
        wz = trace.read(guard, 0, 32)
        rz = trace.read(state, 0, 32)
        status = dict(original["status"])
        status["stable"] = status["stable"] and (a, w, r) == (z, wz, rz)
        return dict(
            mode=self.MODE,
            frames=(*original["frames"], a + z, qraw, w + wz, r + rz, rraw),
            status=status,
        ), self.final_links()


class _CompactControlQueueCapture(_ControlQueueCapture):
    MODE = COMPACT_MODE
