"""UNATTACHED ARM64 candidate: original Root birth -> client-specific free.

Public 580.178.04 ABI only; loaded ABI/verifier and capture integration are NOT
qualified here. Server/parameter/client keys stay private. No census, PID join,
physical release, reference retirement or accounting authority is emitted.
"""

import struct

from gpu_platform_agent.rm_client_context_program import root
from gpu_platform_agent.rm_client_retirement_abi import (
    ALLOC_HEADER_BYTES,
    FREE_FLAGS_OFFSET,
    FREE_HEADER_BYTES,
    FREE_STATUS_OFFSET,
)
from gpu_platform_agent.rm_client_retirement_decode import ATTEMPT_LIMIT, BIRTH_LIMIT
from gpu_platform_agent.rm_dispatch_windows import Scope
from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

KINDS = ("birth-return", "birth-entry", "free-return", "free-entry")
SYMBOLS = (b"serverAllocClient\0", b"serverFreeResourceTree\0")
# Counters, per-thread/kind depth, per-depth frame, sticky original identities,
# birth rows, attempt rows. Identity namespace1=original native ordinal/slot;
# namespace2=original server/client. Neither is deleted on a free return.
SHAPES = (
    (2, 4, 32, 1, 0),
    (1, 16, 8, 128, 0),
    (1, 24, 80, 1024, 0),
    (1, 24, 16, 128, 0),
    (2, 4, 24, BIRTH_LIMIT, 0),
    (2, 4, 48, ATTEMPT_LIMIT, 0),
)


def instructions(scope, native, maps, kind):
    """Generate only; no loader, default profile, pinning, arming or sampling.

    Entry saves original arguments and native generation. Return NEVER reads
    argument registers as arguments. Unselected nested calls have explicit zero
    frames so their returns cannot complete an outer selected call.
    """
    check(type(scope) is Scope and kind in KINDS and type(native) is tuple and len(native) == 3)
    check(type(maps) is tuple and len(maps) == len(SHAPES))
    owned = (*native, *maps)
    check(all(type(fd) is int and 0 <= fd < 2**31 for fd in owned))
    check(len(set(owned)) == len(owned))
    counters, depths, pending, identities, births, attempts = maps
    birth, returning = kind.startswith("birth"), kind.endswith("return")
    limit, rows = (BIRTH_LIMIT, births) if birth else (ATTEMPT_LIMIT, attempts)
    p = _BoundImportProgram((scope, *native, identities))
    e, b = p.emit, p.branch

    def lookup(fd, key):
        p.map(fd)
        p.address(2, key)
        e(0x85, imm=1)

    def insert(fd, key, value):
        p.map(fd)
        p.address(2, key)
        p.address(3, value)
        e(0xB7, dst=4, imm=1)  # NOEXIST; never adopt/replace another generation
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)

    def read(target, count, offset=0, failure="error"):
        e(0x79, dst=3, src=10, off=-232)  # saved pParams, not return registers
        e(0x07, dst=3, imm=offset)
        p.address(1, target)
        e(0xB7, dst=2, imm=count)
        e(0x85, imm=113)
        b(0x55, failure, dst=0, imm=0)

    def native_root(entry):
        lookup(native[2], -16)
        b(0x15, "unselected" if entry else "error", dst=0, imm=0)
        for at, saved in ((0, -252), (8, -248)):
            e(0x79, dst=1, src=0, off=at)
            b(0x15, "error", dst=1, imm=0)
            if entry:
                e(0x63 if at == 0 else 0x7B, dst=10, src=1, off=saved)
            else:
                e(0x61 if at == 0 else 0x79, dst=2, src=10, off=saved)
                b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=1, src=0)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=1024)
        e(0x63, dst=10, src=1, off=-4)
        lookup(native[1], -4)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)
        for at, value in ((112, 1), (24, 0)):
            e(0x79, dst=1, src=9, off=at)
            b(0x55, "error", dst=1, imm=value)
        e(0x79, dst=1, src=9, off=8)
        e(0x79, dst=2, src=10, off=-16)
        b(0x5D, "error", dst=1, src=2)
        if entry:
            root(p, "unselected")
        else:
            e(0x61, dst=1, src=9, off=56)
            e(0x61, dst=2, src=10, off=-220)
            b(0x5D, "error", dst=1, src=2)

    def identity_key(namespace):
        e(0x7A, dst=10, off=-96, imm=namespace)
        for src, dst, wide in (
            (-252 if namespace == 1 else -240, -88, namespace == 2),
            (-248 if namespace == 1 else -224, -80, namespace == 1),
        ):
            e(0x79 if wide else 0x61, dst=1, src=10, off=src)
            e(0x7B, dst=10, src=1, off=dst)

    def public_row():
        e(0x61, dst=1, src=10, off=-256)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=limit)
        e(0x63, dst=10, src=1, off=-4)
        lookup(rows, -4)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=9, src=0)

    def original_claim():
        identity_key(1)
        lookup(identities, -96)
        b(0x15, "error", dst=0, imm=0)
        for at, saved, wide in ((0, -188, False), (4, -252, False), (8, -248, True)):
            e(0x79 if wide else 0x61, dst=1, src=0, off=at)
            e(0x79 if wide else 0x61, dst=2, src=10, off=saved)
            b(0x5D, "error", dst=1, src=2)

    def free_inputs(entry):
        # Re-read target together with flags; a racing prefix read must not
        # combine one original client with a different request's flags.
        read(-128, FREE_HEADER_BYTES)
        for at, saved in ((-128, -224), (-124, -220)):
            e(0x61, dst=1, src=10, off=at)
            e(0x61, dst=2, src=10, off=saved)
            b(0x5D, "error", dst=1, src=2)
        for at, shift, saved in ((-112, 0, -208), (-112, 8, -204), (-120, 0, -200)):
            e(0x61, dst=1, src=10, off=at)
            e(0x77, dst=1, imm=shift)
            e(0x57, dst=1, imm=255)
            b(0x35, "error", dst=1, imm=2)
            if entry:
                e(0x63, dst=10, src=1, off=saved)
            else:
                e(0x61, dst=2, src=10, off=saved)
                b(0x5D, "error", dst=1, src=2)
        read(-152, 8, FREE_FLAGS_OFFSET)
        if entry:
            for at, saved in ((-152, -192), (-148, -196)):
                e(0x61, dst=1, src=10, off=at)
                e(0x63, dst=10, src=1, off=saved)
        else:
            e(0x61, dst=1, src=10, off=-152)
            e(0x61, dst=2, src=10, off=-192)
            b(0x5D, "error", dst=1, src=2)
            # freeState at36 is explicitly INOUT: preserve entry, allow change.

    def clock(offset):
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=16, imm=1)
        b(0x35, "error", dst=1, imm=2 * (BIRTH_LIMIT + ATTEMPT_LIMIT))
        e(0x07, dst=1, imm=1)
        e(0x63, dst=9, src=1, off=offset)

    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.callback_init()
    p.admit()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    e(0x7B, dst=10, src=0, off=-64)
    e(0x7A, dst=10, off=-56, imm=1 if birth else 2)
    lookup(counters, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    lookup(depths, -64)
    if returning:
        b(0x15, "exit", dst=0, imm=0)
        e(0x79, dst=1, src=0)
        b(0x15, "error", dst=1, imm=0)
        b(0x35, "error", dst=1, imm=9)
        e(0x7B, dst=10, src=1, off=-48)
        lookup(pending, -64)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        for at in range(0, 80, 8):
            e(0x79, dst=1, src=8, off=at)
            e(0x7B, dst=10, src=1, off=-256 + at)
        e(0x61, dst=1, src=8)
        b(0x15, "foreign-birth-return" if birth else "pop", dst=1, imm=0)
        if birth:
            native_root(False)
            identity_key(1)
            lookup(identities, -96)
            b(0x15, "error", dst=0, imm=0)
            for at in (0, 8):
                e(0x79, dst=1, src=0, off=at)
                e(0x79, dst=2, src=10, off=-256 + at)
                b(0x5D, "error", dst=1, src=2)
            read(-128, ALLOC_HEADER_BYTES)
            # Parent/class immutable; requested resource is INOUT.
            e(0x61, dst=1, src=10, off=-124)
            b(0x55, "error", dst=1, imm=0)
            e(0x61, dst=1, src=10, off=-116)
            b(0x55, "error", dst=1, imm=0x41)
            e(0x61, dst=1, src=6)
            b(0x55, "birth-failed", dst=1, imm=0)
            for at in (-128, -120):
                e(0x61, dst=1, src=10, off=at)
                b(0x15, "error", dst=1, imm=0)
            e(0x61, dst=1, src=10, off=-128)
            e(0x61, dst=2, src=10, off=-120)
            b(0x5D, "error", dst=1, src=2)
            e(0x63, dst=10, src=1, off=-224)
            identity_key(2)
            # Value = original birth ordinal, Root ordinal, active generation.
            insert(identities, -96, -256)
            p.label("birth-failed")
        else:
            identity_key(2)
            lookup(identities, -96)
            b(0x15, "error", dst=0, imm=0)
            for at, saved, wide in ((0, -188, False), (4, -252, False), (8, -248, True)):
                e(0x79 if wide else 0x61, dst=1, src=0, off=at)
                e(0x79 if wide else 0x61, dst=2, src=10, off=saved)
                b(0x5D, "error", dst=1, src=2)
            original_claim()
            free_inputs(False)
            read(-152, 4, FREE_STATUS_OFFSET)  # parameter status is distinct from x0 status
        public_row()
        p.guard("error")
        e(0xB7, imm=1)
        e(0xB7, dst=1, imm=3)
        e(0xC3, dst=9, src=1, imm=0xF1)
        b(0x55, "error", dst=0, imm=1)
        clock(12)
        e(0x61, dst=1, src=6)
        e(0x63, dst=9, src=1, off=16 if birth else 40)
        if not birth:
            e(0x61, dst=1, src=10, off=-152)
            e(0x63, dst=9, src=1, off=36)
        b(0x05, "pop")
        if birth:
            # Observe foreign allocations only to detect key reuse. Never
            # export/adopt them. Their in-flight count must be ZERO at seal.
            p.label("foreign-birth-return")
            e(0x61, dst=1, src=6)
            b(0x55, "foreign-birth-pop", dst=1, imm=0)
            read(-128, ALLOC_HEADER_BYTES)
            e(0x61, dst=1, src=10, off=-128)
            b(0x15, "error", dst=1, imm=0)
            e(0x63, dst=10, src=1, off=-224)
            identity_key(2)
            lookup(identities, -96)
            b(0x55, "error", dst=0, imm=0)
            p.label("foreign-birth-pop")
            e(0x79, dst=1, src=7, off=24)
            b(0x15, "error", dst=1, imm=0)
            e(0xB7, dst=1, imm=-1)
            e(0xDB, dst=7, src=1, off=24)
            b(0x05, "pop")
    else:
        e(0xB7, dst=1, imm=0)
        b(0x15, "depth-read", dst=0, imm=0)
        e(0x79, dst=1, src=0)
        b(0x15, "error", dst=1, imm=0)
        p.label("depth-read")
        b(0x35, "error", dst=1, imm=8)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-48)
        for at in range(-256, -176, 8):
            e(0x7A, dst=10, off=at, imm=0)
        e(0x79, dst=1, src=6)
        e(0x7B, dst=10, src=1, off=-240)
        e(0x79, dst=1, src=6, off=8)
        e(0x7B, dst=10, src=1, off=-232)
        if birth:
            native_root(True)
            read(-128, ALLOC_HEADER_BYTES)
            for at, value in ((-128, 0), (-124, 0), (-116, 0x41)):
                e(0x61, dst=1, src=10, off=at)
                b(0x55, "error", dst=1, imm=value)
            # Same call context alone is insufficient: bind the original
            # requested hResource, including explicit nonzero requests.
            e(0x61, dst=1, src=10, off=-120)
            e(0x61, dst=2, src=9, off=56)
            b(0x5D, "error", dst=1, src=2)
            e(0x63, dst=10, src=1, off=-220)
        else:
            # Read only the target prefix BEFORE selecting an original key.
            # An unreadable/unrelated foreign request cannot fabricate birth.
            read(-128, 8, failure="unselected")
            for at, saved in ((-128, -224), (-124, -220)):
                e(0x61, dst=1, src=10, off=at)
                e(0x63, dst=10, src=1, off=saved)
            e(0x61, dst=1, src=10, off=-224)
            e(0x61, dst=2, src=10, off=-220)
            b(0x5D, "unselected", dst=1, src=2)
            identity_key(2)
            lookup(identities, -96)
            b(0x15, "unselected", dst=0, imm=0)
            for at, saved, wide in ((0, -188, False), (4, -252, False), (8, -248, True)):
                e(0x79 if wide else 0x61, dst=1, src=0, off=at)
                b(0x15, "error", dst=1, imm=0)
                e(0x7B if wide else 0x63, dst=10, src=1, off=saved)
            original_claim()
            # Verify append-only original successful birth, not just hash hit.
            e(0x61, dst=1, src=10, off=-188)
            e(0x07, dst=1, imm=-1)
            b(0x35, "error", dst=1, imm=BIRTH_LIMIT)
            e(0x63, dst=10, src=1, off=-4)
            lookup(births, -4)
            b(0x15, "error", dst=0, imm=0)
            for at, value in ((0, 3), (16, 0)):
                e(0x61, dst=1, src=0, off=at)
                b(0x55, "error", dst=1, imm=value)
            e(0x61, dst=1, src=0, off=4)
            e(0x61, dst=2, src=10, off=-252)
            b(0x5D, "error", dst=1, src=2)
            free_inputs(True)
        e(0x79, dst=1, src=10, off=-240)
        b(0x15, "error", dst=1, imm=0)
        p.guard("error")
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=0 if birth else 8, imm=1)
        b(0x35, "error", dst=1, imm=limit)
        e(0x07, dst=1, imm=1)
        e(0x63, dst=10, src=1, off=-256)
        if birth:
            identity_key(1)
            insert(identities, -96, -256)
        public_row()
        e(0xB7, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xC3, dst=9, src=1, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
        e(0x61, dst=1, src=10, off=-252 if birth else -188)
        e(0x63, dst=9, src=1, off=4)
        clock(8)
        if not birth:
            for at in range(0, 20, 4):
                e(0x61, dst=1, src=10, off=-208 + at)
                e(0x63, dst=9, src=1, off=16 + at)
        b(0x05, "push")
        p.label("unselected")
        if birth:
            e(0x7A, dst=10, off=-256, imm=0)
            e(0x7A, dst=10, off=-248, imm=0)
            e(0xB7, dst=1, imm=1)
            e(0xDB, dst=7, src=1, off=24, imm=1)
            b(0x35, "error", dst=1, imm=1024)
        else:
            e(0x79, dst=1, src=10, off=-48)
            b(0x15, "exit", dst=1, imm=1)
            # Preserve pairing but export nothing for this nested foreign call.
            for at in range(-256, -176, 8):
                e(0x7A, dst=10, off=at, imm=0)
        p.label("push")
        insert(pending, -64, -256)
        lookup(depths, -64)
        b(0x15, "first-depth", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        e(0x79, dst=2, src=10, off=-48)
        e(0xBF, dst=0, src=2)
        e(0x07, dst=0, imm=-1)
        e(0xDB, dst=8, src=2, imm=0xF1)
        e(0x79, dst=1, src=10, off=-48)
        e(0x07, dst=1, imm=-1)
        b(0x5D, "error", dst=0, src=1)
        b(0x05, "checked")
        p.label("first-depth")
        e(0x79, dst=1, src=10, off=-48)
        b(0x55, "error", dst=1, imm=1)
        insert(depths, -64, -48)
        b(0x05, "checked")

    if returning:
        p.label("pop")
        p.map(pending)
        p.address(2, -64)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
        lookup(depths, -64)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        e(0x79, dst=1, src=8)
        e(0x79, dst=2, src=10, off=-48)
        b(0x5D, "error", dst=1, src=2)
        b(0x15, "last-depth", dst=1, imm=1)
        e(0xBF, dst=0, src=1)
        e(0x07, dst=2, imm=-1)
        e(0xDB, dst=8, src=2, imm=0xF1)
        e(0x79, dst=1, src=10, off=-48)
        b(0x5D, "error", dst=0, src=1)
        b(0x05, "checked")
        p.label("last-depth")
        p.map(depths)
        p.address(2, -64)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
    p.label("checked")
    p.guard("error")
    b(0x05, "exit")
    p.label("error")
    e(0x79, dst=4, src=10, off=-304)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=4, src=1, off=48, imm=0x40)
    p.label("exit")
    p.before_exit()
    e(0xB7, imm=0)
    e(0x95)
    for i, label, op, dst, src, imm in p.branches:
        p.code[i] = struct.pack("=BBhi", op, dst | src << 4, p.labels[label] - i - 1, imm)
    check(len(p.code) < 1024)
    return b"".join(p.code)
