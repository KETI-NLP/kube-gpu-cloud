"""Owned native inventory metadata lane, same two pinned window hooks.

One additional ARRAY, original one-shot arm/seal/read and reverse cleanup.
Scalar copied fields only; no user pointer dereference or FD lookup/adoption.
"""

import ctypes as c
import struct

from gpu_platform_agent import rm_allocation_descriptor_program as program
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent.runtime_rm_cleanup_probe import check


class _AllocationTrace(windows._WindowTrace):
    sample_attempted: bool

    def __init__(self, current, scope):
        self.allocation_fd = self.allocation_pin = None
        super().__init__(current, scope)

    def _fresh(self):
        super()._fresh()
        if self.allocation_pin is not None:
            check(
                self._identity(
                    self.allocation_fd, (2, 4, program.RECORD_BYTES, self._capacity(), 0)
                )
                == self.allocation_pin
            )

    def extra_maps(self):
        check(self.allocation_fd is self.allocation_pin is None)
        self.allocation_fd = self._keep(
            self._bpf(0, struct.pack("=5I", 2, 4, program.RECORD_BYTES, self._capacity(), 0))
        )
        self.allocation_pin = self._identity(
            self.allocation_fd, (2, 4, program.RECORD_BYTES, self._capacity(), 0)
        )
        super().extra_maps()

    def instructions(self, kind):
        check(self.allocation_pin is not None and self.allocation_fd == self.allocation_pin[0])
        return windows.instructions(
            self.map_fd,
            self.records_fd,
            self.active_fd,
            self.scope,
            kind,
            allocation_fd=self.allocation_fd,
        )

    def sample(self):
        self._owned()
        check(self.arm_attempted and self.seal_attempted and not self.sample_attempted)
        self.sample_attempted = True
        self._fresh()
        before = self._map()
        count = struct.unpack_from("<Q", before, 16)[0]
        buffers = []
        for fd, size in (
            (self.records_fd, windows.RECORD_BYTES),
            (self.allocation_fd, program.RECORD_BYTES),
        ):
            data = bytearray(self._capacity() * size)
            for index in range(min(count, self._capacity())):
                key, value = c.c_uint32(index), c.create_string_buffer(size)
                self._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(value), 0))
                data[index * size : (index + 1) * size] = value.raw
            buffers.append(bytes(data))
        after = self._map()
        value = windows.project(self.scope, before, buffers[0], after, capacity=self._capacity())
        return dict(
            mode=program.MODE, frames=(*value["frames"], buffers[1]), status=value["status"]
        ), self._coverage_rows()
