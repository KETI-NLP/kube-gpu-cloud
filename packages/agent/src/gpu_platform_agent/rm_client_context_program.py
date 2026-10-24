"""Original RmClient assignment at qualified PUBLIC getter boundaries.

Never hook the protected constructor or export its pointer. Its two exact
public tail-call sites, original native/task slot and public C ABI must match.
Both stored fields are read at name entry AND return, after the PID store.
Nested unrelated calls are paired by depth, never mistaken for our return.
"""

import struct

from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.rm_task_generations_program import current_task, native_slot
from gpu_platform_agent.runtime_rm_cleanup_probe import check

KINDS = ("pid-return", "pid-entry", "name-return", "name-entry")
SYMBOLS = (b"os_get_current_process\0", b"os_get_current_process_name\0")
RETURN_OFFSETS = (0x84, 0xA4)
MARKER = 0xC1


def root(p, other):
    """Only public NVOS21/64 root requests, not every same-sized allocation."""
    e, b = p.emit, p.branch
    for at, value in ((32, 0x2B), (48, 0), (52, 0)):
        e(0x61, dst=1, src=9, off=at)
        b(0x55, other, dst=1, imm=value)
    e(0x61, dst=1, src=9, off=36)
    b(0x15, "context-root-32", dst=1, imm=32)
    b(0x55, other, dst=1, imm=48)
    e(0x61, dst=1, src=9, off=40)
    b(0x55, other, dst=1, imm=2)
    b(0x05, "context-root-class")
    p.label("context-root-32")
    e(0x61, dst=1, src=9, off=40)
    b(0x55, other, dst=1, imm=1)
    p.label("context-root-class")
    e(0x61, dst=1, src=9, off=60)
    for value in (0, 1, 0x41):
        b(0x15, "context-root-selected", dst=1, imm=value)
    b(0x05, other)
    p.label("context-root-selected")


def selected(p, objects):
    """Private -48 original pOSInfo -> live born ordinal, otherwise unknown0."""
    e, b = p.emit, p.branch
    p.map(objects)
    p.address(2, -48)
    e(0x85, imm=1)
    e(0xB7, dst=3, imm=0)
    b(0x15, "context-OS-selected", dst=0, imm=0)
    e(0x61, dst=1, src=0)
    b(0x55, "context-OS-selected", dst=1, imm=3)
    e(0x61, dst=3, src=0, off=4)
    b(0x15, "error", dst=3, imm=0)
    b(0x35, "error", dst=3, imm=65)
    p.label("context-OS-selected")


def instructions(scope, native, tasks, objects, kind, returns, *, storage_binding=None):
    check(kind in KINDS and type(returns) is tuple and len(returns) == 2)
    check(all(type(v) is int and 2**32 <= v < 2**64 and v % 4 == 0 for v in returns))
    owned = (*native, *tasks, objects)
    check(all(type(f) is int and 0 <= f < 2**31 for f in owned))
    check(len(set(owned)) == len(owned))
    if storage_binding is not None:
        from gpu_platform_agent.rm_client_storage_program import binding

        binding(storage_binding, owned, size=4)
    p = _BoundImportProgram((scope, *native, tasks[2]))
    e, b = p.emit, p.branch
    returning, name = kind.endswith("return"), kind.startswith("name")
    depth, chosen = (120, 124) if name else (112, 116)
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
    root(p, "exit")
    # Depth covers ALL same-function calls while our root is active, including
    # unrelated interrupt/nested calls whose original LR must NOT be selected.
    if not returning:
        e(0xB7, dst=1, imm=1)
        e(0xC3, dst=8, src=1, off=depth, imm=1)
        b(0x35, "error", dst=1, imm=8)
        e(0x07, dst=1, imm=1)
        e(0x63, dst=10, src=1, off=-24)
        e(0x79, dst=1, src=6, off=30 * 8)
        p.constant(2, returns[1 if name else 0])
        b(0x5D, "exit", dst=1, src=2)
        e(0xB7, imm=0)
        e(0x61, dst=1, src=10, off=-24)
        e(0xC3, dst=8, src=1, off=chosen, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
    else:
        e(0x61, dst=1, src=8, off=depth)
        b(0x15, "exit", dst=1, imm=0)
        b(0x35, "error", dst=1, imm=9)
        e(0x61, dst=2, src=8, off=chosen)
        b(0x5D, "context-pop", dst=1, src=2)
        e(0x63, dst=10, src=1, off=-24)
    before, after = ((3, 7) if name else (0, 1)) if not returning else ((7, 15) if name else (1, 3))
    e(0xB7, imm=before)
    e(0xB7, dst=1, imm=after)
    e(0xC3, dst=8, src=1, off=92, imm=0xF1)
    b(0x55, "error", dst=0, imm=before)
    if not name and not returning:
        e(0x79, dst=1, src=6, off=19 * 8)  # exact caller-held original RmClient
        b(0x15, "error", dst=1, imm=0)
        b(0x35, "error", dst=1, imm=-4095)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=7)
        b(0x55, "error", dst=2, imm=0)
        e(0x7B, dst=8, src=1, off=80)
    elif not name:
        e(0x61, dst=1, src=6)
        e(0x79, dst=2, src=10, off=-16)
        e(0x77, dst=2, imm=32)
        b(0x5D, "error", dst=1, src=2)
        b(0x15, "error", dst=1, imm=0)
        e(0x63, dst=8, src=1, off=88)
    else:
        if not returning:
            e(0x79, dst=1, src=8, off=80)
            e(0x79, dst=2, src=6, off=23 * 8)
            b(0x5D, "error", dst=1, src=2)
            e(0x07, dst=1, imm=416)
            e(0x79, dst=2, src=6)
            b(0x5D, "error", dst=1, src=2)
            e(0x79, dst=1, src=6, off=8)
            b(0x55, "error", dst=1, imm=100)
        for target, count, offset in ((-56, 4, 280), (-48, 8, 400)):
            e(0x79, dst=3, src=8, off=80)
            e(0x07, dst=3, imm=offset)
            p.address(1, target)
            e(0xB7, dst=2, imm=count)
            e(0x85, imm=113)
            b(0x55, "error", dst=0, imm=0)
        e(0x61, dst=1, src=10, off=-56)
        e(0x61, dst=2, src=8, off=88)
        b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=1, src=10, off=-48)
        b(0x15, "error", dst=1, imm=0)
        b(0x35, "error", dst=1, imm=-4095)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=7)
        b(0x55, "error", dst=2, imm=0)
        if not returning:
            e(0x7B, dst=8, src=1, off=104)
            e(0x79, dst=2, src=8, off=64)
            e(0xB7, dst=3, imm=32)
            b(0x5D, "context-route", dst=1, src=2)
            e(0xB7, dst=3, imm=16)
            p.label("context-route")
            e(0x63, dst=8, src=3, off=100)
        else:
            e(0x79, dst=2, src=8, off=104)
            b(0x5D, "error", dst=1, src=2)
        selected(p, objects)
        if not returning:
            e(0x63, dst=8, src=3, off=96)
        else:
            e(0x61, dst=1, src=8, off=96)
            b(0x5D, "error", dst=1, src=3)
    if returning:
        e(0x61, dst=0, src=10, off=-24)
        e(0xB7, dst=1, imm=0)
        e(0xC3, dst=8, src=1, off=chosen, imm=0xF1)
        e(0x61, dst=1, src=10, off=-24)
        b(0x5D, "error", dst=0, src=1)
        if name and storage_binding is not None:
            from gpu_platform_agent.rm_client_storage_program import publish

            publish(p, storage_binding)
        p.label("context-pop")
        e(0xB7, dst=1, imm=-1)
        e(0xC3, dst=8, src=1, off=depth)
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


def finish(p, active, objects):
    """Run ONLY after original private source revalidation, before publication."""
    e, b = p.emit, p.branch
    p.map(active)
    p.address(2, -16)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=8, src=0)
    for at in (112, 120):
        e(0x79, dst=1, src=8, off=at)
        b(0x55, "error", dst=1, imm=0)
    root(p, "context-no-root")
    e(0x61, dst=1, src=8, off=92)
    b(0x15, "context-complete", dst=1, imm=15)
    b(0x55, "error", dst=1, imm=0)
    # A failed root may stop before construction; success may NEVER guess PID.
    for at in (-104, -100):
        e(0x61, dst=1, src=10, off=at)
        b(0x55, "context-no-root", dst=1, imm=0)
    b(0x05, "error")
    p.label("context-complete")
    e(0x79, dst=1, src=8, off=104)
    e(0x7B, dst=10, src=1, off=-48)
    selected(p, objects)
    e(0x61, dst=1, src=8, off=96)
    b(0x5D, "error", dst=1, src=3)
    b(0x05, "context-publish")
    p.label("context-no-root")
    for at in (80, 88, 96, 104):
        e(0x79, dst=1, src=8, off=at)
        b(0x55, "error", dst=1, imm=0)
    p.label("context-publish")
    e(0x61, dst=1, src=9, off=120)
    e(0x61, dst=2, src=8, off=96)
    e(0x67, dst=2, imm=8)
    e(0x0F, dst=1, src=2)
    e(0x61, dst=2, src=8, off=92)
    e(0x61, dst=3, src=8, off=100)
    e(0x0F, dst=2, src=3)
    e(0x67, dst=2, imm=16)
    e(0x0F, dst=1, src=2)
    p.constant(2, MARKER << 24)
    e(0x0F, dst=1, src=2)
    e(0x63, dst=9, src=1, off=120)
    e(0x61, dst=1, src=8, off=88)
    e(0x63, dst=9, src=1, off=124)
