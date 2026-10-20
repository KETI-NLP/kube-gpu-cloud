"""Public first-page control copies bound to the ORIGINAL native/task maps.

No firmware entrypoint/offset probe, user read, params array, pointer export or
new native clock. The original seal admission counter includes these callbacks.
Reserved64 is compared privately and only its zero/nonzero fact is exported.
"""

import struct

from gpu_platform_agent.gsp_free_copy_program import RX_RETURN_OFFSET, TX_RETURN_OFFSET
from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.rm_task_generations_program import current_task, native_slot
from gpu_platform_agent.runtime_rm_cleanup_probe import check

LIMIT, RECORD_BYTES, PENDING_BYTES = 384, 304, 64
UNBOUND_BYTES = 16
TX, RX, OPAQUE, UNSUPPORTED, BIND_LOST, MISMATCH, CONTROL, RESERVED = (1 << i for i in range(8))


class _Copy(_BoundImportProgram):
    NATIVE_CAPACITY = 1024
    copy_errors: list[tuple[str, int]]

    def branch(self, op, name, dst=0, src=0, imm=0):
        if name == "error":
            site = len(self.code) + 1
            name = "copy-error-" + str(site)
            self.copy_errors.append((name, site))
        super().branch(op, name, dst, src, imm)

    def read(self, size, register, offset=0):
        self.emit(0xBF, dst=3, src=register)
        if offset:
            self.emit(0x07, dst=3, imm=offset)
        self.address(1, -128 + offset)
        self.emit(0xB7, dst=2, imm=size)
        self.emit(0x85, imm=113)
        self.branch(0x55, "error", dst=0, imm=0)

    def word(self, offset, value, destination):
        self.emit(0x61, dst=1, src=10, off=-128 + offset)
        self.constant(2, value)
        self.branch(0x5D, destination, dst=1, src=2)

    def flag(self, bits):
        self.emit(0x61, dst=1, src=10, off=-392)
        self.emit(0x47, dst=1, imm=bits)
        self.emit(0x63, dst=10, src=1, off=-392)


def instructions(
    scope,
    native,
    tasks,
    state,
    rows,
    pending,
    unbound,
    targets,
    kind,
    *,
    queues=None,
    compact=False,
):
    check(kind in {"entry", "return"})
    check(type(compact) is bool and (not compact or queues is not None))
    fds = (*native, *tasks, state, rows, pending, unbound)
    if queues is not None:
        check(type(queues) is tuple and len(queues) == 3)
        fds = (*fds, *queues)
    check(all(type(f) is int and 0 <= f < 2**31 for f in fds) and len(set(fds)) == len(fds))
    check(type(targets) is tuple and len(targets) == 2 and len(set(targets)) == 2)
    check(all(type(v) is int and 2**32 <= v < 2**64 - 1000 and v % 4 == 0 for v in targets))
    p = _Copy((scope, *native, tasks[2]))
    p.copy_errors = []
    e, b = p.emit, p.branch

    def lookup(fd, key=-4):
        p.map(fd)
        p.address(2, key)
        e(0x85, imm=1)

    def clock(destination):
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=24, imm=1)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=9, src=1, off=destination)

    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.callback_init()
    p.admit()
    e(0xB7, dst=1, imm=scope.level)
    e(0x85, imm=123)
    p.constant(1, scope.group_id)
    b(0x5D, "exit", dst=0, src=1)
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-352)
    lookup(pending, -352)
    e(0xBF, dst=8, src=0)
    if kind == "entry":
        b(0x55, "selected", dst=8, imm=0)
        e(0x79, dst=1, src=6, off=240)
        for i, (target, offset) in enumerate(
            zip(targets, (TX_RETURN_OFFSET, RX_RETURN_OFFSET), strict=True)
        ):
            p.constant(2, target + offset)
            b(0x1D, "tx" if i == 0 else "rx", dst=1, src=2)
        b(0x05, "exit")
        p.label("tx")
        e(0x7A, dst=10, off=-392, imm=TX)
        b(0x05, "selected")
        p.label("rx")
        e(0x7A, dst=10, off=-392, imm=RX)
    else:
        b(0x15, "exit", dst=8, imm=0)
    p.label("selected")
    e(0x7B, dst=10, src=8, off=-416)
    current_task(p, tasks, incarnations=True, missing="error")
    e(0x61, dst=1, src=10, off=-224)
    e(0x7B, dst=10, src=1, off=-360)
    if kind == "entry" and queues is not None:
        from gpu_platform_agent.rm_control_queue_program import select_queue

        e(0x79, dst=1, src=10, off=-416)
        b(0x55, "queue-nested", dst=1, imm=0)
        select_queue(p, queues, create=True)
        p.label("queue-nested")
    if kind == "entry":
        lookup(native[2], -352)
        b(0x55, "bound-copy", dst=0, imm=0)
        e(0x79, dst=1, src=10, off=-416)
        b(0x55, "error", dst=1, imm=0)  # an existing interval LOST its binding
        e(0x62, dst=10, off=-4, imm=0)
        lookup(state)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=7, src=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=56, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT if queues is None else 1024 if compact else 512)
        e(0x63, dst=10, src=1, off=-4)
        lookup(unbound)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        for at in (0, 8) if queues is None else (0,):
            e(0x61 if compact else 0x79, dst=1, src=9, off=at)
            b(0x55, "error", dst=1, imm=0)
        p.guard("error")
        if queues is None:
            e(0x79, dst=1, src=10, off=-352)
            e(0x7B, dst=9, src=1)
            for at, stack in ((8, -360), (12, -392)):
                e(0x61, dst=1, src=10, off=stack)
                e(0x63, dst=9, src=1, off=at)
        else:
            from gpu_platform_agent.rm_control_queue_program import unbound_value

            unbound_value(p, compact=compact)
        b(0x05, "exit")  # retained entry ONLY, never a late/native/return adoption
        p.label("bound-copy")
    p.invocation(entry=True, memory_class=None)
    for at, dest in ((-56, -336), (-48, -344)):
        e(0x79, dst=1, src=10, off=at)
        e(0x7B, dst=10, src=1, off=dest)
    e(0x61, dst=1, src=10, off=-224)
    e(0x7B, dst=10, src=1, off=-360)
    e(0x79, dst=1, src=10, off=-336)
    e(0x07, dst=1, imm=-1)
    e(0x63, dst=10, src=1, off=-4)
    native_slot(p, tasks, False)
    e(0x79, dst=8, src=10, off=-416)
    if kind == "entry":
        b(0x15, "new", dst=8, imm=0)
    for at, stack in ((0, -336), (8, -344)):
        e(0x79, dst=1, src=8, off=at)
        e(0x79, dst=2, src=10, off=stack)
        b(0x5D, "error", dst=1, src=2)
    if kind == "entry":
        e(0x79, dst=1, src=6, off=240)
        for target, offset in zip(targets, (TX_RETURN_OFFSET, RX_RETURN_OFFSET), strict=True):
            p.constant(2, target + offset)
            b(0x1D, "error", dst=1, src=2)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=8, src=1, off=32, imm=1)
        b(0x15, "error", dst=1, imm=0)
        b(0x35, "error", dst=1, imm=8)
        b(0x05, "exit")
        p.label("new")
        e(0x62, dst=10, off=-4, imm=0)
        lookup(state)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=7, src=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=0, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x63, dst=10, src=1, off=-4)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-368)
        lookup(rows)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        for at in (0, 56):
            e(0x79, dst=1, src=9, off=at)
            b(0x55, "error", dst=1, imm=0)
        if queues is not None:
            from gpu_platform_agent.rm_control_queue_program import stamp_copy

            stamp_copy(p, queues[2], entry=True)
        for at in range(-128, -8, 8):
            e(0x7A, dst=10, off=at, imm=0)
        e(0x7A, dst=10, off=-384, imm=0)
        e(0x7A, dst=10, off=-424, imm=0)
        e(0x79, dst=1, src=6, off=152)
        b(0x55, "unsupported", dst=1, imm=0)
        e(0x79, dst=1, src=6, off=16)
        b(0x55, "unsupported", dst=1, imm=4096)
        for at in (0, 8):
            e(0x79, dst=1, src=6, off=at)
            b(0x15, "unsupported", dst=1, imm=0)
            e(0x57, dst=1, imm=4095)
            b(0x55, "unsupported", dst=1, imm=0)
        e(0x79, dst=1, src=6, off=0)
        e(0x79, dst=2, src=6, off=8)
        b(0x1D, "unsupported", dst=1, src=2)
        e(0x7B, dst=10, src=1, off=-376)
        e(0xBF, dst=8, src=2)
        p.read(80, 8)
        e(0x7A, dst=10, off=-384, imm=80)
        for at in range(0, 32, 8):
            e(0x79, dst=1, src=10, off=-128 + at)
            b(0x55, "error", dst=1, imm=0)  # never export unknown reserved words
        p.word(44, 0, "error")
        for at, value in ((44, 0), (48, 0x03000000), (52, 0x43505256), (60, 76), (76, 0)):
            p.word(at, value, "opaque")
        e(0x61, dst=1, src=10, off=-72)
        b(0x35, "control-header", dst=1, imm=72)
        b(0x05, "opaque")
        p.label("control-header")
        p.read(40, 8, 80)
        e(0x7A, dst=10, off=-384, imm=120)
        p.flag(CONTROL)
        e(0x79, dst=1, src=10, off=-16)
        e(0x7B, dst=10, src=1, off=-424)
        b(0x15, "reserved-zero", dst=1, imm=0)
        p.flag(RESERVED)
        p.label("reserved-zero")
        e(0x7A, dst=10, off=-16, imm=0)
        b(0x05, "publish-entry")
        p.label("opaque")
        p.flag(OPAQUE)
        b(0x05, "publish-entry")
        p.label("unsupported")
        p.flag(UNSUPPORTED)
        e(0x7A, dst=10, off=-376, imm=0)
        p.label("publish-entry")
        p.guard("error")
        for at in range(0, 120, 8):
            e(0x79, dst=1, src=10, off=-128 + at)
            e(0x7B, dst=9, src=1, off=64 + at)
        for stack, at in ((-368, 0), (-336, 8), (-352, 16), (-360, 24)):
            e(0x79, dst=1, src=10, off=stack)
            e(0x7B, dst=9, src=1, off=at)
        for stack, at in ((-384, 32), (-392, 36)):
            e(0x61, dst=1, src=10, off=stack)
            e(0x63, dst=9, src=1, off=at)
        clock(40)
        # One private 64-byte pending record, never part of the safe Raw.
        for stack, at in (
            (-336, -208),
            (-344, -200),
            (-368, -192),
            (-376, -184),
            (-392, -168),
            (-384, -160),
            (-424, -152),
        ):
            e(0x79, dst=1, src=10, off=stack)
            e(0x7B, dst=10, src=1, off=at)
        e(0x7A, dst=10, off=-176, imm=1)
        p.map(pending)
        p.address(2, -352)
        p.address(3, -208)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=40)
        e(0xB7, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=9, src=1, off=56, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
    else:
        e(0x79, dst=1, src=8, off=32)
        b(0x15, "error", dst=1, imm=0)
        b(0x15, "outer-return", dst=1, imm=1)
        e(0xB7, dst=1, imm=-1)
        e(0xDB, dst=8, src=1, off=32)
        b(0x05, "exit")
        p.label("outer-return")
        for at, stack in ((16, -368), (24, -376), (40, -392), (48, -384), (56, -424)):
            e(0x79, dst=1, src=8, off=at)
            e(0x7B, dst=10, src=1, off=stack)
        e(0x79, dst=1, src=10, off=-368)
        b(0x15, "error", dst=1, imm=0)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x63, dst=10, src=1, off=-4)
        lookup(rows)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        for at, stack in ((0, -368), (8, -336), (16, -352), (24, -360)):
            e(0x79, dst=1, src=9, off=at)
            e(0x79, dst=2, src=10, off=stack)
            b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=1, src=9, off=56)
        b(0x55, "error", dst=1, imm=1)
        if queues is not None:
            from gpu_platform_agent.rm_control_queue_program import select_queue, stamp_copy

            select_queue(p, queues, create=False)
            stamp_copy(p, queues[2], entry=False)
        for at in range(-128, -8, 8):
            e(0x7A, dst=10, off=at, imm=0)
        e(0x79, dst=1, src=10, off=-384)
        b(0x15, "copied", dst=1, imm=0)
        e(0x79, dst=8, src=10, off=-376)
        b(0x15, "read-control", dst=1, imm=120)
        b(0x55, "error", dst=1, imm=80)
        p.read(80, 8)
        b(0x05, "copied")
        p.label("read-control")
        p.read(120, 8)
        e(0x79, dst=1, src=10, off=-16)
        e(0x79, dst=2, src=10, off=-424)
        b(0x1D, "reserved-same", dst=1, src=2)
        p.flag(MISMATCH)
        p.label("reserved-same")
        e(0x7A, dst=10, off=-16, imm=0)
        p.label("copied")
        e(0x79, dst=1, src=6)
        e(0x79, dst=2, src=10, off=-376)
        # Unsupported copies did not retain a destination pointer; no claim.
        e(0x79, dst=3, src=10, off=-384)
        b(0x15, "return-pointer-ok", dst=3, imm=0)
        b(0x1D, "return-pointer-ok", dst=1, src=2)
        p.flag(MISMATCH)
        p.label("return-pointer-ok")
        for at in range(0, 120, 8):
            e(0x79, dst=1, src=10, off=-128 + at)
            e(0x7B, dst=9, src=1, off=184 + at)
            e(0x79, dst=2, src=9, off=64 + at)
            b(0x1D, "same-" + str(at), dst=1, src=2)
            p.flag(MISMATCH)
            p.label("same-" + str(at))
        e(0x61, dst=1, src=10, off=-392)
        e(0x63, dst=9, src=1, off=36)
        e(0x62, dst=10, off=-4, imm=0)
        lookup(state)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=7, src=0)
        p.guard("error")
        clock(48)
        e(0xB7, imm=1)
        e(0xB7, dst=1, imm=2)
        e(0xDB, dst=9, src=1, off=56, imm=0xF1)
        b(0x55, "error", dst=0, imm=1)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=8)
        e(0xB7, dst=1, imm=-1)
        e(0xDB, dst=7, src=1, off=40)
        p.map(pending)
        p.address(2, -352)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
        e(0x61, dst=1, src=10, off=-392)
        e(0x57, dst=1, imm=MISMATCH | BIND_LOST)
        b(0x55, "error", dst=1, imm=0)
    return finish(p, state, kind)


def finish(p, state, kind):
    e, b = p.emit, p.branch

    def lookup(fd):
        p.map(fd)
        p.address(2, -4)
        e(0x85, imm=1)

    b(0x05, "exit")
    # Preserve the FIRST rejected instruction and a rejection count without
    # exporting task/kernel pointers or forgiving the original sticky Gap.
    # The site is meaningful only with this exact program/source hash.
    for label, site in p.copy_errors:
        p.label(label)
        e(
            0x7A,
            dst=10,
            off=-432,
            imm=site | {"entry": 0, "return": 0x10000, "receipt": 0x20000}[kind],
        )
        _BoundImportProgram.branch(p, 0x05, "error")
    p.label("error")
    e(0x62, dst=10, off=-4, imm=0)
    lookup(state)
    _BoundImportProgram.branch(p, 0x15, "native-error", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    e(0xB7, imm=0)
    e(0x79, dst=1, src=10, off=-432)
    e(0xDB, dst=7, src=1, off=16, imm=0xF1)
    for offset in (32, 48):
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=offset)
    p.label("native-error")
    e(0x79, dst=4, src=10, off=-304)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=4, src=1, off=48, imm=0x40)
    p.label("exit")
    p.before_exit()
    e(0xB7, imm=0)
    e(0x95)
    for i, name, op, dst, src, imm in p.branches:
        p.code[i] = struct.pack("=BBhi", op, dst | src << 4, p.labels[name] - i - 1, imm)
    check(len(p.code) < 1024)
    return b"".join(p.code)
