"""CPU/fake syscall loader MODELS, no actual verifier/perf/ARM/GPU evidence."""

import ctypes as c
import hashlib
import os
import struct
from io import StringIO
from types import SimpleNamespace

import pytest
from gpu_platform_agent import gsp_origin_trace as m
from gpu_platform_agent import runtime_rm_cleanup_probe as base
from gpu_platform_agent import runtime_uvm_lifecycle_probe as shared
from test_gsp_allocation_origin import VM, scope


def run_arm(code, raw, *, before_cas=lambda _: None):
    """Interpret ONLY fixed map/stack/compare/CAS instructions, not kernel BPF."""
    raw = bytearray(raw)
    r, stack, pc = [0] * 11, {}, 0
    r[10] = 0x1000
    while pc < len(code) // 8:
        op, bits, off, imm = struct.unpack_from("=BBhi", code, pc * 8)
        dst, src = bits & 15, bits >> 4
        pc += 1
        if op == 0x18:
            _, _, _, hi = struct.unpack_from("=BBhi", code, pc * 8)
            r[dst] = (hi & 0xFFFFFFFF) << 32 | imm & 0xFFFFFFFF
            pc += 1
        elif op == 0xBF:
            r[dst] = r[src]
        elif op == 0xB7:
            r[dst] = imm & (2**64 - 1)
        elif op == 0x07:
            r[dst] += imm
        elif op == 0x62:
            stack[r[dst] + off] = imm
        elif op == 0x85:
            assert imm == 1 and r[1] == 101 and stack[r[2]] == 0
            r[0] = 0x2000
            r[1:6] = [0] * 5
        elif op == 0x79:
            assert r[src] == 0x2000
            r[dst] = struct.unpack_from("<Q", raw, off)[0]
        elif op in (0x15, 0x55, 0x5D):
            jump = (
                r[dst] == imm if op == 0x15 else r[dst] != imm if op == 0x55 else r[dst] != r[src]
            )
            if jump:
                pc += off
        elif op == 0xDB:
            assert imm == 0xF1 and r[dst] == 0x2000 and off == 8
            before_cas(raw)
            old = struct.unpack_from("<Q", raw, 8)[0]
            if old == r[0]:
                struct.pack_into("<Q", raw, 8, r[src])
            r[0] = old
        else:
            assert op == 0x95
            return r[0], bytes(raw)
    pytest.fail("no exit")


def configure(monkeypatch, trace):
    """Replace every IO boundary, retain REAL owned loader/arm/cleanup code."""
    state = dict(
        ops=[],
        closed=[],
        programs={},
        links={},
        events={},
        nextfd=100,
        raw=bytes(trace.STATE_BYTES),
        initializations=0,
        fault=None,
        fail_at=None,
        before_arm=lambda: None,
        after_map=lambda: None,
        closes_fail=False,
    )
    monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))

    class TestPath:
        def __init__(self, path):
            self.path = path

        def read_text(self):
            return "config:0" if self.path.endswith("retprobe") else "8"

        def open(self):
            if self.path == "/proc/kallsyms":
                return StringIO(
                    "ffffffff81000000 T GspMsgQueueSendCommand [nvidia]\nffffffff82000000 t portMemCopy [nvidia]\nffffffff83000000 T os_mem_copy [nvidia]\n"
                )
            assert self.path == "/sys/kernel/tracing/available_filter_functions"
            names = sorted({trace.function(kind)[:-1].decode() for kind in trace.kinds()})
            return StringIO(
                "" if state["fault"] == "notrace" else "".join(n + " [nvidia]\n" for n in names)
            )

    monkeypatch.setattr(m, "Path", TestPath)
    monkeypatch.setattr(shared, "Path", TestPath)

    def operation(op):
        state["ops"].append(op)
        if len(state["ops"]) == state["fail_at"]:
            raise OSError("TEST secret verifier pointer must not escape")

    def fd():
        state["nextfd"] += 1
        return state["nextfd"]

    def bpf(command, raw):
        operation(("bpf", command))
        if command == 0:
            assert struct.unpack("=IIIII", raw) == (2, 4, trace.STATE_BYTES, 1, 0)
            return fd()
        if command == 5:
            kind, n, ptr = struct.unpack_from("=IIQ", raw)
            assert kind in (1, 2)
            result = fd()
            state["programs"][result] = (kind, c.string_at(ptr, n * 8))
            return result
        if command == 28:
            program, event, attach, flags, cookie = struct.unpack("=IIIIQ", raw)
            assert attach == 41 and flags == 0 and state["programs"][program][0] == 2
            result = fd()
            state["links"][result] = (program, state["events"][event], cookie)
            return result
        if command == 1:
            selected, zero, key, value, flags = struct.unpack("=IIQQQ", raw)
            assert (
                selected == trace.map_fd
                and zero == flags == 0
                and c.c_uint32.from_address(key).value == 0
            )
            c.memmove(value, state["raw"], trace.STATE_BYTES)
            if trace.arm_attempted:
                state["after_map"]()
            return 0
        assert command == 15
        selected, size, ptr = struct.unpack("=IIQ", raw)
        if selected in state["programs"]:
            kind, code = state["programs"][selected]
            data = bytearray(216)
            struct.pack_into("=II8s", data, 0, kind, selected, hashlib.sha256(code).digest()[:8])
            struct.pack_into("=I", data, 48, os.getuid())
            struct.pack_into("=Q", data, 208, int(state["fault"] == "recursion"))
        else:
            program, (name, ret, offset), cookie = state["links"][selected]
            nameptr = struct.unpack_from("=Q", c.string_at(ptr, size), 24)[0]
            c.memmove(nameptr, name + b"\0", len(name) + 1)
            data = bytearray(64)
            struct.pack_into("=III", data, 0, 7, selected, program)
            struct.pack_into("=I", data, 16, 4 if ret else 3)
            struct.pack_into("=I", data, 36, offset + int(state["fault"] == "offset"))
            struct.pack_into("=Q", data, 40, 0xFEEDEADBEEF)
            struct.pack_into("=Q", data, 48, int(state["fault"] == "miss"))
            struct.pack_into("=Q", data, 56, cookie + int(state["fault"] == "cookie"))
            if state["fault"] == "foreign-program":
                struct.pack_into("=I", data, 8, 9999)
        c.memmove(ptr, bytes(data), size)
        return 0

    def syscall(*args):
        if args[0].value == trace.bpf_number:
            command, ptr, size = args[1].value, args[2], args[3].value
            raw = c.string_at(ptr, size)
            operation(("extra", command))
            if command == 2:
                assert not state["events"] and not state["links"] and state["initializations"] == 0
                selected, _, key, value, flags = struct.unpack("=IIQQQ", raw)
                assert (
                    selected == trace.map_fd
                    and flags == 0
                    and c.c_uint32.from_address(key).value == 0
                )
                state["raw"] = c.string_at(value, trace.STATE_BYTES)
                assert state["raw"] == trace.initial_state()
                state["initializations"] += 1
                return 0
            assert command == 10
            selected, retval, length, outlength, data, dataout, repeat, duration = struct.unpack(
                "=IIIIQQII", raw
            )
            assert (
                selected == trace.arm_fd
                and retval == outlength == dataout == duration == 0
                and length == 14
                and repeat == 1
            )
            assert c.string_at(data, 14) == bytes(14)
            state["before_arm"]()
            retval, state["raw"] = run_arm(state["programs"][selected][1], state["raw"])
            changed = bytearray(raw)
            struct.pack_into("=I", changed, 4, retval)
            c.memmove(ptr, bytes(changed), size)
            return 0
        operation(("perf",))
        raw = c.string_at(args[1], 128)
        assert struct.unpack_from("=Q", raw, 40)[0] == 1
        assert args[2].value == -1 and args[3].value == 0 and args[5].value == 8
        name = c.string_at(struct.unpack_from("=Q", raw, 56)[0])
        assert name in {trace.function(kind)[:-1] for kind in trace.kinds()}
        offset = struct.unpack_from("=Q", raw, 64)[0]
        assert offset in {trace.probe_offset(kind) for kind in trace.kinds()}
        result = fd()
        state["events"][result] = (name, bool(struct.unpack_from("=Q", raw, 8)[0]), offset)
        return result

    def ioctl(selected, op, arg):
        assert selected in state["events"] and op in (0x2400, 0x2401) and arg == 0
        operation(("ioctl", selected, op))
        if op == 0x2401 and state["closes_fail"]:
            raise OSError("TEST disable unknown")

    monkeypatch.setattr(trace, "_bpf", bpf)
    monkeypatch.setattr(trace, "libc", SimpleNamespace(syscall=syscall))
    monkeypatch.setattr(shared.fcntl, "ioctl", ioctl)
    original_os = base.os
    monkeypatch.setattr(
        base,
        "os",
        SimpleNamespace(
            **{n: getattr(original_os, n) for n in dir(original_os) if not n.startswith("__")}
        ),
    )
    monkeypatch.setattr(base.os, "close", lambda selected: state["closed"].append(selected))
    return state


def native_backend(monkeypatch):
    monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))
    trace = m._OriginTrace(lambda: None, scope())
    return trace, configure(monkeypatch, trace)


@pytest.mark.parametrize("offset", range(0, 328, 8))
def test_atomic_arm_rejects_every_changed_word_without_reset_or_pointer_export(offset):
    raw = bytearray(m.origin.initial_state(scope()))
    raw[offset] ^= 1
    retval, after = run_arm(m.arm_instructions(101, scope()), raw)
    assert retval == 0 and after == raw


def test_atomic_arm_is_one_word_once_and_CAS_race_cannot_reset_capture():
    before = m.origin.initial_state(scope())
    code = m.arm_instructions(101, scope())
    retval, raw = run_arm(code, before)
    assert retval == 1 and raw[:8] == before[:8] and raw[16:] == before[16:]
    assert struct.unpack_from("<Q", raw, 8)[0] == 1
    assert run_arm(code, raw) == (0, raw)
    retval, raw = run_arm(code, before, before_cas=lambda v: struct.pack_into("<Q", v, 8, 1))
    assert retval == 0 and struct.unpack_from("<Q", raw, 8)[0] == 1


def test_fixed_owned_loader_disarmed_through_ready_atomic_arm_and_reverse_cleanup(monkeypatch):
    trace, state = native_backend(monkeypatch)
    with trace:
        assert len(state["ops"]) == 16
        assert len(trace.fds) == 8 and len(trace.events) == len(trace.links) == 2
        assert state["raw"] == m.origin.initial_state(trace.scope)
        state["before_arm"] = lambda: None
        trace.arm()
        vm = VM(trace.scope)
        vm.tx()
        state["raw"] = vm.raw
        projection, rows = trace.sample()
        assert (
            projection["frames"][0] == projection["frames"][1]
            and projection["status"]["phase"] == 2
        )
        assert len(rows) == 2 and "feed" not in repr((projection, rows)).lower()
        with pytest.raises(ValueError):
            trace.arm()
        with pytest.raises(ValueError):
            trace.state()
    assert trace.close_result is True and state["closed"] == list(reversed(trace.fds))
    assert state["initializations"] == 1 and state["ops"].count(("extra", 10)) == 1


@pytest.mark.parametrize("fail_at", range(1, 17))
def test_partial_install_failure_closes_only_original_fds_once_no_rearm(monkeypatch, fail_at):
    trace, state = native_backend(monkeypatch)
    state["fail_at"] = fail_at
    with pytest.raises((OSError, ValueError)):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))
    before = list(state["closed"])
    trace.close()
    assert state["closed"] == before
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("fault", ["notrace", "miss", "recursion", "cookie", "foreign-program"])
def test_unqualified_initial_link_or_missing_symbol_never_arms(monkeypatch, fault):
    trace, state = native_backend(monkeypatch)
    state["fault"] = fault
    with pytest.raises(ValueError):
        trace.__enter__()
    assert ("extra", 10) not in state["ops"] and trace.closed


@pytest.mark.parametrize("fault", ["miss", "recursion"])
def test_later_nonzero_miss_can_be_retained_as_raw_not_positive_coverage(monkeypatch, fault):
    trace, state = native_backend(monkeypatch)
    with trace:
        trace.arm()
        vm = VM(trace.scope)
        vm.tx()
        state["raw"], state["fault"] = vm.raw, fault
        projection, rows = trace.sample()
        assert projection["status"]["phase"] == 2 and any(
            r["kernel_probe_missed"] or r["BPF_recursion_missed"] for r in rows
        )
        with pytest.raises(ValueError):
            trace.coverage()


def test_cleanup_failure_is_sticky_and_never_retries_numeric_FDs(monkeypatch):
    trace, state = native_backend(monkeypatch)
    trace.__enter__()
    state["closes_fail"] = True
    with pytest.raises(ValueError):
        trace.close()
    before = list(state["ops"]), list(state["closed"])
    with pytest.raises(ValueError):
        trace.close()
    assert before == (state["ops"], state["closed"]) and trace.close_result is False


@pytest.mark.parametrize(
    "change", ["hidden", "duplicate", "foreign-module", "wrong-type", "unaligned", "alias"]
)
def test_loaded_symbol_ambiguity_or_hidden_addresses_reject_before_attach(monkeypatch, change):
    lines = [
        "ffffffff81000000 T GspMsgQueueSendCommand [nvidia]\n",
        "ffffffff82000000 t portMemCopy [nvidia]\n",
        "ffffffff83000000 T os_mem_copy [nvidia]\n",
    ]
    if change == "hidden":
        lines[0] = lines[0].replace("ffffffff81000000", "0000000000000000")
    if change == "duplicate":
        lines.append(lines[0])
    if change == "foreign-module":
        lines[0] = lines[0].replace("[nvidia]", "[other]")
    if change == "wrong-type":
        lines[0] = lines[0].replace(" T ", " D ")
    if change == "unaligned":
        lines[0] = lines[0].replace("81000000", "81000001")
    if change == "alias":
        lines[1] = lines[1].replace("82000000", "81000000")
    monkeypatch.setattr(m.Path, "open", lambda _: StringIO("".join(lines)))
    with pytest.raises(ValueError):
        m.resolve_send(lambda: None)
