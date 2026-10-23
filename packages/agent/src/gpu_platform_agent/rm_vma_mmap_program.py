"""Prospective mmap attempts bound to ORIGINAL file/NVFP generations.

Local bytecode builder only: no loader, attach, wire mode or release authority.
Opaque VMA/mm/ops/private pointers stay in private maps. Success does not prove
allocation identity, a complete VMA inventory, callback completion or a fence.
"""

import struct

from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

LIMIT = 64
SYMBOL = b"nvidia_mmap\0"
# thread frame, private mapping identities, counters, append-only safe attempts.
SHAPES = ((1, 8, 48, LIMIT, 0), (1, 8, 64, LIMIT, 0), (2, 4, 32, 1, 0), (2, 4, 32, LIMIT, 0))


def instructions(
    threads,
    objects,
    counters,
    rows,
    scope,
    native,
    files,
    bindings,
    returning,
    *,
    context_objects=None,
):
    check(type(returning) is bool)
    check(type(native) is tuple and len(native) == 3)
    check(type(files) is tuple and len(files) == 3)
    owned = (
        threads,
        objects,
        counters,
        rows,
        *native,
        *files,
        bindings,
        *((context_objects,) if context_objects is not None else ()),
    )
    check(all(type(fd) is int and 0 <= fd < 2**31 for fd in owned))
    check(len(owned) == len(set(owned)))
    file_objects, _, _ = files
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

    def pointer(register):
        b(0x15, "error", dst=register, imm=0)
        e(0xBF, dst=1, src=register)
        e(0x57, dst=1, imm=7)
        b(0x55, "error", dst=1, imm=0)

    def read(saved, offset, destination):
        e(0x79, dst=3, src=10, off=saved)
        e(0x07, dst=3, imm=offset)
        p.address(1, destination)
        e(0xB7, dst=2, imm=8)
        e(0x85, imm=113)
        b(0x55, "error", dst=0, imm=0)

    def equal(left, right):
        e(0x79, dst=1, src=10, off=left)
        e(0x79, dst=2, src=10, off=right)
        b(0x5D, "error", dst=1, src=2)

    def context_check():
        # Prospective identity selected at mmap ENTRY, never adopted later.
        if returning:
            e(0x79, dst=1, src=10, off=-80)
            b(0x15, "context-checked", dst=1, imm=0)
        else:
            e(0x7A, dst=10, off=-80, imm=0)
        lookup(context_objects, -104)
        b(0x15, "error" if returning else "context-checked", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        e(0x61, dst=1, src=8)
        b(0x55, "error" if returning else "context-checked", dst=1, imm=3)
        e(0x79, dst=1, src=8, off=40)
        e(0x79, dst=2, src=10, off=-96)
        b(0x5D, "error" if returning else "context-checked", dst=1, src=2)
        e(0x79, dst=1, src=8, off=32)
        e(0x79, dst=2, src=10, off=-120)
        b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=1, src=8)
        if returning:
            e(0x79, dst=2, src=10, off=-80)
            b(0x5D, "error", dst=1, src=2)
        else:
            e(0x7B, dst=10, src=1, off=-80)
        e(0x77, dst=1, imm=32)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=LIMIT)
        p.guard("error")
        e(0x79, dst=0, src=10, off=-80)
        e(0xBF, dst=1, src=0)
        e(0xDB, dst=8, src=1, imm=0xF1)
        e(0x79, dst=2, src=10, off=-80)
        b(0x5D, "error", dst=0, src=2)
        p.label("context-checked")

    lookup(counters, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    lookup(threads, -16)
    if returning:
        # No frame after restart/unselected entry: never adopt a late return.
        b(0x15, "exit", dst=0, imm=0)
        for offset in range(0, 56 if context_objects is not None else 48, 8):
            e(0x79, dst=1, src=0, off=offset)
            e(0x7B, dst=10, src=1, off=-128 + offset)
    else:
        b(0x55, "error", dst=0, imm=0)  # nested callbacks cannot steal a frame
        for offset, saved in ((0, -120), (8, -112)):
            e(0x79, dst=3, src=6, off=offset)
            pointer(3)
            e(0x7B, dst=10, src=3, off=saved)
        read(-120, 24, -104)  # public file.private_data, not a private dereference
        lookup(file_objects, -104)
        b(0x15, "exit", dst=0, imm=0)
        e(0x61, dst=1, src=0)
        b(0x15, "exit", dst=1, imm=27)
        b(0x55, "error", dst=1, imm=3)
        e(0x79, dst=1, src=0)
        e(0x7B, dst=10, src=1, off=-96)  # whole original generation + phase
        e(0x79, dst=1, src=0, off=8)
        e(0x79, dst=2, src=10, off=-120)
        b(0x5D, "error", dst=1, src=2)
        read(-112, 88, -56)
        equal(-56, -120)
        read(-112, 16, -88)
        e(0x79, dst=3, src=10, off=-88)
        pointer(3)
        if context_objects is not None:
            context_check()
        lookup(objects, -112)
        b(0x15, "mapping-address-available", dst=0, imm=0)
        e(0x61, dst=1, src=0)
        b(0x55, "error", dst=1, imm=27)  # exact earlier callback return, not timeout
        p.label("mapping-address-available")
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-128)

    e(0x79, dst=1, src=10, off=-128)
    e(0x07, dst=1, imm=-1)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    lookup(rows, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    e(0x79, dst=1, src=10, off=-96)
    e(0x77, dst=1, imm=32)
    b(0x15, "error", dst=1, imm=0)
    b(0x25, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-52)
    if returning:
        e(0x61, dst=2, src=9)
        b(0x5D, "error", dst=1, src=2)
        e(0x61, dst=1, src=6)  # original int return, no firmware status inference
        e(0x63, dst=10, src=1, off=-48)
        if context_objects is not None:
            context_check()
            e(0x61, dst=1, src=10, off=-48)
        b(0x55, "failed", dst=1, imm=0)
        # Successful mmap can install ops/private data; entry values are not
        # expected to match them. file/mm and original NVFP stamp MUST match.
        read(-120, 24, -56)
        equal(-56, -104)
        for offset, saved in ((88, -120), (16, -88)):
            read(-112, offset, -56)
            equal(-56, saved)
        read(-112, 72, -72)
        read(-112, 96, -64)
        lookup(file_objects, -104)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        e(0x79, dst=1, src=8, off=8)
        e(0x79, dst=2, src=10, off=-120)
        b(0x5D, "error", dst=1, src=2)
        p.guard("error")
        e(0x79, dst=0, src=10, off=-96)
        e(0xBF, dst=1, src=0)
        e(0xDB, dst=8, src=1, imm=0xF1)  # exact stamp, not merely phase3
        e(0x79, dst=2, src=10, off=-96)
        b(0x5D, "error", dst=0, src=2)
        # Private map: whole mapping stamp, file, mm, NVFP, original stamp,
        # opaque ops/private, reserved. No backing identity is inferred.
        for offset, saved in ((8, -120), (16, -88), (24, -104), (32, -96), (40, -72), (48, -64)):
            e(0x79, dst=1, src=10, off=saved)
            e(0x7B, dst=10, src=1, off=-224 + offset)
        e(0x79, dst=1, src=10, off=-128)
        e(0x67, dst=1, imm=32)
        e(0x47, dst=1, imm=3)
        e(0x7B, dst=10, src=1, off=-224)
        e(0x7A, dst=10, off=-168, imm=0)
        lookup(objects, -112)
        b(0x15, "insert-mapping", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        e(0x61, dst=1, src=8)
        b(0x55, "error", dst=1, imm=27)
        e(0x79, dst=0, src=8)
        e(0x7B, dst=10, src=0, off=-40)
        e(0x79, dst=1, src=10, off=-224)
        e(0x07, dst=1, imm=-2)  # reserve new whole ordinal+phase1 before fields
        e(0xDB, dst=8, src=1, imm=0xF1)
        e(0x79, dst=2, src=10, off=-40)
        b(0x5D, "error", dst=0, src=2)
        for offset in range(8, 64, 8):
            e(0x79, dst=1, src=10, off=-224 + offset)
            e(0x7B, dst=8, src=1, off=offset)
        p.guard("error")
        e(0x79, dst=1, src=10, off=-224)
        e(0xBF, dst=0, src=1)
        e(0x07, dst=0, imm=-2)
        e(0x7B, dst=10, src=0, off=-40)
        e(0xDB, dst=8, src=1, imm=0xF1)
        e(0x79, dst=2, src=10, off=-40)
        b(0x5D, "error", dst=0, src=2)
        b(0x05, "mapping-published")
        p.label("insert-mapping")
        p.map(objects)
        p.address(2, -112)
        p.address(3, -224)
        e(0xB7, dst=4, imm=1)  # BPF_NOEXIST, no overwrite of a live identity
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        p.label("mapping-published")
        e(0xB7, dst=3, imm=1)  # every mapping remains explicitly unresolved
        for saved, bit in ((-64, 2), (-72, 4)):
            e(0x79, dst=1, src=10, off=saved)
            b(0x55, "nonnull" + str(bit), dst=1, imm=0)
            e(0x47, dst=3, imm=bit)
            p.label("nonnull" + str(bit))
        e(0x63, dst=9, src=3, off=20)
        e(0xB7, dst=8, imm=3)
        b(0x05, "publish")
        p.label("failed")
        e(0xB7, dst=8, imm=5)
        p.label("publish")
    else:
        e(0x63, dst=9, src=1)
        e(0xB7, dst=8, imm=1)
    p.guard("error")
    if context_objects is not None:
        e(0x79, dst=1, src=10, off=-80)
        e(0x77, dst=1, imm=32)
        e(0x63, dst=9, src=1, off=28 if returning else 24)
    e(0xB7, imm=1 if returning else 0)
    e(0xC3, dst=9, src=8, off=4, imm=0xF1)
    b(0x55, "error", dst=0, imm=1 if returning else 0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=8, imm=1)
    b(0x35, "error", dst=1, imm=LIMIT * 2)
    e(0x07, dst=1, imm=1)
    e(0x63, dst=9, src=1, off=12 if returning else 8)
    if returning:
        e(0x61, dst=1, src=10, off=-48)
        e(0x63, dst=9, src=1, off=16)
        p.map(threads)
        p.address(2, -16)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
    else:
        p.map(threads)
        p.address(2, -16)
        p.address(3, -128)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
    for offset, amount in ((24, 1), (16, -1)) if returning else ((16, 1),):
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
