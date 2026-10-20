"""Prospective public Free copies/expected polls in ORIGINAL live close spans.

Unattached bytecode builder. Original close HASHes are the only selection
authority; no native invocation is invented and no cgroup/PID census is adopted.
All kernel pointers remain in private maps. This is not physical authority.
"""

from gpu_platform_agent import gsp_reply_recognition as recognition
from gpu_platform_agent import rm_control_copy_program as copy
from gpu_platform_agent import rm_control_queue_program as queue
from gpu_platform_agent.gsp_free_copy_program import RX_RETURN_OFFSET, TX_RETURN_OFFSET
from gpu_platform_agent.rm_gsp_call_copies import _queue_identity
from gpu_platform_agent.runtime_rm_cleanup_probe import check

LIMIT, ROW_BYTES, RECEIPTS, RECEIPT_BYTES = 384, 224, 128, 24


def instructions(
    scope,
    native,
    bindings,
    closes,
    queues,
    state,
    rows,
    pending,
    receipts,
    targets,
    receipt_targets,
    kind,
    *,
    inherited=False,
):
    check(kind in {"entry", "return", "receipt"})
    check(type(inherited) is bool)
    check(type(queues) is tuple and len(queues) == 2)
    counter, identities = queues
    fds = (*native, bindings, *closes, *queues, state, rows, pending, receipts)
    check(len(closes) == 2 and len(set(fds)) == len(fds))
    check(all(type(fd) is int and 0 <= fd < 2**31 for fd in fds))
    check(type(targets) is tuple and len(targets) == len(set(targets)) == 2)
    check(type(receipt_targets) is tuple and len(receipt_targets) == len(set(receipt_targets)) == 3)
    check(
        all(
            type(v) is int and 2**32 <= v < 2**64 - 2048 and v % 4 == 0
            for v in (*targets, *receipt_targets)
        )
    )
    p = copy._Copy((scope, *native, bindings))
    p.copy_errors = []
    e, b = p.emit, p.branch

    def lookup(fd, key=-4):
        queue.lookup(p, fd, key)

    def load_state():
        e(0x62, dst=10, off=-4, imm=0)
        lookup(state)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=7, src=0)

    def read(register, at, count, offset=0):
        e(0xBF, dst=3, src=register)
        if offset:
            e(0x07, dst=3, imm=offset)
        p.address(1, at)
        e(0xB7, dst=2, imm=count)
        e(0x85, imm=113)
        b(0x55, "error", dst=0, imm=0)

    def select(*, missing="exit"):
        # No current-worker adoption: these entries were published by the SAME
        # original open/private-generation close programs, before this callback.
        e(0x7A, dst=10, off=-32, imm=0)
        e(0x7A, dst=10, off=-40, imm=0)
        lookup(closes[0], -16)
        b(0x15, "inner-only", dst=0, imm=0)
        e(0x79, dst=1, src=0)
        e(0x7B, dst=10, src=1, off=-32)
        e(0x7A, dst=10, off=-40, imm=1)
        p.label("inner-only")
        lookup(closes[1], -16)
        b(0x15, "close-selected", dst=0, imm=0)
        e(0x79, dst=1, src=0)
        e(0x79, dst=2, src=10, off=-32)
        b(0x15, "use-inner", dst=2, imm=0)
        b(0x5D, "error", dst=1, src=2)
        b(0x05, "close-selected")
        p.label("use-inner")
        e(0x7B, dst=10, src=1, off=-32)
        e(0x7A, dst=10, off=-40, imm=2)
        p.label("close-selected")
        e(0x79, dst=1, src=10, off=-32)
        b(0x15, missing, dst=1, imm=0)
        b(0x25, "error", dst=1, imm=64)

    def clock(offset):
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=24, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT * 2)
        e(0x07, dst=1, imm=1)
        e(0x63, dst=9, src=1, off=offset)

    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    if inherited:
        e(0x79, dst=1, src=10, off=-312)
        b(0x15, "exit", dst=1, imm=0)
        p.guard("error")
    else:
        p.callback_init()
        p.admit()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    if kind == "receipt":
        select()
        e(0x79, dst=1, src=6, off=240)
        p.constant(2, receipt_targets[2] + recognition.TIMESTAMP_RETURN)
        b(0x5D, "exit", dst=1, src=2)
        e(0x79, dst=8, src=6, off=232)
        read(8, -48, 8, 8)
        e(0x79, dst=1, src=10, off=-48)
        p.constant(2, receipt_targets[0] + recognition.HELPER_RETURN)
        b(0x5D, "exit", dst=1, src=2)
        read(8, -48, 8)
        e(0x79, dst=8, src=10, off=-48)
        read(8, -48, 8, 8)
        e(0x79, dst=1, src=10, off=-48)
        p.constant(2, receipt_targets[1] + recognition.POLL_RETURN)
        b(0x5D, "exit", dst=1, src=2)
        read(8, -56, 8, 24)
        e(0x61, dst=1, src=10, off=-56)
        b(0x55, "exit", dst=1, imm=10)
        read(8, -48, 8, 40)
        e(0x79, dst=8, src=10, off=-48)
        read(8, -48, 8, 1296)
        e(0x79, dst=1, src=10, off=-48)
        queue.existing_queue(p, identities)
        load_state()
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=56, imm=1)
        b(0x35, "error", dst=1, imm=RECEIPTS)
        e(0x63, dst=10, src=1, off=-4)
        lookup(receipts)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        for at in (0, 8, 16):
            e(0x79, dst=1, src=9, off=at)
            b(0x55, "error", dst=1, imm=0)
        p.guard("error")
        for offset, saved in ((4, -40), (8, -440), (12, -56)):
            e(0x61, dst=1, src=10, off=saved)
            e(0x63, dst=9, src=1, off=offset)
        e(0x61, dst=1, src=6, off=192)
        e(0x63, dst=9, src=1, off=16)
        e(0x79, dst=1, src=7, off=24)
        b(0x25, "error", dst=1, imm=LIMIT * 2)
        e(0x63, dst=9, src=1, off=20)
        e(0xB7, imm=0)
        e(0x61, dst=1, src=10, off=-32)
        e(0xC3, dst=9, src=1, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
    else:
        lookup(pending, -16)
        e(0x7B, dst=10, src=0, off=-64)
        if kind == "entry":
            b(0x55, "nested", dst=0, imm=0)
            select()
            e(0x79, dst=1, src=6, off=240)
            p.constant(2, targets[0] + TX_RETURN_OFFSET)
            b(0x1D, "tx", dst=1, src=2)
            p.constant(2, targets[1] + RX_RETURN_OFFSET)
            b(0x5D, "exit", dst=1, src=2)
            e(0x7A, dst=10, off=-72, imm=2)
            b(0x05, "arguments")
            p.label("tx")
            e(0x7A, dst=10, off=-72, imm=1)
            p.label("arguments")
            for offset, value in ((152, 0), (16, 4096)):
                e(0x79, dst=1, src=6, off=offset)
                b(0x55, "exit", dst=1, imm=value)
            for offset in (0, 8):
                e(0x79, dst=1, src=6, off=offset)
                b(0x15, "error", dst=1, imm=0)
                e(0x57, dst=1, imm=4095)
                b(0x55, "error", dst=1, imm=0)
            e(0x79, dst=8, src=6, off=8)
            read(8, -96, 4, 60)
            e(0x61, dst=1, src=10, off=-96)
            b(0x55, "exit", dst=1, imm=10)
            read(8, -192, 96)
            # Same strict non-CC public subset as the existing copy lane:
            # never publish unknown authentication/AAD/reserved words.
            for at in (0, 8, 16, 24, 44):
                e(0x61 if at == 44 else 0x79, dst=1, src=10, off=-192 + at)
                b(0x55, "error", dst=1, imm=0)
            # Observe this typed Free's private MQI after selection, using the
            # existing bounded NOEXIST protocol, NOT queue birth/incarnation.
            e(0x79, dst=1, src=10, off=-72)
            b(0x15, "queue-tx", dst=1, imm=1)
            e(0x79, dst=1, src=6, off=168)
            b(0x05, "queue-ready")
            p.label("queue-tx")
            e(0x79, dst=1, src=6, off=160)
            p.label("queue-ready")
            _queue_identity(p, counter, identities)
            e(0x79, dst=1, src=10, off=-248)
            e(0x7B, dst=10, src=1, off=-440)
            load_state()
            e(0xB7, dst=1, imm=1)
            e(0xDB, dst=7, src=1, imm=1)
            b(0x35, "error", dst=1, imm=LIMIT)
            e(0x63, dst=10, src=1, off=-4)
            e(0x07, dst=1, imm=1)
            e(0x7B, dst=10, src=1, off=-232)
            lookup(rows)
            b(0x15, "error", dst=0, imm=0)
            e(0xBF, dst=9, src=0)
            for at in range(0, ROW_BYTES, 8):
                e(0x79, dst=1, src=9, off=at)
                b(0x55, "error", dst=1, imm=0)
            p.guard("error")
            for offset, saved in ((4, -32), (8, -40), (12, -72), (24, -440)):
                e(0x61, dst=1, src=10, off=saved)
                e(0x63, dst=9, src=1, off=offset)
            for at in range(0, 96, 8):
                e(0x79, dst=1, src=10, off=-192 + at)
                e(0x7B, dst=9, src=1, off=32 + at)
            clock(16)
            e(0x79, dst=1, src=6)
            e(0x7B, dst=10, src=1, off=-224)
            e(0x7A, dst=10, off=-216, imm=1)
            e(0x79, dst=1, src=10, off=-32)
            e(0x7B, dst=10, src=1, off=-208)
            p.map(pending)
            p.address(2, -16)
            p.address(3, -232)
            e(0xB7, dst=4, imm=1)
            e(0x85, imm=2)
            b(0x55, "error", dst=0, imm=0)
            e(0xB7, dst=1, imm=1)
            e(0xDB, dst=7, src=1, off=40)
            e(0xB7, imm=0)
            e(0xB7, dst=1, imm=1)
            e(0xC3, dst=9, src=1, imm=0xF1)
            b(0x55, "error", dst=0, imm=0)
            b(0x05, "exit")
            p.label("nested")
            e(0xBF, dst=8, src=0)
            e(0x79, dst=1, src=6, off=240)
            for target, offset in zip(targets, (TX_RETURN_OFFSET, RX_RETURN_OFFSET), strict=True):
                p.constant(2, target + offset)
                b(0x1D, "error", dst=1, src=2)
            e(0x79, dst=1, src=8, off=16)
            b(0x15, "error", dst=1, imm=0)
            b(0x35, "error", dst=1, imm=8)
            e(0xB7, dst=1, imm=1)
            e(0xDB, dst=8, src=1, off=16)
        else:
            b(0x15, "exit", dst=0, imm=0)
            e(0xBF, dst=8, src=0)
            e(0x79, dst=1, src=8, off=16)
            b(0x15, "error", dst=1, imm=0)
            b(0x25, "nested-return", dst=1, imm=1)
            # Binding was selected at entry, and must still be the same close.
            select(missing="error")
            e(0x79, dst=8, src=10, off=-64)
            e(0x79, dst=1, src=8, off=24)
            e(0x79, dst=2, src=10, off=-32)
            b(0x5D, "error", dst=1, src=2)
            e(0x79, dst=1, src=8)
            e(0x07, dst=1, imm=-1)
            b(0x35, "error", dst=1, imm=LIMIT)
            e(0x63, dst=10, src=1, off=-4)
            e(0x79, dst=8, src=8, off=8)
            lookup(rows)
            b(0x15, "error", dst=0, imm=0)
            e(0xBF, dst=9, src=0)
            e(0x61, dst=1, src=9, off=8)
            e(0x79, dst=2, src=10, off=-40)
            b(0x5D, "error", dst=1, src=2)
            read(8, -192, 96)
            for at in range(0, 96, 8):
                e(0x79, dst=1, src=10, off=-192 + at)
                e(0x7B, dst=9, src=1, off=128 + at)
            e(0x79, dst=1, src=6)
            b(0x5D, "error", dst=1, src=8)
            for at in range(0, 96, 8):
                e(0x79, dst=1, src=9, off=32 + at)
                e(0x79, dst=2, src=9, off=128 + at)
                b(0x5D, "error", dst=1, src=2)
            load_state()
            p.guard("error")
            clock(20)
            e(0xB7, imm=1)
            e(0xB7, dst=1, imm=3)
            e(0xC3, dst=9, src=1, imm=0xF1)
            b(0x55, "error", dst=0, imm=1)
            e(0xB7, dst=1, imm=1)
            e(0xDB, dst=7, src=1, off=8)
            e(0xB7, dst=1, imm=-1)
            e(0xDB, dst=7, src=1, off=40)
            p.map(pending)
            p.address(2, -16)
            e(0x85, imm=3)
            b(0x55, "error", dst=0, imm=0)
            b(0x05, "exit")
            p.label("nested-return")
            e(0xB7, dst=1, imm=-1)
            e(0xDB, dst=8, src=1, off=16)
    return copy.finish(p, state, kind)


def compose(original, extension):
    """One public hook, one inherited admission, never a second kretprobe.

    Remove ONLY the exact old before_exit tail. Its admitted flag/native pointer
    remain in the same BPF stack; extension finally releases that counter once.
    Old error branches/bytes and every retained native record stay untouched.
    """
    import struct

    check(type(original) is type(extension) is bytes)
    check(len(original) % 8 == len(extension) % 8 == 0)

    def ins(op, dst=0, src=0, off=0, imm=0):
        return struct.pack("=BBhi", op, dst | src << 4, off, imm)

    tail = b"".join(
        (
            ins(0x79, 1, 10, -312),
            ins(0x15, 1, off=3),
            ins(0x79, 2, 10, -304),
            ins(0xB7, 1, imm=-1),
            ins(0xDB, 2, 1, 32),
            ins(0xB7),
            ins(0x95),
        )
    )
    check(original.endswith(tail) and original.startswith(ins(0xBF, 6, 1)))
    prefix = original[: -len(tail)]
    for i, (op, reg, off, _imm) in enumerate(struct.iter_unpack("=BBhi", prefix)):
        if op & 7 == 5 and op not in {0x85, 0x95}:
            check(0 <= i + 1 + off <= len(prefix) // 8)
        if i and reg & 15 == 6 and op & 7 in {0, 1, 4, 7}:
            check(False)
    return prefix + ins(0xBF, 1, 6) + extension
