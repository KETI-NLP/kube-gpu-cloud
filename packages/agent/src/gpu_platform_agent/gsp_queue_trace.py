"""Same five hooks/owned loader plus bounded private MQI IDs; no extra reads."""

import struct

from gpu_platform_agent import gsp_queue_custody as queues
from gpu_platform_agent import rm_gsp_call_copies as copies
from gpu_platform_agent.gsp_reply_recognition_trace import _RecognitionTrace
from gpu_platform_agent.runtime_rm_cleanup_probe import check


class _QueueTrace(_RecognitionTrace):
    def __init__(self, current, scope):
        self.queue_fds = self.queue_pins = None
        super().__init__(current, scope)

    def _fresh(self):
        super()._fresh()
        if self.queue_pins is not None:
            check(type(self.queue_fds) is tuple and len(self.queue_fds) == 3)
            assert self.queue_fds is not None
            check(
                tuple(
                    self._identity(fd, shape)
                    for fd, shape in zip(self.queue_fds, self._queue_shapes(), strict=True)
                )
                == self.queue_pins
            )

    @staticmethod
    def _queue_shapes():
        return ((2, 4, 8, 1, 0), (1, 8, 8, 128, 0), (2, 4, 8, 128, 0))

    def extra_maps(self):
        super().extra_maps()
        check(self.queue_fds is self.queue_pins is None)
        fds, pins = [], []
        for shape in self._queue_shapes():
            fd = self._keep(self._bpf(0, struct.pack("=5I", *shape)))
            fds.append(fd)
            pins.append(self._identity(fd, shape))
        self.queue_fds, self.queue_pins = tuple(fds), tuple(pins)

    def instructions(self, kind):
        if not kind.startswith("copy-"):
            return super().instructions(kind)
        check(type(self.queue_fds) is tuple)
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
        )

    def sample(self):
        base, links = super().sample()
        assert self.queue_fds is not None
        counter, _, records = self.queue_fds
        before = self._recognition_map(counter, 0, 8)
        count = struct.unpack_from("<Q", base["frames"][0], 56)[0]
        raw = bytearray(queues.LIMIT * 8)
        for index in range(min(count, queues.LIMIT)):
            raw[index * 8 : (index + 1) * 8] = self._recognition_map(records, index, 8)
        after = self._recognition_map(counter, 0, 8)
        return dict(
            mode=queues.MODE, frames=(*base["frames"], before + after + raw), status=base["status"]
        ), links
