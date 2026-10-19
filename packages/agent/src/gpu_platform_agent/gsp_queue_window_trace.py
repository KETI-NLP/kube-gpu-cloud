"""Same owned seven-hook capture; two global LR-only invalidators, no grant."""

import struct
from pathlib import Path

from gpu_platform_agent import gsp_queue_window as window
from gpu_platform_agent.gsp_receipt_queue_trace import _ReceiptQueueTrace
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile


def _targets(current):
    check(current() is None)
    _compiled_profile(current)
    names = ("GspMsgQueuesInit", "GspMsgQueuesCleanup", "GspStatusQueueInit")
    found: dict[str, list[int]] = {name: [] for name in names}
    with Path("/proc/kallsyms").open() as stream:
        for i, line in enumerate(stream):
            check(i < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if len(fields) >= 3 and fields[2] in found:
                check(len(fields) == 4 and fields[1] in {"t", "T"} and fields[3] == "[nvidia]")
                check(len(fields[0]) == 16 and all(c in "0123456789abcdef" for c in fields[0]))
                value = int(fields[0], 16)
                check(2**32 <= value < 2**64 - 2048 and value % 4 == 0)
                found[fields[2]].append(value)
    check(all(len(v) == 1 for v in found.values()))
    addresses = tuple(found[name][0] for name in names)
    check(len(set(addresses)) == 3)
    supported = {"os_mem_set": 0, "os_free_mem": 0}
    with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
        for i, line in enumerate(stream):
            check(i < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if len(fields) == 2 and fields[0] in supported and fields[1] == "[nvidia]":
                supported[fields[0]] += 1
    check(all(v == 1 for v in supported.values()))
    check(current() is None)
    return addresses


class _QueueWindowTrace(_ReceiptQueueTrace):
    def __init__(self, current, scope):
        self.window_fd = self.window_pin = None
        self.window_targets = self.window_targets_pin = _targets(current)
        super().__init__(current, scope)

    def _owned(self):
        super()._owned()
        check(self.window_targets is self.window_targets_pin)

    def _fresh(self):
        super()._fresh()
        if self.window_pin is not None:
            check(self._identity(self.window_fd, (2, 4, 32, 1, 0)) == self.window_pin)

    def extra_maps(self):
        super().extra_maps()
        check(self.window_fd is self.window_pin is None)
        shape = (2, 4, 32, 1, 0)
        self.window_fd = self._keep(self._bpf(0, struct.pack("=5I", *shape)))
        self.window_pin = self._identity(self.window_fd, shape)

    def kinds(self):
        return ("queue-memset", "queue-free", *super().kinds())

    def function(self, kind):
        if kind in {"queue-memset", "queue-free"}:
            return b"os_mem_set\0" if kind == "queue-memset" else b"os_free_mem\0"
        return super().function(kind)

    def probe_offset(self, kind):
        return 0 if kind in {"queue-memset", "queue-free"} else super().probe_offset(kind)

    def instructions(self, kind):
        if kind not in {"queue-memset", "queue-free"}:
            return super().instructions(kind)
        return window.instructions(
            self.map_fd, self.window_fd, self.scope, self.window_targets, kind
        )

    def sample(self):
        # The original seal stops callbacks and its sample consumes the read
        # attempt BEFORE any payload lookup. Preserve that failure/retry rule.
        base, links = super().sample()
        before = self._recognition_map(self.window_fd, 0, window.STATE_BYTES)
        after = self._recognition_map(self.window_fd, 0, window.STATE_BYTES)
        return dict(
            mode=window.MODE, frames=(*base["frames"], before + after), status=base["status"]
        ), links
