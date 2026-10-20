"""Close-Free extension in EXISTING copy/receipt hooks, no second return probe.

Explicit unpromoted capture, not a product S1 profile/authority. Native admission
is held through original and added observers and released only by the shared tail.
"""

import struct

from gpu_platform_agent import rm_close_free_program as program
from gpu_platform_agent.rm_close_span_capture import (
    _CloseSpanTrace,
    _OuterCloseCapture,
    _OuterCloseTrace,
)
from gpu_platform_agent.rm_control_queue_capture import (
    _CompactControlQueueCapture,
    _CompactControlQueueTrace,
)
from gpu_platform_agent.runtime_rm_cleanup_probe import check

FRAME_SIZES = (128, program.LIMIT * program.ROW_BYTES, program.RECEIPTS * program.RECEIPT_BYTES)
SHAPES = (
    (2, 4, 64, 1, 0),
    (2, 4, program.ROW_BYTES, program.LIMIT, 0),
    (1, 8, 32, 64, 0),
    (2, 4, program.RECEIPT_BYTES, program.RECEIPTS, 0),
    (2, 4, 8, 1, 0),
    (1, 8, 8, 128, 0),
)


class _CloseFreeQueueTrace(_CompactControlQueueTrace):
    def __init__(self, capture):
        check(type(self) is _CloseFreeQueueTrace and type(capture) is _CloseFreeCapture)
        self.capture = capture
        self.closes = (capture.outer_trace, capture.close_trace)
        self.free_fds = self.free_pins = None
        self.free_read_attempted = False
        super().__init__(
            capture.native, capture.targets, capture.receipt_targets, capture.window_targets
        )

    def extra_maps(self):
        super().extra_maps()
        check(self.free_fds is self.free_pins is None)
        self.free_fds = tuple(self._keep(self._bpf(0, struct.pack("=5I", *s))) for s in SHAPES)
        self.free_pins = tuple(
            self._identity(fd, s) for fd, s in zip(self.free_fds, SHAPES, strict=True)
        )

    def _fresh(self):
        super()._fresh()
        c = self.capture
        check(type(c) is _CloseFreeCapture and not c.closed)
        check(self.closes == (c.outer_trace, c.close_trace))
        check(type(c.outer_trace) is _OuterCloseTrace and c.outer_trace is c.outer_pin)
        check(type(c.close_trace) is _CloseSpanTrace and c.close_trace is c.close_pin)
        for t in self.closes:
            t._fresh()
            check(t.native is self.native and t.owner == self.owner and t.cpus == self.cpus)
        if self.free_pins is not None:
            check(type(self.free_fds) is tuple and len(self.free_fds) == 6)
            assert self.free_fds is not None
            check(
                tuple(self._identity(fd, s) for fd, s in zip(self.free_fds, SHAPES, strict=True))
                == self.free_pins
            )

    def instructions(self, kind):
        original = super().instructions(kind)
        if kind not in {"entry", "return", "recognition-entry"}:
            return original
        n = self.native
        check(self.free_fds is not None and n.task_binding is not None)
        assert self.free_fds is not None and n.task_binding is not None
        state, rows, pending, receipts, counter, identities = self.free_fds
        extra = program.instructions(
            n.scope,
            (n.map_fd, n.records_fd, n.active_fd),
            n.task_binding[2],
            tuple(t.threads_fd for t in self.closes),
            (counter, identities),
            state,
            rows,
            pending,
            receipts,
            self.targets,
            self.receipt_targets,
            "receipt" if kind == "recognition-entry" else kind,
            inherited=True,
        )
        return program.compose(original, extra)

    def sample_free(self):
        check(not self.free_read_attempted)
        self.free_read_attempted = True
        self._fresh()
        native_before = self.native._map()
        check(
            struct.unpack_from("<Q", native_before, 8)[0] == 2
            and struct.unpack_from("<Q", native_before, 32)[0] == 0
        )
        check(self.free_fds is not None)
        assert self.free_fds is not None
        state, rows, _, receipts, _, _ = self.free_fds
        before = self.read(state, 0, 64)
        raw = b"".join(self.read(rows, i, program.ROW_BYTES) for i in range(program.LIMIT))
        polls = b"".join(
            self.read(receipts, i, program.RECEIPT_BYTES) for i in range(program.RECEIPTS)
        )
        after = self.read(state, 0, 64)
        self._fresh()
        check(self.native._map() == native_before)
        return before + after, raw, polls


class _CloseFreeCapture(_OuterCloseCapture):
    """Same original 50 hooks, additional private maps only, no profile fallback."""

    def _new_copy_trace(self):
        # Original close maps must exist before the existing copy programs load.
        # A second kretprobe changes earlier entry observers' LR on this kernel.
        for attr, cls in (("close", _CloseSpanTrace), ("outer", _OuterCloseTrace)):
            check(getattr(self, attr + "_trace") is None)
            t = cls(self.native)
            self.stack.callback(t.close)
            t.__enter__()
            setattr(self, attr + "_trace", t)
            setattr(self, attr + "_pin", t)
        return _CloseFreeQueueTrace(self)

    def __enter__(self):
        # Bypass later duplicate close allocation: these exact maps/hooks were
        # already created once by _new_copy_trace above.
        return _CompactControlQueueCapture.__enter__(self)
