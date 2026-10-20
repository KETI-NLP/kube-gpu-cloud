"""Prospective kernel RM call intervals, NOT completion-order generations.

Exact public R580 ARM64 wrapper: +1488 before rm_ioctl, +1492 afterwards,
still before copy-to-user. Same worker AND kernel argument-copy address must
match. Addresses stay in a private bounded HASH; only canonical public scalar
input/output and interval numbers leave the observer. No user memory/params,
source enrollment, journal, accountant, physical authority or GSP guess.
"""

import ctypes as c
import struct

from gpu_platform_agent import rm_dispatch_completion as completion
from gpu_platform_agent import rm_dispatch_history as history
from gpu_platform_agent.gsp_free_copy_program import _CopyProgram
from gpu_platform_agent.gsp_origin_trace import _OriginTrace
from gpu_platform_agent.runtime_rm_cleanup_probe import check

Scope = completion.Scope
MODE = "rm-dispatch-windows"
LIMIT = 256
LARGE_LIMIT = 1024
LARGE_MODE = "rm-dispatch-windows-1024"
RECORD_BYTES = 128
ACTIVE_BYTES = 32
STATE_BYTES = completion.STATE_BYTES
OFFSETS = {"call-entry": 1488, "call-exit": 1492}
# state: epoch, armed, reserved, completed, callbacks, clock, error, open_calls,
#        original scope digest, zero tail. No pointer or handle in this map.


def initial_state(scope):
    return completion.initial_state(scope)


def instructions(
    state_fd,
    records_fd,
    active_fd,
    scope,
    kind,
    *,
    allocation_fd=None,
    task_binding=None,
    task_incarnations=False,
    capacity=LIMIT,
    _typed=False,
    _share_policy=False,
    _policy_copy=False,
    _unix_registration=False,
    _unix_files=None,
    _client_context=False,
    _firmware_control=False,
):
    check(type(capacity) is int and capacity in {LIMIT, LARGE_LIMIT})
    # Larger native intervals are NOT a port of the typed/task/GSP lanes.
    check(type(_typed) is bool)
    check(type(_share_policy) is bool and (not _share_policy or _typed))
    check(type(_policy_copy) is bool and (not _policy_copy or _share_policy))
    check(type(_unix_registration) is bool and (not _unix_registration or _policy_copy))
    check(type(_client_context) is bool and (not _client_context or _unix_files is not None))
    check(type(_firmware_control) is bool and (not _firmware_control or _client_context))
    if _unix_files is not None:
        check(_unix_registration and type(_unix_files) is tuple and len(_unix_files) == 3)
        owned_files = (
            state_fd,
            records_fd,
            active_fd,
            allocation_fd,
            *(task_binding or ()),
            *_unix_files,
        )
        check(
            all(type(fd) is int and 0 <= fd < 2**31 for fd in owned_files)
            and len(set(owned_files)) == len(owned_files)
        )
    check(
        not _typed
        or capacity == LARGE_LIMIT
        and allocation_fd is not None
        and task_binding is not None
        and task_incarnations is True
    )
    check(capacity == LIMIT or allocation_fd is task_binding is None or _typed)
    check(type(task_incarnations) is bool and (not task_incarnations or task_binding is not None))
    check(type(scope) is Scope and type(kind) is str and kind in OFFSETS)
    check(all(type(fd) is int and 0 <= fd < 2**31 for fd in (state_fd, records_fd, active_fd)))
    check(len({state_fd, records_fd, active_fd}) == 3)
    if allocation_fd is not None:
        check(type(allocation_fd) is int and 0 <= allocation_fd < 2**31)
        check(allocation_fd not in {state_fd, records_fd, active_fd})
    entry = kind == "call-entry"
    p = _CopyProgram()
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    e(0x7A, dst=10, off=-136, imm=0)  # own callback admission, on EVERY path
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

    current()
    if task_binding is not None:
        from gpu_platform_agent.rm_task_generations_program import current_task

        check(type(task_binding) is tuple and len(task_binding) == 3)
        owned = (state_fd, records_fd, active_fd, allocation_fd, *task_binding)
        check(
            all(type(f) is int and 0 <= f < 2**31 for f in owned) and len(set(owned)) == len(owned)
        )
        current_task(p, task_binding, incarnations=task_incarnations)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=32)
    e(0x7A, dst=10, off=-136, imm=1)
    current()  # seal cannot miss a callback admitted before its first check
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    p.map(active_fd)
    p.address(2, -16)
    e(0x85, imm=1)
    e(0xBF, dst=8, src=0)
    if entry:
        b(0x55, "error", dst=8, imm=0)  # recursive/reentrant call: never overwrite
        for before, saved, width in ((4, 20, 8), (3, 21, 4), (5, 23, 4)):
            op = 0x79 if width == 8 else 0x61
            e(op, dst=1, src=6, off=before * 8)
            e(op, dst=2, src=6, off=saved * 8)
            b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=8, src=7, off=16)
        b(0x35, "error", dst=8, imm=capacity)
        e(0xB7, dst=8, imm=1)
        e(0xDB, dst=7, src=8, off=16, imm=1)
        b(0x35, "error", dst=8, imm=capacity)
        e(0x7B, dst=10, src=8, off=-24)
        e(0x63, dst=10, src=8, off=-4)
    else:
        b(0x15, "error", dst=8, imm=0)  # exit across arm / missed entry is a GAP
        e(0x79, dst=1, src=8, off=0)
        b(0x15, "error", dst=1, imm=0)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=capacity)
        e(0x7B, dst=10, src=1, off=-24)
        e(0x63, dst=10, src=1, off=-4)
        for field, register, width in ((8, 20, 8), (16, 21, 4), (20, 23, 4)):
            op = 0x79 if width == 8 else 0x61
            e(op, dst=1, src=8, off=field)
            e(op, dst=2, src=6, off=register * 8)
            b(0x5D, "error", dst=1, src=2)
    p.map(records_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    if entry:
        e(0x79, dst=1, src=9, off=112)
        b(0x55, "error", dst=1, imm=0)
    else:
        e(0x79, dst=1, src=9, off=112)
        b(0x55, "error", dst=1, imm=1)
        e(0x79, dst=1, src=9, off=8)
        e(0x79, dst=2, src=10, off=-16)
        b(0x5D, "error", dst=1, src=2)
    e(0x79, dst=8, src=6, off=20 * 8)
    # Exact command/size only selects PUBLIC scalar ranges. Unknown ABIs are
    # recorded opaque (including their native status), never probed/truncated.
    e(0x61, dst=1, src=6, off=21 * 8)
    e(0x61, dst=2, src=6, off=23 * 8)
    for command in dict.fromkeys(cmd for cmd, _ in history.SPECS):
        b(0x15, f"cmd-{command}", dst=1, imm=command)
    b(0x05, "opaque")
    for command in dict.fromkeys(cmd for cmd, _ in history.SPECS):
        p.label(f"cmd-{command}")
        for cmd, size in history.SPECS:
            if cmd == command:
                b(0x15, f"abi-{cmd}-{size}", dst=2, imm=size)
        b(0x05, "opaque")
    for (command, size), (abi, spans) in history.SPECS.items():
        p.label(f"abi-{command}-{size}")
        b(0x15, "error", dst=8, imm=0)
        e(0xBF, dst=1, src=8)
        e(0x57, dst=1, imm=7)
        b(0x55, "error", dst=1, imm=0)
        for at in range(-128, -96, 8):
            e(0x7A, dst=10, off=at, imm=0)
        for source, count, destination in spans:
            p.read(-128 + destination, count, 8, source)
        e(0x7A, dst=10, off=-144, imm=abi)
        b(0x05, "publish")
    p.label("opaque")
    for at in range(-128, -96, 8):
        e(0x7A, dst=10, off=at, imm=0)
    e(0x62, dst=10, off=-104, imm=-1)
    e(0x7A, dst=10, off=-144, imm=0)
    p.label("publish")
    if not entry:
        e(0x61, dst=1, src=6, off=0)
        e(0x63, dst=10, src=1, off=-100)
        e(0x61, dst=1, src=9, off=40)
        e(0x61, dst=2, src=10, off=-144)
        b(0x5D, "error", dst=1, src=2)
    if allocation_fd is not None:
        from gpu_platform_agent.rm_allocation_descriptor_program import capture

        if entry and _unix_registration:
            # New explicit lane only: private original nvfp/FD/entry snapshot.
            # None of these extra active-map bytes are exported as Raw.
            for at in range(-72, -32, 8):
                e(0x7A, dst=10, off=at, imm=0)
        capture(
            p,
            allocation_fd,
            entry,
            share_policy=_share_policy,
            policy_copy=_policy_copy,
            unix_registration=_unix_registration,
            active_fd=active_fd,
            unix_files=_unix_files,
            firmware_control=_firmware_control,
        )
    if task_binding is not None:
        from gpu_platform_agent.rm_task_generations_program import native_slot

        native_slot(p, task_binding, entry)
    if _unix_files is not None:
        from gpu_platform_agent.rm_unix_file_program import origin

        origin(p, entry, active_fd, _unix_files[0])
    if _client_context and not entry:
        from gpu_platform_agent.rm_client_context_program import finish

        finish(p, active_fd, _unix_files[0])
    current()  # do not publish scalars after original scope/arm changed
    at = 48 if entry else 80
    for index in range(0, 32, 8):
        e(0x79, dst=1, src=10, off=-128 + index)
        e(0x7B, dst=9, src=1, off=at + index)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=40, imm=1)
    e(0x07, dst=1, imm=1)
    e(0x7B, dst=9, src=1, off=16 if entry else 24)
    if entry:
        e(0x79, dst=1, src=10, off=-24)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=9, src=1, off=0)
        e(0x7B, dst=10, src=1, off=-96)
        e(0x79, dst=1, src=6, off=20 * 8)
        e(0x7B, dst=10, src=1, off=-88)
        for register, offset in ((21, -80), (23, -76)):
            e(0x61, dst=1, src=6, off=register * 8)
            e(0x63, dst=10, src=1, off=offset)
            e(0x63, dst=9, src=1, off=32 + (offset + 80))
        if not _unix_registration:
            e(0x7A, dst=10, off=-72, imm=0)
        e(0x79, dst=1, src=10, off=-16)
        e(0x7B, dst=9, src=1, off=8)
        e(0x61, dst=1, src=10, off=-144)
        e(0x63, dst=9, src=1, off=40)
        if _unix_files is not None:
            active_base = -480 if _client_context else -400
            for source in range(-96, -32, 8):
                e(0x79, dst=1, src=10, off=source)
                e(0x7B, dst=10, src=1, off=active_base + source + 96)
            for source, destination in ((-320, active_base + 64), (-312, active_base + 72)):
                e(0x79, dst=1, src=10, off=source)
                e(0x7B, dst=10, src=1, off=destination)
            if _client_context:
                for at in range(active_base + 80, active_base + 128, 8):
                    e(0x7A, dst=10, off=at, imm=0)
        p.map(active_fd)
        p.address(2, -16)
        p.address(3, -480 if _client_context else -400 if _unix_files is not None else -96)
        e(0xB7, dst=4, imm=1)  # NOEXIST: no replacement or numeric worker adoption
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=56)
    else:
        p.map(active_fd)
        p.address(2, -16)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
    e(0xB7, imm=0 if entry else 1)
    e(0xB7, dst=1, imm=1 if entry else 2)
    e(0xDB, dst=9, src=1, off=112, imm=0xF1)
    b(0x55, "error", dst=0, imm=0 if entry else 1)
    if not entry:
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, off=24)
        e(0xB7, dst=1, imm=-1)
        e(0xDB, dst=7, src=1, off=56)
    b(0x05, "exit")
    p.label("error")
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=48, imm=0x40)
    p.label("exit")
    e(0x79, dst=1, src=10, off=-136)
    b(0x15, "return", dst=1, imm=0)
    e(0xB7, dst=1, imm=-1)
    e(0xDB, dst=7, src=1, off=32)
    p.label("return")
    e(0xB7, imm=0)
    e(0x95)
    for index, name, op, dst, src, imm in p.branches:
        p.code[index] = struct.pack("=BBhi", op, dst | src << 4, p.labels[name] - index - 1, imm)
    check(len(p.code) < (1024 if task_binding is not None else 512))
    return b"".join(p.code)


def project(scope, before, records, after, *, capacity=LIMIT):
    """Raw scalar projection only; semantic validation must follow Raw COMMIT."""
    check(type(scope) is Scope and type(before) is type(after) is bytes)
    check(type(capacity) is int and capacity in {LIMIT, LARGE_LIMIT})
    check(len(before) == len(after) == STATE_BYTES)
    check(type(records) is bytes and len(records) == capacity * RECORD_BYTES)
    for raw in (before, after):
        check(raw[96:] == bytes(232))
    matches = all(
        raw[:8] == struct.pack("<Q", scope.epoch) and raw[64:96] == completion._stamp(scope)
        for raw in (before, after)
    )
    return dict(
        mode=MODE if capacity == LIMIT else LARGE_MODE,
        frames=(before[8:64] + after[8:64], records),
        status=dict(
            scope_matches=matches,
            stable=before == after,
            sealed=after[8:16] == struct.pack("<Q", 2),
        ),
    )


class _WindowTrace(history._HistoryTrace):
    """Same owned loader/one-way arm+seal; no old-mode or actor replacement."""

    CAPACITY = LIMIT
    ACTIVE_RECORD_BYTES = ACTIVE_BYTES
    records_fd: int | None
    records_pin: tuple[int, int] | None

    def __init__(self, current, scope):
        self.window_policy = type(self), self.CAPACITY, self.ACTIVE_RECORD_BYTES
        self.active_fd = self.active_pin = None
        self.sample_attempted = False
        super().__init__(current, scope)

    def _capacity(self):
        self._owned()
        check(self.window_policy == (type(self), self.CAPACITY, self.ACTIVE_RECORD_BYTES))
        from gpu_platform_agent.rm_client_context_capture import _ClientContextNative
        from gpu_platform_agent.rm_firmware_control_capture import _FirmwareNative
        from gpu_platform_agent.rm_unix_file_capture import _UnixFileNative
        from gpu_platform_agent.rm_unix_registration_capture import _RegistrationNative

        check(
            self.ACTIVE_RECORD_BYTES
            == (
                128
                if type(self) in {_ClientContextNative, _FirmwareNative}
                else 80
                if type(self) is _UnixFileNative
                else 64
                if type(self) is _RegistrationNative
                else 32
            )
        )
        check(type(self.CAPACITY) is int and self.CAPACITY in {LIMIT, LARGE_LIMIT})
        if self.CAPACITY != LIMIT:
            from gpu_platform_agent.rm_policy_copy_capture import _CopyPolicyNative
            from gpu_platform_agent.rm_share_policy_capture import _PolicyNative
            from gpu_platform_agent.rm_task_lineage_capture import _LargeTaskLineageNative

            check(
                type(self)
                in {
                    _LargeWindowTrace,
                    _LargeTaskLineageNative,
                    _PolicyNative,
                    _CopyPolicyNative,
                    _RegistrationNative,
                    _UnixFileNative,
                    _ClientContextNative,
                    _FirmwareNative,
                }
            )
        return self.CAPACITY

    def kinds(self):
        return ("call-exit", "call-entry")  # all hooks live before explicit arm

    def function(self, kind):
        check(kind in OFFSETS)
        return completion.SYMBOL

    def probe_offset(self, kind):
        check(kind in OFFSETS)
        return OFFSETS[kind]

    def _identity(self, fd, expected):
        data = c.create_string_buffer(88)
        self._bpf(15, struct.pack("=IIQ", fd, 88, c.addressof(data)))
        kind, identity, key, value, maximum, flags = struct.unpack_from("=6I", data.raw)
        check((kind, key, value, maximum, flags) == expected and identity > 0)
        return fd, identity

    def _record_identity(self):
        return self._identity(self.records_fd, (2, 4, RECORD_BYTES, self._capacity(), 0))

    def _fresh(self):
        capacity = self._capacity()  # Before inherited maps or any native IO.
        super()._fresh()
        if self.active_pin is not None:
            check(
                self._identity(self.active_fd, (1, 8, self.ACTIVE_RECORD_BYTES, capacity, 0))
                == self.active_pin
            )

    def create_threads_map(self):
        capacity = self._capacity()
        check(self.active_fd is self.active_pin is None)
        self.active_fd = self._keep(
            self._bpf(0, struct.pack("=5I", 1, 8, self.ACTIVE_RECORD_BYTES, capacity, 0))
        )
        self.active_pin = self._identity(
            self.active_fd, (1, 8, self.ACTIVE_RECORD_BYTES, capacity, 0)
        )
        return self.active_fd

    def extra_maps(self):
        capacity = self._capacity()
        check(self.records_fd is None and self.records_pin is None)
        self.records_fd = self._keep(
            self._bpf(0, struct.pack("=5I", 2, 4, RECORD_BYTES, capacity, 0))
        )
        self.records_pin = self._record_identity()
        _OriginTrace.extra_maps(self)
        code = history.seal_instructions(self.map_fd, self.scope)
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
            b"gp_rm_win_seal",
        )
        self.seal_fd = self._keep(self._bpf(5, attr))

    def instructions(self, kind):
        return instructions(
            self.map_fd,
            self.records_fd,
            self.active_fd,
            self.scope,
            kind,
            capacity=self._capacity(),
        )

    def sample(self):
        self._owned()
        check(self.arm_attempted and self.seal_attempted and not self.sample_attempted)
        self.sample_attempted = True  # even a failed read never retries numeric FDs
        self._fresh()
        before = self._map()
        reserved = struct.unpack_from("<Q", before, 16)[0]
        capacity = self._capacity()
        records = bytearray(capacity * RECORD_BYTES)
        for index in range(min(reserved, capacity)):
            key, value = c.c_uint32(index), c.create_string_buffer(RECORD_BYTES)
            self._bpf(
                1,
                struct.pack("=IIQQQ", self.records_fd, 0, c.addressof(key), c.addressof(value), 0),
            )
            records[index * RECORD_BYTES : (index + 1) * RECORD_BYTES] = value.raw
        after = self._map()
        # Preserve copied bytes for the original owner's Raw -> ScopeLost
        # handling. No post-read admission may discard already observed raw.
        return project(
            self.scope, before, bytes(records), after, capacity=capacity
        ), self._coverage_rows()


class _LargeWindowTrace(_WindowTrace):
    """Explicit 1024-call native-only lane, never fallback or legacy Raw upgrade.

    Same two qualified points and one-way arm/seal/read. Typed resources,
    task lineage, GSP and authenticated source/S1 require their OWN port; this
    class does not widen their maps or change any existing profile/wire bytes.
    """

    CAPACITY = LARGE_LIMIT
