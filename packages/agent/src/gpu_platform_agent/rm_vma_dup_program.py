"""Original vm_area_dup argument/return lineage, under the native admission.

LOCAL builder for the forthcoming JOINT callback/dup/free profile, not the old
callback profile. No loader, hook attachment, wire/source or release authority.
The shared clock belongs to that joint profile: old independent clock values
MUST NOT be joined. A returned child is provisional (phase5), not an open VMA,
verified backing or completed physical allocation. Addresses stay private.
"""

from gpu_platform_agent.rm_import_invocation_program import validate
from gpu_platform_agent.rm_vma_callback_program import OPEN_BASE, _VMAProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

LIMIT, DUP_BASE = 64, 131072
SYMBOL = b"vm_area_dup\0"
# Joint state: callback count/clock/pending/returned, dup count/pending/returned,
# free count/pending/returned and two reserved words. Only clock is shared.
SHAPES = ((1, 8, 88, LIMIT, 0), (2, 4, 96, 1, 0), (2, 4, 32, LIMIT, 0))
SHARED_MAPPING_SHAPE = (1, 8, 64, LIMIT * 3, 0)


def instructions(threads, counters, rows, mappings, scope, native, files, bindings, returning):
    check(type(returning) is bool)
    check(type(native) is type(files) is tuple and len(native) == len(files) == 3)
    validate((scope, *native, bindings), (threads, counters, rows, mappings, *files))
    p = _VMAProgram((scope, *native, bindings))
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.callback_init()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    # Node-global hook: ignore foreign entries and unmatched returns before
    # admission/public dereferences. Never discover/adopt a VMA by its fields.
    if returning:
        p.lookup(threads, -16)
        b(0x15, "exit", dst=0, imm=0)
        for offset in range(0, 88, 8):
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
        b(0x55, "error", dst=1, imm=3)
    else:
        e(0x61, dst=1, src=8)
        b(0x55, "error", dst=1, imm=3)
        for offset in range(0, 64, 8):
            e(0x79, dst=1, src=8, off=offset)
            e(0x7B, dst=10, src=1, off=-208 + offset)
        p.lookup(threads, -16)
        b(0x55, "error", dst=0, imm=0)
        for offset, saved in ((88, -200), (16, -192), (72, -168), (96, -160)):
            p.read(-216, offset, -56)
            p.same(-56, saved)
        p.read(-200, 24, -56)
        p.same(-56, -184)
        p.original_file(files[0])
        p.lookup(mappings, -216)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        p.match()
        p.stamp(3, 3)  # pin WHOLE original generation, not just phase3
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=32, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-224)
        e(0x7A, dst=10, off=-144, imm=3)

    e(0x79, dst=1, src=10, off=-224)
    e(0x07, dst=1, imm=-1)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    p.lookup(rows, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    e(0x79, dst=1, src=10, off=-176)
    e(0x77, dst=1, imm=32)
    b(0x15, "error", dst=1, imm=0)
    b(0x25, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-64)
    # Exact namespace comes from the original private mapping, never opaque
    # pointer equality or an ordinal comparison between independent tables.
    e(0x79, dst=1, src=10, off=-208)
    e(0x77, dst=1, imm=32)
    e(0x79, dst=2, src=10, off=-152)
    b(0x15, "parent-initial", dst=2, imm=0)
    b(0x15, "parent-open", dst=2, imm=1)
    b(0x55, "error", dst=2, imm=2)
    e(0x07, dst=1, imm=-DUP_BASE)
    b(0x05, "parent-initial")
    p.label("parent-open")
    e(0x07, dst=1, imm=-OPEN_BASE)
    p.label("parent-initial")
    b(0x15, "error", dst=1, imm=0)
    b(0x25, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-60)
    if returning:
        e(0x61, dst=1, src=9, off=4)
        b(0x55, "error", dst=1, imm=1)
        for offset, saved in ((0, -64), (16, -152), (20, -60)):
            e(0x61, dst=1, src=9, off=offset)
            e(0x61, dst=2, src=10, off=saved)
            b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=3, src=6)  # original pointer return, NOT an int status
        e(0x7A, dst=10, off=-48, imm=1)  # null return births NO child
        b(0x15, "returned", dst=3, imm=0)
        p.pointer(3)
        e(0x79, dst=1, src=10, off=-216)
        b(0x1D, "error", dst=3, src=1)
        e(0x7B, dst=10, src=3, off=-128)
        p.lookup(mappings, -216)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        p.match()
        p.stamp(3, 3)
        p.original_file(files[0])
        for offset, saved in ((88, -200), (72, -168), (96, -160)):
            p.read(-128, offset, -56)
            p.same(-56, saved)
        # Child mm may be assigned after vm_area_dup returns (e.g. fork).
        # Do NOT call that inherited value its eventual mm or task ownership.
        e(0x79, dst=1, src=10, off=-224)
        e(0x07, dst=1, imm=DUP_BASE)
        e(0x67, dst=1, imm=32)
        e(0x47, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-120)
        for offset, saved in ((8, -200), (24, -184), (32, -176), (40, -168), (48, -160)):
            e(0x79, dst=1, src=10, off=saved)
            e(0x7B, dst=10, src=1, off=-120 + offset)
        e(0x7A, dst=10, off=-104, imm=0)
        e(0x7A, dst=10, off=-64, imm=2)  # private origin=dup; safe file kept in row
        p.lookup(mappings, -128)
        b(0x15, "insert-child", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        e(0x61, dst=1, src=8)
        b(0x55, "error", dst=1, imm=27)
        e(0x79, dst=0, src=8)
        e(0x7B, dst=10, src=0, off=-40)
        e(0x79, dst=1, src=10, off=-120)
        e(0xDB, dst=8, src=1, imm=0xF1)
        e(0x79, dst=2, src=10, off=-40)
        b(0x5D, "error", dst=0, src=2)
        for offset in range(8, 64, 8):
            e(0x79, dst=1, src=10, off=-120 + offset)
            e(0x7B, dst=8, src=1, off=offset)
        b(0x05, "child-reserved")
        p.label("insert-child")
        p.map(mappings)
        p.address(2, -128)
        p.address(3, -120)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        p.label("child-reserved")
        p.lookup(mappings, -128)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        p.guard("error")
        e(0x79, dst=0, src=10, off=-120)
        e(0xBF, dst=1, src=0)
        e(0x07, dst=1, imm=4)
        e(0xDB, dst=8, src=1, imm=0xF1)
        e(0x79, dst=2, src=10, off=-120)
        b(0x5D, "error", dst=0, src=2)
        e(0x7A, dst=10, off=-48, imm=2)
        p.label("returned")
        e(0x61, dst=1, src=10, off=-48)
        e(0x63, dst=9, src=1, off=24)
    else:
        for offset, saved in ((0, -64), (16, -152), (20, -60)):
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
    for offset, amount in ((48, 1), (40, -1)) if returning else ((40, 1),):
        e(0xB7, dst=1, imm=amount)
        e(0xDB, dst=7, src=1, off=offset)
    return p.finish()
