"""Unattached original-cgroup GSP allocation REQUEST metadata capture.

Discover the issuer/handles at the actual TX copy, not from manual handle seeds
or mutable userspace ioctl readback. A copied request is NOT a successful alloc,
authenticated source, complete inventory, firmware response or physical fact.
No loader/syscall, private structure walk, payload export, journal or accounting.
"""

import hashlib
import struct
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from uuid import UUID

from gpu_platform_evidence import canonical

from gpu_platform_agent import gsp_free_diagnostic as diagnostic
from gpu_platform_agent.gsp_free_copy_program import (
    ELEMENT_INDEX_OFFSET,
    MAX_DEPTH,
    TX_RETURN_OFFSET,
    _CopyProgram,
)

PREFIX_BYTES = 112  # queue48 + RPC32 + allocation metadata32, NO params[]
STATE_BYTES = 328
ENTRY, COPIED, WORKER = 96, 208, 320
ENTRY_READS = ((60, 4), (0, 60), (64, 48))


def _stamp(scope):
    return hashlib.sha256(canonical(asdict(scope))).digest()


def _check(value, reason="origin-scope"):
    if not value:
        raise diagnostic.DiagnosticError(reason)


@dataclass(frozen=True, repr=False)
class Scope:
    cluster_uid: str
    node_uid: str
    boot_id: str
    source_uid: str
    execution_uid: str
    capture_epoch: str
    source_revision: int
    epoch: int
    group_id: int
    level: int
    send_function: int

    def __post_init__(self):
        for name in (
            "cluster_uid",
            "node_uid",
            "boot_id",
            "source_uid",
            "execution_uid",
            "capture_epoch",
        ):
            value = getattr(self, name)
            try:
                _check(type(value) is str and len(value) == 36 and str(UUID(value)) == value)
            except ValueError:
                raise diagnostic.DiagnosticError("origin-scope") from None
        for value in (self.source_revision, self.epoch, self.group_id):
            _check(diagnostic._uint(value, 64, positive=True))
        _check(type(self.level) is int and 0 <= self.level <= 32)
        _check(
            diagnostic._uint(self.send_function, 64, positive=True)
            and self.send_function % 4 == 0
            and self.send_function + 1000 < 2**64
        )

    def __repr__(self):
        return "Scope(<private unqualified original-cgroup labels>)"


def initial_state(scope: Scope) -> bytes:
    _check(type(scope) is Scope)
    # Same epoch/disarmed/phase/depth/pointer/error/worker+1 ABI as copy primitive.
    return struct.pack("<8Q", scope.epoch, 0, 0, 0, 0, 0, 0, 0) + _stamp(scope) + bytes(232)


def instructions(state_fd: int, scope: Scope, kind: str) -> bytes:
    _check(type(state_fd) is int and 0 <= state_fd < 2**31)
    _check(type(scope) is Scope and type(kind) is str and kind in ("entry", "return"))
    p = _CopyProgram()
    e, b = p.emit, p.branch

    def original_group():
        p.identity_guard(scope.epoch, _stamp(scope))
        e(0xB7, dst=1, imm=scope.level)
        e(0x85, imm=123)  # current ANCESTOR cgroup ID, not a PID/name/handle guess
        p.constant(1, scope.group_id)
        b(0x5D, "exit", dst=0, src=1)

    def retain(offset):
        for at in range(0, PREFIX_BYTES, 8):
            e(0x79, dst=1, src=10, off=-128 + at)
            e(0x7B, dst=7, src=1, off=offset + at)

    e(0xBF, dst=6, src=1)
    e(0x85, imm=14)
    # Prefix112 occupies [-128,-16); keep worker temporaries OUTSIDE that range.
    e(0x7B, dst=10, src=0, off=-144)
    e(0x07, imm=1)
    e(0x7B, dst=10, src=0, off=-152)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    original_group()
    # One prospective REQUEST witness, not a continuous allocation inventory.
    # Freeze a completed record; later traffic cannot overwrite it or require
    # userspace to detach in the few instructions before the next driver RPC.
    # A competing/incomplete frame below still causes a sticky GAP. A complete
    # witness cannot be rebound/rearmed or certify a later handle generation.
    e(0x79, dst=1, src=7, off=16)
    b(0x15, "exit", dst=1, imm=2)
    if kind == "entry":
        e(0x79, dst=1, src=7, off=56)
        e(0x79, dst=2, src=10, off=-152)
        b(0x5D, "outer", dst=1, src=2)
        e(0x79, dst=1, src=7, off=24)
        b(0x35, "error", dst=1, imm=MAX_DEPTH)
        b(0x15, "error", dst=1, imm=0)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=7, src=1, off=24)
        e(0x79, dst=1, src=6, off=240)
        p.constant(2, scope.send_function + TX_RETURN_OFFSET)
        b(0x1D, "error", dst=1, src=2)
        b(0x05, "exit")
        p.label("outer")
        e(0x79, dst=1, src=6, off=240)
        p.constant(2, scope.send_function + TX_RETURN_OFFSET)
        b(0x5D, "exit", dst=1, src=2)
        e(0x79, dst=1, src=6, off=ELEMENT_INDEX_OFFSET)
        b(0x55, "exit", dst=1, imm=0)
        e(0x79, dst=1, src=6, off=16)
        b(0x55, "exit", dst=1, imm=4096)
        for offset in (0, 8):
            e(0x79, dst=1, src=6, off=offset)
            b(0x15, "error", dst=1, imm=0)
            e(0x57, dst=1, imm=4095)
            b(0x55, "error", dst=1, imm=0)
        e(0x79, dst=8, src=6, off=8)
        e(0x79, dst=1, src=6, off=0)
        b(0x1D, "error", dst=1, src=8)
        p.read(-68, 4, 8, 60)
        p.compare_word(60, 103, "exit")
        p.read(-128, 60, 8)
        p.read(-64, 48, 8, 64)
        for offset, value in (
            (48, diagnostic.HEADER_VERSION),
            (52, diagnostic.SIGNATURE),
            (60, 103),
            (64, diagnostic.PENDING),
            (68, diagnostic.PENDING),
            (76, 0),
        ):
            p.compare_word(offset, value)
        original_group()
        e(0xB7, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=16, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
        retain(ENTRY)
        e(0x79, dst=1, src=6, off=0)
        e(0x7B, dst=7, src=1, off=40)
        e(0x79, dst=1, src=10, off=-152)
        e(0x7B, dst=7, src=1, off=56)
        e(0x7A, dst=7, off=24, imm=1)
        e(0x79, dst=1, src=10, off=-144)
        e(0x7B, dst=7, src=1, off=WORKER)
    else:
        e(0x79, dst=1, src=7, off=56)
        e(0x79, dst=2, src=10, off=-152)
        b(0x5D, "exit", dst=1, src=2)
        e(0x79, dst=1, src=7, off=24)
        b(0x15, "error", dst=1, imm=0)
        b(0x35, "nested-return", dst=1, imm=2)
        e(0x79, dst=1, src=7, off=16)
        b(0x55, "error", dst=1, imm=1)
        e(0x79, dst=8, src=7, off=40)
        e(0x79, dst=1, src=6, off=0)
        b(0x5D, "error", dst=1, src=8)
        p.read(-128, PREFIX_BYTES, 8)
        for at in range(0, PREFIX_BYTES, 8):
            e(0x79, dst=1, src=10, off=-128 + at)
            e(0x79, dst=2, src=7, off=ENTRY + at)
            b(0x5D, "error", dst=1, src=2)
        original_group()
        retain(COPIED)
        for offset in (24, 40, 56):
            e(0x7A, dst=7, off=offset, imm=0)
        e(0xB7, imm=1)
        e(0xB7, dst=1, imm=2)
        e(0xDB, dst=7, src=1, off=16, imm=0xF1)
        b(0x55, "error", dst=0, imm=1)
        b(0x05, "exit")
        p.label("nested-return")
        e(0x07, dst=1, imm=-1)
        e(0x7B, dst=7, src=1, off=24)
    b(0x05, "exit")
    return p.finish()


@dataclass(frozen=True, repr=False)
class RequestOrigin:
    client: int
    parent: int
    object: int
    klass: int
    actor: int
    queue_sequence: int
    rpc_sequence: int
    rpc_length: int
    element_count: int
    params_size: int
    flags: int
    request_status: int
    prefix: bytes
    copied_request_only: bool = field(default=True, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    checksum_verified: bool = field(default=False, init=False)
    successful_allocation: bool = field(default=False, init=False)
    generation_established: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)

    def __repr__(self):
        return "RequestOrigin(<private copied-request metadata; NOT allocation authority>)"


def decode_snapshot(scope: Scope, raw: bytes, *, current: Callable[[], Scope]) -> RequestOrigin:
    _check(
        type(scope) is Scope and type(raw) is bytes and len(raw) == STATE_BYTES,
        "origin-snapshot-shape",
    )
    _check(
        raw[:96] == struct.pack("<8Q", scope.epoch, 1, 2, 0, 0, 0, 0, 0) + _stamp(scope),
        "origin-incomplete-or-gap",
    )
    prefix = raw[COPIED:WORKER]
    _check(raw[ENTRY:COPIED] == prefix, "origin-prefix-mismatch")
    actor = struct.unpack_from("<Q", raw, WORKER)[0]
    _check(0 < actor >> 32 < 2**31 and 0 < actor & 0xFFFFFFFF < 2**31, "origin-actor")

    def original():
        try:
            value = current()
        except Exception:
            raise diagnostic.DiagnosticError("origin-current-reader-failed") from None
        _check(type(value) is Scope and asdict(value) == asdict(scope), "origin-current")

    original()
    _check(prefix[:32] == bytes(32) and prefix[44:48] == bytes(4), "origin-nonCC-subset")
    _, queue, count = struct.unpack_from("<3I", prefix, 32)
    version, signature, length, function, result, private, sequence, gfid = struct.unpack_from(
        "<8I", prefix, 48
    )
    client, parent, obj, klass, status, size, flags, reserved = struct.unpack_from(
        "<8I", prefix, 80
    )
    _check(
        version == diagnostic.HEADER_VERSION
        and signature == diagnostic.SIGNATURE
        and function == 103
        and result == private == diagnostic.PENDING
        and gfid == 0,
        "origin-request-ABI",
    )
    # R580 NV01_ROOT is class zero. Its initial client request can have a
    # null parent/object; those observed zeros are not a lost copy. Retain
    # only that closed root shape, not partial zero non-root identities.
    root_request = parent == obj == klass == 0
    _check(
        count > 0
        and length >= 64
        and client > 0
        and (root_request or obj > 0 and klass > 0)
        and reserved == 0,
        "origin-metadata",
    )
    # Never validate a variable-size request's checksum over a truncated prefix,
    # interpret flags/status as firmware success, or invent a generation here.
    original()
    return RequestOrigin(
        client,
        parent,
        obj,
        klass,
        actor,
        queue,
        sequence,
        length,
        count,
        size,
        flags,
        status,
        prefix,
    )
