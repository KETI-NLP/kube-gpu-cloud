"""Original VMA object retirement in the forthcoming JOINT profile only.

A verified joint close-return (phase19), or unopened provisional duplicate
(phase5), may enter vm_area_free. Keep the original WHOLE stamp until the
matching original return; never dereference a freed VMA. This is not backing,
GSP completion, allocation return or fence authority. Local builder only.
"""

from gpu_platform_agent.rm_import_invocation_program import validate
from gpu_platform_agent.rm_vma_callback_program import OPEN_BASE, _VMAProgram
from gpu_platform_agent.rm_vma_dup_program import DUP_BASE, LIMIT
from gpu_platform_agent.runtime_rm_cleanup_probe import check

SYMBOL = b"vm_area_free\0"
SHAPES = ((1, 8, 96, LIMIT, 0), (2, 4, 96, 1, 0), (2, 4, 32, LIMIT, 0))


def instructions(threads, counters, rows, mappings, scope, native, bindings, returning):
    check(type(returning) is bool and type(native) is tuple and len(native) == 3)
    validate((scope, *native, bindings), (threads, counters, rows, mappings))
    p = _VMAProgram((scope, *native, bindings))
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.callback_init()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    if returning:
        p.lookup(threads, -16)
        b(0x15, "exit", dst=0, imm=0)
        for offset in range(0, 96, 8):
            e(0x79, dst=1, src=0, off=offset)
            e(0x7B, dst=10, src=1, off=-224 + offset)
    else:
        e(0x79, dst=1, src=6)
        e(0x7B, dst=10, src=1, off=-216)
        p.lookup(mappings, -216)
        b(0x15, "exit", dst=0, imm=0)
        e(0x61, dst=1, src=0)
        b(0x15, "exit", dst=1, imm=27)
        e(0xBF, dst=8, src=0)
    p.admit()
    p.lookup(counters, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    if returning:
        e(0x79, dst=1, src=10, off=-144)
        b(0x55, "error", dst=1, imm=4)
    else:
        p.lookup(threads, -16)
        b(0x55, "error", dst=0, imm=0)
        for offset in range(0, 64, 8):
            e(0x79, dst=1, src=8, off=offset)
            e(0x7B, dst=10, src=1, off=-208 + offset)
        e(0x61, dst=1, src=8)
        e(0x7B, dst=10, src=1, off=-136)
        b(0x15, "closed", dst=1, imm=19)
        b(0x55, "error", dst=1, imm=5)
        e(0x79, dst=1, src=8, off=56)
        b(0x55, "error", dst=1, imm=2)
        p.label("closed")
        p.match()
        e(0x79, dst=1, src=10, off=-136)
        b(0x15, "reserve-closed", dst=1, imm=19)
        p.stamp(5, 23)
        b(0x05, "reserved")
        p.label("reserve-closed")
        p.stamp(19, 23)
        p.label("reserved")
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=56, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-224)
        e(0x7A, dst=10, off=-144, imm=4)
    e(0x79, dst=1, src=10, off=-224)
    e(0x07, dst=1, imm=-1)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    p.lookup(rows, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    e(0x61, dst=1, src=10, off=-176)
    b(0x55, "error", dst=1, imm=3)
    e(0x79, dst=1, src=10, off=-176)
    e(0x77, dst=1, imm=32)
    b(0x15, "error", dst=1, imm=0)
    b(0x25, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-64)
    e(0x79, dst=1, src=10, off=-208)
    e(0x77, dst=1, imm=32)
    e(0x79, dst=2, src=10, off=-152)
    b(0x15, "initial", dst=2, imm=0)
    b(0x15, "opened", dst=2, imm=1)
    b(0x55, "error", dst=2, imm=2)
    e(0x07, dst=1, imm=-DUP_BASE)
    b(0x05, "initial")
    p.label("opened")
    e(0x07, dst=1, imm=-OPEN_BASE)
    p.label("initial")
    b(0x15, "error", dst=1, imm=0)
    b(0x25, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-60)
    if returning:
        e(0x61, dst=1, src=9, off=4)
        b(0x55, "error", dst=1, imm=1)
        for offset, saved in ((0, -64), (16, -152), (20, -60), (24, -136)):
            e(0x61, dst=1, src=9, off=offset)
            e(0x61, dst=2, src=10, off=saved)
            b(0x5D, "error", dst=1, src=2)
        p.lookup(mappings, -216)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        p.match()
        p.stamp(23, 27)
    else:
        for offset, saved in ((0, -64), (16, -152), (20, -60), (24, -136)):
            e(0x61, dst=1, src=10, off=saved)
            e(0x63, dst=9, src=1, off=offset)
    p.guard("error")
    e(0xB7, imm=1 if returning else 0)
    e(0xB7, dst=1, imm=3 if returning else 1)
    e(0xC3, dst=9, src=1, off=4, imm=0xF1)
    b(0x55, "error", dst=0, imm=1 if returning else 0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=8, imm=1)
    b(0x35, "error", dst=1, imm=LIMIT * 6)
    e(0x07, dst=1, imm=1)
    e(0x63, dst=9, src=1, off=12 if returning else 8)
    p.map(threads)
    p.address(2, -16)
    if returning:
        e(0x85, imm=3)
    else:
        p.address(3, -224)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
    b(0x55, "error", dst=0, imm=0)
    for offset, amount in ((72, 1), (64, -1)) if returning else ((64, 1),):
        e(0xB7, dst=1, imm=amount)
        e(0xDB, dst=7, src=1, off=offset)
    return p.finish()
