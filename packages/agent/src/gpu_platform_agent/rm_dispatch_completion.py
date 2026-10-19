"""One prospective kernel-owned RM dispatch result, never user-buffer readback.

Exact signed R580 ARM64 OS wrapper +1492, immediately AFTER rm_ioctl and BEFORE
copy-to-user/free. Only public NVOS21/64/00 scalar fields are read; no pointer
contents, params arrays, rights, private RM object layout or user memory.
This witness is not continuous inventory, original source/S1 authentication,
client generation, whole free/fence or physical/accounting authority.
"""

import struct
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from uuid import UUID

from gpu_platform_evidence import canonical

from gpu_platform_agent.gsp_free_copy_program import _CopyProgram
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError, _uint
from gpu_platform_agent.gsp_origin_trace import _arm_initial_state, _OriginTrace
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace

PROFILE = "spark-580.178.04-kernel-rm-dispatch-witness/v1"
SYMBOL = b"nvidia_unlocked_ioctl\0"
OFFSET = 1492
STATE_BYTES = 328  # Existing fixed zero-state arm ABI; unused tail stays zero.
ENTRY_READS = ((0, 16), (24, 8), (32, 12))
RESULT = 96  # canonical scalar words: root,parent,object,class,size,flags,status,RMstatus
WORKER = 128
COMMAND = 136
PARAMETER_BYTES = 144


def _check(value, reason="rm-dispatch-scope"):
    if not value:
        raise DiagnosticError(reason)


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
                raise DiagnosticError("rm-dispatch-scope") from None
        _check(
            all(
                _uint(v, 64, positive=True)
                for v in (self.source_revision, self.epoch, self.group_id)
            )
        )
        _check(type(self.level) is int and 0 <= self.level <= 32)

    def __repr__(self):
        return "Scope(<unqualified original-cgroup labels; no handles or addresses>)"


def _stamp(scope):
    import hashlib

    return hashlib.sha256(canonical(asdict(scope))).digest()


def initial_state(scope):
    _check(type(scope) is Scope)
    return struct.pack("<8Q", scope.epoch, 0, 0, 0, 0, 0, 0, 0) + _stamp(scope) + bytes(232)


def instructions(state_fd, scope, kind):
    _check(type(state_fd) is int and 0 <= state_fd < 2**31 and type(scope) is Scope)
    _check(type(kind) is str and kind == "entry")
    p = _CopyProgram()
    e, b = p.emit, p.branch

    def current():
        p.identity_guard(scope.epoch, _stamp(scope))
        e(0xB7, dst=1, imm=scope.level)
        e(0x85, imm=123)
        p.constant(1, scope.group_id)
        b(0x5D, "exit", dst=0, src=1)

    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    current()
    # Frozen witness, NOT all subsequent allocations or handle generations.
    e(0x79, dst=1, src=7, off=16)
    b(0x55, "exit", dst=1, imm=0)
    e(0x61, dst=1, src=6, off=21 * 8)  # w21: actual unwrapped command
    b(0x15, "alloc", dst=1, imm=0x2B)
    b(0x55, "exit", dst=1, imm=0x29)  # unselected command: zero kernel reads
    e(0x61, dst=1, src=6, off=23 * 8)
    b(0x55, "error", dst=1, imm=16)
    b(0x05, "claim")
    p.label("alloc")
    e(0x61, dst=1, src=6, off=23 * 8)  # w23: kernel arg_size BEFORE user-copy
    b(0x15, "claim", dst=1, imm=32)
    b(0x55, "error", dst=1, imm=48)
    p.label("claim")
    e(0xB7, imm=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=16, imm=0xF1)
    b(0x55, "exit", dst=0, imm=0)  # competing completed call cannot overwrite
    e(0x79, dst=8, src=6, off=20 * 8)  # x20: actual kernel arg_copy
    b(0x15, "error", dst=8, imm=0)
    e(0xBF, dst=1, src=8)
    e(0x57, dst=1, imm=7)
    b(0x55, "error", dst=1, imm=0)
    # Zero canonical record, never retain embedded pointers or NVOS64 padding.
    for at in range(-128, -96, 8):
        e(0x7A, dst=10, off=at, imm=0)
    p.read(-128, 16, 8)
    e(0x61, dst=1, src=6, off=21 * 8)
    b(0x15, "free-status", dst=1, imm=0x29)
    e(0x61, dst=1, src=6, off=23 * 8)
    b(0x15, "extended", dst=1, imm=48)
    p.read(-112, 8, 8, 24)  # paramsSize,status; skip pAllocParms
    e(0x61, dst=1, src=10, off=-108)
    e(0x63, dst=10, src=1, off=-104)
    e(0x62, dst=10, off=-108, imm=0)  # no flags in NVOS21
    b(0x05, "status")
    p.label("extended")
    p.read(-112, 12, 8, 32)  # paramsSize,flags,status; skip BOTH pointers
    b(0x05, "status")
    p.label("free-status")
    e(0x61, dst=1, src=10, off=-116)
    e(0x63, dst=10, src=1, off=-104)
    e(0x62, dst=10, off=-116, imm=0)
    p.label("status")
    e(0x61, dst=1, src=6, off=0)  # w0: rm_ioctl's NV_STATUS, NOT syscall errno
    e(0x63, dst=10, src=1, off=-100)
    current()
    for at in range(0, 32, 8):
        e(0x79, dst=1, src=10, off=-128 + at)
        e(0x7B, dst=7, src=1, off=RESULT + at)
    e(0x85, imm=14)
    e(0x7B, dst=7, src=0, off=WORKER)
    for register, offset in ((21, COMMAND), (23, PARAMETER_BYTES)):
        e(0x61, dst=1, src=6, off=register * 8)
        e(0x7B, dst=7, src=1, off=offset)
    e(0xB7, imm=1)
    e(0xB7, dst=1, imm=2)
    e(0xDB, dst=7, src=1, off=16, imm=0xF1)
    b(0x55, "error", dst=0, imm=1)
    b(0x05, "exit")
    return p.finish()


def project(scope, raw):
    _check(
        type(scope) is Scope and type(raw) is bytes and len(raw) == STATE_BYTES, "rm-dispatch-shape"
    )
    _check(
        raw[:16] == struct.pack("<2Q", scope.epoch, 1) and raw[64:96] == _stamp(scope),
        "rm-dispatch-binding",
    )
    _check(raw[24:48] == bytes(24), "rm-dispatch-private")
    _check(raw[56:64] == bytes(8) and raw[152:] == bytes(176), "rm-dispatch-private")
    return dict(
        raw_scalars=raw[RESULT:WORKER],
        phase=struct.unpack_from("<Q", raw, 16)[0],
        errors=struct.unpack_from("<Q", raw, 48)[0],
        worker=struct.unpack_from("<Q", raw, WORKER)[0],
        command=struct.unpack_from("<Q", raw, COMMAND)[0],
        parameter_bytes=struct.unpack_from("<Q", raw, PARAMETER_BYTES)[0],
    )


@dataclass(frozen=True, repr=False)
class Result:
    command: int
    parameter_bytes: int
    worker: int
    scalars: tuple[int, ...]
    kernel_dispatch_succeeded: bool
    parameter_succeeded: bool
    successful_root_handle: int | None
    original_source_authenticated: bool = field(default=False, init=False)
    generation_established: bool = field(default=False, init=False)
    complete_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)

    def __repr__(self):
        return "Result(<kernel dispatch witness; no source/generation/physical authority>)"


def decode_snapshot(scope: Scope, raw: bytes, *, current: Callable[[], Scope]) -> Result:
    def check_current():
        try:
            value = current()
        except Exception:
            raise DiagnosticError("rm-dispatch-current-reader") from None
        _check(type(value) is Scope and asdict(value) == asdict(scope), "rm-dispatch-current")

    check_current()
    record = project(scope, raw)
    _check(record["phase"] == 2 and record["errors"] == 0, "rm-dispatch-incomplete-or-gap")
    worker = record["worker"]
    _check(0 < worker >> 32 < 2**31 and 0 < worker & 0xFFFFFFFF < 2**31, "rm-dispatch-worker")
    cmd, size = record["command"], record["parameter_bytes"]
    _check((cmd, size) in {(0x2B, 32), (0x2B, 48), (0x29, 16)}, "rm-dispatch-ABI")
    words = struct.unpack("<8I", record["raw_scalars"])
    root, parent, obj, klass, params_size, flags, status, dispatch = words
    if cmd == 0x29:
        _check(klass == params_size == flags == 0, "rm-dispatch-canonical")
    if size == 32:
        _check(flags == 0, "rm-dispatch-canonical")
    success = dispatch == status == 0
    handle = (
        obj
        if success and cmd == 0x2B and root == parent == 0 and klass == 0x41 and obj > 0
        else None
    )
    check_current()
    return Result(cmd, size, worker, words, dispatch == 0, status == 0, handle)


class _DispatchTrace(_OriginTrace):
    STATE_BYTES = STATE_BYTES

    def __init__(self, current, scope):
        _check(type(scope) is Scope)
        self.scope = scope
        self.initialized = self.arm_attempted = False
        self.close_result = None
        _UVMTrace.__init__(self, current, thread_bound=True)

    def kinds(self):
        return ("completion",)

    def function(self, kind):
        _check(kind == "completion")
        return SYMBOL

    def probe_offset(self, kind):
        _check(kind == "completion")
        return OFFSET

    def instructions(self, kind):
        _check(kind == "completion")
        return instructions(self.map_fd, self.scope, "entry")

    def initial_state(self):
        return initial_state(self.scope)

    def arm_code(self):
        return _arm_initial_state(self.map_fd, self.initial_state())

    def sample(self):
        self._fresh()
        _check(self.arm_attempted)
        raw = self._map()
        return project(self.scope, raw), self._coverage_rows()
