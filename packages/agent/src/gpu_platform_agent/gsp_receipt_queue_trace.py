"""Same five owned hooks, one immutable receipt-slot ARRAY; no MQI dereference."""

import struct

from gpu_platform_agent import gsp_receipt_queue as receipts
from gpu_platform_agent import gsp_reply_recognition as reply
from gpu_platform_agent.gsp_queue_trace import _QueueTrace
from gpu_platform_agent.runtime_rm_cleanup_probe import check


class _ReceiptQueueTrace(_QueueTrace):
    def __init__(self, current, scope):
        self.receipt_queue_fd = self.receipt_queue_pin = None
        super().__init__(current, scope)

    def _fresh(self):
        super()._fresh()
        if self.receipt_queue_pin is not None:
            check(
                self._identity(self.receipt_queue_fd, (2, 4, 8, 128, 0)) == self.receipt_queue_pin
            )

    def extra_maps(self):
        super().extra_maps()
        check(self.receipt_queue_fd is self.receipt_queue_pin is None)
        shape = (2, 4, 8, 128, 0)
        self.receipt_queue_fd = self._keep(self._bpf(0, struct.pack("=5I", *shape)))
        self.receipt_queue_pin = self._identity(self.receipt_queue_fd, shape)

    def instructions(self, kind):
        if kind != "recognition-entry":
            return super().instructions(kind)
        assert self.queue_fds is not None
        return reply.instructions(
            self.map_fd,
            self.records_fd,
            self.active_fd,
            self.recognition_state_fd,
            self.recognition_records_fd,
            self.scope,
            self.recognition_targets,
            queue_maps=(self.queue_fds[1], self.receipt_queue_fd),
        )

    def sample(self):
        base, links = super().sample()
        count = struct.unpack_from("<Q", base["frames"][3])[0]
        raw = bytearray(receipts.FRAME_BYTES)
        for i in range(min(count, reply.LIMIT)):
            raw[i * 8 : (i + 1) * 8] = self._recognition_map(self.receipt_queue_fd, i, 8)
        return dict(
            mode=receipts.MODE, frames=(*base["frames"], bytes(raw)), status=base["status"]
        ), links
