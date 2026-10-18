"""Bounded, offline-only Free-copy diagnostics for the pinned Spark 580 ABI.

No hook, kernel read, journal, ACK, reservation, release or accounting operation.
Caller-supplied identity/callsite/CC labels are UNTRUSTED: equality checks do not
authenticate them. Even a matched pair is not proof of submit/consume, firmware
completion, whole allocation return, fence, FD/VMA custody or current authority.
Feed future qualified raw collection through the existing observation/archive
path; this module neither registers a physical profile nor persists replay state.
"""

import hashlib
import os
import struct
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from uuid import UUID

MODULE_SHA256 = "b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719"
PROFILE = "spark-580.178.04-free-copy-diagnostic-v1"
HEADER_VERSION = 0x03000000
SIGNATURE = 0x43505256
FREE = 10
PENDING = 0xFFFFFFFF
PAGE_BYTES = 4096
QUEUE_HEADER_BYTES = 48
RPC_HEADER_BYTES = 32
FREE_BYTES = 16
RPC_BYTES = RPC_HEADER_BYTES + FREE_BYTES
CAPTURE_BYTES = QUEUE_HEADER_BYTES + RPC_BYTES  # 96, already 8-byte padded
# Public ARM64 ELF CALL instruction offsets, NOT live addresses or LR values.
CALLSITES = {"tx": ("GspMsgQueueSendCommand", 292), "rx": ("GspMsgQueueReceiveStatus", 116)}


class DiagnosticError(ValueError):
    """Closed reason codes only: never include raw payload or object handles."""


class StaleRevision(DiagnosticError):
    """A competing caller must inspect state; no automatic retry or GAP reset."""


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise DiagnosticError(reason)


def _uint(value: object, bits: int, *, positive: bool = False) -> bool:
    return type(value) is int and int(positive) <= value < 2**bits


@dataclass(frozen=True)
class Binding:
    """Untrusted expected provenance; opaque epochs must not be kernel addresses."""

    cluster_uid: str
    node_uid: str
    boot_id: str
    source_uid: str
    execution_uid: str
    capture_epoch: str
    queue_epoch: str
    source_revision: int
    process_birth: int
    client_generation: int
    object_generation: int
    client: int = field(repr=False)
    parent: int = field(repr=False)
    object: int = field(repr=False)
    module_sha256: str = MODULE_SHA256
    profile: str = PROFILE

    def __post_init__(self) -> None:
        for name in (
            "cluster_uid",
            "node_uid",
            "boot_id",
            "source_uid",
            "execution_uid",
            "capture_epoch",
            "queue_epoch",
        ):
            value = getattr(self, name)
            _require(type(value) is str and len(value) == 36, "binding")
            try:
                _require(str(UUID(value)) == value, "binding")
            except ValueError:
                raise DiagnosticError("binding") from None
        for name in ("source_revision", "process_birth", "client_generation", "object_generation"):
            _require(_uint(getattr(self, name), 64, positive=True), "binding")
        _require(_uint(self.client, 32, positive=True), "binding")
        _require(_uint(self.parent, 32), "binding")
        _require(_uint(self.object, 32, positive=True), "binding")
        _require(self.module_sha256 == MODULE_SHA256 and self.profile == PROFILE, "profile")


@dataclass(frozen=True)
class Copy:
    binding: Binding = field(repr=False)
    event: int
    direction: str
    callsite: tuple[str, int]
    raw: bytes = field(repr=False)
    copied_bytes: int = PAGE_BYTES
    returned: bool = True
    encrypted: bool = False
    lost_events: int = 0


@dataclass(frozen=True)
class FreeRecord:
    queue_sequence: int
    rpc_sequence: int
    rpc_result: int
    private_result: int
    parameter_status: int
    frame_sha256: str


def decode(copy: Copy, expected: Binding) -> FreeRecord:
    """Validate exactly 96 bytes of one non-CC Free envelope, never whole pages.

    Reject rather than truncate trailing data. This envelope covers all bytes in
    the non-CC checksum; the other 4000 queue-page bytes are deliberately unread.
    No multi-element, different RPC, vGPU GFID or encrypted format is supported.
    """
    _require(type(copy) is Copy and type(expected) is Binding, "shape")
    _require(type(copy.binding) is Binding and copy.binding == expected, "binding")
    _require(type(copy.direction) is str and copy.direction in CALLSITES, "direction")
    site = copy.callsite
    _require(
        type(site) is tuple
        and len(site) == 2
        and type(site[0]) is str
        and type(site[1]) is int
        and site == CALLSITES[copy.direction],
        "callsite",
    )
    _require(_uint(copy.event, 64), "event")
    _require(type(copy.copied_bytes) is int and copy.copied_bytes == PAGE_BYTES, "copy-size")
    _require(copy.returned is True, "partial-copy")
    _require(copy.encrypted is False, "cc-unsupported")
    _require(type(copy.lost_events) is int and copy.lost_events == 0, "event-loss")
    _require(type(copy.raw) is bytes and len(copy.raw) == CAPTURE_BYTES, "capture-size")
    raw = copy.raw
    # Strict canonical non-CC subset, not an assertion that every non-CC buffer
    # has zero auth/AAD bytes. Unknown/stale metadata is unsupported.
    _require(raw[:32] == bytes(32) and raw[44:48] == bytes(4), "queue-metadata")
    _, queue_sequence, count = struct.unpack_from("<3I", raw, 32)
    _require(count == 1, "element-count")
    version, signature, length, function, result, private, sequence, gfid = struct.unpack_from(
        "<8I", raw, QUEUE_HEADER_BYTES
    )
    _require(version == HEADER_VERSION and signature == SIGNATURE, "rpc-abi")
    _require(length == RPC_BYTES and function == FREE and gfid == 0, "free-envelope")
    # Vendor _checkSum32: XOR 64-bit words then fold high/low 32 bits. Not CRC.
    checksum = 0
    for (word,) in struct.iter_unpack("<Q", raw):
        checksum ^= word
    _require(((checksum >> 32) ^ (checksum & 0xFFFFFFFF)) == 0, "checksum")
    client, parent, object_handle, status = struct.unpack_from("<4I", raw, 80)
    _require(
        (client, parent, object_handle) == (expected.client, expected.parent, expected.object),
        "free-target",
    )
    if copy.direction == "tx":
        _require(result == private == PENDING and status == 0, "request-status")
    else:
        _require(result != PENDING, "response-pending")
    return FreeRecord(
        queue_sequence, sequence, result, private, status, hashlib.sha256(raw).hexdigest()
    )


@dataclass(frozen=True)
class State:
    revision: int = 0
    phase: str = "await-tx"
    reason: str | None = None
    response: FreeRecord | None = None
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


class FreeCopySession:
    """One pair, bounded RAM state and in-process CAS; no durable ACK or recovery.

    A new instance has no prior TX: RX after restart becomes GAP. Forked children
    cannot inherit the original session, even with the same untrusted labels.
    Check process ownership BEFORE every inherited lock and around callbacks.
    Replaying both retained raw events can reproduce a diagnostic only, not
    current authority.
    Queue anchors need a future qualified collector; taking observed numbers as
    anchors cannot establish complete queue history. Other traffic/interleaving
    and sequence wrap are unsupported, never silently skipped or resynchronized.
    """

    def __init__(self, binding: Binding, *, tx_queue: int, rx_queue: int, rpc_sequence: int):
        _require(type(binding) is Binding, "binding")
        _require(
            all(_uint(v, 32) and v < PENDING for v in (tx_queue, rx_queue, rpc_sequence)),
            "sequence-anchor",
        )
        self._binding = binding
        self._anchors = (tx_queue, rx_queue, rpc_sequence)
        self._state = State()
        self._last: Copy | None = None
        self._last_revision: int | None = None
        self._pid = os.getpid()
        self._lock = threading.Lock()

    def _owned(self) -> None:
        _require(self._pid == os.getpid(), "session-owner")

    @property
    def state(self) -> State:
        self._owned()
        with self._lock:
            return self._state

    def _gap(self, reason: str) -> None:
        self._owned()
        self._state = State(self._state.revision + 1, "gap", reason)
        self._last = None
        self._last_revision = None

    def _current(self, current: Callable[[], Binding]) -> Binding:
        self._owned()
        try:
            value = current()
        except Exception:
            raise DiagnosticError("current-reader-failed") from None
        self._owned()
        _require(type(value) is Binding and value == self._binding, "current-binding")
        return value

    def observe(
        self, copy: Copy, *, expected_revision: int, current: Callable[[], Binding]
    ) -> State:
        self._owned()
        with self._lock:
            _require(type(expected_revision) is int and expected_revision >= 0, "revision")
            _require(self._state.phase != "gap", "gap")
            try:
                _require(type(copy) is Copy, "shape")
                before = self._current(current)
                # Exact immediate retransmission is idempotent, including after
                # matched RX. A changed payload with the same event is NOT a retry.
                if self._last is not None and copy.event == self._last.event:
                    # Dataclass equality alone accepts True == 1, bytearray ==
                    # bytes, etc. Reapply the strict bounded schema on retries.
                    decode(copy, self._binding)
                    _require(copy == self._last, "replay-conflict")
                    if expected_revision not in (self._last_revision, self._state.revision):
                        raise StaleRevision("stale-revision")
                    self._current(current)
                    return self._state
                if expected_revision != self._state.revision:
                    raise StaleRevision("stale-revision")
                record = decode(copy, self._binding)
                phase = self._state.phase
                _require(phase in ("await-tx", "await-rx"), "pair-closed")
                _require(copy.direction == ("tx" if phase == "await-tx" else "rx"), "order")
                _require(copy.event == (0 if phase == "await-tx" else 1), "event-order")
                tx, rx, rpc = self._anchors
                _require(
                    record.queue_sequence == (tx if phase == "await-tx" else rx), "queue-sequence"
                )
                _require(record.rpc_sequence == rpc, "rpc-sequence")
                after = self._current(current)
                _require(after == before, "current-binding")
                self._last = copy
                self._last_revision = self._state.revision
                # Even nonzero firmware/parameter results are matched diagnostics,
                # not transport errors swallowed into a boolean success.
                self._state = State(
                    self._state.revision + 1,
                    "await-rx" if phase == "await-tx" else "matched-copies",
                    response=record if phase == "await-rx" else None,
                )
                return self._state
            except StaleRevision:
                raise
            except Exception as error:
                self._owned()  # A callback fork cannot mutate the inherited state.
                reason = str(error) if type(error) is DiagnosticError else "current-reader-failed"
                self._gap(reason)
                raise DiagnosticError(reason) from None

    def finish(self, *, expected_revision: int) -> State:
        """Explicit stream end with no response remains GAP, never timeout release."""
        self._owned()
        with self._lock:
            if type(expected_revision) is not int or expected_revision != self._state.revision:
                raise StaleRevision("stale-revision")
            if self._state.phase not in ("matched-copies", "gap"):
                self._gap("incomplete-stream")
            return self._state
