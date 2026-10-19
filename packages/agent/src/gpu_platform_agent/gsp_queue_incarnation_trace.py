"""Seven owned hooks, bounded append-only storage events and invocation tags."""

import struct

from gpu_platform_agent import gsp_queue_incarnation as contract
from gpu_platform_agent import gsp_queue_incarnation_program as program
from gpu_platform_agent import gsp_reply_recognition as reply
from gpu_platform_agent import rm_gsp_call_copies as copies
from gpu_platform_agent.gsp_queue_window_trace import _targets
from gpu_platform_agent.gsp_receipt_queue_trace import _ReceiptQueueTrace
from gpu_platform_agent.runtime_rm_cleanup_probe import check


class _IncarnationTrace(_ReceiptQueueTrace):
    def __init__(self, current, scope):
        self.life_fds = self.life_pins = None
        self.life_targets = self.life_targets_pin = _targets(current)
        super().__init__(current, scope)

    def _owned(self):
        super()._owned()
        check(self.life_targets is self.life_targets_pin)

    def _fresh(self):
        super()._fresh()
        if self.life_pins is not None:
            assert self.life_fds is not None
            check(
                tuple(
                    self._identity(fd, shape)
                    for fd, shape in zip(self.life_fds, program.SHAPES, strict=True)
                )
                == self.life_pins
            )

    def extra_maps(self):
        super().extra_maps()
        check(self.life_fds is self.life_pins is None)
        fds, pins = [], []
        for shape in program.SHAPES:
            fd = self._keep(self._bpf(0, struct.pack("=5I", *shape)))
            fds.append(fd)
            pins.append(self._identity(fd, shape))
        self.life_fds, self.life_pins = tuple(fds), tuple(pins)

    def kinds(self):
        return ("queue-memset", "queue-free", *super().kinds())

    def function(self, kind):
        if kind in {"queue-memset", "queue-free"}:
            return b"os_mem_set\0" if kind == "queue-memset" else b"os_free_mem\0"
        return super().function(kind)

    def probe_offset(self, kind):
        return 0 if kind in {"queue-memset", "queue-free"} else super().probe_offset(kind)

    def instructions(self, kind):
        assert self.life_fds is not None and self.queue_fds is not None
        h, records, state, copy_tags, receipt_tags = self.life_fds
        if kind in {"queue-memset", "queue-free"}:
            return program.instructions(
                self.map_fd,
                self.queue_fds[:2],
                (h, records, state),
                self.scope,
                self.life_targets,
                kind,
            )
        if kind.startswith("copy-"):
            return copies.instructions(
                self.map_fd,
                self.records_fd,
                self.active_fd,
                self.copies_fd,
                self.pending_fd,
                self.scope,
                self.targets,
                kind,
                queue_maps=self.queue_fds,
                incarnation_maps=(state, copy_tags),
            )
        if kind == "recognition-entry":
            return reply.instructions(
                self.map_fd,
                self.records_fd,
                self.active_fd,
                self.recognition_state_fd,
                self.recognition_records_fd,
                self.scope,
                self.recognition_targets,
                queue_maps=(self.queue_fds[1], self.receipt_queue_fd),
                incarnation_maps=(state, receipt_tags),
            )
        return super().instructions(kind)

    def sample(self):
        # Consume original one-shot sample BEFORE ANY additional map lookup.
        base, links = super().sample()
        assert self.life_fds is not None
        header, records, _, copy_tags, receipt_tags = self.life_fds
        before = self._recognition_map(header, 0, 32)
        count = struct.unpack_from("<Q", before)[0]

        def array(fd, size, count, limit):
            raw = bytearray(size * limit)
            for i in range(min(count, limit)):
                raw[i * size : (i + 1) * size] = self._recognition_map(fd, i, size)
            return bytes(raw)

        events = array(records, 64, count, program.LIMIT)
        after = self._recognition_map(header, 0, 32)
        ncopies = struct.unpack_from("<Q", base["frames"][0], 56)[0]
        nreceipts = struct.unpack_from("<Q", base["frames"][3])[0]
        return dict(
            mode=contract.MODE,
            status=base["status"],
            frames=(
                *base["frames"],
                before + events + after,
                array(copy_tags, 32, ncopies, 128),
                array(receipt_tags, 16, nreceipts, 128),
            ),
        ), links
