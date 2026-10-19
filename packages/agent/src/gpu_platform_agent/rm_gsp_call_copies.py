"""Fixed GSP copy callbacks stamping the SAME kernel-owned native invocation.

Private HASH lookup is on the original active call, not a post-hoc TID/handle/
time join. Both entry and copied prefixes are retained; unmatched/opaque copies
stay explicit. No source, queue lifetime, physical/fence or accounting grant.
Only public fixed prefixes, no params arrays, embedded pointers or user memory.
"""

import struct

from gpu_platform_agent import gsp_free_diagnostic as diagnostic
from gpu_platform_agent import rm_dispatch_completion as completion
from gpu_platform_agent import rm_dispatch_history as history
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent.gsp_free_copy_program import (
    MAX_DEPTH,
    RX_RETURN_OFFSET,
    TX_RETURN_OFFSET,
    _CopyProgram,
)
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODE = "rm-gsp-call-copies"
LIMIT = 128
RECORD_BYTES = 288
PENDING_BYTES = 64
TX, RX, OPAQUE, UNSUPPORTED, BIND_LOST, MISMATCH = 1, 2, 4, 8, 16, 32
PREFIX_BYTES = (80, 96, 112)


def instructions(
    state_fd,
    native_fd,
    active_fd,
    copies_fd,
    pending_fd,
    scope,
    targets,
    kind,
    *,
    queue_maps=None,
    incarnation_maps=None,
):
    check(type(scope) is completion.Scope and kind in {"copy-entry", "copy-return"})
    check(
        all(
            type(fd) is int and 0 <= fd < 2**31
            for fd in (state_fd, native_fd, active_fd, copies_fd, pending_fd)
        )
    )
    check(len({state_fd, native_fd, active_fd, copies_fd, pending_fd}) == 5)
    if queue_maps is not None:
        check(type(queue_maps) is tuple and len(queue_maps) == 3)
        all_fds = (state_fd, native_fd, active_fd, copies_fd, pending_fd, *queue_maps)
        check(len(set(all_fds)) == 8)
        check(all(type(fd) is int and 0 <= fd < 2**31 for fd in all_fds))
    if incarnation_maps is not None:
        check(
            queue_maps is not None
            and type(incarnation_maps) is tuple
            and len(incarnation_maps) == 2
        )
        check(all(type(fd) is int and 0 <= fd < 2**31 for fd in incarnation_maps))
        check(len(set((*all_fds, *incarnation_maps))) == 10)
    check(type(targets) is tuple and len(targets) == 2 and len(set(targets)) == 2)
    check(
        all(
            type(value) is int and 2**32 <= value < 2**64 - 1000 and value % 4 == 0
            for value in targets
        )
    )
    entry = kind == "copy-entry"
    p = _CopyProgram()
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    e(0x7A, dst=10, off=-208, imm=0)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)

    def current():
        history._guard(p, scope)
        e(0xB7, dst=1, imm=scope.level)
        e(0x85, imm=123)
        p.constant(1, scope.group_id)
        b(0x5D, "exit", dst=0, src=1)

    def lookup(fd, key):
        p.map(fd)
        p.address(2, key)
        e(0x85, imm=1)

    def flag(bits):
        e(0x61, dst=1, src=10, off=-200)
        e(0x47, dst=1, imm=bits)
        e(0x63, dst=10, src=1, off=-200)

    current()
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=32)
    e(0x7A, dst=10, off=-208, imm=1)
    current()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    lookup(pending_fd, -16)
    e(0xBF, dst=8, src=0)
    if entry:
        b(0x15, "outer", dst=8, imm=0)
        e(0x79, dst=1, src=8, off=24)
        b(0x15, "error", dst=1, imm=0)
        b(0x35, "error", dst=1, imm=MAX_DEPTH)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=8, src=1, off=24)
        b(0x05, "exit")
        p.label("outer")
        e(0x79, dst=1, src=6, off=240)
        for index, (target, offset) in enumerate(
            zip(targets, (TX_RETURN_OFFSET, RX_RETURN_OFFSET), strict=True)
        ):
            p.constant(2, target + offset)
            b(0x1D, "tx" if index == 0 else "rx", dst=1, src=2)
        b(0x05, "exit")
        p.label("tx")
        e(0x62, dst=10, off=-200, imm=TX)
        b(0x05, "selected")
        p.label("rx")
        e(0x62, dst=10, off=-200, imm=RX)
        p.label("selected")
        e(0x7A, dst=10, off=-192, imm=0)  # native call ID, zero means UNMATCHED
        lookup(active_fd, -16)
        b(0x15, "no-native", dst=0, imm=0)
        e(0x79, dst=1, src=0, off=0)
        b(0x15, "error", dst=1, imm=0)
        e(0x7B, dst=10, src=1, off=-192)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=windows.LIMIT)
        e(0x63, dst=10, src=1, off=-4)
        lookup(native_fd, -4)
        b(0x15, "error", dst=0, imm=0)
        e(0x79, dst=1, src=0, off=112)
        b(0x55, "error", dst=1, imm=1)
        e(0x79, dst=1, src=0, off=8)
        e(0x79, dst=2, src=10, off=-16)
        b(0x5D, "error", dst=1, src=2)
        p.label("no-native")
        # Reserve BEFORE reading any kernel payload. Every selected unknown
        # frame has its own immutable record, not silent filtering by function.
        e(0x79, dst=1, src=7, off=96)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=96, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x7B, dst=10, src=1, off=-216)
        e(0x63, dst=10, src=1, off=-4)
        lookup(copies_fd, -4)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        e(0x79, dst=1, src=9, off=272)
        b(0x55, "error", dst=1, imm=0)
        if queue_maps is not None:
            _queue_stamp(p, queue_maps)
        if incarnation_maps is not None:
            from gpu_platform_agent.gsp_queue_incarnation_program import stamp

            stamp(p, incarnation_maps, -248, -4, 0, 16, -272)
        for at in range(-128, -16, 8):
            e(0x7A, dst=10, off=at, imm=0)
        e(0x7A, dst=10, off=-184, imm=0)  # prefix bytes, no unbounded reads
        e(0x79, dst=1, src=6, off=19 * 8)
        b(0x55, "unsupported", dst=1, imm=0)
        e(0x79, dst=1, src=6, off=16)
        b(0x55, "unsupported", dst=1, imm=4096)
        for offset in (0, 8):
            e(0x79, dst=1, src=6, off=offset)
            b(0x15, "unsupported", dst=1, imm=0)
            e(0x57, dst=1, imm=4095)
            b(0x55, "unsupported", dst=1, imm=0)
        e(0x79, dst=8, src=6, off=8)
        e(0x79, dst=1, src=6, off=0)
        b(0x1D, "unsupported", dst=1, src=8)
        p.read(-128, 80, 8)
        e(0x7A, dst=10, off=-184, imm=80)
        for at in range(0, 32, 8):
            e(0x79, dst=1, src=10, off=-128 + at)
            b(0x55, "opaque", dst=1, imm=0)
        p.compare_word(44, 0, "opaque")
        for offset, value in ((48, diagnostic.HEADER_VERSION), (52, diagnostic.SIGNATURE), (76, 0)):
            p.compare_word(offset, value, "opaque")
        e(0x61, dst=1, src=10, off=-68)
        b(0x15, "alloc", dst=1, imm=103)
        b(0x55, "opaque", dst=1, imm=10)
        p.compare_word(40, 1, "opaque")
        p.compare_word(56, 48, "opaque")
        p.read(-48, 16, 8, 80)
        e(0x7A, dst=10, off=-184, imm=96)
        b(0x05, "retain-entry")
        p.label("alloc")
        e(0x61, dst=1, src=10, off=-72)
        b(0x35, "alloc-size", dst=1, imm=64)
        b(0x05, "opaque")
        p.label("alloc-size")
        b(0x35, "opaque", dst=1, imm=4049)
        p.read(-48, 32, 8, 80)
        e(0x7A, dst=10, off=-184, imm=112)
        b(0x05, "retain-entry")
        p.label("opaque")
        flag(OPAQUE)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=128)
        b(0x05, "retain-entry")
        p.label("unsupported")
        flag(UNSUPPORTED)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=136)
        p.label("retain-entry")
        current()
        for at in range(0, 112, 8):
            e(0x79, dst=1, src=10, off=-128 + at)
            e(0x7B, dst=9, src=1, off=48 + at)
        e(0x79, dst=1, src=10, off=-216)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=9, src=1, off=0)
        e(0x7B, dst=10, src=1, off=-176)
        e(0x79, dst=1, src=10, off=-192)
        e(0x7B, dst=9, src=1, off=8)
        e(0x7B, dst=10, src=1, off=-160)
        b(0x55, "bound", dst=1, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=120)
        p.label("bound")
        e(0x79, dst=1, src=10, off=-16)
        e(0x7B, dst=9, src=1, off=16)
        e(0x79, dst=1, src=6, off=0)
        e(0x7B, dst=10, src=1, off=-168)
        e(0x7A, dst=10, off=-152, imm=1)
        e(0x79, dst=1, src=10, off=-184)
        e(0x7B, dst=10, src=1, off=-144)
        e(0x63, dst=9, src=1, off=40)
        e(0x61, dst=1, src=10, off=-200)
        e(0x63, dst=9, src=1, off=44)
        e(0x7B, dst=10, src=1, off=-136)
        # Pending HASH is64 bytes [-176,-112); scratch prefix is no longer
        # needed once retained, so initialize its final16 bytes explicitly.
        e(0x7A, dst=10, off=-128, imm=0)
        e(0x7A, dst=10, off=-120, imm=0)
        e(0x79, dst=1, src=6, off=19 * 8)
        e(0x7B, dst=9, src=1, off=280)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=40, imm=1)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=9, src=1, off=24)
        p.map(pending_fd)
        p.address(2, -16)
        p.address(3, -176)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=112)
        e(0xB7, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=9, src=1, off=272, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
    else:
        b(0x15, "exit", dst=8, imm=0)
        e(0x79, dst=1, src=8, off=24)
        b(0x15, "error", dst=1, imm=0)
        b(0x35, "nested", dst=1, imm=2)
        e(0x79, dst=1, src=8, off=0)
        b(0x15, "error", dst=1, imm=0)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x63, dst=10, src=1, off=-4)
        e(0x79, dst=1, src=8, off=8)
        e(0x7B, dst=10, src=1, off=-168)
        e(0x79, dst=1, src=8, off=16)
        e(0x7B, dst=10, src=1, off=-192)
        e(0x79, dst=1, src=8, off=32)
        e(0x7B, dst=10, src=1, off=-184)
        e(0x61, dst=1, src=8, off=40)
        e(0x63, dst=10, src=1, off=-200)
        lookup(copies_fd, -4)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        e(0x79, dst=1, src=9, off=272)
        b(0x55, "error", dst=1, imm=1)
        e(0x79, dst=1, src=9, off=16)
        e(0x79, dst=2, src=10, off=-16)
        b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=1, src=6, off=0)
        e(0x79, dst=2, src=10, off=-168)
        b(0x1D, "return-pointer-ok", dst=1, src=2)
        flag(MISMATCH)
        p.label("return-pointer-ok")
        e(0x79, dst=1, src=10, off=-192)
        b(0x15, "native-checked", dst=1, imm=0)
        lookup(active_fd, -16)
        b(0x15, "bind-lost", dst=0, imm=0)
        e(0x79, dst=1, src=0, off=0)
        e(0x79, dst=2, src=10, off=-192)
        b(0x1D, "native-checked", dst=1, src=2)
        p.label("bind-lost")
        flag(BIND_LOST)
        p.label("native-checked")
        for at in range(-128, -16, 8):
            e(0x7A, dst=10, off=at, imm=0)
        e(0x79, dst=8, src=10, off=-168)
        e(0x79, dst=1, src=10, off=-184)
        b(0x15, "copy-read-complete", dst=1, imm=0)
        b(0x15, "read-free", dst=1, imm=96)
        b(0x15, "read-alloc", dst=1, imm=112)
        b(0x55, "error", dst=1, imm=80)
        p.read(-128, 80, 8)
        b(0x05, "copy-read-complete")
        p.label("read-free")
        p.read(-128, 96, 8)
        b(0x05, "copy-read-complete")
        p.label("read-alloc")
        p.read(-128, 112, 8)
        p.label("copy-read-complete")
        current()
        for at in range(0, 112, 8):
            e(0x79, dst=1, src=10, off=-128 + at)
            e(0x7B, dst=9, src=1, off=160 + at)
            e(0x79, dst=2, src=9, off=48 + at)
            b(0x1D, f"same-{at}", dst=1, src=2)
            flag(MISMATCH)
            p.label(f"same-{at}")
        e(0x61, dst=1, src=10, off=-200)
        e(0x63, dst=9, src=1, off=44)
        e(0x57, dst=1, imm=BIND_LOST | MISMATCH)
        b(0x15, "no-copy-errors", dst=1, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=48, imm=0x40)
        p.label("no-copy-errors")
        if incarnation_maps is not None:
            assert queue_maps is not None
            from gpu_platform_agent.gsp_queue_incarnation_program import stamp

            lookup(queue_maps[2], -4)
            b(0x15, "error", dst=0, imm=0)
            e(0x79, dst=1, src=0)
            e(0x7B, dst=10, src=1, off=-248)
            stamp(p, incarnation_maps, -248, -4, 8, 24, -272)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=40, imm=1)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=9, src=1, off=32)
        p.map(pending_fd)
        p.address(2, -16)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
        e(0xB7, imm=1)
        e(0xB7, dst=1, imm=2)
        e(0xDB, dst=9, src=1, off=272, imm=0xF1)
        b(0x55, "error", dst=0, imm=1)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=104)
        e(0xB7, dst=1, imm=-1)
        e(0xDB, dst=7, src=1, off=112)
        b(0x05, "exit")
        p.label("nested")
        e(0x07, dst=1, imm=-1)
        e(0x7B, dst=8, src=1, off=24)
    b(0x05, "exit")
    p.label("error")
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=48, imm=0x40)
    p.label("exit")
    e(0x79, dst=1, src=10, off=-208)
    b(0x15, "return", dst=1, imm=0)
    e(0xB7, dst=1, imm=-1)
    e(0xDB, dst=7, src=1, off=32)
    p.label("return")
    e(0xB7, imm=0)
    e(0x95)
    for index, name, op, dst, src, imm in p.branches:
        p.code[index] = struct.pack("=BBhi", op, dst | src << 4, p.labels[name] - index - 1, imm)
    check(len(p.code) < 512)
    return b"".join(p.code)


def _queue_stamp(p, maps):
    """Exact public callee-saved MQI register, NEVER dereference/export pointer.

    Own fresh HASH/monotonic counter/immutable ARRAY. Concurrent insertion of
    the same key resolves to its winner; unused IDs are not gaps in copy data.
    No eviction/delete/rearm, no queue lifetime or pointer-reuse attestation.
    r6/r7/r9 and existing stack slots/clock stay untouched.
    """
    counter, identities, records = maps
    e, b = p.emit, p.branch
    e(0x61, dst=1, src=10, off=-200)
    b(0x15, "queue-tx", dst=1, imm=TX)
    e(0x79, dst=1, src=6, off=21 * 8)
    b(0x05, "queue-selected")
    p.label("queue-tx")
    e(0x79, dst=1, src=6, off=20 * 8)
    p.label("queue-selected")
    _queue_identity(p, counter, identities)
    p.map(records)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xB7, dst=1, imm=0)
    e(0x79, dst=2, src=10, off=-248)
    e(0xBF, dst=8, src=0)
    e(0xBF, dst=0, src=1)
    e(0xDB, dst=8, src=2, imm=0xF1)
    b(0x55, "error", dst=0, imm=0)


def _queue_identity(p, counter, identities):
    """Resolve private MQI in r1; retain only bounded ID at stack -248.

    Same NOEXIST winner protocol for copy and lifecycle callbacks. No pointer
    dereference, address export, eviction or generation inference.
    """
    e, b = p.emit, p.branch
    p.constant(2, 2**32)
    b(0xAD, "error", dst=1, src=2)
    e(0x7B, dst=10, src=1, off=-240)
    e(0x57, dst=1, imm=7)
    b(0x55, "error", dst=1, imm=0)
    p.map(identities)
    p.address(2, -240)
    e(0x85, imm=1)
    b(0x55, "queue-existing", dst=0, imm=0)
    p.map(counter)
    # The copy index is not zero; initialize a separate counter key.
    e(0x62, dst=10, off=-260, imm=0)
    p.address(2, -260)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0x79, dst=1, src=0)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=0, src=1, imm=1)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0x07, dst=1, imm=1)
    e(0x7B, dst=10, src=1, off=-248)
    p.map(identities)
    p.address(2, -240)
    p.address(3, -248)
    e(0xB7, dst=4, imm=1)  # NOEXIST, never replace a winner.
    e(0x85, imm=2)
    b(0x15, "queue-lookup", dst=0, imm=0)
    b(0x55, "error", dst=0, imm=-17)  # Only EEXIST race may use its winner.
    p.label("queue-lookup")
    p.map(identities)
    p.address(2, -240)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    p.label("queue-existing")
    e(0x79, dst=1, src=0)
    b(0x15, "error", dst=1, imm=0)
    b(0x25, "error", dst=1, imm=LIMIT)
    e(0x7B, dst=10, src=1, off=-248)


def project(scope, before, native, copies, after):
    check(type(scope) is completion.Scope and type(before) is type(after) is bytes)
    check(len(before) == len(after) == completion.STATE_BYTES)
    check(type(native) is type(copies) is bytes)
    check(
        len(native) == windows.LIMIT * windows.RECORD_BYTES and len(copies) == LIMIT * RECORD_BYTES
    )
    for raw in (before, after):
        check(raw[144:] == bytes(completion.STATE_BYTES - 144))
    matches = all(
        raw[:8] == struct.pack("<Q", scope.epoch) and raw[64:96] == completion._stamp(scope)
        for raw in (before, after)
    )
    header = b"".join(raw[8:64] + raw[96:144] for raw in (before, after))
    return dict(
        mode=MODE,
        frames=(header, native, copies),
        status=dict(
            scope_matches=matches,
            stable=before == after,
            sealed=after[8:16] == struct.pack("<Q", 2),
        ),
    )
