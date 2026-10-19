"""Observed storage incarnations, never firmware success/end/fence authority.

Same seven hooks as queue-window. MQI registers are PRIVATE keys only. The
global callbacks use no PID/cgroup filter, payload reads or address export.
Each successful state CAS carries its immutable birth-event token, not time.
"""

import struct

from gpu_platform_agent import rm_dispatch_history as history
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent.gsp_free_copy_program import _CopyProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

LIMIT = 64
RECORD_BYTES = 64
FRAME_BYTES = 32 + LIMIT * RECORD_BYTES + 32
COLLECTION, WORKING, RETIRED, DEAD, SHARED = 1, 2, 3, 4, 5
BAD, UNKNOWN, CONFLICT = 1, 2, 4
SHAPES = (
    (2, 4, 32, 1, 0),
    (2, 4, 64, 64, 0),
    (2, 4, 8, 128, 0),
    (2, 4, 32, 128, 0),
    (2, 4, 16, 128, 0),
)
# kind -> (caller index, continuation, MQI register, collection-to-MQI delta)
SITES = (
    (0, 68, 0, 32),
    (0, 460, 23, 0),
    (0, 576, 23, 0),
    (0, 1164, 23, 0),
    (1, 40, 20, 32),
    (1, 124, 20, 32),
    (2, 356, 19, 0),
)


def stamp(p, maps, qid_at, index_at, word_at, phase_at, scratch):
    """One immutable slot annotation; zero word explicitly means borrowed.

    CAS admission precedes the word write; CAS publication follows it. Never
    overwrite a published word, even if a callback is erroneously repeated.
    Preserve r6/r7/r9, original index and source/native clock.
    """
    e, b = p.emit, p.branch
    e(0x79, dst=1, src=10, off=qid_at)
    b(0x15, "error", dst=1, imm=0)
    b(0x25, "error", dst=1, imm=128)
    e(0x07, dst=1, imm=-1)
    e(0x63, dst=10, src=1, off=scratch)
    p.map(maps[0])
    p.address(2, scratch)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0x79, dst=1, src=0)
    e(0x7B, dst=10, src=1, off=scratch - 8)
    p.map(maps[1])
    p.address(2, index_at)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=8, src=0)
    e(0xB7, imm=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=8, src=1, off=phase_at, imm=0xF1)
    b(0x55, "error", dst=0, imm=0)
    e(0x79, dst=1, src=10, off=scratch - 8)
    e(0x7B, dst=8, src=1, off=word_at)
    e(0xB7, imm=1)
    e(0xB7, dst=1, imm=2)
    e(0xDB, dst=8, src=1, off=phase_at, imm=0xF1)
    b(0x55, "error", dst=0, imm=1)


def instructions(master_fd, identity_maps, life_maps, scope, targets, kind):
    from gpu_platform_agent.rm_gsp_call_copies import _queue_identity

    check(type(scope) is windows.Scope and kind in {"queue-memset", "queue-free"})
    check(type(identity_maps) is tuple and len(identity_maps) == 2)
    check(type(life_maps) is tuple and len(life_maps) == 3)
    fds = (master_fd, *identity_maps, *life_maps)
    check(len(set(fds)) == 6 and all(type(fd) is int and 0 <= fd < 2**31 for fd in fds))
    check(type(targets) is tuple and len(targets) == len(set(targets)) == 3)
    check(all(type(v) is int and 2**32 <= v < 2**64 - 2048 and v % 4 == 0 for v in targets))
    header, records, states = life_maps
    p = _CopyProgram()
    e, b = p.emit, p.branch

    def lookup(fd, at):
        p.map(fd)
        p.address(2, at)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)

    e(0xBF, dst=6, src=1)
    e(0x7A, dst=10, off=-16, imm=0)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(master_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "return", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    history._guard(p, scope)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=32)
    e(0x7A, dst=10, off=-16, imm=1)
    history._guard(p, scope)
    e(0x79, dst=8, src=6, off=30 * 8)
    selected = range(3) if kind == "queue-memset" else range(3, 7)
    for i in selected:
        caller, at, _, _ = SITES[i]
        p.constant(1, targets[caller] + at)
        b(0x1D, f"site-{i}", dst=8, src=1)
    b(0x05, "exit")
    for i in selected:
        _, _, register, delta = SITES[i]
        p.label(f"site-{i}")
        e(0x7A, dst=10, off=-24, imm=i + 1)
        e(0x79, dst=1, src=6, off=register * 8)
        if delta:
            # Reject zero, underflow and overflow BEFORE collection+32.
            p.constant(2, 2**32)
            b(0xAD, "error", dst=1, src=2)
            p.constant(2, 2**64 - 32)
            b(0x3D, "error", dst=1, src=2)
            e(0x07, dst=1, imm=delta)
        b(0x05, "selected")
    p.label("selected")
    _queue_identity(p, *identity_maps)
    lookup(header, -4)
    e(0xBF, dst=8, src=0)
    e(0x79, dst=1, src=8)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=8, src=1, imm=1)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    e(0x07, dst=1, imm=1)
    e(0x7B, dst=10, src=1, off=-48)
    lookup(records, -4)
    e(0xBF, dst=9, src=0)
    e(0xB7, imm=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=9, src=1, off=56, imm=0xF1)
    b(0x55, "error", dst=0, imm=0)
    for at, stack in ((0, -48), (8, -248), (16, -24)):
        e(0x79, dst=1, src=10, off=stack)
        e(0x7B, dst=9, src=1, off=at)
    e(0x79, dst=1, src=7, off=40)
    e(0x7B, dst=9, src=1, off=48)
    e(0x79, dst=1, src=10, off=-248)
    e(0x07, dst=1, imm=-1)
    e(0x63, dst=10, src=1, off=-52)
    lookup(states, -52)
    e(0xBF, dst=8, src=0)
    e(0x79, dst=1, src=8)
    e(0x7B, dst=9, src=1, off=24)
    e(0x7B, dst=9, src=1, off=32)
    e(0xBF, dst=2, src=1)
    e(0x57, dst=2, imm=7)
    e(0x79, dst=3, src=10, off=-24)
    b(0x15, "birth", dst=3, imm=1)
    b(0x15, "unknown", dst=1, imm=0)
    b(0x25, "bad", dst=1, imm=LIMIT * 8 + SHARED)
    b(0x15, "bad", dst=1, imm=8)
    e(0xBF, dst=4, src=1)
    e(0x57, dst=4, imm=-8)
    b(0x15, "bad", dst=4, imm=0)
    b(0x15, "bad", dst=2, imm=0)
    b(0x25, "bad", dst=2, imm=SHARED)
    b(0x15, "shared", dst=3, imm=2)
    b(0x15, "work", dst=3, imm=3)
    b(0x15, "destroy", dst=3, imm=6)
    b(0x55, "bad", dst=2, imm=WORKING)
    e(0x07, dst=1, imm=1)
    b(0x05, "cas")
    p.label("shared")
    b(0x55, "bad", dst=2, imm=COLLECTION)
    e(0x07, dst=1, imm=SHARED - COLLECTION)
    b(0x05, "cas")
    p.label("work")
    b(0x55, "bad", dst=2, imm=SHARED)
    e(0x07, dst=1, imm=WORKING - SHARED)
    b(0x05, "cas")
    p.label("destroy")
    # Parent free alone MUST NOT assert its workarea ended.
    b(0x15, "destroy-ok", dst=2, imm=COLLECTION)
    b(0x15, "destroy-ok", dst=2, imm=SHARED)
    b(0x55, "bad", dst=2, imm=RETIRED)
    p.label("destroy-ok")
    e(0x57, dst=1, imm=-8)
    e(0x07, dst=1, imm=DEAD)
    b(0x05, "cas")
    p.label("birth")
    b(0x15, "birth-ok", dst=1, imm=0)
    b(0x55, "bad", dst=2, imm=DEAD)
    b(0x25, "bad", dst=1, imm=LIMIT * 8 + DEAD)
    b(0x15, "bad", dst=1, imm=DEAD)
    p.label("birth-ok")
    e(0x79, dst=1, src=10, off=-48)
    e(0x27, dst=1, imm=8)
    e(0x07, dst=1, imm=COLLECTION)
    p.label("cas")
    e(0x7B, dst=10, src=1, off=-40)
    e(0x79, dst=0, src=9, off=24)
    e(0xDB, dst=8, src=1, imm=0xF1)
    e(0x79, dst=2, src=9, off=24)
    b(0x5D, "conflict", dst=0, src=2)
    e(0x79, dst=1, src=10, off=-40)
    e(0x7B, dst=9, src=1, off=32)
    b(0x05, "publish")
    for name, flag in (("bad", BAD), ("unknown", UNKNOWN), ("conflict", CONFLICT)):
        p.label(name)
        e(0x7A, dst=9, off=40, imm=flag)
        if flag != UNKNOWN:
            e(0xB7, dst=1, imm=1)
            e(0xDB, dst=7, src=1, off=48, imm=0x40)
        b(0x05, "publish")
    p.label("publish")
    e(0xB7, imm=1)
    e(0xB7, dst=1, imm=2)
    e(0xDB, dst=9, src=1, off=56, imm=0xF1)
    b(0x55, "error", dst=0, imm=1)
    e(0x62, dst=10, off=-4, imm=0)
    lookup(header, -4)
    e(0xBF, dst=8, src=0)
    e(0x79, dst=1, src=9, off=40)
    b(0x15, "count-done", dst=1, imm=0)
    b(0x15, "count-unknown", dst=1, imm=UNKNOWN)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=8, src=1, off=24)
    b(0x05, "count-done")
    p.label("count-unknown")
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=8, src=1, off=16)
    p.label("count-done")
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=8, src=1, off=8)
    b(0x05, "exit")
    p.label("error")
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=48, imm=0x40)
    p.label("exit")
    e(0x79, dst=1, src=10, off=-16)
    b(0x15, "return", dst=1, imm=0)
    e(0xB7, dst=1, imm=-1)
    e(0xDB, dst=7, src=1, off=32)
    p.label("return")
    e(0xB7, imm=0)
    e(0x95)
    for i, name, op, dst, src, imm in p.branches:
        p.code[i] = struct.pack("=BBhi", op, dst | src << 4, p.labels[name] - i - 1, imm)
    check(len(p.code) < 512)
    return b"".join(p.code)
