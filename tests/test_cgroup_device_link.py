"""Emulated UAPI only; no real root/BPF/GPU/return authority."""

import ctypes
import os
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import cgroup_device_link as link
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, DevicePolicyError, ProgramPin


def emulated(kernel, monkeypatch, programs, *, group_fd=9):
    port = link.BpfCgroupDeviceLink(kernel)
    group = (17, 1, os.getuid(), 0o40755)
    state = dict(links={}, calls=[], flags=None, foreign=[], slow=None, loss=None, short=False)
    monkeypatch.setattr(kernel, "group", lambda fd: group)
    monkeypatch.setattr(kernel, "info", lambda fd: programs[fd])

    def query(fd):
        ids = [v[1] for v in state["links"].values() if v[2] == 1] + state["foreign"]
        flags = state["flags"] if state["flags"] is not None else (2 if ids else 0)
        return flags, tuple(ids)

    def current(fd, pin):
        flags, ids = query(fd)
        assert flags == 2 and pin.program_id in ids and programs[pin.program_id] == pin
        return pin

    def call(command, raw):
        state["calls"].append(command)
        if command == link.LINK_CREATE:
            program_fd, supplied_fd, attach_type, flags = struct.unpack("=IIII", raw)
            assert supplied_fd == group_fd and attach_type == 6 and flags == 0
            fd = os.open("/dev/null", os.O_RDONLY)
            state["links"][fd] = (120, program_fd, 1, 6)
            return fd, raw
        if command == 15:
            fd, length, address = struct.unpack("=IIQ", raw)
            assert length == 32
            values = state["links"][fd]
            ctypes.memmove(address, struct.pack("=III4xQI4x", 3, *values), 32)
            if state["short"]:
                raw = struct.pack("=IIQ", fd, 8, address)
            return 0, raw
        assert command == link.LINK_DETACH
        fd = struct.unpack("=I", raw)[0]
        if state["slow"] is not None:
            state["slow"]()
        value = state["links"][fd]
        state["links"][fd] = value[:2] + (0, 6)
        if state["loss"]:
            raise OSError("TEST original syscall outcome lost")
        return 0, raw

    monkeypatch.setattr(kernel, "query", query)
    monkeypatch.setattr(kernel, "current", current)
    monkeypatch.setattr(port, "_call", call)
    return SimpleNamespace(port=port, state=state, kernel=kernel, programs=programs)


@pytest.fixture
def native(monkeypatch):
    pin = ProgramPin(101, "a" * 16, 222, os.getuid(), 128)
    return emulated(BpfDeviceKernel(), monkeypatch, {101: pin})


def create(s):
    return s.port.create(9, 101, before_effect=lambda: None)


def test_exact_original_create_detach_and_competitors_no_legacy_syscall(native):
    s = native
    held = create(s)
    try:
        assert held.current() == link.LinkPin(120, 101, 1)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: held.detach(before_effect=lambda: None), range(16)))
        assert sum(r["native_invoked"] for r in results) == 1
        assert all(
            not r["physical_release_verified"] and not r["settlement_authorized"] for r in results
        )
        assert s.state["calls"].count(28) == 1 and s.state["calls"].count(34) == 1
        assert 8 not in s.state["calls"] and 9 not in s.state["calls"]
        with pytest.raises(DevicePolicyError):
            held.current()
    finally:
        held.close()


def test_mode_changed_after_last_read_never_detaches_foreign_exclusive_program(native):
    s = native
    held = create(s)
    try:

        def foreign_change():
            s.state["links"][held.fd] = (120, 101, 0, 6)
            s.state["flags"], s.state["foreign"] = 0, [999]

        s.state["slow"] = foreign_change
        result = held.detach(before_effect=lambda: None)
        assert result["original_link_detach_syscall_observed"]
        assert s.kernel.query(9) == (0, (999,))  # Foreign exclusive object is untouched.
        assert s.state["foreign"] == [999]
    finally:
        held.close()


def test_syscall_response_loss_not_resolved_from_detached_readback_or_retried(native):
    held = create(native)
    try:
        native.state["loss"] = True
        with pytest.raises(OSError):
            held.detach(before_effect=lambda: None)
        native.state["loss"] = False
        with pytest.raises(DevicePolicyError):
            held.detach(before_effect=lambda: None)
        assert native.state["links"][held.fd][2] == 0
        assert native.state["calls"].count(34) == 1
    finally:
        held.close()


def test_post_effect_readback_loss_stays_unknown_no_second_syscall(native):
    held = create(native)
    try:
        native.state["slow"] = lambda: native.state.update(short=True)
        with pytest.raises(DevicePolicyError):
            held.detach(before_effect=lambda: None)
        native.state["short"] = False
        with pytest.raises(DevicePolicyError):
            held.detach(before_effect=lambda: None)
        assert native.state["calls"].count(34) == 1 and held.result is None
    finally:
        held.close()


@pytest.mark.parametrize("change", ["program", "link", "group", "attach_type", "closed", "pid"])
def test_original_identity_change_denied_before_effect(native, change):
    held = create(native)
    try:
        if change in {"program", "link", "group", "attach_type"}:
            index = dict(program=1, link=0, group=2, attach_type=3)[change]
            values = list(native.state["links"][held.fd])
            values[index] += 1
            native.state["links"][held.fd] = tuple(values)
        elif change == "closed":
            held.close()
        else:
            monkey_pid = held.pid
            held.pid += 1
        with pytest.raises(DevicePolicyError):
            held.detach(before_effect=lambda: None)
        assert 34 not in native.state["calls"]
        if change == "pid":
            held.pid = monkey_pid
    finally:
        held.close()


def test_slow_permission_revocation_before_create_or_detach(native):
    def revoked():
        raise PermissionError("TEST revoked")

    with pytest.raises(PermissionError):
        native.port.create(9, 101, before_effect=revoked)
    assert 28 not in native.state["calls"]
    held = create(native)
    try:
        with pytest.raises(PermissionError):
            held.detach(before_effect=revoked)
        assert not held.attempted and 34 not in native.state["calls"]
    finally:
        held.close()


@pytest.mark.parametrize("flags,ids", [(0, [101]), (1, [998]), (0, [998]), (2, [101])])
def test_never_convert_existing_program_or_replace_exclusive_slot(native, flags, ids, monkeypatch):
    monkeypatch.setattr(native.kernel, "query", lambda fd: (flags, tuple(ids)))
    with pytest.raises(DevicePolicyError):
        create(native)
    assert 28 not in native.state["calls"]


def test_short_info_rejected(native):
    held = create(native)
    try:
        native.state["short"] = True
        with pytest.raises(DevicePolicyError):
            held.current()
    finally:
        held.close()


def test_UAPI_constants_offsets_match_native_headers(tmp_path):
    source = """#include <linux/bpf.h>
#include <stddef.h>
#include <stdio.h>
int main(void) {
printf("%d %d %d %zu %zu %zu %zu %zu\\n", BPF_LINK_CREATE, BPF_LINK_DETACH,
BPF_LINK_TYPE_CGROUP, offsetof(union bpf_attr, link_create.prog_fd),
offsetof(union bpf_attr, link_create.target_fd), offsetof(union bpf_attr, link_create.attach_type),
offsetof(struct bpf_link_info, cgroup.cgroup_id), offsetof(struct bpf_link_info, cgroup.attach_type));
}
"""
    binary = tmp_path / "link-uapi"
    subprocess.run(
        ["cc", "-Wall", "-Werror", "-x", "c", "-", "-o", str(binary)],
        input=source.encode(),
        capture_output=True,
        check=True,
    )
    assert subprocess.check_output([binary]).decode().strip() == "28 34 3 0 4 8 16 24"


def test_closed_UAPI_port_denies_legacy_detach_replace_lookup_commands():
    port = link.BpfCgroupDeviceLink(BpfDeviceKernel())
    for command in (5, 8, 9, 29, 30, 31, True):
        with pytest.raises(DevicePolicyError):
            port._call(command, b"\0" * 16)


def test_native_syscall_wrapper_and_sanitized_failure(monkeypatch):
    kernel = BpfDeviceKernel()
    port = link.BpfCgroupDeviceLink(kernel)
    calls = []

    def syscall(number, command, buffer, size):
        calls.append(
            (number.value, command.value, size.value, ctypes.string_at(buffer, size.value))
        )
        return -1

    monkeypatch.setattr(kernel.libc, "syscall", syscall)
    with pytest.raises(DevicePolicyError, match="^CgroupDevicePolicyRejected$"):
        port._call(34, struct.pack("=I", 12))
    assert calls == [(kernel.number, 34, 4, struct.pack("=I", 12))]


@pytest.mark.parametrize(
    "field,value", [("link_id", True), ("program_id", 0), ("cgroup_id", 0), ("attach_type", 7)]
)
def test_link_pin_closed_types(field, value):
    with pytest.raises(DevicePolicyError):
        replace(link.LinkPin(1, 2, 3), **{field: value})
