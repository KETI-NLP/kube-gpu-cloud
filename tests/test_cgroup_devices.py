"""UAPI and bytecode tests; emulated syscalls are NOT kernel enforcement."""

import ctypes
import os
import struct
from dataclasses import replace

import pytest
from gpu_platform_agent import cgroup_devices as devices


def evaluate(policy, kind, major, minor, access):
    rows = list(struct.iter_unpack("=BBhi", policy.instructions))
    registers = [None] * 11
    context = {0: access << 16 | kind, 4: major, 8: minor}
    index, budget = 0, len(rows) + 1
    while budget:
        budget -= 1
        code, packed, offset, immediate = rows[index]
        dst, src = packed & 15, packed >> 4
        if code == 0x61:
            assert src == 1
            registers[dst] = context[offset]
        elif code == 0xBC:
            registers[dst] = registers[src]
        elif code == 0xB4:
            registers[dst] = immediate & 0xFFFFFFFF
        elif code == 0x54:
            registers[dst] &= immediate & 0xFFFFFFFF
        elif code == 0x74:
            registers[dst] >>= immediate
        elif code in {0x55, 0x15}:
            equal = registers[dst] == immediate & 0xFFFFFFFF
            if equal == (code == 0x15):
                index += offset
        else:
            assert code == 0x95 and type(registers[0]) is int
            return registers[0]
        index += 1
    pytest.fail("unbounded program")


@pytest.mark.parametrize("kind", [0, 1, 2, 3])
@pytest.mark.parametrize("major,minor", [(1, 3), (1, 5), (195, 0), (195, 1), (195, 255)])
@pytest.mark.parametrize("access", list(range(8)) + [8, 65535])
def test_closed_bytecode_access_matrix_no_block_mknod_or_wildcard(kind, major, minor, access):
    policy = devices.DevicePolicy(
        (devices.CharacterRule(1, 3, "r"), devices.CharacterRule(195, 0, "rw"))
    )
    allowed = kind == 2 and (
        (major, minor) == (1, 3)
        and access == 2
        or (major, minor) == (195, 0)
        and access in {2, 4, 6}
    )
    assert evaluate(policy, kind, major, minor, access) == int(allowed)
    assert evaluate(devices.DevicePolicy(()), kind, major, minor, access) == 0


@pytest.mark.parametrize(
    "value",
    [
        (-1, 0, "rw"),
        (0, -1, "r"),
        (True, 0, "rw"),
        (1, 3, "rwm"),
        (1, 3, "*"),
        (1, 3, "wr"),
        (2**31, 0, "r"),
        (1, 3, None),
    ],
)
def test_invalid_character_rules(value):
    with pytest.raises(devices.DevicePolicyError):
        devices.CharacterRule(*value)


def test_policy_is_bounded_unique_canonical_and_immutable():
    a, b = devices.CharacterRule(1, 3, "r"), devices.CharacterRule(1, 5, "w")
    for rules in ([a], (b, a), (a, a), tuple(devices.CharacterRule(1, n, "r") for n in range(65))):
        with pytest.raises(devices.DevicePolicyError):
            devices.DevicePolicy(rules)
    policy = devices.DevicePolicy((a, b))
    assert len(policy.sha256) == 64 and policy.sha256 != replace(policy, rules=(a,)).sha256
    maximum = devices.DevicePolicy(tuple(devices.CharacterRule(1, n, "r") for n in range(64)))
    assert len(maximum.instructions) == (10 + 64 * 7) * 8
    assert evaluate(maximum, 2, 1, 63, 2) == 1
    assert evaluate(maximum, 2, 1, 64, 2) == 0


def test_native_UAPI_constants_and_layout_match_C_headers(tmp_path):
    import subprocess

    source = """#include <linux/bpf.h>
#include <stddef.h>
#include <stdio.h>
int main(void) {
printf("%d %d %d %d %d %d %d %d %zu %zu %zu %zu %zu\\n",
 BPF_PROG_TYPE_CGROUP_DEVICE, BPF_CGROUP_DEVICE, BPF_F_ALLOW_MULTI,
 BPF_PROG_LOAD, BPF_PROG_ATTACH, BPF_PROG_GET_FD_BY_ID, BPF_OBJ_GET_INFO_BY_FD, BPF_PROG_QUERY,
 offsetof(union bpf_attr, expected_attach_type), offsetof(union bpf_attr, query.prog_cnt),
 offsetof(struct bpf_prog_info, load_time), offsetof(struct bpf_prog_info, created_by_uid),
 offsetof(struct bpf_prog_info, name)); }
"""
    binary = tmp_path / "uapi"
    subprocess.run(
        ["cc", "-Wall", "-Werror", "-x", "c", "-", "-o", str(binary)],
        input=source.encode(),
        capture_output=True,
        check=True,
    )
    result = subprocess.run([str(binary)], capture_output=True, check=True)
    assert list(map(int, result.stdout.split())) == [15, 6, 2, 5, 8, 13, 15, 16, 68, 24, 40, 48, 64]


def fake_kernel(monkeypatch):
    kernel = devices.BpfDeviceKernel()
    events = []
    fd = os.open("/dev/null", os.O_RDONLY)
    pin = devices.ProgramPin(17, "a" * 16, 123, os.getuid(), 80)
    monkeypatch.setattr(kernel, "group", lambda _fd: (1, 2, os.getuid(), 0o40755))
    monkeypatch.setattr(kernel, "info", lambda _fd: pin)
    monkeypatch.setattr(kernel, "query", lambda _fd: (devices.ALLOW_MULTI, (17,)))

    def call(command, raw):
        events.append((command, raw))
        return fd if command in {5, 13} else 0, raw

    monkeypatch.setattr(kernel, "_call", call)
    return kernel, events, fd, pin


def test_load_closed_type_license_no_verifier_log_no_maps_and_FD_closed(monkeypatch):
    kernel, events, fd, pin = fake_kernel(monkeypatch)
    with kernel.loaded(devices.DevicePolicy((devices.CharacterRule(1, 3, "r"),))) as (
        value,
        original,
    ):
        assert value == fd and original == pin
        cmd, raw = events[0]
        assert cmd == 5 and len(raw) == 72
        assert struct.unpack_from("=II", raw) == (15, 17)
        assert struct.unpack_from("=IIQII", raw, 24) == (0, 0, 0, 0, 0)
        assert struct.unpack_from("=I", raw, 68)[0] == 6
    with pytest.raises(OSError):
        os.fstat(fd)


@pytest.mark.parametrize(
    "flags,ids", [(0, (3,)), (1, (3,)), (3, (3,)), (2, tuple(range(1, 65))), (2, (17,))]
)
def test_never_replace_override_duplicate_or_unbounded_attach(monkeypatch, flags, ids):
    kernel, events, fd, _ = fake_kernel(monkeypatch)
    monkeypatch.setattr(kernel, "query", lambda _fd: (flags, ids))
    try:
        with pytest.raises(devices.DevicePolicyError):
            kernel.attach(9, fd, before_effect=lambda: None)
        assert not events
    finally:
        os.close(fd)


def test_attach_checks_immediately_before_native_effect_and_preserves_policy_on_check_loss(
    monkeypatch,
):
    kernel, events, fd, pin = fake_kernel(monkeypatch)
    calls = []
    monkeypatch.setattr(kernel, "query", lambda _fd: (2, ()))
    monkeypatch.setattr(
        kernel, "current", lambda *_: (_ for _ in ()).throw(devices.DevicePolicyError())
    )
    try:
        with pytest.raises(devices.DevicePolicyError):
            kernel.attach(9, fd, before_effect=lambda: calls.append("current"))
        assert calls == ["current"] and [c[0] for c in events] == [8]
        assert struct.unpack("=IIII", events[0][1]) == (9, fd, 6, 2)
    finally:
        os.close(fd)


def test_revoked_before_effect_has_no_attach(monkeypatch):
    kernel, events, fd, _ = fake_kernel(monkeypatch)
    monkeypatch.setattr(kernel, "query", lambda _fd: (0, ()))
    try:
        with pytest.raises(PermissionError):
            kernel.attach(
                9, fd, before_effect=lambda: (_ for _ in ()).throw(PermissionError("private"))
            )
        assert not events
    finally:
        os.close(fd)


def test_query_bounds_native_ids_and_flags(monkeypatch):
    kernel = devices.BpfDeviceKernel()
    monkeypatch.setattr(kernel, "group", lambda _fd: None)

    def call(_command, raw):
        addr = struct.unpack_from("=Q", raw, 16)[0]
        ctypes.c_uint32.from_address(addr).value = 21
        output = bytearray(raw)
        struct.pack_into("=I", output, 12, 2)
        struct.pack_into("=I", output, 24, 1)
        return 0, bytes(output)

    monkeypatch.setattr(kernel, "_call", call)
    assert kernel.query(9) == (2, (21,))


def test_regular_directory_is_not_a_cgroup(tmp_path):
    kernel = devices.BpfDeviceKernel()
    fd = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        with pytest.raises(devices.DevicePolicyError):
            kernel.group(fd)
    finally:
        os.close(fd)


@pytest.mark.parametrize(
    "field,value",
    [
        ("program_id", 0),
        ("tag", "f" * 17),
        ("load_time_ns", True),
        ("owner", -1),
        ("translated_bytes", 65537),
    ],
)
def test_original_pin_is_closed(field, value):
    pin = devices.ProgramPin(1, "f" * 16, 1, 0, 8)
    with pytest.raises(devices.DevicePolicyError):
        replace(pin, **{field: value})
