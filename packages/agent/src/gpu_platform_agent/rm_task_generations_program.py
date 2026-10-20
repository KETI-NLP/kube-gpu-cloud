"""Original initial-wake task identity -> native call ordinal, not PID adoption.

Fixed public current task pid/tgid/start_boottime only; pointers stay private.
One append-only 256-task map, same native admission/seal, no rearm or eviction.
"""

from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODE = "rm-native-task-generations"
LIMIT = 256
PID_OFFSET, START_OFFSET = 1904, 2256


def _lookup(p, fd, key):
    p.map(fd)
    p.address(2, key)
    p.emit(0x85, imm=1)


def current_task(p, binding, *, stack=-224, incarnations=False, missing="exit"):
    """Only a previously observed actual task + same exact start ns is selected."""
    check(stack in {-224, -336})
    check(type(incarnations) is bool)
    check(missing in {"exit", "error"})
    ordinal, index, pointer, started, observed, worker = (
        stack,
        stack - 4,
        stack - 16,
        stack - 24,
        stack - 32,
        stack - 40,
    )
    objects, rows, _ = binding
    e, b = p.emit, p.branch
    e(0x85, imm=35)  # get_current_task, private pointer only
    e(0x7B, dst=10, src=0, off=pointer)
    key = stack - 64 if incarnations else pointer
    if incarnations:
        e(0x7B, dst=10, src=0, off=key)
        e(0xBF, dst=3, src=0)
        e(0x07, dst=3, imm=START_OFFSET)
        p.address(1, key + 8)
        e(0xB7, dst=2, imm=8)
        e(0x85, imm=113)
        b(0x55, "error", dst=0, imm=0)
    _lookup(p, objects, key)
    b(0x15, missing, dst=0, imm=0)  # preexisting task is NOT adopted
    e(0x79, dst=1, src=0, off=0)
    b(0x15, "error", dst=1, imm=0)
    b(0x35, "error", dst=1, imm=LIMIT + 1)
    e(0x63, dst=10, src=1, off=ordinal)
    e(0x07, dst=1, imm=-1)
    e(0x63, dst=10, src=1, off=index)
    e(0x79, dst=1, src=0, off=8)
    e(0x7B, dst=10, src=1, off=started)
    e(0x79, dst=3, src=10, off=pointer)
    e(0x07, dst=3, imm=START_OFFSET)
    p.address(1, observed)
    e(0xB7, dst=2, imm=8)
    e(0x85, imm=113)
    b(0x55, "error", dst=0, imm=0)
    e(0x79, dst=1, src=10, off=started)
    e(0x79, dst=2, src=10, off=observed)
    b(0x5D, "error", dst=1, src=2)
    _lookup(p, rows, index)
    b(0x15, "error", dst=0, imm=0)
    e(0x79, dst=1, src=0, off=8)
    e(0x79, dst=2, src=10, off=started)
    b(0x5D, "error", dst=1, src=2)
    e(0x79, dst=1, src=0, off=0)
    e(0x7B, dst=10, src=1, off=worker)
    e(0x85, imm=14)
    e(0x79, dst=1, src=10, off=worker)
    b(0x5D, "error", dst=0, src=1)


def native_slot(p, binding, entry):
    """Publish/recheck the SAME initial-wake ordinal at entry AND return."""
    e, b = p.emit, p.branch
    _lookup(p, binding[2], -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=3, src=0)
    e(0x61, dst=1, src=10, off=-224)
    if entry:
        e(0xB7, imm=0)
        e(0xC3, dst=3, src=1, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
    else:
        e(0x61, dst=2, src=3, off=0)
        b(0x5D, "error", dst=1, src=2)


def instructions(
    state, objects, rows, scope, native, *, owner=None, incarnations=False, lineage=False
):
    check(type(incarnations) is bool and (not incarnations or owner is not None))
    check(type(lineage) is bool and (not lineage or incarnations and owner is not None))
    fds = (state, objects, rows, *native)
    check(len(native) == 3 and len(set(fds)) == len(fds))
    check(all(type(f) is int and 0 <= f < 2**31 for f in fds))
    p = _BoundImportProgram((scope, *native, rows))
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    p.callback_init()
    e(0x62, dst=10, off=-4, imm=0)
    _lookup(p, state, -4)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    if lineage:
        e(0x7A, dst=10, off=-328, imm=0)  # Trusted observer root, not a fake task row.
    if owner is not None:
        check(type(owner) is int and 1 < owner < 2**31)
        e(0x85, imm=14)
        e(0x77, imm=32)
        b(0x15, "root-selected", dst=0, imm=owner)
        e(0x85, imm=35)
        e(0x7B, dst=10, src=0, off=-240)
        if incarnations:
            e(0xBF, dst=3, src=0)
            e(0x07, dst=3, imm=START_OFFSET)
            p.address(1, -232)
            e(0xB7, dst=2, imm=8)
            e(0x85, imm=113)
            if lineage:
                b(0x15, "parent-start-read", dst=0, imm=0)
                p.admit()  # Unknown initiator read while armed is a Gap, not silent loss.
                b(0x05, "error")
                p.label("parent-start-read")
            else:
                b(0x55, "exit", dst=0, imm=0)
        _lookup(p, objects, -240)
        b(0x15, "exit", dst=0, imm=0)  # Foreign births do not enter native admission.
        p.label("root-selected")
    p.admit()
    if owner is None:
        e(0xB7, dst=1, imm=scope.level)
        e(0x85, imm=123)
        p.constant(1, scope.group_id)
        b(0x5D, "exit", dst=0, src=1)
    else:
        check(type(owner) is int and 1 < owner < 2**31)
        e(0x85, imm=14)
        e(0x77, imm=32)
        b(0x15, "owned-parent", dst=0, imm=owner)
        current_task(p, (objects, rows, 0), incarnations=incarnations)
        if lineage:
            e(0x61, dst=1, src=10, off=-224)
            e(0x7B, dst=10, src=1, off=-328)
        p.label("owned-parent")
    e(0x79, dst=8, src=6, off=0)
    b(0x15, "error", dst=8, imm=0)
    e(0x7B, dst=10, src=8, off=-16)
    for destination, offset in ((-128, PID_OFFSET), (-120, START_OFFSET)):
        e(0xBF, dst=3, src=8)
        e(0x07, dst=3, imm=offset)
        p.address(1, destination)
        e(0xB7, dst=2, imm=8)
        e(0x85, imm=113)
        b(0x55, "error", dst=0, imm=0)
    for offset in (-128, -124):
        e(0x61, dst=1, src=10, off=offset)
        b(0x15, "error", dst=1, imm=0)
        b(0x35, "error", dst=1, imm=2**31 - 1)
    e(0x79, dst=1, src=10, off=-120)
    b(0x15, "error", dst=1, imm=0)
    if incarnations:
        e(0x7B, dst=10, src=1, off=-24)
        e(0x7B, dst=10, src=8, off=-32)
    e(0xBF, dst=3, src=7)
    e(0x07, dst=3, imm=8)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=3, src=1, imm=1)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-200)
    e(0x07, dst=1, imm=1)
    e(0x7B, dst=10, src=1, off=-96)
    e(0x79, dst=1, src=10, off=-120)
    e(0x7B, dst=10, src=1, off=-88)
    p.map(objects)
    p.address(2, -32 if incarnations else -16)
    p.address(3, -96)
    e(0xB7, dst=4, imm=1)
    e(0x85, imm=2)
    b(0x55, "error", dst=0, imm=0)
    _lookup(p, rows, -200)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=3, src=0)
    e(0x79, dst=1, src=3, off=8)
    b(0x55, "error", dst=1, imm=0)
    if lineage:
        e(0x79, dst=1, src=3, off=16)
        b(0x55, "error", dst=1, imm=0)
        e(0x79, dst=1, src=10, off=-328)
        e(0x79, dst=2, src=10, off=-96)
        b(0x3D, "error", dst=1, src=2)  # Initiator must precede this original birth.
        e(0x7B, dst=3, src=1, off=16)
    e(0x79, dst=1, src=10, off=-120)
    e(0x7B, dst=3, src=1, off=8)
    e(0xB7, imm=0)
    e(0x79, dst=1, src=10, off=-128)
    e(0xDB, dst=3, src=1, imm=0xF1)
    b(0x55, "error", dst=0, imm=0)
    p.increment(16)
    b(0x05, "exit")
    return p.finish()
