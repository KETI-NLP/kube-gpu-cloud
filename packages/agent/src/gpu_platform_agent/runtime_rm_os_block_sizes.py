"""Pointer-free requested-size histogram of owned RM OS blocks, NOT GPU return.

Only opt-in diagnostic maps differ: thread24/object16 instead of16/8 bytes.
Original default RM624/UVM/all-RM bytecode and official S1/ALL/accounting stay
unchanged. Public os_alloc_mem NvU64 request size is not physical allocation
size, a resource type, or shared/DMA completeness. Map keys are briefly read
inside this supervised observer for bounded enumeration; NEVER returned/logged.
"""

import ctypes as c
import errno
import struct
from collections import Counter
from typing import Protocol

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace
from gpu_platform_agent.runtime_target_driver_trace import LIMIT, instructions


class _KeyCursor(Protocol):
    """The read-only map cursor is shared by unrelated owned trace types."""

    objects_fd: int
    libc: c.CDLL
    bpf_number: int

    def _fresh(self) -> None: ...


class RMOSBlockSizeTrace(RMOSBlockTrace):
    THREAD_VALUE_BYTES = 24
    OBJECT_VALUE_BYTES = 16

    def _scope(self):
        return (*super()._scope(), self.OBJECT_VALUE_BYTES)

    def extra_maps(self):
        self.objects_fd = self._keep(
            self._bpf(0, struct.pack("=IIIII", 1, 8, self.OBJECT_VALUE_BYTES, LIMIT, 0))
        )

    def instructions(self, kind):
        return instructions(
            self.map_fd,
            self.threads_fd,
            self.objects_fd,
            self.group_id,
            self.level,
            kind,
            rm=True,
            all_rm_blocks=True,
            rm_block_sizes=True,
        )

    def _next_key(self: _KeyCursor, previous: int | None) -> int | None:
        self._fresh()
        key, following = c.c_uint64(previous or 0), c.c_uint64(0)
        raw = struct.pack(
            "=IIQQQ",
            self.objects_fd,
            0,
            0 if previous is None else c.addressof(key),
            c.addressof(following),
            0,
        )
        data = c.create_string_buffer(raw, len(raw))
        c.set_errno(0)
        result = self.libc.syscall(
            c.c_long(self.bpf_number), c.c_int(4), c.byref(data), c.c_uint(len(raw))
        )  # BPF_MAP_GET_NEXT_KEY, read-only, THIS owned map only.
        error = c.get_errno()
        self._fresh()
        if result < 0:
            check(error == errno.ENOENT)
            return None
        check(result == 0 and following.value != 0)
        return following.value  # Private implementation detail; never part of a report.

    def _decode(self, raw):
        phase, size = struct.unpack("=QQ", raw)
        return phase, size, ()

    def _extra_fields(self, extra):
        return {}

    def sample(self):
        before = super().sample()
        check(before["errors"] == 0 and before["created_entries"] == before["created_returns"])
        seen: set[int]
        sizes: Counter[tuple[int, int, tuple[int, ...]]]
        seen, sizes, freeing = set(), Counter(), 0
        previous = None
        while True:
            key = self._next_key(previous)
            if key is None:
                break
            check(key not in seen and len(seen) < LIMIT)
            seen.add(key)
            pointer, value = c.c_uint64(key), c.create_string_buffer(self.OBJECT_VALUE_BYTES)
            self._fresh()
            self._bpf(
                1,
                struct.pack(
                    "=IIQQQ", self.objects_fd, 0, c.addressof(pointer), c.addressof(value), 0
                ),
            )
            self._fresh()
            phase, size, extra = self._decode(value.raw)
            check(phase in (1, 2))
            sizes[(size, phase, extra)] += 1
            freeing += phase == 2
            previous = key
        after = super().sample()
        check(after == before)  # In-flight/mutation/ABA races deny; never retry/adopt.
        check(len(seen) == before["pending_blocks"])
        check(freeing == before["destroy_entries"] - before["destroy_returns"])
        self._fresh()
        return {
            **before,
            "profile": "runtime-target-rm-os-block-sizes/v1",
            "pending_requests": [
                dict(
                    requested_bytes=size,
                    phase="allocated" if phase == 1 else "free-entered",
                    blocks=count,
                    **self._extra_fields(extra),
                )
                for (size, phase, extra), count in sorted(sizes.items())
            ],
            "requested_size_is_physical_size_or_resource_identity": False,
        }
