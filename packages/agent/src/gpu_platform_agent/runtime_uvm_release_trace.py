"""Original VA create -> exact destroy/deferred return, NOT GPU authority.

Only fixed ARM64 C arguments/output** are read. No private object layout,
PM/suspend mutation or unrelated object adoption. Unsupported/inlined FD release
helpers are NOT required, and FD close/timeout cannot stand in for destruction.
Selected addresses remain inside the original bounded BPF maps.
"""

import ctypes as c
import struct

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_target_driver_trace import LIMIT
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _Program, _UVMTrace

KINDS = (
    "destroy-return",
    "destroy-entry",
    "deferred-return",
    "deferred-entry",
    "create-return",
    "create-entry",
)
FUNCTIONS = dict(
    create=b"uvm_va_space_create\0",
    deferred=b"uvm_release_deferred\0",
    destroy=b"uvm_va_space_destroy\0",
)
EXTRA = "deferred_entries deferred_returns retired_objects"


def instructions(state_fd, threads_fd, objects_fd, group_id, level, kind):
    check(all(type(v) is int and 0 <= v < 2**31 for v in (state_fd, threads_fd, objects_fd)))
    check(type(group_id) is int and 0 < group_id < 2**63)
    check(type(level) is int and 1 <= level <= 32 and kind in KINDS)
    operation, phase = kind.split("-")
    create, entry = operation == "create", phase == "entry"
    index = ("create", "deferred", "destroy").index(operation)
    field = {"create": 0, "deferred": 0, "destroy": 16}[operation]
    p = _Program()
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    e(0x7A, dst=10, off=-8, imm=index)
    p.map(threads_fd)
    p.address(2, -16)
    e(0x85, imm=1)
    e(0xBF, dst=9, src=0)

    def object_lookup():
        p.map(objects_fd)
        p.address(2, -40)
        e(0x85, imm=1)

    def flag(offset):
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=8, src=1, off=offset, imm=1)  # Atomic FETCH_ADD, previous counter.
        b(0x55, "error", dst=1, imm=0)

    if entry:
        b(0x15, "new-frame", dst=9, imm=0)
        e(0x79, dst=1, src=9, off=8)
        b(0x35, "error", dst=1, imm=8)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=9, src=1, off=8)
        if create:
            b(0x05, "error")
        else:
            e(0x79, dst=1, src=6, off=0)
            e(0x7B, dst=10, src=1, off=-40)
            object_lookup()
            b(0x55, "error", dst=0, imm=0)
            b(0x05, "exit")
        p.label("new-frame")
        if create:
            e(0xB7, dst=1, imm=level)
            e(0x85, imm=123)
            e(0x18, dst=1, imm=(group_id & 0xFFFFFFFF) - (2**32 if group_id & 2**31 else 0))
            e(0, imm=group_id >> 32)
            b(0x5D, "exit", dst=0, src=1)
            e(0x79, dst=1, src=6, off=8)
            b(0x15, "error", dst=1, imm=0)
            e(0x7B, dst=10, src=1, off=-40)
        else:
            e(0x79, dst=1, src=6, off=0)
            e(0x7B, dst=10, src=1, off=-40)
            object_lookup()
            b(0x15, "exit", dst=0, imm=0)
            e(0xBF, dst=8, src=0)
            if operation == "deferred":
                e(0x79, dst=1, src=8, off=16)
                b(0x55, "error", dst=1, imm=0)
            flag(field)
        e(0x79, dst=1, src=10, off=-40)
        e(0x7B, dst=10, src=1, off=-32)
        e(0x7A, dst=10, off=-24, imm=1)
        p.map(threads_fd)
        p.address(2, -16)
        p.address(3, -32)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        p.increment({"create": 16, "deferred": 64, "destroy": 32}[operation])
    else:
        b(0x15, "exit", dst=9, imm=0)
        e(0x79, dst=1, src=9, off=8)
        b(0x15, "error", dst=1, imm=0)
        b(0x15, "selected-return", dst=1, imm=1)
        e(0x07, dst=1, imm=-1)
        e(0x7B, dst=9, src=1, off=8)
        b(0x05, "exit")
        p.label("selected-return")
        e(0x79, dst=8, src=9, off=0)
        e(0x7B, dst=10, src=8, off=-40)
        if create:
            e(0x61, dst=1, src=6, off=0)
            b(0x55, "error", dst=1, imm=0)
            e(0xBF, dst=3, src=8)
            e(0x7A, dst=10, off=-48, imm=0)
            p.address(1, -48)
            e(0xB7, dst=2, imm=8)
            e(0x85, imm=113)
            b(0x55, "error", dst=0, imm=0)
            e(0x79, dst=8, src=10, off=-48)
            b(0x15, "error", dst=8, imm=0)
            e(0x79, dst=1, src=7, off=24)
            b(0x35, "error", dst=1, imm=LIMIT)
            e(0x7B, dst=10, src=8, off=-40)
            for offset in range(-104, -64, 8):
                e(0x7A, dst=10, off=offset, imm=0)
            p.map(objects_fd)
            p.address(2, -40)
            p.address(3, -104)
            e(0xB7, dst=4, imm=1)
            e(0x85, imm=2)
            b(0x55, "error", dst=0, imm=0)
            p.increment(8)
            p.increment(24)
        else:
            object_lookup()
            b(0x15, "error", dst=0, imm=0)
            e(0xBF, dst=8, src=0)
            e(0x79, dst=1, src=8, off=field)
            b(0x55, "error", dst=1, imm=1)
            if operation == "deferred":
                e(0x79, dst=1, src=8, off=24)
                b(0x55, "error", dst=1, imm=1)
            p.increment(72 if operation == "deferred" else 40)
            flag(field + 8)
            if operation == "destroy":
                e(0x85, imm=14)
                e(0x7B, dst=7, src=0, off=56)
            for offset in (16, 24):
                e(0x79, dst=1, src=8, off=offset)
                b(0x55, "keep-object", dst=1, imm=1)
            e(0x79, dst=1, src=8, off=0)
            e(0x79, dst=2, src=8, off=8)
            b(0x5D, "keep-object", dst=1, src=2)
            b(0x35, "error", dst=1, imm=2)
            # One retirement even if independently executing return probes see
            # completion together. Never export the captured pointer.
            e(0xB7, dst=1, imm=1)
            e(0xDB, dst=8, src=1, off=32, imm=1)
            b(0x55, "keep-object", dst=1, imm=0)
            p.map(objects_fd)
            p.address(2, -40)
            e(0x85, imm=3)
            b(0x55, "error", dst=0, imm=0)
            p.increment(80)
            p.label("keep-object")
        p.map(threads_fd)
        p.address(2, -16)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
    b(0x05, "exit")
    return p.finish()


class TargetUVMReleaseTrace(_UVMTrace):
    STATE_BYTES, THREAD_KEY_BYTES, THREAD_VALUE_BYTES = 88, 16, 16

    def __init__(self, current, group_id, level, *, thread_bound=False):
        self.group_id, self.level = group_id, level
        instructions(0, 1, 2, group_id, level, "create-entry")
        self.scope_pin = self._scope()
        super().__init__(current, thread_bound=thread_bound)

    def kinds(self):
        return KINDS

    def function(self, kind):
        return FUNCTIONS[kind.split("-")[0]]

    def _fresh(self):
        check(self.scope_pin == self._scope())
        super()._fresh()

    def _scope(self):
        return (
            self.group_id,
            self.level,
            tuple(FUNCTIONS.items()),
            KINDS,
            self.STATE_BYTES,
            self.THREAD_KEY_BYTES,
            self.THREAD_VALUE_BYTES,
        )

    def extra_maps(self):
        self.objects_fd = self._keep(self._bpf(0, struct.pack("=IIIII", 1, 8, 40, LIMIT, 0)))

    def instructions(self, kind):
        return instructions(
            self.map_fd, self.threads_fd, self.objects_fd, self.group_id, self.level, kind
        )

    def initial_state(self):
        return super().initial_state() | {k: 0 for k in EXTRA.split()}

    def state(self):
        self._fresh()
        key, value = c.c_uint32(0), c.create_string_buffer(self.STATE_BYTES)
        self._bpf(1, struct.pack("=IIQQQ", self.map_fd, 0, c.addressof(key), c.addressof(value), 0))
        raw = struct.unpack("=11Q", value.raw)
        self._fresh()
        return dict(
            created_entries=raw[2],
            created_returns=raw[3],
            destroy_entries=raw[4],
            destroy_returns=raw[5],
            errors=raw[6],
            selected_object_captured=raw[1] != 0,
            destroy_on_other_thread=raw[7] != 0 and raw[7] != (self.owner[0] << 32 | self.owner[1]),
            **dict(zip(EXTRA.split(), raw[8:11], strict=True)),
        )
