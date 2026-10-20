"""Original successful open -> exact public nvfp final-free, never FD adoption.

Only prospective own-task births create private keys. Final-free callbacks may
run elsewhere but select ONLY an already observed live key. All pointer/file
values stay in private HASH maps; a returned free is not whole GPU/fence proof.
"""

import struct

from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.rm_task_generations_program import current_task
from gpu_platform_agent.runtime_rm_cleanup_probe import check

LIMIT = 64
SHAPES = ((1, 8, 16, 128, 0), (2, 4, 32, 1, 0), (2, 4, 16, LIMIT, 0))
SYMBOLS = {"open": b"nvidia_open\0", "free": b"nv_free_file_private.part.0\0"}


def instructions(threads, scope, native, shared, tasks, event, returning):
    check(event in SYMBOLS and type(returning) is bool)
    owned = (threads, *native, *shared, *tasks)
    check(all(type(f) is int and 0 <= f < 2**31 for f in owned))
    check(len(owned) == len(set(owned)))
    objects, counters, rows = shared
    p = _BoundImportProgram((scope, *native, tasks[2]))
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.callback_init()
    p.admit()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    p.map(counters)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=7, src=0)

    def lookup(fd, key):
        p.map(fd)
        p.address(2, key)
        e(0x85, imm=1)

    def pending(off, amount):
        e(0xB7, dst=1, imm=amount)
        e(0xDB, dst=7, src=1, off=off)

    def thread_insert():
        p.map(threads)
        p.address(2, -16)
        p.address(3, -96)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)

    def remove_thread():
        p.map(threads)
        p.address(2, -16)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)

    def clock(destination):
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=8, imm=1)
        e(0x07, dst=1, imm=1)
        e(0x63, dst=9, src=1, off=destination)

    if event == "open":
        e(0xB7, dst=1, imm=scope.level)
        e(0x85, imm=123)
        p.constant(1, scope.group_id)
        b(0x5D, "exit", dst=0, src=1)
        current_task(p, tasks, incarnations=True)
        if not returning:
            e(0x79, dst=1, src=6, off=8)  # original struct file *, not fd number
            b(0x15, "error", dst=1, imm=0)
            e(0x7B, dst=10, src=1, off=-96)
            e(0x57, dst=1, imm=7)
            b(0x55, "error", dst=1, imm=0)
            e(0x7A, dst=10, off=-88, imm=0)
            e(0x61, dst=1, src=10, off=-224)
            e(0x63, dst=10, src=1, off=-88)
            thread_insert()
            pending(16, 1)
        else:
            lookup(threads, -16)
            b(0x15, "error", dst=0, imm=0)
            e(0x79, dst=1, src=0, off=0)
            e(0x7B, dst=10, src=1, off=-96)
            e(0x61, dst=1, src=0, off=8)
            e(0x61, dst=2, src=10, off=-224)
            b(0x5D, "error", dst=1, src=2)
            remove_thread()
            pending(16, -1)
            e(0x61, dst=1, src=6, off=0)
            b(0x55, "exit", dst=1, imm=0)  # failed opens never publish a birth
            e(0x79, dst=3, src=10, off=-96)
            e(0x07, dst=3, imm=24)  # exact public BTF file.private_data
            p.address(1, -24)
            e(0xB7, dst=2, imm=8)
            e(0x85, imm=113)
            b(0x55, "error", dst=0, imm=0)
            e(0x79, dst=1, src=10, off=-24)
            b(0x15, "error", dst=1, imm=0)
            b(0x35, "error", dst=1, imm=-4095)
            e(0x57, dst=1, imm=7)
            b(0x55, "error", dst=1, imm=0)
            lookup(objects, -24)
            e(0x7B, dst=10, src=0, off=-104)
            b(0x15, "new-object", dst=0, imm=0)
            e(0x61, dst=1, src=0, off=0)
            b(0x55, "error", dst=1, imm=27)
            e(0x79, dst=1, src=0)
            e(0x7B, dst=10, src=1, off=-128)
            p.label("new-object")
            e(0xB7, dst=1, imm=1)
            e(0xDB, dst=7, src=1, off=0, imm=1)
            b(0x35, "error", dst=1, imm=LIMIT)
            e(0x63, dst=10, src=1, off=-4)
            e(0x07, dst=1, imm=1)
            e(0x63, dst=10, src=1, off=-84)
            e(0x62, dst=10, off=-88, imm=3)
            # New map key and original file pointer are PRIVATE.
            e(0x79, dst=1, src=10, off=-96)
            e(0x7B, dst=10, src=1, off=-80)
            e(0x79, dst=8, src=10, off=-104)
            b(0x55, "reuse-object", dst=8, imm=0)
            p.map(objects)
            p.address(2, -24)
            p.address(3, -88)
            e(0xB7, dst=4, imm=1)
            e(0x85, imm=2)
            b(0x55, "error", dst=0, imm=0)
            b(0x05, "birth-row")
            p.label("reuse-object")
            e(0x79, dst=0, src=10, off=-128)
            e(0x79, dst=1, src=10, off=-88)
            e(0xDB, dst=8, src=1, imm=0xF1)
            e(0x79, dst=1, src=10, off=-128)
            b(0x5D, "error", dst=0, src=1)
            e(0x79, dst=1, src=10, off=-80)
            e(0x7B, dst=8, src=1, off=8)
            p.label("birth-row")
            lookup(rows, -4)
            b(0x15, "error", dst=0, imm=0)
            e(0xBF, dst=9, src=0)
            for at in (0, 8):
                e(0x79, dst=1, src=9, off=at)
                b(0x55, "error", dst=1, imm=0)
            p.guard("error")
            e(0x61, dst=1, src=10, off=-224)
            e(0x63, dst=9, src=1)
            clock(8)
            e(0x62, dst=9, off=4, imm=3)
    else:
        if not returning:
            e(0x79, dst=1, src=6, off=0)  # original public nvlfp, no dereference
            e(0x7B, dst=10, src=1, off=-96)
            lookup(objects, -96)
            b(0x15, "exit", dst=0, imm=0)  # no birth, no late adoption
            e(0xBF, dst=8, src=0)
            e(0x61, dst=1, src=8)
            b(0x15, "exit", dst=1, imm=27)  # retired address reused elsewhere
            b(0x55, "error", dst=1, imm=3)
            e(0x79, dst=1, src=8)
            e(0x7B, dst=10, src=1, off=-88)
            thread_insert()
            pending(24, 1)
        else:
            lookup(threads, -16)
            b(0x15, "exit", dst=0, imm=0)
            e(0x79, dst=1, src=0)
            e(0x7B, dst=10, src=1, off=-96)
            e(0x79, dst=1, src=0, off=8)
            e(0x7B, dst=10, src=1, off=-88)
            lookup(objects, -96)
            b(0x15, "error", dst=0, imm=0)
            e(0xBF, dst=8, src=0)
            e(0x79, dst=1, src=8)
            e(0x79, dst=2, src=10, off=-88)
            e(0x07, dst=2, imm=4)  # original generation phase3 -> entered phase7
            b(0x5D, "error", dst=1, src=2)
            e(0x7B, dst=10, src=2, off=-88)
        # Whole original generation+phase, then its append-only row phase.
        e(0x79, dst=0, src=10, off=-88)
        e(0xBF, dst=1, src=0)
        e(0x07, dst=1, imm=20 if returning else 4)
        e(0xDB, dst=8, src=1, imm=0xF1)
        e(0x79, dst=1, src=10, off=-88)
        b(0x5D, "error", dst=0, src=1)
        e(0x61, dst=1, src=10, off=-84)
        e(0x07, dst=1, imm=-1)
        e(0x63, dst=10, src=1, off=-4)
        lookup(rows, -4)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        p.guard("error")
        e(0xB7, imm=7 if returning else 3)
        e(0xB7, dst=1, imm=27 if returning else 7)
        e(0xC3, dst=9, src=1, off=4, imm=0xF1)
        b(0x55, "error", dst=0, imm=7 if returning else 3)
        if returning:
            clock(12)
            remove_thread()
            pending(24, -1)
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


def bind(p, entry, objects):
    """Tag5 packs original live private generations in unused u32 halves."""
    e, b = p.emit, p.branch
    if entry:
        e(0x79, dst=1, src=10, off=-72)
    else:
        e(0x79, dst=1, src=10, off=-208)
        e(0x79, dst=1, src=1, off=24)
    e(0x7B, dst=10, src=1, off=-216)
    for label, pointer, destination in (("source", -216, 4), ("target", -192, 12 if entry else 28)):
        e(0xB7, dst=3, imm=0)
        e(0x79, dst=1, src=10, off=pointer)
        b(0x15, label + "-generation-done", dst=1, imm=0)
        p.map(objects)
        p.address(2, pointer)
        e(0x85, imm=1)
        e(0xB7, dst=3, imm=0)
        b(0x15, label + "-generation-done", dst=0, imm=0)
        e(0x61, dst=1, src=0)
        b(0x55, label + "-generation-done", dst=1, imm=3)
        e(0x61, dst=3, src=0, off=4)
        if label == "target":
            e(0x79, dst=1, src=0, off=8)
            e(0x79, dst=2, src=10, off=-184)
            b(0x5D, "error", dst=1, src=2)
        p.label(label + "-generation-done")
        if label == "source" and not entry:
            e(0x61, dst=1, src=9, off=destination)
            b(0x5D, "error", dst=1, src=3)
        else:
            e(0x63, dst=9, src=3, off=destination)


def origin(p, entry, active, objects):
    """Every original native call, including root allocation, to its born nvfp.

    Reserved native u32+120 stores only its private ordinal, +124 marks the
    explicit new layout. Original nvfp/gen are private active+64/+72, never Raw.
    """
    e, b = p.emit, p.branch
    e(0x7A, dst=10, off=-312, imm=0)
    if entry:
        e(0x79, dst=1, src=6, off=16)
        e(0x7B, dst=10, src=1, off=-320)
    else:
        p.map(active)
        p.address(2, -16)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        e(0x79, dst=1, src=0, off=64)
        e(0x7B, dst=10, src=1, off=-320)
        e(0x79, dst=1, src=0, off=72)
        e(0x7B, dst=10, src=1, off=-328)
    e(0xB7, dst=3, imm=0)
    e(0x79, dst=1, src=10, off=-320)
    b(0x15, "native-file-origin-selected", dst=1, imm=0)
    p.map(objects)
    p.address(2, -320)
    e(0x85, imm=1)
    e(0xB7, dst=3, imm=0)
    b(0x15, "native-file-origin-selected", dst=0, imm=0)
    e(0x61, dst=1, src=0)
    b(0x55, "native-file-origin-selected", dst=1, imm=3)
    e(0x61, dst=3, src=0, off=4)
    p.label("native-file-origin-selected")
    if entry:
        e(0x63, dst=10, src=3, off=-312)
        e(0x63, dst=9, src=3, off=120)
        e(0x62, dst=9, off=124, imm=1)
    else:
        e(0x61, dst=1, src=10, off=-328)
        b(0x5D, "error", dst=1, src=3)
        e(0x61, dst=1, src=9, off=120)
        b(0x5D, "error", dst=1, src=3)
        e(0x61, dst=1, src=9, off=124)
        b(0x55, "error", dst=1, imm=1)
