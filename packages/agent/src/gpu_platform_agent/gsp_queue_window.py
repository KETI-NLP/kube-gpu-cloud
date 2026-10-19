"""Global exact-call-site queue-transition invalidation, NOT queue birth proof.

Observe ONLY caller LR, not pointers/PID/parameters or arbitrary kernel memory.
No cgroup filter: transitions on another worker must invalidate this capture.
A quiet borrowed queue is still NOT an authenticated queue generation/fence.
"""

import struct

from gpu_platform_agent import gsp_receipt_queue as receipts
from gpu_platform_agent import rm_dispatch_history as history
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent.gsp_free_copy_program import _CopyProgram
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODE = "rm-gsp-queue-window"
STATE_BYTES = 32
FRAME_BYTES = 64
LIMIT = 128
# Exact public 580.178.04 ARM module call continuations; never hook notrace core.
SET_RETURNS = (68, 460, 576)
FREE_RETURNS = ((0, 1164), (1, 40), (1, 124), (2, 356))


def instructions(master_fd, guard_fd, scope, targets, kind):
    check(type(scope) is windows.Scope and kind in {"queue-memset", "queue-free"})
    check(all(type(fd) is int and 0 <= fd < 2**31 for fd in (master_fd, guard_fd)))
    check(master_fd != guard_fd)
    check(type(targets) is tuple and len(targets) == len(set(targets)) == 3)
    check(all(type(v) is int and 2**32 <= v < 2**64 - 2048 and v % 4 == 0 for v in targets))
    selected = (
        tuple((targets[0] + at, 1 << i) for i, at in enumerate(SET_RETURNS))
        if kind == "queue-memset"
        else tuple(
            (targets[index] + at, 1 << (i + 3)) for i, (index, at) in enumerate(FREE_RETURNS)
        )
    )
    p = _CopyProgram()
    e, b = p.emit, p.branch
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
    for i, (address, _) in enumerate(selected):
        p.constant(1, address)
        b(0x1D, f"site-{i}", dst=8, src=1)
    b(0x05, "exit")
    for i, (_, reason) in enumerate(selected):
        p.label(f"site-{i}")
        e(0xB7, dst=9, imm=reason)
        b(0x05, "selected")
    p.label("selected")
    # Invalidate FIRST. A failed counter lookup cannot turn a transition into
    # an empty successful window. No existing native/copy clock is incremented.
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=48, imm=0x40)
    p.map(guard_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=8, src=0)
    e(0xDB, dst=8, src=9, off=8, imm=0x40)
    e(0x79, dst=1, src=8)
    b(0x35, "exit", dst=1, imm=LIMIT)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=8, src=1)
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
    check(len(p.code) < 256)
    return b"".join(p.code)


def decode(projection, scope, *, current):
    def require(value):
        if not value:
            raise DiagnosticError("gsp-queue-window-gap")

    try:
        require(current() == scope)
    except Exception:
        raise DiagnosticError("gsp-queue-window-current") from None
    require(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    require(projection["mode"] == MODE)
    frames = projection["frames"]
    require(type(frames) is tuple and len(frames) == 7)
    raw = frames[6]
    require(type(raw) is bytes and len(raw) == FRAME_BYTES and raw[:32] == raw[32:])
    # This is an invalidation guard, not a lifecycle journal. ANY observed
    # transition, saturation, drift or nonzero reserved word is Gap, never reset.
    require(raw == bytes(FRAME_BYTES))
    return receipts.decode(
        dict(mode=receipts.MODE, frames=frames[:6], status=projection["status"]),
        scope,
        current=current,
    )
