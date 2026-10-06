"""Compiled ancestry gate + emulated UAPI; NOT installed GPU custody/authority."""

import ctypes
import os
import struct
import subprocess
from dataclasses import replace

import pytest
from gpu_platform_agent import cgroup_devices as devices
from gpu_platform_agent.cgroup_device_boundary import ANCESTOR_HELPER, DeviceBoundaryPolicy


def evaluate(policy, kind, major, minor, access, *, ancestor):
    rows = list(struct.iter_unpack("=BBhi", policy.instructions))
    regs = [None] * 11
    context = {0: (access << 16) | kind, 4: major, 8: minor}
    calls, index, budget = [], 0, len(rows) + 1
    while budget:
        budget -= 1
        code, packed, offset, imm = rows[index]
        dst, src = packed & 15, packed >> 4
        if code == 0x61:
            assert src == 1
            regs[dst] = context[offset]
        elif code == 0x54:
            regs[dst] &= imm & 0xFFFFFFFF
        elif code == 0x74:
            regs[dst] >>= imm
        elif code == 0xB4:
            regs[dst] = imm & 0xFFFFFFFF
        elif code == 0x18:
            high = rows[index + 1]
            assert high[:3] == (0, 0, 0)
            regs[dst] = (imm & 0xFFFFFFFF) | ((high[3] & 0xFFFFFFFF) << 32)
            index += 1
        elif code == 0x85:
            assert imm == ANCESTOR_HELPER == 123 and packed == offset == 0
            calls.append(regs[1])
            regs[0] = ancestor
            regs[1:6] = [None] * 5  # helpers clobber caller-saved registers
        elif code == 0x05:
            index += offset
        elif code in {0x15, 0x55, 0x25, 0x5D}:
            value = regs[src] if code == 0x5D else imm & 0xFFFFFFFF
            match = regs[dst] > value if code == 0x25 else (regs[dst] == value) == (code == 0x15)
            if match:
                index += offset
        else:
            assert code == 0x95 and type(regs[0]) is int
            return regs[0], calls
        index += 1
    pytest.fail("unbounded policy")


@pytest.mark.parametrize("majors", [(195, 235), (195, 500)])
@pytest.mark.parametrize("kind", [0, 1, 2, 3])
@pytest.mark.parametrize("access", [0, 1, 2, 4, 6, 7, 8, 65535])
def test_all_minors_protected_no_alias_or_shared_control_escape(majors, kind, access):
    policy = DeviceBoundaryPolicy(majors, 2, 2**40 + 7)
    for major in majors:
        for minor in (0, 1, 255, 2**31 - 1):
            for ancestor in (0, 1, 7, policy.ancestor_id + 1, policy.ancestor_id):
                result, calls = evaluate(policy, kind, major, minor, access, ancestor=ancestor)
                expected = kind == 1 or (
                    kind == 2 and 1 <= access <= 7 and ancestor == policy.ancestor_id
                )
                assert result == int(expected)
                assert calls == ([2] if kind == 2 and 1 <= access <= 7 else [])


def test_unprotected_standard_devices_no_helper_no_global_standard_IO_denial():
    policy = DeviceBoundaryPolicy((195, 235), 2, 2**63 + 2**32 + 1)
    for kind in (1, 2):
        for major in (0, 1, 5, 8, 136, 234, 236, 500):
            assert evaluate(policy, kind, major, 255, 6, ancestor=0) == (1, [])
    assert evaluate(policy, 2, 195, 0, 6, ancestor=policy.ancestor_id) == (1, [2])
    assert evaluate(policy, 2, 195, 0, 6, ancestor=1) == (0, [2])


@pytest.mark.parametrize(
    "majors,level,identity",
    [
        ([], 2, 7),
        ((), 2, 7),
        ((195, 195), 2, 7),
        ((500, 195), 2, 7),
        ((1, 195), 2, 7),
        ((5, 195), 2, 7),
        ((True,), 2, 7),
        ((2**31,), 2, 7),
        (tuple(range(195, 212)), 2, 7),
        ((195,), 0, 7),
        ((195,), 65, 7),
        ((195,), True, 7),
        ((195,), 2, 0),
        ((195,), 2, 1),
        ((195,), 2, True),
        ((195,), 2, 2**64),
        ((195,), 2, -1),
    ],
)
def test_no_root_wildcard_unbounded_noncanonical_or_namespace_default(majors, level, identity):
    with pytest.raises(devices.DevicePolicyError):
        DeviceBoundaryPolicy(majors, level, identity)


def test_policy_hash_full_identity_level_and_majors_and_bounded_code():
    policy = DeviceBoundaryPolicy((195, 235), 2, 2**64 - 1)
    assert len(policy.sha256) == 64
    for changed in (
        replace(policy, protected_majors=(195, 500)),
        replace(policy, ancestor_level=3),
        replace(policy, ancestor_id=2**32 - 1),
    ):
        assert changed.sha256 != policy.sha256 and changed.instructions != policy.instructions
    assert evaluate(policy, 2, 195, 0, 7, ancestor=2**64 - 1) == (1, [2])
    assert evaluate(policy, 2, 195, 0, 7, ancestor=2**32 - 1) == (0, [2])
    maximum = DeviceBoundaryPolicy(tuple(range(195, 211)), 64, 2**64 - 1)
    assert len(maximum.instructions) == (19 + 16) * 8
    assert len(maximum.instructions) < 4096


def test_helper_enum_matches_native_linux_header(tmp_path):
    binary = tmp_path / "uapi"
    source = """#include <linux/bpf.h>
#include <stdio.h>
int main(void) { printf("%d\\n", BPF_FUNC_get_current_ancestor_cgroup_id); }
"""
    subprocess.run(
        ["cc", "-Wall", "-Werror", "-x", "c", "-", "-o", str(binary)],
        input=source.encode(),
        capture_output=True,
        check=True,
    )
    assert subprocess.run([str(binary)], capture_output=True, check=True).stdout == b"123\n"


def test_same_kernel_loader_exact_type_no_maps_log_or_new_command(monkeypatch):
    kernel = devices.BpfDeviceKernel()
    fd = os.open("/dev/null", os.O_RDONLY)
    pin = devices.ProgramPin(17, "a" * 16, 123, os.getuid(), 80)
    events = []

    def call(command, raw):
        events.append((command, raw))
        return fd, raw

    monkeypatch.setattr(kernel, "_call", call)
    monkeypatch.setattr(kernel, "info", lambda _: pin)
    policy = DeviceBoundaryPolicy((195, 235), 2, 2**40 + 7)
    with kernel.loaded(policy) as (held, original):
        assert held == fd and original == pin
        assert len(events) == 1
        command, raw = events[0]
        assert command == 5 and len(raw) == 72
        assert struct.unpack_from("=II", raw) == (15, len(policy.instructions) // 8)
        assert struct.unpack_from("=IIQII", raw, 24) == (0, 0, 0, 0, 0)
        assert struct.unpack_from("=I", raw, 68)[0] == 6
    with pytest.raises(OSError):
        os.fstat(fd)
    with pytest.raises(devices.DevicePolicyError):
        with kernel.loaded(type("Foreign", (), {"instructions": policy.instructions})()):
            pytest.fail("foreign instructions must not load")
    assert len(events) == 1


def test_effective_query_uses_same_UAPI_without_adopting_direct_flags(monkeypatch):
    kernel = devices.BpfDeviceKernel()
    events = []
    monkeypatch.setattr(kernel, "group", lambda fd: (1, fd, os.getuid(), 0o40755))

    def call(command, raw):
        assert command == 16
        fd, kind, flags, attach = struct.unpack_from("=IIII", raw)
        assert (fd, kind, flags, attach) == (9, 6, 1, 0)
        events.append(command)
        ctypes.c_uint32.from_address(struct.unpack_from("=Q", raw, 16)[0]).value = 21
        output = bytearray(raw)
        struct.pack_into("=I", output, 24, 1)
        return 0, bytes(output)

    monkeypatch.setattr(kernel, "_call", call)
    assert kernel.effective(9) == (0, (21,))
    assert events == [16]


@pytest.mark.parametrize(
    "flags,count,ids", [(2, 1, (21,)), (0, 65, (21,)), (0, 2, (21, 21)), (0, 1, (0,))]
)
def test_effective_query_rejects_bad_flags_count_duplicate_or_missing_ids(
    monkeypatch, flags, count, ids
):
    kernel = devices.BpfDeviceKernel()
    monkeypatch.setattr(kernel, "group", lambda _: None)

    def call(command, raw):
        assert command == 16
        base = struct.unpack_from("=Q", raw, 16)[0]
        for index, value in enumerate(ids):
            ctypes.c_uint32.from_address(base + 4 * index).value = value
        result = bytearray(raw)
        struct.pack_into("=I", result, 12, flags)
        struct.pack_into("=I", result, 24, count)
        return 0, bytes(result)

    monkeypatch.setattr(kernel, "_call", call)
    with pytest.raises(devices.DevicePolicyError):
        kernel.effective(9)


def inherited_kernel(monkeypatch):
    kernel = devices.BpfDeviceKernel()
    pin = devices.ProgramPin(17, "a" * 16, 123, os.getuid(), 80)
    events = []
    monkeypatch.setattr(kernel, "group", lambda fd: (1, fd, os.getuid(), 0o40755))

    def current(fd, held):
        assert fd == 7 and held == pin
        events.append("original")
        return held

    def effective(fd):
        assert fd == 9
        events.append("member")
        return 0, (pin.program_id, 19)

    monkeypatch.setattr(kernel, "current", current)
    monkeypatch.setattr(kernel, "effective", effective)
    return kernel, pin, events


def test_effective_is_fresh_after_restart_no_cached_acceptance(monkeypatch):
    kernel, pin, events = inherited_kernel(monkeypatch)
    assert kernel.current_effective(7, 9, pin) == pin
    assert events == ["original", "member", "member", "original"]
    events.clear()
    # Same retained original pin after metadata restart; kernel is read again.
    assert kernel.current_effective(7, 9, pin) == pin
    assert events == ["original", "member", "member", "original"]
    monkeypatch.setattr(kernel, "effective", lambda _: (0, (19,)))
    with pytest.raises(devices.DevicePolicyError):
        kernel.current_effective(7, 9, pin)


@pytest.mark.parametrize("change", ["first-query", "second-query", "original", "group"])
def test_effective_recheck_loss_never_becomes_inherited_custody(monkeypatch, change):
    kernel, pin, _ = inherited_kernel(monkeypatch)
    n = 0
    method = (
        kernel.effective
        if change.endswith("query")
        else (kernel.current if change == "original" else kernel.group)
    )

    def mutation(*args):
        nonlocal n
        n += 1
        original = method(*args)
        if change == "first-query" and n == 1 or change == "second-query" and n == 2:
            return 0, (19,)
        if change == "original" and n == 2:
            raise devices.DevicePolicyError()
        if change == "group" and n == 4:
            return 1, 10, os.getuid(), 0o40755
        return original

    monkeypatch.setattr(
        kernel,
        "effective"
        if change.endswith("query")
        else ("current" if change == "original" else "group"),
        mutation,
    )
    with pytest.raises(devices.DevicePolicyError):
        kernel.current_effective(7, 9, pin)


def test_same_cgroup_not_a_managed_member_ancestry_proof(monkeypatch):
    kernel, pin, events = inherited_kernel(monkeypatch)
    with pytest.raises(devices.DevicePolicyError):
        kernel.current_effective(7, 7, pin)
    assert events == []
