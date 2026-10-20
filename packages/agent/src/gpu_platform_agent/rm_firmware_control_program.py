"""Original native window -> bounded public GSP control entry/return witness.

Only fixed header scalars and pointer presence, NEVER payload/user reads. Same
worker/task/epoch and original arg-copy are rechecked across nested callbacks.
This proves an interval witness, not payload identity or firmware completion.
"""

import struct

from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.rm_task_generations_program import current_task, native_slot
from gpu_platform_agent.runtime_rm_cleanup_probe import check

SYMBOL = b"rpcRmApiControl_GSP\0"
CONTROL, SIZE, TAG = 0x20810108, 992, 6


def selected(p, destination):
    e, b = p.emit, p.branch
    for at, value in ((32, 0x2A), (36, 32), (40, 6), (56, CONTROL), (60, 0), (64, SIZE), (68, 0)):
        e(0x61, dst=1, src=9, off=at)
        b(0x55, destination, dst=1, imm=value)


def descriptor_branch(p, entry):
    """Same descriptor row, selected before original header publication."""
    e, b = p.emit, p.branch
    e(0x79, dst=1, src=10, off=-144)
    b(0x55, "firmware-descriptor-done", dst=1, imm=6)
    for at, value in ((-120, CONTROL), (-116, 0), (-112, SIZE), (-108, 0)):
        e(0x61, dst=1, src=10, off=at)
        b(0x55, "firmware-descriptor-done", dst=1, imm=value)
    if entry:
        for at in range(0, 56, 8):
            e(0x79, dst=1, src=9, off=at)
            b(0x55, "error", dst=1, imm=0)
        e(0x7A, dst=9, off=48, imm=TAG)
    else:
        e(0x79, dst=1, src=9, off=48)
        b(0x55, "error", dst=1, imm=TAG)
        e(0x79, dst=1, src=9, off=40)
        b(0x15, "firmware-descriptor-complete", dst=1, imm=0)
        b(0x55, "error", dst=1, imm=3)
        p.label("firmware-descriptor-complete")
        e(0x61, dst=1, src=10, off=-104)
        e(0x7B, dst=9, src=1, off=24)
    b(0x05, "descriptor-publish")
    p.label("firmware-descriptor-done")


def instructions(scope, native, tasks, descriptors, threads, kind):
    check(kind in {"entry", "return"})
    owned = (*native, *tasks, descriptors, threads)
    check(all(type(f) is int and 0 <= f < 2**31 for f in owned))
    check(len(set(owned)) == len(owned))
    p = _BoundImportProgram((scope, *native, tasks[2]))
    e, b = p.emit, p.branch
    entry = kind == "entry"
    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.callback_init()
    p.admit()
    e(0xB7, dst=1, imm=scope.level)
    e(0x85, imm=123)
    p.constant(1, scope.group_id)
    b(0x5D, "exit", dst=0, src=1)
    current_task(p, tasks, incarnations=True)
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    p.map(native[2])
    p.address(2, -16)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=8, src=0)
    e(0x79, dst=1, src=8)
    b(0x15, "error", dst=1, imm=0)
    e(0x07, dst=1, imm=-1)
    b(0x35, "error", dst=1, imm=1024)
    e(0x63, dst=10, src=1, off=-4)
    p.map(native[1])
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    for at, value in ((112, 1), (24, 0)):
        e(0x79, dst=1, src=9, off=at)
        b(0x55, "error", dst=1, imm=value)
    e(0x79, dst=1, src=9, off=8)
    e(0x79, dst=2, src=10, off=-16)
    b(0x5D, "error", dst=1, src=2)
    native_slot(p, tasks, False)
    selected(p, "exit")
    e(0x7B, dst=10, src=9, off=-24)
    p.map(threads)
    p.address(2, -16)
    e(0x85, imm=1)
    e(0x7B, dst=10, src=0, off=-32)
    if entry:
        b(0x55, "nested-entry", dst=0, imm=0)
        # Original slot/arg-copy are private retained identities, not Raw.
        for src, dest in ((0, -96), (8, -88)):
            e(0x79, dst=1, src=8, off=src)
            e(0x7B, dst=10, src=1, off=dest)
        e(0x7A, dst=10, off=-80, imm=1)  # depth
        e(0x7A, dst=10, off=-72, imm=0)  # selected depth
        p.map(threads)
        p.address(2, -16)
        p.address(3, -96)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        p.map(threads)
        p.address(2, -16)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        e(0x7B, dst=10, src=0, off=-32)
        b(0x05, "match")
        p.label("nested-entry")
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=0, src=1, off=16, imm=1)
        b(0x35, "error", dst=1, imm=7)
        p.label("match")
    else:
        b(0x15, "exit", dst=0, imm=0)
    e(0x79, dst=0, src=10, off=-32)
    for offset in (0, 8):
        e(0x79, dst=1, src=0, off=offset)
        e(0x79, dst=2, src=8, off=offset)
        b(0x5D, "error", dst=1, src=2)
    if entry:
        for native_at, register in ((48, 1), (52, 2), (56, 3), (64, 5)):
            e(0x61, dst=1, src=9, off=native_at)
            e(0x61, dst=2, src=6, off=register * 8)
            b(0x5D, "exit", dst=1, src=2)
        e(0x79, dst=1, src=6, off=32)  # presence only, never a dereference
        b(0x15, "error", dst=1, imm=0)
        e(0x79, dst=1, src=0, off=24)
        b(0x55, "error", dst=1, imm=0)
        e(0x79, dst=1, src=0, off=16)
        e(0x7B, dst=0, src=1, off=24)
    else:
        e(0x79, dst=1, src=0, off=16)
        b(0x15, "error", dst=1, imm=0)
        e(0x79, dst=2, src=0, off=24)
        b(0x5D, "finish-return", dst=1, src=2)
    p.map(descriptors)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    for at, value in ((48, TAG), (56, 1)):
        e(0x79, dst=1, src=9, off=at)
        b(0x55, "error", dst=1, imm=value)
    p.guard("error")
    if not entry:
        e(0x61, dst=1, src=6)
        e(0x7B, dst=9, src=1, off=8)
    e(0xB7, imm=0 if entry else 1)
    e(0xB7, dst=1, imm=1 if entry else 3)
    e(0xDB, dst=9, src=1, off=40, imm=0xF1)
    b(0x55, "error", dst=0, imm=0 if entry else 1)
    if entry:
        e(0x7A, dst=9, off=0, imm=7)
        b(0x05, "exit")
    else:
        e(0x79, dst=0, src=10, off=-32)
        e(0x7A, dst=0, off=24, imm=0)
    p.label("finish-return")
    if not entry:
        e(0x79, dst=0, src=10, off=-32)
        e(0xB7, dst=1, imm=-1)
        e(0xDB, dst=0, src=1, off=16, imm=1)
        b(0x15, "remove-thread", dst=1, imm=1)
        b(0x05, "exit")
        p.label("remove-thread")
        p.map(threads)
        p.address(2, -16)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
    b(0x05, "exit")
    p.label("error")
    e(0x79, dst=4, src=10, off=-304)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=4, src=1, off=48, imm=0x40)
    p.label("exit")
    p.before_exit()
    e(0xB7, imm=0)
    e(0x95)
    for i, name, op, dst, src, imm in p.branches:
        p.code[i] = struct.pack("=BBhi", op, dst | src << 4, p.labels[name] - i - 1, imm)
    check(len(p.code) < 512)
    return b"".join(p.code)
