"""Unattached ARM64 BPF copy primitive, NOT a qualified source or GPU authority.

All seeds, including function addresses and target generations, are UNAUTHENTICATED
caller inputs. A future loader must establish their original execution/module
provenance before attaching anything. No syscall, hook/FD creation, kernel walk,
address export, persistence, profile registration or accounting occurs here.
Use a fresh private map per capture epoch; never rearm/rebind a previous map.
"""

import hashlib
import struct
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

from gpu_platform_evidence import canonical

from gpu_platform_agent import gsp_free_diagnostic as diagnostic
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _Program

STATE_BYTES = 400
ENTRY, TX, RX = 96, 192, 288
FRAME_END, WORKERS = 384, 384
MAX_DEPTH = 8
# Exact signed ELF: w19 is the element index at BOTH copy calls; portMemCopy
# tail-branches to os_mem_copy without touching x19 (AAPCS64 preserved register).
# Reject continuation pages before reading even function4: user-controlled data
# in another RPC's later page can mimic a perfectly checksummed Free envelope.
ELEMENT_INDEX_OFFSET = 19 * 8
TX_RETURN_OFFSET = 296
RX_RETURN_OFFSET = 120


def _check(value: bool, reason: str = "native-seed") -> None:
    if not value:
        raise diagnostic.DiagnosticError(reason)


@dataclass(frozen=True, repr=False)
class Seed:
    binding: diagnostic.Binding
    epoch: int
    owner: int  # original actor LABEL, not a restriction to a single cleanup worker
    send_function: int
    receive_function: int

    def __repr__(self) -> str:
        return "Seed(<private unqualified diagnostic inputs>)"

    def __post_init__(self) -> None:
        _check(type(self.binding) is diagnostic.Binding)
        _check(diagnostic._uint(self.epoch, 64, positive=True))
        _check(diagnostic._uint(self.owner, 64, positive=True))
        _check(0 < self.owner >> 32 < 2**31 and 0 < self.owner & 0xFFFFFFFF < 2**31)
        for value in (self.send_function, self.receive_function):
            _check(
                diagnostic._uint(value, 64, positive=True)
                and value % 4 == 0
                and value + 1000 < 2**64
            )
        _check(self.send_function != self.receive_function)


def _stamp(seed: Seed) -> bytes:
    # Kept only in our temporary map. Hashing these labels does NOT attest them.
    return hashlib.sha256(canonical(asdict(seed))).digest()


def initial_state(seed: Seed) -> bytes:
    _check(type(seed) is Seed)
    # epoch, armed, phase, depth, workspace*, destination*, errors, active pid_tgid+1
    # Disarmed until a future qualified loader has installed/verified both owned
    # links and original execution/current seeds. No implicit initial authority.
    return struct.pack("<8Q", seed.epoch, 0, 0, 0, 0, 0, 0, 0) + _stamp(seed) + bytes(304)


class _CopyProgram(_Program):
    def constant(self, register, value):
        def signed(v):
            return v - 2**32 if v & 2**31 else v

        self.emit(0x18, dst=register, imm=signed(value & 0xFFFFFFFF))
        self.emit(0, imm=signed(value >> 32))

    def guard(self, seed):
        self.identity_guard(seed.epoch, _stamp(seed))

    def identity_guard(self, epoch, stamp):
        e, b = self.emit, self.branch
        for offset, value in [
            (0, epoch),
            *[
                (64 + 8 * index, word)
                for index, (word,) in enumerate(struct.iter_unpack("<Q", stamp))
            ],
        ]:
            e(0x79, dst=1, src=7, off=offset)
            self.constant(2, value)
            b(0x5D, "exit", dst=1, src=2)
        for offset, expected in ((8, 1), (48, 0)):
            e(0x79, dst=1, src=7, off=offset)
            b(0x55, "exit", dst=1, imm=expected)

    def compare_word(self, offset, value, destination="error"):
        self.emit(0x61, dst=1, src=10, off=-128 + offset)
        self.constant(2, value)
        self.branch(0x5D, destination, dst=1, src=2)

    def read(self, destination, size, source_register, source_offset=0):
        self.emit(0xBF, dst=3, src=source_register)
        if source_offset:
            self.emit(0x07, dst=3, imm=source_offset)
        self.address(1, destination)
        self.emit(0xB7, dst=2, imm=size)
        self.emit(0x85, imm=113)  # probe_read_kernel, fixed public envelope only
        self.branch(0x55, "error", dst=0, imm=0)

    def retain(self, offset):
        for index in range(0, 96, 8):
            self.emit(0x79, dst=1, src=10, off=-128 + index)
            self.emit(0x7B, dst=7, src=1, off=offset + index)

    def finish(self):
        # Reuse the existing emitter/map/branch ABI, not its lifecycle policy.
        self.label("error")
        self.emit(0xB7, dst=1, imm=1)
        self.emit(0xDB, dst=7, src=1, off=48, imm=0x40)  # sticky OR, never clears
        self.label("exit")
        self.emit(0xB7, imm=0)
        self.emit(0x95)
        for index, name, op, dst, src, imm in self.branches:
            self.code[index] = struct.pack(
                "=BBhi", op, dst | src << 4, self.labels[name] - index - 1, imm
            )
        _check(len(self.code) < 512, "native-program-bound")
        return b"".join(self.code)


def instructions(state_fd: int, seed: Seed, kind: str) -> bytes:
    _check(type(state_fd) is int and 0 <= state_fd < 2**31)
    _check(type(seed) is Seed and type(kind) is str and kind in ("entry", "return"))
    p = _CopyProgram()
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)  # fixed ARM64 pt_regs: x0/x1/x2/x30, no private layout
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)  # observed worker, not inferred actor ownership
    e(0x07, dst=0, imm=1)  # encode even idle/IRQ pid_tgid=0 without a sentinel clash
    e(0x7B, dst=10, src=0, off=-24)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    p.guard(seed)
    if kind == "entry":
        e(0x79, dst=1, src=7, off=56)
        e(0x79, dst=2, src=10, off=-24)
        b(0x5D, "outer-entry", dst=1, src=2)
        # Only the active frame's worker can nest or return that frame. Other
        # workers can deliver the next original-target response, not steal it.
        e(0x79, dst=1, src=7, off=24)
        b(0x35, "error", dst=1, imm=MAX_DEPTH)
        b(0x15, "error", dst=1, imm=0)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=7, src=1, off=24)
        e(0x79, dst=1, src=6, off=240)
        for address in (
            seed.send_function + TX_RETURN_OFFSET,
            seed.receive_function + RX_RETURN_OFFSET,
        ):
            p.constant(2, address)
            b(0x1D, "error", dst=1, src=2)
        b(0x05, "exit")
        p.label("outer-entry")
        e(0x79, dst=1, src=6, off=240)  # x30 contains return LR, not CALL PC
        p.constant(2, seed.send_function + TX_RETURN_OFFSET)
        b(0x1D, "tx", dst=1, src=2)
        p.constant(2, seed.receive_function + RX_RETURN_OFFSET)
        b(0x5D, "exit", dst=1, src=2)
        e(0xB7, dst=9, imm=2)  # expected global phase for RX
        # RX must use the workspace observed in THIS target's TX, not an
        # address guessed from a previous call or a private driver structure.
        e(0x79, dst=2, src=7, off=32)
        e(0x79, dst=1, src=6, off=0)
        b(0x5D, "exit", dst=1, src=2)
        b(0x05, "arguments")
        p.label("tx")
        e(0xB7, dst=9, imm=0)
        p.label("arguments")
        e(0x79, dst=1, src=6, off=ELEMENT_INDEX_OFFSET)  # canonical first-index x19 == 0
        b(0x55, "exit", dst=1, imm=0)
        e(0x79, dst=1, src=6, off=16)
        b(0x55, "exit", dst=1, imm=4096)
        # Public queue entries AND staging workspace are 4096-aligned. Pointer
        # values are facts of this copy, not authenticated queue ownership.
        for offset in (0, 8):
            e(0x79, dst=1, src=6, off=offset)
            b(0x15, "error", dst=1, imm=0)
            e(0x57, dst=1, imm=4095)
            b(0x55, "error", dst=1, imm=0)
        e(0x79, dst=8, src=6, off=8)
        e(0x79, dst=1, src=6, off=0)
        b(0x1D, "error", dst=1, src=8)
        # Shared queue discovery: function4 first, then target16 only for Free.
        # Never publish another target's bytes. Original target generation still
        # needs an independent authenticated allocation source in the loader.
        p.read(-68, 4, 8, 60)
        p.compare_word(60, 10, "exit")
        p.read(-48, 16, 8, 80)
        for offset, value in (
            (80, seed.binding.client),
            (84, seed.binding.parent),
            (88, seed.binding.object),
        ):
            p.compare_word(offset, value, "exit")
        p.read(-128, 60, 8)
        p.read(-64, 16, 8, 64)  # total = 4+16+60+16 = 96, not a whole page
        for offset, value in (
            (40, 1),
            (48, diagnostic.HEADER_VERSION),
            (52, diagnostic.SIGNATURE),
            (56, 48),
            (60, 10),
            (76, 0),
        ):
            p.compare_word(offset, value)
        b(0x15, "claim", dst=9, imm=0)
        e(0x61, dst=1, src=10, off=-56)  # RX rpc.sequence
        e(0x61, dst=2, src=7, off=TX + 72)  # original TX rpc.sequence
        b(0x5D, "error", dst=1, src=2)
        p.label("claim")
        p.guard(seed)
        e(0xBF, dst=0, src=9)
        e(0xBF, dst=1, src=9)
        e(0x07, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=16, imm=0xF1)
        b(0x5D, "error", dst=0, src=9)
        p.retain(ENTRY)
        b(0x55, "keep-workspace", dst=9, imm=0)
        e(0x7B, dst=7, src=8, off=32)
        p.label("keep-workspace")
        e(0x79, dst=1, src=6, off=0)
        e(0x7B, dst=7, src=1, off=40)
        e(0x79, dst=1, src=10, off=-24)
        e(0x7B, dst=7, src=1, off=56)
        e(0x7A, dst=7, off=24, imm=1)
        e(0x79, dst=1, src=10, off=-16)
        b(0x55, "rx-worker", dst=9, imm=0)
        e(0x7B, dst=7, src=1, off=WORKERS)
        b(0x05, "exit")
        p.label("rx-worker")
        e(0x7B, dst=7, src=1, off=WORKERS + 8)
    else:
        e(0x79, dst=1, src=7, off=56)
        e(0x79, dst=2, src=10, off=-24)
        b(0x5D, "exit", dst=1, src=2)
        e(0x79, dst=1, src=7, off=24)
        b(0x15, "unpaired-return", dst=1, imm=0)
        b(0x35, "ignored-return", dst=1, imm=2)
        e(0x79, dst=9, src=7, off=16)
        b(0x15, "pending", dst=9, imm=1)
        b(0x55, "error", dst=9, imm=3)
        p.label("pending")
        e(0x79, dst=8, src=7, off=40)
        e(0x79, dst=1, src=6, off=0)  # os_mem_copy returns destination, not NV_STATUS
        b(0x5D, "error", dst=1, src=8)
        p.read(-128, 96, 8)
        for offset in range(0, 96, 8):
            e(0x79, dst=1, src=10, off=-128 + offset)
            e(0x79, dst=2, src=7, off=ENTRY + offset)
            b(0x5D, "error", dst=1, src=2)
        p.guard(seed)
        b(0x15, "retain-tx", dst=9, imm=1)
        p.retain(RX)
        b(0x05, "publish")
        p.label("retain-tx")
        p.retain(TX)
        p.label("publish")
        # Preserve the TX workspace between packets, then erase it at RX end.
        b(0x15, "clear-other-pointers", dst=9, imm=1)
        e(0x7A, dst=7, off=32, imm=0)
        p.label("clear-other-pointers")
        for offset in (40, 56):
            e(0x7A, dst=7, off=offset, imm=0)
        e(0x79, dst=1, src=7, off=24)
        e(0x07, dst=1, imm=-1)
        e(0x7B, dst=7, src=1, off=24)
        e(0xBF, dst=0, src=9)
        e(0xBF, dst=1, src=9)
        e(0x07, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=16, imm=0xF1)
        b(0x5D, "error", dst=0, src=9)
        b(0x05, "exit")
        p.label("ignored-return")
        e(0x07, dst=1, imm=-1)
        e(0x7B, dst=7, src=1, off=24)
        b(0x05, "exit")
        p.label("unpaired-return")
        b(0x05, "error")  # active worker but lost/invalid depth
    if kind == "entry":
        b(0x05, "exit")
    # Every return path already branches. An additional jump here is dead
    # code: Linux rejects it in CFG validation before symbolic verification.
    return p.finish()


@dataclass(frozen=True)
class CapturedPair:
    tx: diagnostic.FreeRecord
    response: diagnostic.FreeRecord
    frames: tuple[bytes, bytes] = field(repr=False)
    worker_ids: tuple[int, int] = field(repr=False)
    phase: str = field(default="captured-copies", init=False)
    identity_authenticated: bool = field(default=False, init=False)
    queue_currentness_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode_snapshot(
    seed: Seed, raw: bytes, *, current: Callable[[], diagnostic.Binding]
) -> CapturedPair:
    """Return bounded Free frames/digests/statuses; never pointers or raw maps.

    A future loader must additionally seal owned hooks/miss counts and retain raw
    frames through the existing observation journal. This is not that loader or
    a persisted ACK. Replaying forged labels/maps cannot grant any authority.
    """
    _check(
        type(seed) is Seed and type(raw) is bytes and len(raw) == STATE_BYTES,
        "native-snapshot-shape",
    )
    _check(
        raw[:96] == struct.pack("<8Q", seed.epoch, 1, 4, 0, 0, 0, 0, 0) + _stamp(seed),
        "native-incomplete-or-gap",
    )
    _check(raw[ENTRY:TX] == raw[RX:FRAME_END], "native-last-frame")
    workers = struct.unpack_from("<2Q", raw, WORKERS)
    _check(
        all((value >> 32) < 2**31 and (value & 0xFFFFFFFF) < 2**31 for value in workers),
        "native-worker-shape",
    )  # never project pointer-shaped data as a worker ID

    def original():
        try:
            value = current()
        except Exception:
            raise diagnostic.DiagnosticError("native-current-reader-failed") from None
        _check(type(value) is diagnostic.Binding and value == seed.binding, "current-binding")

    original()
    records = []
    frames = (raw[TX:RX], raw[RX:FRAME_END])
    for event, direction, offset in ((0, "tx", TX), (1, "rx", RX)):
        packet = diagnostic.Copy(
            seed.binding,
            event,
            direction,
            diagnostic.CALLSITES[direction],
            raw[offset : offset + 96],
        )
        records.append(diagnostic.decode(packet, seed.binding))
    _check(records[0].rpc_sequence == records[1].rpc_sequence, "native-rpc-sequence")
    original()
    # Do NOT feed observed queue numbers back as trusted expected anchors to
    # FreeCopySession. Capture is not independent queue-currentness validation.
    return CapturedPair(records[0], records[1], frames, workers)
