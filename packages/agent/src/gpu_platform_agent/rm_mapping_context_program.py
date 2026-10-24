"""Prospective setter/resolver bytecode; not installed or physical authority.

Reuse original typed allocation/file maps and native seal admission. Read only
the resolver's retained file output/public private_data, never after put. All
opaque values stay in private maps. No wire/profile, loader or accounting yet.
"""

import struct

from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.rm_task_generations_program import current_task
from gpu_platform_agent.runtime_rm_cleanup_probe import check

LIMIT = 64
SYMBOLS = {"setter": b"nv_add_mapping_context_to_file\0", "resolver": b"nv_get_file_private\0"}
SHAPES = ((1, 8, 104, LIMIT, 0), (1, 8, 64, LIMIT, 0), (2, 4, 32, 1, 0), (2, 4, 48, LIMIT, 0))


def instructions(
    threads, objects, counters, rows, scope, native, resources, files, tasks, event, returning
):
    check(event in SYMBOLS and type(returning) is bool)
    check(
        type(native) is type(resources) is type(files) is type(tasks) is tuple
        and len(native) == len(resources) == len(files) == len(tasks) == 3
    )
    owned = (threads, objects, counters, rows, *native, *resources, *files, *tasks)
    check(
        all(type(fd) is int and 0 <= fd < 2**31 for fd in owned) and len(set(owned)) == len(owned)
    )
    p = _BoundImportProgram((scope, *native, tasks[2]))
    e, b = p.emit, p.branch
    file_objects, _, file_rows = files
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

    def read(pointer, offset, destination):
        e(0x79, dst=3, src=10, off=pointer)
        b(0x15, "error", dst=3, imm=0)
        e(0x07, dst=3, imm=offset)
        p.address(1, destination)
        e(0xB7, dst=2, imm=8)
        e(0x85, imm=113)
        b(0x55, "error", dst=0, imm=0)

    def equals(left, right):
        e(0x79, dst=1, src=10, off=left)
        e(0x79, dst=2, src=10, off=right)
        b(0x5D, "error", dst=1, src=2)

    def clock(destination):
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=8, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT * 3)
        e(0x07, dst=1, imm=1)
        e(0x63, dst=8, src=1, off=destination)

    def exact_allocation():
        # Original frame stamp and type, never discover an allocation at RETURN.
        e(0x79, dst=1, src=10, off=-184)
        b(0x15, "allocation-checked", dst=1, imm=0)
        for kind, fd in enumerate(resources, 1):
            b(0x55, "allocation-next-" + str(kind), dst=1, imm=kind)
            lookup(fd, -200)
            b(0x15, "error", dst=0, imm=0)
            e(0x79, dst=1, src=0)
            e(0x79, dst=2, src=10, off=-192)
            b(0x5D, "error", dst=1, src=2)
            e(0xBF, dst=3, src=0)
            e(0xBF, dst=0, src=1)
            e(0xDB, dst=3, src=1, imm=0xF1)
            b(0x5D, "error", dst=0, src=2)
            b(0x05, "allocation-checked")
            p.label("allocation-next-" + str(kind))
        b(0x05, "error")
        p.label("allocation-checked")

    lookup(counters, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    lookup(threads, -16)
    if event == "setter" and not returning:
        b(0x55, "error", dst=0, imm=0)
        e(0xB7, dst=1, imm=scope.level)
        e(0x85, imm=123)
        p.constant(1, scope.group_id)
        b(0x5D, "exit", dst=0, src=1)
        current_task(p, tasks, stack=-336, incarnations=True)
        for off in range(-208, -104, 8):
            e(0x7A, dst=10, off=off, imm=0)
        e(0x61, dst=1, src=10, off=-336)
        e(0x7B, dst=10, src=1, off=-112)
        e(0x79, dst=1, src=6, off=24)
        e(0x7B, dst=10, src=1, off=-200)
        e(0x79, dst=1, src=6, off=32)
        e(0x7B, dst=10, src=1, off=-176)
        e(0x61, dst=1, src=6, off=40)
        e(0x7B, dst=10, src=1, off=-168)
        for kind, fd in enumerate(resources, 1):
            lookup(fd, -200)
            b(0x15, "entry-next-" + str(kind), dst=0, imm=0)
            e(0x79, dst=1, src=0)
            e(0xBF, dst=2, src=1)
            e(0x57, dst=2, imm=15)
            b(0x55, "entry-next-" + str(kind), dst=2, imm=1)
            e(0x79, dst=2, src=10, off=-184)
            b(0x55, "error", dst=2, imm=0)
            e(0x7B, dst=10, src=1, off=-192)
            e(0x7A, dst=10, off=-184, imm=kind)
            p.label("entry-next-" + str(kind))
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-208)
    else:
        b(0x15, "exit", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        for off in range(0, 104, 8):
            e(0x79, dst=1, src=9, off=off)
            e(0x7B, dst=10, src=1, off=-208 + off)
        current_task(p, tasks, stack=-336, incarnations=True, missing="error")
        e(0x61, dst=1, src=10, off=-336)
        e(0x79, dst=2, src=10, off=-112)
        b(0x5D, "error", dst=1, src=2)
    e(0x79, dst=1, src=10, off=-208)
    e(0x07, dst=1, imm=-1)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    lookup(rows, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=8, src=0)

    if event == "resolver":
        e(0x79, dst=1, src=9, off=88)
        b(0x55, "error", dst=1, imm=1 if returning else 0)
        if not returning:
            e(0x61, dst=1, src=6)
            e(0x79, dst=2, src=9, off=40)
            b(0x5D, "error", dst=1, src=2)
            e(0x79, dst=1, src=6, off=16)
            b(0x15, "error", dst=1, imm=0)
            e(0x7B, dst=9, src=1, off=48)
            e(0x61, dst=1, src=6, off=8)
            e(0x57, dst=1, imm=255)
            e(0x7B, dst=9, src=1, off=56)
            p.guard("error")
            e(0xB7, imm=0)
            e(0xB7, dst=1, imm=1)
            e(0xDB, dst=9, src=1, off=88, imm=0xF1)
            b(0x55, "error", dst=0, imm=0)
            e(0x79, dst=1, src=9, off=56)
            e(0xB7, dst=2, imm=1)
            b(0x15, "resolver-control-published", dst=1, imm=0)
            e(0xB7, dst=2, imm=2)
            p.label("resolver-control-published")
            e(0x63, dst=8, src=2, off=44)
        else:
            exact_allocation()
            e(0x79, dst=1, src=6)
            e(0x7B, dst=10, src=1, off=-144)
            b(0x15, "resolver-unresolved", dst=1, imm=0)
            read(-160, 0, -136)  # retained struct file*, not numeric fd lookup
            read(-136, 24, -224)  # public BTF file.private_data while fget held
            equals(-224, -144)
            lookup(file_objects, -144)
            b(0x15, "resolver-unresolved", dst=0, imm=0)
            e(0x61, dst=1, src=0)
            b(0x55, "error", dst=1, imm=3)
            e(0x79, dst=1, src=0, off=8)
            e(0x7B, dst=10, src=1, off=-224)
            equals(-224, -136)
            e(0x79, dst=1, src=0)
            e(0x7B, dst=9, src=1, off=80)
            e(0x77, dst=1, imm=32)
            e(0x63, dst=8, src=1, off=8)
            for saved, off in ((-144, 64), (-136, 72)):
                e(0x79, dst=1, src=10, off=saved)
                e(0x7B, dst=9, src=1, off=off)
            p.label("resolver-unresolved")
            p.guard("error")
            e(0xB7, imm=1)
            e(0xB7, dst=1, imm=2)
            e(0xDB, dst=9, src=1, off=88, imm=0xF1)
            b(0x55, "error", dst=0, imm=1)
            clock(24)
        # Fall through to the common exit jump below. An extra unconditional
        # jump here made that common instruction unreachable in BOTH resolver
        # programs; the kernel CFG verifier rejects it before type checking.
    elif not returning:
        p.guard("error")
        e(0xB7, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xC3, dst=8, src=1, off=4, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
        e(0x79, dst=1, src=10, off=-208)
        e(0x63, dst=8, src=1)
        for saved, off, shift in ((-184, 12, 0), (-192, 16, 4), (-112, 40, 0)):
            e(0x79, dst=1, src=10, off=saved)
            if shift:
                e(0x77, dst=1, imm=shift)
            e(0x63, dst=8, src=1, off=off)
        clock(20)
        p.map(threads)
        p.address(2, -16)
        p.address(3, -208)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=16)
    else:
        exact_allocation()
        # Failure is still an observed setter RETURN, not permission to erase
        # an absent nested resolver return from this original frame.
        e(0x79, dst=1, src=9, off=88)
        b(0x55, "error", dst=1, imm=2)
        e(0x61, dst=1, src=6)
        e(0x63, dst=8, src=1, off=32)
        b(0x55, "setter-failed", dst=1, imm=0)
        # Successful setter without supported provenance stays unresolved.
        e(0xB7, dst=3, imm=0)
        for saved, bit in ((-184, 1), (-128, 2), (-152, 4)):
            e(0x79, dst=1, src=10, off=saved)
            b(0x55, "present-" + str(bit), dst=1, imm=0)
            e(0x47, dst=3, imm=bit)
            p.label("present-" + str(bit))
        e(0x63, dst=8, src=3, off=36)
        b(0x55, "setter-unresolved", dst=3, imm=0)
        lookup(file_objects, -144)
        b(0x15, "error", dst=0, imm=0)
        e(0x79, dst=1, src=0)
        e(0x79, dst=2, src=10, off=-128)
        b(0x5D, "error", dst=1, src=2)
        e(0xBF, dst=3, src=0)
        e(0xBF, dst=0, src=1)
        e(0xDB, dst=3, src=1, imm=0xF1)
        b(0x5D, "error", dst=0, src=2)
        # No dereference of file or NVFP after nv_put_file_private.
        p.guard("error")
        lookup(objects, -144)
        e(0x7B, dst=10, src=0, off=-216)
        b(0x15, "context-slot-available", dst=0, imm=0)
        e(0x79, dst=1, src=0)
        e(0x7B, dst=10, src=1, off=-296)
        e(0x61, dst=2, src=0)
        b(0x55, "error", dst=2, imm=3)
        e(0x79, dst=1, src=0, off=40)
        e(0x79, dst=2, src=10, off=-128)
        b(0x1D, "error", dst=1, src=2)  # same original file context stays live
        e(0xBF, dst=2, src=1)
        e(0x67, dst=2, imm=32)
        e(0x77, dst=2, imm=32)
        b(0x55, "error", dst=2, imm=3)
        e(0x77, dst=1, imm=32)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x63, dst=10, src=1, off=-4)
        lookup(file_rows, -4)
        b(0x15, "error", dst=0, imm=0)
        e(0x61, dst=1, src=0, off=4)
        b(0x55, "error", dst=1, imm=27)  # exact original final-free RETURN
        p.label("context-slot-available")
        for off, saved in ((8, -200), (16, -192), (24, -184), (32, -136), (40, -128), (48, -176)):
            e(0x79, dst=1, src=10, off=saved)
            e(0x7B, dst=10, src=1, off=-288 + off)
        e(0x79, dst=1, src=10, off=-208)
        e(0x67, dst=1, imm=32)
        e(0x47, dst=1, imm=3)
        e(0x7B, dst=10, src=1, off=-288)
        e(0x7A, dst=10, off=-232, imm=0)
        e(0x79, dst=9, src=10, off=-216)
        b(0x15, "context-first-insert", dst=9, imm=0)
        p.guard("error")
        e(0x79, dst=0, src=10, off=-296)
        e(0x79, dst=1, src=10, off=-288)
        e(0x07, dst=1, imm=-2)
        e(0xDB, dst=9, src=1, imm=0xF1)
        e(0x79, dst=1, src=10, off=-296)
        b(0x5D, "error", dst=0, src=1)
        for off in range(8, 64, 8):
            e(0x79, dst=1, src=10, off=-288 + off)
            e(0x7B, dst=9, src=1, off=off)
        p.guard("error")
        e(0x79, dst=1, src=10, off=-288)
        e(0xBF, dst=0, src=1)
        e(0x07, dst=0, imm=-2)
        e(0xDB, dst=9, src=1, imm=0xF1)
        e(0x79, dst=1, src=10, off=-288)
        e(0x07, dst=1, imm=-2)
        b(0x5D, "error", dst=0, src=1)
        b(0x05, "context-published")
        p.label("context-first-insert")
        p.map(objects)
        p.address(2, -144)
        p.address(3, -288)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        p.label("context-published")
        p.label("setter-unresolved")
        e(0xB7, dst=2, imm=3)
        b(0x05, "setter-publish")
        p.label("setter-failed")
        e(0xB7, dst=2, imm=5)
        p.label("setter-publish")
        e(0x7B, dst=10, src=2, off=-296)
        p.guard("error")
        e(0x79, dst=2, src=10, off=-296)
        e(0xB7, imm=1)
        e(0xC3, dst=8, src=2, off=4, imm=0xF1)
        b(0x55, "error", dst=0, imm=1)
        for saved, off, shift in ((-128, 8, 32), (-184, 12, 0), (-192, 16, 4)):
            e(0x79, dst=1, src=10, off=saved)
            if shift:
                e(0x77, dst=1, imm=shift)
            e(0x63, dst=8, src=1, off=off)
        e(0x61, dst=1, src=10, off=-112)
        e(0x63, dst=8, src=1, off=40)
        clock(28)
        p.map(threads)
        p.address(2, -16)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
        for off, amount in ((16, -1), (24, 1)):
            e(0xB7, dst=1, imm=amount)
            e(0xDB, dst=7, src=1, off=off)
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
