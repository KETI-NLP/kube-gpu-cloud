"""Bounded original RM shadow-list traversal, not GPU/backing inventory.

ARM64 public First/Next C ABI only. Read one RmClient* cell, never RmClient
contents. All clients visited by the original locked GET_PIDS iterator are
counted BEFORE its user/kernel/device filters. Pointers remain in private
maps; even equal addresses in different sweeps are NOT lifetime identities.
No autonomous kernel walk, setters, user reads or incoming bytecode/offsets.
"""

from gpu_platform_agent.gsp_free_copy_program import _CopyProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MAX_SWEEPS, MAX_CLIENTS = 8, 256
ROW_BYTES = 32
KINDS = (
    "create-sweep-return",
    "create-first-return",
    "create-next-return",
    "create-next-entry",
    "create-sweep-entry",  # All completion hooks installed before admitting calls.
)
SYMBOLS = {
    "create-sweep": b"gpuGetProcWithObject_IMPL\0",
    "create-first": b"serverutilGetFirstClientUnderLock\0",
    "create-next": b"serverutilGetNextClientUnderLock\0",
}
# Private state: active, entered, completed, first_seen, next_pending,
#               previous_cell*, errors, clients_in_current_sweep.
# Rows: ordinal:u64, query_class:u64, client_count:u64, status:u32, returned:u32.


def instructions(state_fd, seen_fd, rows_fd, owner, kind):
    check(type(kind) is str and kind in KINDS)
    fds = (state_fd, seen_fd, rows_fd)
    check(all(type(f) is int and 0 <= f < 2**31 for f in fds) and len(set(fds)) == 3)
    check(type(owner) is tuple and len(owner) == 2)
    check(all(type(n) is int and 0 < n < 2**31 for n in owner))
    p = _CopyProgram()
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    e(0x85, imm=14)
    p.constant(1, owner[0] << 32 | owner[1])
    b(0x5D, "exit", dst=0, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    e(0x79, dst=1, src=7, off=48)
    b(0x55, "exit", dst=1, imm=0)  # Sticky Gap; never reset/rearm a capture.

    def expect(offset, value):
        e(0x79, dst=1, src=7, off=offset)
        b(0x55, "error", dst=1, imm=value)

    def row():
        e(0x79, dst=1, src=7, off=8)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=MAX_SWEEPS)
        e(0x63, dst=10, src=1, off=-4)
        p.map(rows_fd)
        p.address(2, -4)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)

    if kind == "create-sweep-entry":
        expect(0, 0)
        e(0x61, dst=1, src=6, off=8)  # elementID, public second argument.
        b(0x55, "error", dst=1, imm=0x2080)
        e(0x79, dst=1, src=7, off=8)
        b(0x35, "error", dst=1, imm=MAX_SWEEPS)
        p.increment(8)
        e(0x7A, dst=7, off=0, imm=1)
        for at in (24, 32, 40, 56):
            e(0x7A, dst=7, off=at, imm=0)
        row()
        e(0x79, dst=1, src=7, off=8)
        e(0x7B, dst=8, src=1)
        e(0x7A, dst=8, off=8, imm=0x2080)
    else:
        e(0x79, dst=1, src=7)
        b(0x15, "error" if kind == "create-sweep-return" else "exit", dst=1, imm=0)
        expect(0, 1)
        if kind == "create-first-return":
            expect(24, 0)
            expect(32, 0)
            e(0x7A, dst=7, off=24, imm=1)
        else:
            expect(24, 1)
            expect(32, 1 if kind == "create-next-return" else 0)
        if kind == "create-next-entry":
            e(0x79, dst=1, src=7, off=40)
            b(0x15, "error", dst=1, imm=0)  # No Next after terminal NULL.
            e(0x79, dst=2, src=6)
            b(0x5D, "error", dst=1, src=2)
            e(0x7A, dst=7, off=32, imm=1)
        elif kind == "create-sweep-return":
            expect(40, 0)  # Original iterator actually reached terminal NULL.
            row()
            e(0x79, dst=1, src=7, off=56)
            e(0x7B, dst=8, src=1, off=16)
            e(0x61, dst=1, src=6)
            e(0x63, dst=8, src=1, off=24)
            e(0x62, dst=8, off=28, imm=1)
            p.increment(16)
            e(0x7A, dst=7, off=0, imm=0)
        else:
            if kind == "create-next-return":
                e(0x7A, dst=7, off=32, imm=0)
            e(0x79, dst=9, src=6)  # RmClient **, never its contents beyond one cell.
            b(0x15, "terminal", dst=9, imm=0)
            b(0x35, "error", dst=9, imm=-4095)
            p.constant(2, 2**32)
            b(0xAD, "error", dst=9, src=2)
            e(0xBF, dst=1, src=9)
            e(0x57, dst=1, imm=7)
            b(0x55, "error", dst=1, imm=0)
            e(0x7A, dst=10, off=-24, imm=0)
            p.address(1, -24)
            e(0xB7, dst=2, imm=8)
            e(0xBF, dst=3, src=9)
            e(0x85, imm=113)
            b(0x55, "error", dst=0, imm=0)
            e(0x79, dst=1, src=10, off=-24)
            b(0x15, "error", dst=1, imm=0)
            b(0x35, "error", dst=1, imm=-4095)
            p.constant(2, 2**32)
            b(0xAD, "error", dst=1, src=2)
            e(0xBF, dst=2, src=1)
            e(0x57, dst=2, imm=7)
            b(0x55, "error", dst=2, imm=0)
            e(0x79, dst=1, src=7, off=56)
            b(0x35, "error", dst=1, imm=MAX_CLIENTS)
            # Distinct key spaces reject BOTH repeated client pointers and
            # repeated list cells, even if a corrupt cell changes its client.
            for cell in (False, True):
                e(0x79, dst=1, src=7, off=8)
                e(0x67, dst=1, imm=1)
                if cell:
                    e(0x07, dst=1, imm=1)
                    e(0x7B, dst=10, src=9, off=-24)
                e(0x7B, dst=10, src=1, off=-32)
                e(0x7A, dst=10, off=-40, imm=1)
                p.map(seen_fd)
                p.address(2, -32)
                p.address(3, -40)
                e(0xB7, dst=4, imm=1)  # NOEXIST: duplicate, cycle or full is a Gap.
                e(0x85, imm=2)
                b(0x55, "error", dst=0, imm=0)
            p.increment(56)
            e(0x7B, dst=7, src=9, off=40)
            b(0x05, "exit")
            p.label("terminal")
            e(0x7A, dst=7, off=40, imm=0)
    b(0x05, "exit")
    return p.finish()
