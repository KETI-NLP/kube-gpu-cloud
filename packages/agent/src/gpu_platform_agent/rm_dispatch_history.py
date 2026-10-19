"""Bounded append-only kernel dispatch scalars, not a GPU resource authority.

One fixed public R580 OS-wrapper point. Every dispatch is numbered, including
unknown commands/ABIs (opaque, never silently omitted). No event overwrite,
eviction, map adoption, retry/reset, user memory or embedded pointer reads.
An intact batch is not complete global RM coverage, source authentication,
physical end/fence or accounting. Unknown semantics remain explicit.
"""

import ctypes as c
import struct

from gpu_platform_agent import rm_dispatch_completion as completion
from gpu_platform_agent.gsp_free_copy_program import _CopyProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

Scope = completion.Scope
STATE_BYTES = completion.STATE_BYTES
LIMIT = 1024
RECORD_BYTES = 64
MODE = "rm-dispatch-history"
# command,size -> (closed ABI kind, public scalar spans: source,size,destination)
# Canonical words: 6 identity/auxiliary scalars, parameter status, RM status.
# All offsets/sizes were checked against unmodified public native C declarations.
SPECS = {
    (0x2B, 32): (1, ((0, 16, 0), (24, 4, 16), (28, 4, 24))),
    (0x2B, 48): (2, ((0, 16, 0), (32, 12, 16))),
    (0x29, 16): (3, ((0, 12, 0), (12, 4, 24))),
    (0x27, 56): (4, ((0, 20, 0), (40, 4, 24))),
    (0x28, 20): (5, ((0, 16, 0), (16, 4, 24))),
    (0x2A, 32): (6, ((0, 16, 0), (24, 4, 16), (28, 4, 24))),
    (0x34, 28): (7, ((0, 28, 0),)),
    (0x35, 24): (8, ((0, 16, 0), (16, 2, 16), (18, 1, 18), (20, 4, 24))),
    (0x54, 56): (9, ((0, 20, 0), (24, 4, 20), (48, 4, 24))),
}


def initial_state(scope):
    return completion.initial_state(scope)


def _guard(p, scope, *, destination="exit", armed=1):
    e, b = p.emit, p.branch
    for offset, word in [
        (0, scope.epoch),
        *[
            (64 + 8 * i, w)
            for i, (w,) in enumerate(struct.iter_unpack("<Q", completion._stamp(scope)))
        ],
    ]:
        e(0x79, dst=1, src=7, off=offset)
        p.constant(2, word)
        b(0x5D, destination, dst=1, src=2)
    e(0x79, dst=1, src=7, off=8)
    b(0x55, destination, dst=1, imm=armed)


def instructions(state_fd, records_fd, scope):
    check(type(scope) is Scope)
    check(all(type(fd) is int and 0 <= fd < 2**31 for fd in (state_fd, records_fd)))
    check(state_fd != records_fd)
    p = _CopyProgram()
    e, b = p.emit, p.branch

    def current(destination):
        _guard(p, scope, destination=destination)
        e(0xB7, dst=1, imm=scope.level)
        e(0x85, imm=123)
        p.constant(1, scope.group_id)
        b(0x5D, destination, dst=0, src=1)

    e(0xBF, dst=6, src=1)
    e(0x7A, dst=10, off=-208, imm=0)  # entered producer; safe even on map-lookup failure
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    current("exit")
    # Seal can race the first guard. Enter BEFORE rechecking armed, so a
    # sealed snapshot with active=0 cannot miss an already admitted writer.
    # A writer entering after that snapshot sees armed=2 and cannot reserve.
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=32)
    e(0x7A, dst=10, off=-208, imm=1)
    current("exit")
    # Atomic fetch-add reserves a UNIQUE immutable slot before any scalar read.
    # Failed/overflowed reservations are never decremented or reused.
    e(0x79, dst=8, src=7, off=16)
    b(0x35, "error", dst=8, imm=LIMIT)  # stop before wrap; racing overflow also rejects
    e(0xB7, dst=8, imm=1)
    e(0xDB, dst=7, src=8, off=16, imm=1)
    b(0x35, "error", dst=8, imm=LIMIT)
    e(0x7B, dst=10, src=8, off=-200)
    e(0x63, dst=10, src=8, off=-4)
    p.map(records_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    e(0x79, dst=1, src=9, off=0)
    b(0x55, "error", dst=1, imm=0)
    # Every byte exported below is initialized, including canonical holes.
    for at in range(-128, -96, 8):
        e(0x7A, dst=10, off=at, imm=0)
    e(0x62, dst=10, off=-104, imm=-1)  # unknown parameter status, never fake OK
    e(0x62, dst=10, off=-192, imm=0)  # ABI kind0 = opaque command/size
    e(0x61, dst=1, src=6, off=21 * 8)
    for (command, size), (kind, _) in SPECS.items():
        b(0x55, "next-" + str(kind), dst=1, imm=command)
        e(0x61, dst=2, src=6, off=23 * 8)
        b(0x15, "kind-" + str(kind), dst=2, imm=size)
        p.label("next-" + str(kind))
    b(0x05, "publish")
    for _, (kind, spans) in SPECS.items():
        p.label("kind-" + str(kind))
        e(0x79, dst=8, src=6, off=20 * 8)
        b(0x15, "error", dst=8, imm=0)
        e(0xBF, dst=1, src=8)
        e(0x57, dst=1, imm=7)
        # All selected headers except 20/28/24-byte structures are 8-aligned;
        # native kmalloc arg_copy is always at least 8-aligned for every ABI.
        b(0x55, "error", dst=1, imm=0)
        e(0x62, dst=10, off=-104, imm=0)
        for source, size, destination in spans:
            p.read(-128 + destination, size, 8, source)
        e(0x62, dst=10, off=-192, imm=kind)
        b(0x05, "publish")
    p.label("publish")
    e(0x61, dst=1, src=6, off=0)
    e(0x63, dst=10, src=1, off=-100)  # actual dispatcher NV_STATUS
    current("error")
    e(0x85, imm=14)
    e(0x7B, dst=9, src=0, off=8)
    for register, at in ((21, 16), (23, 20)):
        e(0x61, dst=1, src=6, off=register * 8)
        e(0x63, dst=9, src=1, off=at)
    for at in range(0, 32, 8):
        e(0x79, dst=1, src=10, off=-128 + at)
        e(0x7B, dst=9, src=1, off=24 + at)
    e(0x61, dst=1, src=10, off=-192)
    e(0x63, dst=9, src=1, off=56)
    e(0x62, dst=9, off=60, imm=0)
    e(0x79, dst=1, src=10, off=-200)
    e(0x07, dst=1, imm=1)
    e(0xB7, imm=0)
    e(0xDB, dst=9, src=1, off=0, imm=0xF1)  # release publication, exactly once
    b(0x55, "error", dst=0, imm=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=24)  # completed publications, no inferred success
    b(0x05, "exit")
    p.label("error")
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=48, imm=0x40)
    p.label("exit")
    e(0x79, dst=1, src=10, off=-208)
    b(0x15, "return", dst=1, imm=0)
    e(0xB7, dst=1, imm=-1)
    e(0xDB, dst=7, src=1, off=32)  # every admitted path releases active exactly once
    p.label("return")
    e(0xB7, imm=0)
    e(0x95)
    for i, name, op, dst, src, imm in p.branches:
        p.code[i] = struct.pack("=BBhi", op, dst | src << 4, p.labels[name] - i - 1, imm)
    check(len(p.code) < 512)
    return b"".join(p.code)


def seal_instructions(state_fd, scope):
    check(type(scope) is Scope and type(state_fd) is int and 0 <= state_fd < 2**31)
    p = _CopyProgram()
    e, b = p.emit, p.branch
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "rejected", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    _guard(p, scope, destination="rejected")
    e(0xB7, imm=1)
    e(0xB7, dst=1, imm=2)
    e(0xDB, dst=7, src=1, off=8, imm=0xF1)
    b(0x55, "rejected", dst=0, imm=1)
    e(0xB7, imm=1)
    e(0x95)
    p.label("rejected")
    e(0xB7, imm=0)
    e(0x95)
    for i, name, op, dst, src, imm in p.branches:
        p.code[i] = struct.pack("=BBhi", op, dst | src << 4, p.labels[name] - i - 1, imm)
    return b"".join(p.code)


def project(scope, before, records, after):
    check(type(scope) is Scope and type(before) is type(after) is bytes)
    check(len(before) == len(after) == STATE_BYTES)
    check(type(records) is bytes and len(records) == LIMIT * RECORD_BYTES)
    expected = struct.pack("<Q", scope.epoch)
    matches = all(
        raw[:8] == expected and raw[64:96] == completion._stamp(scope) for raw in (before, after)
    )
    for raw in (before, after):
        check(raw[40:48] == bytes(8) and raw[56:64] == bytes(8) and raw[96:] == bytes(232))
    # Only bounded nonpointer counters plus canonical public scalars leave us.
    # This projection does not parse records or validate native outcomes.
    header = b"".join(
        struct.pack("<5Q", *struct.unpack_from("<4Q", raw, 8), struct.unpack_from("<Q", raw, 48)[0])
        for raw in (before, after)
    )
    return dict(
        mode=MODE,
        frames=(header, records),
        status=dict(
            scope_matches=matches,
            stable=before == after,
            sealed=struct.unpack_from("<Q", after, 8)[0] == 2,
        ),
    )


class _HistoryTrace(completion._DispatchTrace):
    """Same owned loader/point, fresh immutable event ARRAY and one-way seal."""

    def __init__(self, current, scope):
        self.records_fd = self.records_pin = None
        self.seal_attempted = False
        super().__init__(current, scope)

    def _record_identity(self):
        data = c.create_string_buffer(88)
        self._bpf(15, struct.pack("=IIQ", self.records_fd, 88, c.addressof(data)))
        kind, identity, key, value, maximum, flags = struct.unpack_from("=6I", data.raw)
        check((kind, key, value, maximum, flags) == (2, 4, RECORD_BYTES, LIMIT, 0) and identity > 0)
        return self.records_fd, identity

    def _fresh(self):
        super()._fresh()
        if self.records_pin is not None:
            check(self._record_identity() == self.records_pin)

    def extra_maps(self):
        check(self.records_fd is None and self.records_pin is None)
        self.records_fd = self._keep(self._bpf(0, struct.pack("=5I", 2, 4, RECORD_BYTES, LIMIT, 0)))
        self.records_pin = self._record_identity()
        super().extra_maps()
        code = seal_instructions(self.map_fd, self.scope)
        program, license = c.create_string_buffer(code), c.create_string_buffer(b"GPL\0")
        attr = struct.pack(
            "=IIQQIIQII16s",
            1,
            len(code) // 8,
            c.addressof(program),
            c.addressof(license),
            0,
            0,
            0,
            0,
            0,
            b"gp_rm_seal",
        )
        self.seal_fd = self._keep(self._bpf(5, attr))

    def instructions(self, kind):
        check(kind == "completion")
        return instructions(self.map_fd, self.records_fd, self.scope)

    def seal(self):
        self._fresh()
        check(self.arm_attempted and not self.seal_attempted)
        self.seal_attempted = True  # No retry after ambiguous kernel result.
        packet = c.create_string_buffer(bytes(14))
        raw = struct.pack("=IIIIQQII", self.seal_fd, 0, 14, 0, c.addressof(packet), 0, 1, 0)
        result = self._extra_call(10, raw)
        check(struct.unpack_from("=I", result, 4)[0] == 1)
        self._fresh()

    def sample(self):
        self._fresh()
        check(self.arm_attempted)
        before = self._map()
        reserved = struct.unpack_from("<Q", before, 16)[0]
        records = bytearray(LIMIT * RECORD_BYTES)
        for index in range(min(reserved, LIMIT)):
            key, value = c.c_uint32(index), c.create_string_buffer(RECORD_BYTES)
            self._bpf(
                1,
                struct.pack("=IIQQQ", self.records_fd, 0, c.addressof(key), c.addressof(value), 0),
            )
            records[index * RECORD_BYTES : (index + 1) * RECORD_BYTES] = value.raw
        after = self._map()
        return project(self.scope, before, bytes(records), after), self._coverage_rows()
