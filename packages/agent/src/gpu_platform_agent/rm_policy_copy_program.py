"""Original NVOS54 source identity -> successful copied KERNEL destination.

No user-memory helper or user dereference. All unrelated copies are ignored;
the wrapper still requires exactly one complete matching copy or records Gap.
No addresses leave the existing private active word. No new lookup maps.
"""

import struct

from gpu_platform_agent import rm_dispatch_history as history
from gpu_platform_agent.gsp_free_copy_program import _CopyProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

SYMBOL = b"os_memcpy_from_user\0"


def descriptor_branch(p, entry):
    e, b = p.emit, p.branch
    e(0x79, dst=1, src=10, off=-144)
    b(0x55, "copy-descriptor-done", dst=1, imm=6)
    e(0x61, dst=1, src=10, off=-120)
    b(0x55, "copy-descriptor-done", dst=1, imm=0xD04)
    for offset, value in ((-116, 0), (-112, 12)):
        e(0x61, dst=1, src=10, off=offset)
        b(0x55, "error", dst=1, imm=value)
    e(0x61, dst=1, src=10, off=-128)
    e(0x61, dst=2, src=10, off=-124)
    b(0x5D, "error", dst=1, src=2)
    if entry:
        for off in range(0, 56, 8):
            e(0x79, dst=1, src=9, off=off)
            b(0x55, "error", dst=1, imm=0)
        e(0x7A, dst=9, off=48, imm=3)
    else:
        for off, value in ((48, 3), (40, 15)):
            e(0x79, dst=1, src=9, off=off)
            b(0x55, "error", dst=1, imm=value)
        e(0x61, dst=1, src=10, off=-104)
        e(0x7B, dst=9, src=1, off=24)  # OUTER control status, not handler status
    b(0x05, "descriptor-publish")
    p.label("copy-descriptor-done")


def instructions(state, rows, active, descriptors, scope, kind):
    check(kind in {"policy-copy-entry", "policy-copy-return"})
    check(all(type(f) is int and 0 <= f < 2**31 for f in (state, rows, active, descriptors)))
    check(len({state, rows, active, descriptors}) == 4)
    p = _CopyProgram()
    e, b = p.emit, p.branch
    entry = kind == "policy-copy-entry"
    e(0xBF, dst=6, src=1)
    e(0x7A, dst=10, off=-136, imm=0)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)

    def current():
        history._guard(p, scope)
        e(0xB7, dst=1, imm=scope.level)
        e(0x85, imm=123)
        p.constant(1, scope.group_id)
        b(0x5D, "exit", dst=0, src=1)

    current()
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=32)
    e(0x7A, dst=10, off=-136, imm=1)
    current()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    p.map(active)
    p.address(2, -16)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)  # ordinary header/other syscall copies
    e(0xBF, dst=8, src=0)
    for off, value in ((16, 0x2A), (20, 32)):
        e(0x61, dst=1, src=8, off=off)
        b(0x55, "exit", dst=1, imm=value)
    e(0x79, dst=1, src=8, off=0)
    b(0x15, "error", dst=1, imm=0)
    e(0x07, dst=1, imm=-1)
    b(0x35, "error", dst=1, imm=1024)
    e(0x63, dst=10, src=1, off=-4)
    p.map(rows)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    # The public control is selected by its original copied header, NOT size.
    for off, value in ((40, 6), (56, 0xD04)):
        e(0x61, dst=1, src=0, off=off)
        b(0x55, "exit", dst=1, imm=value)
    for off, value in ((112, 1), (24, 0), (60, 0), (64, 12)):
        e(0x61 if off in {60, 64} else 0x79, dst=1, src=0, off=off)
        b(0x55, "error", dst=1, imm=value)
    e(0x79, dst=1, src=0, off=8)
    e(0x79, dst=2, src=10, off=-16)
    b(0x5D, "error", dst=1, src=2)
    e(0x61, dst=1, src=0, off=48)
    e(0x61, dst=2, src=0, off=52)
    b(0x5D, "error", dst=1, src=2)
    e(0x79, dst=3, src=8, off=24)
    if entry:
        b(0x55, "error", dst=3, imm=0)  # ANY nested copy while ours is active
        e(0x61, dst=1, src=6, off=16)
        b(0x55, "exit", dst=1, imm=12)
        e(0x79, dst=3, src=8, off=8)  # original native KERNEL arg copy
        b(0x15, "error", dst=3, imm=0)
        p.read(-56, 8, 3, 16)  # NVOS54 params ADDRESS, never dereferenced
        e(0x79, dst=1, src=10, off=-56)
        e(0x79, dst=2, src=6, off=8)
        b(0x5D, "exit", dst=1, src=2)
    else:
        b(0x15, "exit", dst=3, imm=0)  # return of an unrelated unmatched copy
    p.map(descriptors)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    for off, value in ((48, 3), (56, 1)):
        e(0x79, dst=1, src=9, off=off)
        b(0x55, "error", dst=1, imm=value)
    e(0xB7, imm=0 if entry else 3)
    e(0xB7, dst=1, imm=1 if entry else 7)
    e(0xDB, dst=9, src=1, off=40, imm=0xF1)
    b(0x55, "error", dst=0, imm=0 if entry else 3)
    if entry:
        e(0x79, dst=3, src=6, off=0)  # private kernel destination
        b(0x15, "error", dst=3, imm=0)
        e(0xBF, dst=1, src=3)
        e(0x57, dst=1, imm=3)
        b(0x55, "error", dst=1, imm=0)
        e(0xB7, imm=0)
        e(0xDB, dst=8, src=3, off=24, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
    else:
        e(0x61, dst=1, src=6, off=0)
        e(0x7B, dst=10, src=1, off=-64)
        b(0x55, "copy-failed", dst=1, imm=0)
        e(0x79, dst=3, src=8, off=24)
        e(0x7B, dst=10, src=3, off=-24)
        e(0x7A, dst=10, off=-48, imm=0)
        e(0x7A, dst=10, off=-40, imm=0)
        p.read(-48, 8, 3, 0)
        e(0x79, dst=3, src=10, off=-24)
        p.read(-40, 3, 3, 8)  # no user bytes or C padding
        current()
        for source, dest in ((-48, 0), (-40, 8)):
            e(0x79, dst=1, src=10, off=source)
            e(0x7B, dst=9, src=1, off=dest)
        p.label("copy-failed")
        e(0x79, dst=1, src=10, off=-64)
        e(0x7B, dst=9, src=1, off=16)
        e(0x79, src=8, off=24)
        e(0x7B, dst=10, src=0, off=-24)
        e(0xB7, dst=1, imm=0)
        e(0xDB, dst=8, src=1, off=24, imm=0xF1)
        e(0x79, dst=1, src=10, off=-24)
        b(0x5D, "error", dst=0, src=1)
    current()
    e(0xB7, imm=1 if entry else 7)
    e(0xB7, dst=1, imm=3 if entry else 15)
    e(0xDB, dst=9, src=1, off=40, imm=0xF1)
    b(0x55, "error", dst=0, imm=1 if entry else 7)
    b(0x05, "exit")
    p.label("error")
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=48, imm=0x40)
    p.label("exit")
    e(0x79, dst=1, src=10, off=-136)
    b(0x15, "done", dst=1, imm=0)
    e(0xB7, dst=1, imm=-1)
    e(0xDB, dst=7, src=1, off=32)
    p.label("done")
    e(0xB7, imm=0)
    e(0x95)
    for i, name, op, dst, src, imm in p.branches:
        p.code[i] = struct.pack("=BBhi", op, dst | src << 4, p.labels[name] - i - 1, imm)
    check(len(p.code) < 512)
    return b"".join(p.code)
