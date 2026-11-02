"""CPU bytecode VM/transport/lifetime TEST ports, never actual GPU proof."""

import ctypes
import hashlib
import os
import stat
import struct
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_task_file_observation as m
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_task_file_layout import TaskFileObservationError
from test_runtime_task_file_layout import declarations


def test_BTF_decode_cache_is_exact_bytes_not_observation_or_permission(monkeypatch):
    calls = []

    def decode(raw):
        calls.append(raw)
        return ("TEST-immutable-layout", raw)

    m._parsed_layout.cache_clear()
    monkeypatch.setattr(m, "task_file_layout", decode)
    try:
        assert m._parsed_layout(b"first", "task_file") == ("TEST-immutable-layout", b"first")
        assert m._parsed_layout(b"first", "task_file") == ("TEST-immutable-layout", b"first")
        assert m._parsed_layout(b"changed", "task_file") == ("TEST-immutable-layout", b"changed")
        assert calls == [b"first", b"changed"]
        assert m._parsed_layout.cache_info().maxsize == 2
    finally:
        m._parsed_layout.cache_clear()


def record(
    kind=1,
    session=7,
    seq=0,
    pid=100,
    tid=101,
    birth=1234,
    fd=4,
    dev=3 << 20 | 7,
    ino=900,
    mode=stat.S_IFCHR | 0o600,
    rdev=195 << 20 | 255,
):
    return m.RECORD.pack(m.MAGIC, kind, session, seq, pid, tid, birth, fd, dev, ino, mode, rdev)


def end(seq=0, session=7):
    return m.RECORD.pack(m.MAGIC, 2, session, seq, *([0] * 8))


def test_framed_metadata_preserves_large_minor_glibc_encoding_and_nonleader():
    raw = record(rdev=500 << 20 | 999999) + end()
    value = m.decode_file_observation(raw, 100, remaining=1)
    assert value.session_id == 7 and len(value.rows) == 1
    assert value.rows[0] == m.TaskFileRow(
        100, 101, 1234, 4, os.makedev(3, 7), 900, stat.S_IFCHR | 0o600, os.makedev(500, 999999)
    )
    assert not hasattr(value, "authority") and not hasattr(value, "coverage_complete")


def test_terminal_sequence_is_last_index_not_count_and_empty_is_only_transport():
    assert m.decode_file_observation(end(), 100, remaining=0).rows == ()
    raw = record() + record(seq=1, fd=5) + end(seq=1)
    assert len(m.decode_file_observation(raw, 100, remaining=2).rows) == 2
    with pytest.raises(TaskFileObservationError):
        m.decode_file_observation(record() + end(seq=1), 100, remaining=1)


@pytest.mark.parametrize(
    "damage",
    [
        "empty",
        "missing-end",
        "truncated",
        "tail",
        "error",
        "wrong-session",
        "duplicate-end",
        "early-end",
        "bad-magic",
        "fd-reused",
        "task-reused",
        "gap",
        "pid",
        "tid",
        "fd",
        "mode",
        "dev",
        "rdev",
        "zero-session",
        "dirty-end",
        "overflow",
    ],
)
def test_unresolved_partial_replay_or_foreign_stream_is_never_empty_positive(damage):
    raw, remaining = record() + end(), 2
    if damage == "empty":
        raw = b""
    if damage == "missing-end":
        raw = record()
    if damage == "truncated":
        raw = raw[:-1]
    if damage == "tail":
        raw += b"x"
    if damage == "error":
        raw = record(kind=3) + end()
    if damage == "wrong-session":
        raw = record() + end(session=8)
    if damage == "duplicate-end":
        raw += end()
    if damage == "early-end":
        raw = end() + record()
    if damage == "bad-magic":
        raw = b"badmagic" + raw[8:]
    if damage == "fd-reused":
        raw = record() + record(seq=1) + end(seq=1)
    if damage == "task-reused":
        raw = record() + record(seq=1, fd=5, birth=1235) + end(seq=1)
    for field, value in [
        ("gap", 1),
        ("pid", 102),
        ("tid", 2**31),
        ("fd", 2**31),
        ("mode", 2**16),
        ("dev", 2**32),
        ("rdev", 2**32),
        ("zero-session", 0),
    ]:
        if damage == field:
            raw = (
                record(**{{"gap": "seq", "zero-session": "session"}.get(field, field): value})
                + end()
            )
    if damage == "dirty-end":
        raw = record() + record(kind=2)
    if damage == "overflow":
        remaining = 0
    with pytest.raises(TaskFileObservationError, match="^RuntimeTaskFileObservationRejected$"):
        m.decode_file_observation(raw, 100, remaining=remaining)


@pytest.mark.parametrize(
    "pid,remaining", [(True, 1), (0, 1), (2**31, 1), (100, True), (100, -1), (100, m.MAX_ROWS + 1)]
)
def test_request_bounds_before_stream(pid, remaining):
    with pytest.raises(TaskFileObservationError):
        m.decode_file_observation(end(), pid, remaining=remaining)


class VM:
    """The emitted instruction subset; helper calls clobber R1..R5."""

    def __init__(self, *, terminal=False, fault=None):
        self.output_size = 96
        self.layout = declarations()[1]
        self.memory, self.writes, self.reads, self.calls = {}, [], [], []
        self.fault = fault
        self.put(0x1000, 0x2000)
        self.put(0x1008, 0x3000)
        self.put(0x1010, 4, 4)
        self.put(0x1018, 0 if terminal else 0x4000)
        self.put(0x2000, 0x7000)
        self.put(0x2008, 7)
        self.put(0x2010, 0)
        self.put(0x3010, 101, 4)
        self.put(0x3014, 100, 4)
        self.put(0x3018, 1234)
        self.put(0x4018, 0x5000)
        self.put(0x5000, stat.S_IFCHR | 0o600, 2)
        self.put(0x5004, 195 << 20 | 255, 4)
        self.put(0x5008, 0x6000)
        self.put(0x5018, 900)
        self.put(0x6000, 3 << 20 | 7, 4)

    def put(self, addr, value, width=8):
        for i, b in enumerate((value & ((1 << (8 * width)) - 1)).to_bytes(width, "little")):
            self.memory[addr + i] = b

    def raw(self, addr, width):
        return bytes(self.memory[addr + i] for i in range(width))

    def run(self, instructions=None):
        code = list(
            struct.iter_unpack(
                "<BBhi", m._instructions(self.layout) if instructions is None else instructions
            )
        )
        reg, pc, steps = [0] * 11, 0, 0
        reg[1], reg[10] = 0x1000, 0x100000
        while pc < len(code):
            steps += 1
            assert steps <= len(code)
            op, pair, off, imm = code[pc]
            dst, src = pair & 15, pair >> 4
            pc += 1
            if op == 0x18:
                reg[dst] = (imm & 0xFFFFFFFF) | (code[pc][3] & 0xFFFFFFFF) << 32
                pc += 1
            elif op in {0x79, 0x61}:
                reg[dst] = int.from_bytes(
                    self.raw(reg[src] + off, 8 if op == 0x79 else 4), "little"
                )
            elif op == 0x7A:
                self.put(reg[dst] + off, imm)
            elif op == 0x7B:
                self.put(reg[dst] + off, reg[src])
            elif op == 0xBF:
                reg[dst] = reg[src]
            elif op == 0xB7:
                reg[dst] = imm & ((1 << 64) - 1)
            elif op == 0x07:
                reg[dst] = (reg[dst] + imm) & ((1 << 64) - 1)
            elif op in {0x15, 0x55, 0x05}:
                if op == 0x05 or (reg[dst] == imm) == (op == 0x15):
                    pc += off
            elif op == 0x5D:
                if reg[dst] != reg[src]:
                    pc += off
            elif op == 0x85:
                self.calls.append(imm)
                if imm == 113:
                    self.reads.append((reg[3], reg[2]))
                    if reg[3] == self.fault:
                        reg[0] = (1 << 64) - 14
                    else:
                        data = self.raw(reg[3], reg[2])
                        for i, b in enumerate(data):
                            self.memory[reg[1] + i] = b
                        reg[0] = 0
                else:
                    assert imm == 127 and reg[1] == 0x7000 and reg[3] == self.output_size
                    self.writes.append(self.raw(reg[2], reg[3]))
                    reg[0] = 0
                reg[1:6] = [0] * 5
            elif op == 0x95:
                assert reg[0] == 0
                return b"".join(self.writes)
            else:
                raise AssertionError(hex(op))
        raise AssertionError("TEST missing exit")


def test_compiler_reads_only_typed_public_fields_without_outputting_pointer_scratch():
    vm = VM()
    raw = vm.run()
    assert raw == record()
    assert vm.reads == [
        (0x3014, 4),
        (0x3010, 4),
        (0x3018, 8),
        (0x4018, 8),
        (0x5018, 8),
        (0x5000, 2),
        (0x5004, 4),
        (0x5008, 8),
        (0x6000, 4),
    ]
    assert set(vm.calls) == {113, 127}
    assert m.decode_file_observation(raw + VM(terminal=True).run(), 100, remaining=1).rows


@pytest.mark.parametrize(
    "fault", [0x3014, 0x3010, 0x3018, 0x4018, 0x5018, 0x5000, 0x5004, 0x5008, 0x6000]
)
def test_each_public_field_read_error_produces_explicit_error_not_skipped_empty(fault):
    vm = VM(fault=fault)
    assert m.RECORD.unpack(vm.run())[1] == 3
    with pytest.raises(TaskFileObservationError):
        m.decode_file_observation(vm.writes[0] + end(), 100, remaining=1)


def test_empty_kernel_iterator_has_explicit_zero_payload_terminal():
    vm = VM(terminal=True)
    assert vm.run() == end() and vm.reads == [] and vm.calls == [127]


@pytest.mark.parametrize(
    "value",
    [
        None,
        object(),
        replace(declarations()[1], task_pid=-1),
        replace(declarations()[1], file_inode=32768),
    ],
)
def test_compiler_rejects_foreign_or_unbounded_layout(value):
    with pytest.raises(TaskFileObservationError):
        m._instructions(value)


def test_UAPI_load_and_pidfd_link_are_exact_and_no_tid_numeric_fallback():
    kernel, layout = object.__new__(m._Kernel), declarations()[1]
    instructions = m._instructions(layout)
    calls = []

    def call(command, raw):
        calls.append(command)
        if command == 5:
            assert len(raw) == 128
            kind, count, code, license = struct.unpack_from("<IIQQ", raw)
            assert (kind, count) == (26, len(instructions) // 8)
            assert ctypes.string_at(code, len(instructions)) == instructions
            assert ctypes.string_at(license) == b"GPL"
            assert raw[48:64] == b"gp_task_file\0".ljust(16, b"\0")
            assert struct.unpack_from("<I", raw, 68)[0] == 28
            assert struct.unpack_from("<I", raw, 108)[0] == layout.attach_btf_id
            assert not any(raw[24:48]) and not any(raw[72:108]) and not any(raw[112:])
        elif command == 28:
            p, target, attach, flags, ptr, size = struct.unpack("<IIIIQI", raw)
            assert (p, target, attach, flags, size) == (11, 0, 28, 0, 12)
            assert ctypes.string_at(ptr, size) == struct.pack("<III", 0, 0, 12)
        else:
            assert command == 33 and raw == struct.pack("<II", 13, 0)
        return 11 if command == 5 else 13 if command == 28 else 14

    kernel.call = call
    assert kernel.load(instructions, layout) == 11
    assert kernel.link(11, 12) == 13 and kernel.iterator(13) == 14
    assert calls == [5, 28, 33]


@pytest.mark.parametrize("damage", [None, "kind", "id", "loaded", "owner", "maps", "tag"])
def test_original_program_readback_not_tag_only_or_foreign_map_program(damage):
    kernel, code = object.__new__(m._Kernel), m._instructions(declarations()[1])
    values = dict(
        kind=26,
        id=5,
        tag=bytes.fromhex(hashlib.sha256(code).hexdigest()[:16]),
        loaded=7,
        owner=os.getuid(),
        maps=0,
    )
    if damage == "tag":
        values["tag"] = b"\xff" * 8
    elif damage:
        values[damage] += 1 if damage in {"owner", "maps", "kind"} else -values[damage]

    def call(command, raw):
        assert command == 15
        fd, size, ptr = struct.unpack("<IIQ", raw)
        assert (fd, size) == (11, 80)
        data = struct.pack(
            "<II8sIIQQQII",
            values["kind"],
            values["id"],
            values["tag"],
            0,
            len(code),
            0,
            0,
            values["loaded"],
            values["owner"],
            values["maps"],
        )
        ctypes.memmove(ptr, data, len(data))
        return 0

    kernel.call = call
    if damage:
        with pytest.raises(TaskFileObservationError):
            kernel.program(11, code)
    else:
        assert kernel.program(11, code) == (5, values["tag"].hex(), 7, os.getuid())


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "load",
        "program",
        "link",
        "link-info",
        "iterator",
        "read",
        "stream",
        "program-after",
        "link-after",
        "process-after",
        "BTF-after",
        "close",
    ],
)
def test_terminal_or_readback_failure_closes_all_own_FDs_without_retry_or_adoption(
    monkeypatch, fault
):
    # Genuine CPU descriptors, but explicit TEST process/pidfd/kernel ports.
    process = object.__new__(KernelProcessHandle)
    process.fd = os.open("/dev/null", os.O_RDONLY)
    identity = SimpleNamespace(pid=100)
    state = dict(inspects=0, layouts=0, created=[], closed=[], reads=0, events=[])
    real_close, real_stat, real_read = os.close, os.stat, os.read
    real_fcntl = m.fcntl.fcntl

    def duplicate(fd, command, minimum):
        assert fd == process.fd and command == m.fcntl.F_DUPFD_CLOEXEC and minimum == 3
        state["pidfd"] = real_fcntl(fd, command, minimum)
        return state["pidfd"]

    def inspect(self):
        assert self is process
        state["inspects"] += 1
        if fault == "process-after" and state["inspects"] == 3:
            raise ValueError("TEST secret")
        return identity

    def layout():
        state["layouts"] += 1
        return declarations()[1], "changed" if fault == "BTF-after" and state[
            "layouts"
        ] == 2 else "TEST-BTF"

    def at(name):
        state["events"].append(name)
        if fault == name:
            raise ValueError("TEST secret")

    class Kernel:
        def __init__(self):
            self.program_calls = self.link_calls = 0

        def opened(self, name):
            at(name)
            fd = os.open("/dev/null", os.O_RDONLY)
            state["created"].append(fd)
            return fd

        def load(self, *args):
            return self.opened("load")

        def program(self, *args):
            self.program_calls += 1
            at("program" if self.program_calls == 1 else "program-after")
            return 1, "TEST-tag", 1, 0

        def link(self, *args):
            return self.opened("link")

        def link_identity(self, *args):
            self.link_calls += 1
            at("link-info" if self.link_calls == 1 else "link-after")
            return 2, 1

        def iterator(self, *args):
            return self.opened("iterator")

    def read(fd, size):
        if fd not in state["created"]:
            return real_read(fd, size)
        at("read")
        state["reads"] += 1
        if state["reads"] > 1:
            return b""
        return b"broken" if fault == "stream" else record() + end()

    def close(fd):
        state["closed"].append(fd)
        real_close(fd)
        if fault == "close" and len(state["closed"]) == 1:
            raise OSError("TEST close error")

    def info(path, *args, **kwargs):
        if path in {"/proc/self/ns/pid", "/proc/1/ns/pid"}:
            return SimpleNamespace(st_ino=7)
        return real_stat(path, *args, **kwargs)

    monkeypatch.setattr(KernelProcessHandle, "inspect", inspect)
    monkeypatch.setattr(m, "_kernel_layout", layout)
    monkeypatch.setattr(m, "_Kernel", Kernel)
    monkeypatch.setattr(m.os, "getuid", lambda: 0)
    monkeypatch.setattr(m.os, "getgid", lambda: 0)
    monkeypatch.setattr(m.os, "stat", info)
    monkeypatch.setattr(m.os, "read", read)
    monkeypatch.setattr(m.os, "close", close)
    monkeypatch.setattr(m.fcntl, "fcntl", duplicate)
    try:
        if fault:
            with pytest.raises(
                TaskFileObservationError, match="^RuntimeTaskFileObservationRejected$"
            ):
                m.observe_task_files(process, remaining=8)
        else:
            assert len(m.observe_task_files(process, remaining=8).rows) == 1
        assert state["closed"] == [*reversed(state["created"]), state["pidfd"]]
        assert state["events"].count("load") == 1
        assert state["events"].count("link") <= 1 and state["events"].count("iterator") <= 1
        assert os.fstat(process.fd)
    finally:
        real_close(process.fd)
