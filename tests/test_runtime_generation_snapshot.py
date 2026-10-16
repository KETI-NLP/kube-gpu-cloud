"""Pointer-free contract and readonly UAPI, explicitly synthetic kernel bytes."""

import ctypes as c
import os
import struct
from copy import deepcopy
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_target_trace_pins as m
from gpu_platform_agent.cgroup_device_link import BpfCgroupDeviceLink
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import runtime_rm_generation as g


def row():
    return dict(
        profile=g.PROFILE,
        OS=dict(
            created_entries=2, created_returns=2, destroy_entries=2, destroy_returns=2, errors=0
        ),
        RW=dict(
            created_entries=1, created_returns=1, destroy_entries=1, destroy_returns=1, errors=0
        ),
        generations=2,
        retained_address_rows=1,
        retained_prior_generations=1,
        positive_ordinary_free_returns=1,
        positive_RW_free_returns=1,
        pending_generations=0,
        metadata_history_verified=True,
        **{g.FALSE: False},
    )


@pytest.mark.parametrize("field", g.NUMBERS.split())
def test_each_immutable_total_cannot_move_backwards(field):
    old = row()
    g.validate(old)
    if field == "pending_generations":
        new = deepcopy(old)
        new["OS"]["destroy_returns"] -= 1
        new["positive_ordinary_free_returns"] -= 1
        new[field] = 1
        g.advances(new, old)  # completion may reduce pending, never change old bytes
    else:
        new = deepcopy(old)
        new[field] -= 1
        with pytest.raises(ValueError):
            g.advances(old, new)


@pytest.mark.parametrize(
    "fault",
    ["RW-entry", "ordinary", "OS-bool", "RW-error", "meta", "authority", "extra", "profile"],
)
def test_snapshot_cannot_launder_typed_or_unverified_history(fault):
    value = row()
    if fault == "RW-entry":
        value["OS"].update(destroy_entries=0, destroy_returns=0)
        value.update(
            positive_ordinary_free_returns=0, positive_RW_free_returns=0, pending_generations=2
        )
        value["RW"]["destroy_returns"] = 0
    elif fault == "ordinary":
        value["RW"].update(destroy_entries=0, destroy_returns=0)
        value.update(positive_RW_free_returns=0, positive_ordinary_free_returns=2)
    elif fault == "OS-bool":
        value["OS"]["errors"] = False
    elif fault == "RW-error":
        value["RW"]["errors"] = 1
    elif fault == "meta":
        value["metadata_history_verified"] = False
    elif fault == "authority":
        value[g.FALSE] = True
    elif fault == "extra":
        value["pointer"] = 123
    else:
        value["profile"] = "historical/v0"
    with pytest.raises(ValueError):
        g.validate(value)


@pytest.fixture
def port(tmp_path):
    directory = tmp_path / "TEST-bpffs"
    directory.mkdir(mode=0o700)
    kernel = BpfCgroupDeviceLink(BpfDeviceKernel())
    return m.OriginalTargetTracePins(
        kernel,
        str(directory),
        DirectoryPin.capture(str(directory)),
        "a" * 64,
        Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )


@pytest.mark.parametrize("count", [0, 1, 7, 8])
def test_program_info_explicit_capacity_seven_rejects_truncated_or_empty_map_list(
    port, monkeypatch, count
):
    def syscall(number, command, ptr, length):
        assert command.value == 15 and length.value == 16
        fd, size, address = struct.unpack("=IIQ", c.string_at(ptr, 16))
        assert fd == 123 and size == 216
        raw = bytearray(c.string_at(address, size))
        maximum, ids = struct.unpack_from("=IQ", raw, 52)
        assert maximum == 7
        c.memmove(ids, struct.pack("=7I", *range(1, 8)), 28)
        struct.pack_into("=II8s", raw, 0, 2, 456, b"12345678")
        struct.pack_into("=I", raw, 48, os.getuid())
        struct.pack_into("=I", raw, 52, count)
        c.memmove(address, bytes(raw), size)
        return 0

    monkeypatch.setattr(port.link_port.kernel.libc, "syscall", syscall)
    if count in {0, 8}:
        with pytest.raises(ValueError):
            port._info(123, "program", max_maps=7)
    else:
        assert port._info(123, "program", max_maps=7)["map_ids"] == list(range(1, count + 1))


@pytest.mark.parametrize("size", [8, 24])
def test_private_history_lookup_uses_readonly_command_and_exact_layout(port, monkeypatch, size):
    def syscall(number, command, ptr, length):
        assert command.value == 1 and length.value == 32
        fd, padding, key, value, flags = struct.unpack("=IIQQQ", c.string_at(ptr, 32))
        assert fd == 123 and padding == flags == 0 and c.c_uint32.from_address(key).value == 2
        c.memmove(value, struct.pack("=" + "Q" * (size // 8), *range(1, size // 8 + 1)), size)
        return 0

    monkeypatch.setattr(port.link_port.kernel.libc, "syscall", syscall)
    assert port._read_element(123, c.c_uint32(2), size) == tuple(range(1, size // 8 + 1))
