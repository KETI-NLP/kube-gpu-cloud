"""Original getter custody -> cross-worker os_free_mem storage boundary.

UNATTACHED candidate, not full RM tree/reference/GSP/physical retirement. The
existing qualified getter publishes once; no protected function is hooked.
Immutable birth rows and a generation+phase CAS prevent stale completion. No accountant,
source/profile registration, handle/PID join, kernel-memory read or loader here.
"""

import struct

from gpu_platform_agent.rm_dispatch_windows import Scope
from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

LIMIT, ROW_BYTES = 64, 32
KINDS = ("free-return", "free-entry")
SYMBOL = b"os_free_mem\0"
# birth/entry/return/clock; pointer->packed birth ordinal/phase; public rows;
# per-worker depth and per-depth frame, including unselected nested frees.
# Private immutable history holds pointer/native ordinal/argument generation/
# original worker/predecessor token/birth token. No key eviction or BPF_ANY.
SHAPES = (
    (2, 4, 32, 1, 0),
    (1, 8, 8, LIMIT, 0),
    (2, 4, ROW_BYTES, LIMIT, 0),
    (1, 8, 8, 128, 0),
    (1, 16, 40, 1024, 0),
    (2, 4, 48, LIMIT, 0),
)


def binding(maps, inherited, *, size):
    check(type(maps) is tuple and len(maps) == size)
    check(all(type(fd) is int and 0 <= fd < 2**31 for fd in (*maps, *inherited)))
    check(len(set((*maps, *inherited))) == len(maps) + len(inherited))


def _lookup(p, fd, key):
    p.map(fd)
    p.address(2, key)
    p.emit(0x85, imm=1)


def _insert(p, fd, key, value):
    p.map(fd)
    p.address(2, key)
    p.address(3, value)
    p.emit(0xB7, dst=4, imm=1)  # NOEXIST, never replace another incarnation
    p.emit(0x85, imm=2)
    p.branch(0x55, "error", dst=0, imm=0)


def _clock(p, offset):
    e, b = p.emit, p.branch
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=24, imm=1)
    b(0x35, "error", dst=1, imm=LIMIT * 3)
    e(0x07, dst=1, imm=1)
    e(0x63, dst=9, src=1, off=offset)


def publish(p, maps):
    """ONLY after the original chosen name return validated BOTH stored fields.

    Original active R8 and native R9 have already passed root/task/source and
    caller ABI checks. Native return may later FAIL; storage is still observed.
    Do not run a second observer or select an address from a later snapshot.
    """
    counters, claims, rows, history = maps
    e, b = p.emit, p.branch
    e(0x61, dst=1, src=8, off=92)
    b(0x55, "error", dst=1, imm=15)
    e(0x79, dst=1, src=8, off=80)
    b(0x15, "error", dst=1, imm=0)
    e(0x7B, dst=10, src=1, off=-408)
    for at, saved in ((0, -456), (8, -448)):
        e(0x79, dst=1, src=8, off=at)
        b(0x15, "error", dst=1, imm=0)
        e(0x7B, dst=10, src=1, off=saved)
    e(0x79, dst=1, src=10, off=-16)
    e(0x7B, dst=10, src=1, off=-424)
    e(0x7A, dst=10, off=-416, imm=0)
    e(0x62, dst=10, off=-4, imm=0)
    _lookup(p, counters, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, imm=1)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    e(0x07, dst=1, imm=1)
    e(0x7B, dst=10, src=1, off=-440)
    e(0x67, dst=1, imm=2)
    e(0x47, dst=1, imm=1)
    e(0x7B, dst=10, src=1, off=-432)
    _lookup(p, claims, -408)
    b(0x15, "storage-birth-history", dst=0, imm=0)
    e(0xBF, dst=6, src=0)  # Caller no longer needs pt_regs after the chosen return.
    e(0x79, dst=1, src=6)
    e(0x7B, dst=10, src=1, off=-416)
    e(0xBF, dst=2, src=1)
    e(0x57, dst=2, imm=3)
    b(0x55, "error", dst=2, imm=3)  # Positive storage free RETURN is necessary.
    e(0x77, dst=1, imm=2)
    b(0x15, "error", dst=1, imm=0)
    b(0x35, "error", dst=1, imm=LIMIT + 1)
    e(0x79, dst=2, src=10, off=-440)
    b(0x3D, "error", dst=1, src=2)  # strictly earlier, no cyclic history/ABA
    e(0x07, dst=1, imm=-1)
    e(0x63, dst=10, src=1, off=-4)
    _lookup(p, history, -4)
    b(0x15, "error", dst=0, imm=0)
    for at, saved in ((0, -408), (40, -416)):
        e(0x79, dst=1, src=0, off=at)
        e(0x79, dst=2, src=10, off=saved)
        if at == 40:
            e(0x57, dst=2, imm=-4)
            e(0x47, dst=2, imm=1)
        b(0x5D, "error", dst=1, src=2)
    e(0x79, dst=1, src=0, off=8)
    e(0x7B, dst=10, src=1, off=-472)
    _lookup(p, rows, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0x61, dst=1, src=0)
    b(0x55, "error", dst=1, imm=7)
    e(0x61, dst=1, src=0, off=4)
    e(0x79, dst=2, src=10, off=-472)
    b(0x5D, "error", dst=1, src=2)
    e(0x61, dst=1, src=0, off=16)
    b(0x15, "error", dst=1, imm=0)
    p.label("storage-birth-history")
    p.guard("error")
    e(0x79, dst=1, src=4, off=48)
    b(0x55, "error", dst=1, imm=0)  # A previous GAP is never reuse permission.
    e(0x79, dst=1, src=10, off=-440)
    e(0x07, dst=1, imm=-1)
    e(0x63, dst=10, src=1, off=-4)
    _lookup(p, history, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    for at in range(0, 48, 8):
        e(0x79, dst=1, src=9, off=at)
        b(0x55, "error", dst=1, imm=0)
    for at, saved in ((0, -408), (8, -456), (16, -448), (24, -424), (32, -416), (40, -432)):
        e(0x79, dst=1, src=10, off=saved)
        e(0x7B, dst=9, src=1, off=at)
    _lookup(p, rows, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    for at in range(0, ROW_BYTES, 8):
        e(0x79, dst=1, src=9, off=at)
        b(0x55, "error", dst=1, imm=0)
    e(0x61, dst=1, src=10, off=-456)
    e(0x63, dst=9, src=1, off=4)
    e(0x79, dst=1, src=10, off=-416)
    e(0x77, dst=1, imm=2)
    e(0x63, dst=9, src=1, off=24)  # public predecessor ordinal, never its pointer
    _clock(p, 8)
    p.guard("error")
    e(0x79, dst=1, src=10, off=-416)
    b(0x55, "storage-birth-reuse", dst=1, imm=0)
    _insert(p, claims, -408, -432)
    b(0x05, "storage-birth-published")
    p.label("storage-birth-reuse")
    e(0xBF, dst=3, src=6)
    e(0x79, dst=0, src=10, off=-416)
    e(0x79, dst=1, src=10, off=-432)
    e(0xDB, dst=3, src=1, imm=0xF1)
    e(0x79, dst=1, src=10, off=-416)
    b(0x5D, "error", dst=0, src=1)
    p.label("storage-birth-published")
    p.guard("error")
    e(0xB7, imm=0)
    e(0xB7, dst=1, imm=1)
    e(0xC3, dst=9, src=1, imm=0xF1)
    b(0x55, "error", dst=0, imm=0)


def instructions(scope, native, maps, kind):
    """No caller-selected hooks, offsets, body, free result or pointer export."""
    check(type(scope) is Scope and type(native) is tuple and len(native) == 3)
    binding(maps, native, size=6)
    check(kind in KINDS)
    counters, claims, rows, depths, pending, history = maps
    p = _BoundImportProgram((scope, *native, claims))
    e, b = p.emit, p.branch
    entry = kind == "free-entry"

    def native_row():
        e(0x79, dst=1, src=10, off=-120)
        b(0x15, "error", dst=1, imm=0)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=1024)
        e(0x63, dst=10, src=1, off=-4)
        _lookup(p, native[1], -4)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        for at, saved in ((0, -120), (8, -96)):
            e(0x79, dst=1, src=9, off=at)
            e(0x79, dst=2, src=10, off=saved)
            b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=1, src=9, off=112)
        b(0x15, "storage-native-valid", dst=1, imm=1)
        b(0x55, "error", dst=1, imm=2)
        p.label("storage-native-valid")

    def master_CAS():
        e(0xBF, dst=3, src=8)
        e(0x79, dst=0, src=10, off=-80)
        e(0x79, dst=1, src=10, off=-72)
        e(0xDB, dst=3, src=1, imm=0xF1)
        e(0x79, dst=1, src=10, off=-80)
        b(0x5D, "error", dst=0, src=1)

    def transition():
        # R8 is the SAME master. Return compares the original entry generation
        # frame, NEVER x0 (os_free_mem is void) or a fresh pointer-only match.
        native_row()
        e(0x79, dst=1, src=10, off=-104)
        e(0x67, dst=1, imm=2)
        e(0x47, dst=1, imm=1 if entry else 2)
        e(0x7B, dst=10, src=1, off=-80)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-72)
        if entry:
            master_CAS()
        e(0x79, dst=1, src=10, off=-104)
        b(0x15, "error", dst=1, imm=0)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x63, dst=10, src=1, off=-4)
        _lookup(p, rows, -4)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        e(0x61, dst=1, src=9, off=4)
        e(0x79, dst=2, src=10, off=-120)
        b(0x5D, "error", dst=1, src=2)
        e(0x61, dst=1, src=9, off=0)
        b(0x55, "error", dst=1, imm=1 if entry else 3)
        e(0x62, dst=10, off=-4, imm=0)
        _lookup(p, counters, -4)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=7, src=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=8 if entry else 16, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT)
        _clock(p, 12 if entry else 16)
        if entry:
            e(0x79, dst=1, src=10, off=-16)
            e(0x79, dst=2, src=10, off=-96)
            b(0x1D, "storage-same-worker", dst=1, src=2)
            e(0x62, dst=9, off=20, imm=1)
            p.label("storage-same-worker")
        p.guard("error")
        e(0xB7, imm=1 if entry else 3)
        e(0xB7, dst=1, imm=3 if entry else 7)
        e(0xC3, dst=9, src=1, imm=0xF1)
        b(0x55, "error", dst=0, imm=1 if entry else 3)
        if not entry:
            p.guard("error")
            master_CAS()  # phase3 implies public free RETURN has already committed

    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.callback_init()
    p.admit()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    _lookup(p, depths, -16)
    e(0x7A, dst=10, off=-56, imm=0)
    b(0x15, "storage-depth-ready", dst=0, imm=0)
    e(0x79, dst=1, src=0)
    b(0x15, "error", dst=1, imm=0)
    b(0x35, "error", dst=1, imm=9)
    e(0x7B, dst=10, src=1, off=-56)
    p.label("storage-depth-ready")
    if entry:
        for at in range(-128, -88, 8):
            e(0x7A, dst=10, off=at, imm=0)
        e(0x79, dst=1, src=6)  # the actual entry x0, never return x0
        e(0x7B, dst=10, src=1, off=-32)
        _lookup(p, claims, -32)
        b(0x15, "storage-unselected", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        e(0x79, dst=1, src=8)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=3)
        b(0x15, "storage-unselected", dst=2, imm=3)  # no live observed generation
        b(0x55, "error", dst=2, imm=1)
        e(0x77, dst=1, imm=2)
        b(0x15, "error", dst=1, imm=0)
        b(0x35, "error", dst=1, imm=LIMIT + 1)
        e(0x7B, dst=10, src=1, off=-104)
        e(0x07, dst=1, imm=-1)
        e(0x63, dst=10, src=1, off=-4)
        _lookup(p, history, -4)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        e(0x79, dst=1, src=9)
        e(0x79, dst=2, src=10, off=-32)
        b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=1, src=10, off=-104)
        e(0x67, dst=1, imm=2)
        e(0x47, dst=1, imm=1)
        e(0x79, dst=2, src=9, off=40)
        b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=1, src=10, off=-32)
        e(0x7B, dst=10, src=1, off=-128)
        for at, saved in ((8, -120), (16, -112), (24, -96)):
            e(0x79, dst=1, src=9, off=at)
            e(0x7B, dst=10, src=1, off=saved)
        transition()
        p.label("storage-unselected")
        e(0x79, dst=1, src=10, off=-120)
        b(0x55, "storage-keep-frame", dst=1, imm=0)
        e(0x79, dst=1, src=10, off=-56)
        b(0x15, "exit", dst=1, imm=0)
        p.label("storage-keep-frame")
        e(0x79, dst=1, src=10, off=-16)
        e(0x7B, dst=10, src=1, off=-48)
        e(0x79, dst=1, src=10, off=-56)
        b(0x35, "error", dst=1, imm=8)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-40)
        e(0x79, dst=1, src=10, off=-56)
        b(0x55, "storage-existing-depth", dst=1, imm=0)
        _insert(p, depths, -16, -40)
        b(0x05, "storage-insert-frame")
        p.label("storage-existing-depth")
        _lookup(p, depths, -16)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=3, src=0)
        e(0x79, dst=0, src=10, off=-56)
        e(0x79, dst=1, src=10, off=-40)
        e(0xDB, dst=3, src=1, imm=0xF1)
        e(0x79, dst=1, src=10, off=-56)
        b(0x5D, "error", dst=0, src=1)
        p.label("storage-insert-frame")
        _insert(p, pending, -48, -128)
    else:
        e(0x79, dst=1, src=10, off=-56)
        b(0x15, "exit", dst=1, imm=0)
        e(0x7B, dst=10, src=1, off=-40)
        e(0x79, dst=1, src=10, off=-16)
        e(0x7B, dst=10, src=1, off=-48)
        _lookup(p, pending, -48)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        for at in range(0, 40, 8):
            e(0x79, dst=1, src=9, off=at)
            e(0x7B, dst=10, src=1, off=-128 + at)
        e(0x79, dst=1, src=10, off=-120)
        b(0x15, "storage-pop", dst=1, imm=0)
        _lookup(p, claims, -128)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        e(0x79, dst=1, src=10, off=-104)
        b(0x15, "error", dst=1, imm=0)
        b(0x35, "error", dst=1, imm=LIMIT + 1)
        e(0x67, dst=1, imm=2)
        e(0x47, dst=1, imm=2)
        e(0x79, dst=2, src=8)
        b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=1, src=10, off=-104)
        e(0x07, dst=1, imm=-1)
        e(0x63, dst=10, src=1, off=-4)
        _lookup(p, history, -4)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        for at, saved in ((0, -128), (8, -120), (16, -112), (24, -96)):
            e(0x79, dst=1, src=9, off=at)
            e(0x79, dst=2, src=10, off=saved)
            b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=1, src=10, off=-104)
        e(0x67, dst=1, imm=2)
        e(0x47, dst=1, imm=1)
        e(0x79, dst=2, src=9, off=40)
        b(0x5D, "error", dst=1, src=2)
        transition()
        p.label("storage-pop")
        p.map(pending)
        p.address(2, -48)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
        _lookup(p, depths, -16)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=3, src=0)
        e(0x79, dst=0, src=3)
        e(0x79, dst=2, src=10, off=-56)
        b(0x5D, "error", dst=0, src=2)
        b(0x15, "storage-last-depth", dst=0, imm=1)
        e(0xBF, dst=1, src=0)
        e(0x07, dst=1, imm=-1)
        e(0xDB, dst=3, src=1, imm=0xF1)
        e(0x79, dst=1, src=10, off=-56)
        b(0x5D, "error", dst=0, src=1)
        b(0x05, "storage-checked")
        p.label("storage-last-depth")
        p.map(depths)
        p.address(2, -16)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
    p.label("storage-checked")
    p.guard("error")
    b(0x05, "exit")
    p.label("error")
    e(0x79, dst=4, src=10, off=-304)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=4, src=1, off=48, imm=0x40)
    p.label("exit")
    p.before_exit()
    e(0xB7, imm=0)
    e(0x95)
    for i, label, op, dst, src, imm in p.branches:
        p.code[i] = struct.pack("=BBhi", op, dst | src << 4, p.labels[label] - i - 1, imm)
    check(len(p.code) < 1024)
    return b"".join(p.code)
