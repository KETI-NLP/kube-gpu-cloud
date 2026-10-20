"""Original nvlfp generation -> public close callback span, never GPU release.

The callback may run on a deferred worker. Selection uses ONLY an originally
observed live private key, not worker identity, numeric FD or a late census.
Return uses its saved ordinal and append-only row, NOT a possibly reused key.
"""

import struct

from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

LIMIT = 64
SYMBOL = b"nvidia_close_callback\0"
SHAPES = ((2, 4, 32, 1, 0), (2, 4, 16, LIMIT, 0))
OUTER_SYMBOL = b"nvidia_close\0"
OUTER_SHAPES = ((2, 4, 32, 1, 0), (2, 4, 8, LIMIT, 0))


def instructions(
    threads, scope, native, files, counters, rows, bindings, returning, *, outer=False
):
    owned = (threads, *native, *files, counters, rows, bindings)
    check(type(returning) is type(outer) is bool)
    check(all(type(fd) is int and 0 <= fd < 2**31 for fd in owned))
    check(len(owned) == len(set(owned)))
    objects, _, file_rows = files
    p = _BoundImportProgram((scope, *native, bindings))
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.callback_init()
    p.admit()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)

    def lookup(fd, key):
        p.map(fd)
        p.address(2, key)
        e(0x85, imm=1)

    lookup(counters, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    lookup(threads, -16)
    if not returning:
        # Even an unselected nested callback must not complete the outer span.
        b(0x55, "error", dst=0, imm=0)
        if outer:
            # Public BTF file.private_data; never scan/adopt an FD or nvlfp.
            e(0x79, dst=3, src=6, off=8)
            b(0x15, "error", dst=3, imm=0)
            e(0x7B, dst=10, src=3, off=-56)
            e(0xBF, dst=1, src=3)
            e(0x57, dst=1, imm=7)
            b(0x55, "error", dst=1, imm=0)
            e(0x07, dst=3, imm=24)
            p.address(1, -24)
            e(0xB7, dst=2, imm=8)
            e(0x85, imm=113)
            b(0x55, "error", dst=0, imm=0)
        else:
            e(0x79, dst=1, src=6)
            e(0x7B, dst=10, src=1, off=-24)
        lookup(objects, -24)
        b(0x15, "exit", dst=0, imm=0)
        e(0x61, dst=1, src=0)
        b(0x15, "exit", dst=1, imm=27)
        b(0x55, "error", dst=1, imm=3)
        if outer:
            e(0x79, dst=1, src=0, off=8)
            e(0x79, dst=2, src=10, off=-56)
            b(0x5D, "error", dst=1, src=2)  # same ORIGINAL file and private generation
        e(0x61, dst=1, src=0, off=4)
        e(0x7B, dst=10, src=1, off=-32)
    else:
        b(0x15, "exit", dst=0, imm=0)
        e(0x79, dst=1, src=0)
        e(0x7B, dst=10, src=1, off=-32)
    e(0x79, dst=1, src=10, off=-32)
    e(0x07, dst=1, imm=-1)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    lookup(rows, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    if returning:
        # A later successful open can already reuse the old nvlfp address.
        # Only the original append-only generation row can satisfy this check.
        lookup(file_rows, -4)
        b(0x15, "error", dst=0, imm=0)
        e(0x61, dst=1, src=0, off=4)
        if outer:
            for phase in (3, 7, 27):
                b(0x15, "private-phase-valid", dst=1, imm=phase)
            b(0x05, "error")
            p.label("private-phase-valid")
            e(0x7B, dst=10, src=1, off=-40)
        else:
            b(0x55, "error", dst=1, imm=27)
    p.guard("error")
    if outer and returning:
        e(0x61, dst=0, src=9)
        e(0xBF, dst=1, src=0)
        e(0x57, dst=1, imm=255)
        b(0x55, "error", dst=1, imm=1)
        e(0xBF, dst=1, src=0)
        e(0x77, dst=1, imm=8)
        b(0x15, "error", dst=1, imm=0)
        b(0x25, "error", dst=1, imm=128)
        e(0x63, dst=10, src=0, off=-48)
        e(0xBF, dst=1, src=0)
        e(0x07, dst=1, imm=2)
        e(0xC3, dst=9, src=1, imm=0xF1)
        e(0x61, dst=2, src=10, off=-48)
        b(0x5D, "error", dst=0, src=2)
    else:
        if outer:
            e(0x61, dst=1, src=9, off=4)
            b(0x55, "error", dst=1, imm=0)
        e(0xB7, imm=1 if returning else 0)
        e(0xB7, dst=1, imm=3 if returning else 1)
        e(0xC3, dst=9, src=1, imm=0xF1)
        b(0x55, "error", dst=0, imm=1 if returning else 0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=8, imm=1)
    b(0x35, "error", dst=1, imm=LIMIT * 2)
    e(0x07, dst=1, imm=1)
    if outer:
        # Four bytes: phase, entry clock, return clock, private phase at return.
        e(0x67, dst=1, imm=16 if returning else 8)
        if returning:
            e(0x79, dst=2, src=10, off=-40)
            e(0x67, dst=2, imm=24)
            e(0x0F, dst=1, src=2)  # disjoint bounded byte fields
        e(0xC3, dst=9, src=1, imm=0x40)
    else:
        e(0x63, dst=9, src=1, off=8 if returning else 4)
    if returning:
        if outer:
            e(0x61, dst=1, src=6)  # actual int return, never a firmware status
            e(0x63, dst=9, src=1, off=4)
        else:
            e(0x62, dst=9, off=12, imm=27)
        p.map(threads)
        p.address(2, -16)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
    else:
        p.map(threads)
        p.address(2, -16)
        p.address(3, -32)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
    for offset, amount in ((24 if returning else 0, 1), (16, -1 if returning else 1)):
        e(0xB7, dst=1, imm=amount)
        e(0xDB, dst=7, src=1, off=offset)
    b(0x05, "exit")
    p.label("error")
    e(0x79, dst=4, src=10, off=-304)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=4, src=1, off=48, imm=0x40)
    p.label("exit")
    e(0x79, dst=1, src=10, off=-312)
    b(0x15, "done", dst=1, imm=0)
    e(0x79, dst=4, src=10, off=-304)
    e(0xB7, dst=1, imm=-1)
    e(0xDB, dst=4, src=1, off=32)
    p.label("done")
    e(0xB7, imm=0)
    e(0x95)
    for i, label, op, dst, src, imm in p.branches:
        p.code[i] = struct.pack("=BBhi", op, dst | src << 4, p.labels[label] - i - 1, imm)
    check(len(p.code) < 1024)
    return b"".join(p.code)
