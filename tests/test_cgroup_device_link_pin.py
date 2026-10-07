"""Real nofollow inode walks + explicitly emulated bpffs/BPF, not authority."""

import ctypes
import json
import os
import struct
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

import pytest
from gpu_platform_agent import cgroup_device_link as linkmod
from gpu_platform_agent import cgroup_device_link_pin as pinmod
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, DevicePolicyError, ProgramPin
from gpu_platform_agent.scoped_runc import DirectoryPin
from test_cgroup_device_link import emulated


def pin_emulation(monkeypatch, tmp_path, native, *, token="b" * 64, root_owner=False):
    directory = tmp_path / "pins"
    directory.mkdir(mode=0o700)
    # TEST ONLY: ordinary /tmp is never bpffs in product admission.
    monkeypatch.setattr(pinmod.OriginalLinkPinPort, "_filesystem", lambda self, fd: None)
    directory_pin = DirectoryPin.capture(str(directory))
    if root_owner:
        # Explicit TEST root stat emulation for signed contract integration;
        # never change global os UID or the product's actual host checks.
        original_matches = DirectoryPin.matches
        original_capture = pinmod.LinkFilePin.capture
        actual_pin = directory_pin
        root_pin = replace(directory_pin, owner=0)

        def matches(self, fd):
            return original_matches(actual_pin if self == root_pin else self, fd)

        monkeypatch.setattr(DirectoryPin, "matches", matches)
        monkeypatch.setattr(
            pinmod.LinkFilePin,
            "capture",
            classmethod(lambda cls, fd: replace(original_capture(fd), owner=0)),
        )
        directory_pin = root_pin
    port = pinmod.OriginalLinkPinPort(native.port, str(directory), directory_pin, token)
    state = dict(calls=[], objects={}, fault=None, race=None, obtained=[])

    def object_call(command, path, *, fd=0):
        state["calls"].append(command)
        if command == 6:
            candidate = Path(path)
            made = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            os.close(made)
            value = os.stat(candidate)
            state["objects"][(value.st_dev, value.st_ino)] = native.state["links"][fd]
            if state["fault"] == "pin-result":
                raise OSError("TEST response lost after pin effect")
            return 0
        assert command == 7 and fd == 0
        if state["race"]:
            state["race"]()
        value = os.stat(path)  # /proc/self/fd resolves the opened original inode.
        result = os.open("/dev/null", os.O_RDONLY)
        native.state["links"][result] = state["objects"][(value.st_dev, value.st_ino)]
        state["obtained"].append(result)
        return result

    monkeypatch.setattr(port, "_object", object_call)
    return port, state, directory


@pytest.fixture
def original(monkeypatch, tmp_path):
    program = ProgramPin(101, "a" * 16, 222, os.getuid(), 128)
    native = emulated(BpfDeviceKernel(), monkeypatch, {101: program})
    held = native.port.create(9, 101, before_effect=lambda: None)
    port, state, directory = pin_emulation(monkeypatch, tmp_path, native)
    try:
        yield port, state, directory, native, held
    finally:
        held.close()


def test_pin_survives_original_fd_close_and_reopens_exact_object(original):
    port, state, _, native, held = original
    receipt = port.pin(held, before_effect=lambda: None)
    assert receipt == port.current(receipt)
    program, link = held.program, held.link
    held.close()
    reopened = port.restore(receipt, program, link, 9, before_read=lambda: None)
    try:
        assert reopened.current() == link
        assert state["calls"] == [6, 7, 7]
        assert native.state["calls"].count(28) == 1
        assert 34 not in native.state["calls"]
    finally:
        reopened.close()


def test_competitors_pin_once_no_overwrite(original):
    port, state, _, _, held = original

    def run(_):
        try:
            return port.pin(held, before_effect=lambda: None)
        except DevicePolicyError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, range(16)))
    assert sum(v is not None for v in results) == 1
    assert state["calls"].count(6) == 1


def test_pin_lock_order_matches_detach_callback_original_then_pin(monkeypatch, tmp_path):
    order = []

    class TracedLock:
        def __init__(self, name):
            self.name, self.lock = name, threading.RLock()

        def __enter__(self):
            self.lock.acquire()
            order.append(self.name)
            return self

        def __exit__(self, *exc):
            self.lock.release()

    monkeypatch.setattr(linkmod, "RLock", lambda: TracedLock("original"))
    monkeypatch.setattr(pinmod, "RLock", lambda: TracedLock("pin"))
    program = ProgramPin(101, "a" * 16, 222, os.getuid(), 128)
    native = emulated(BpfDeviceKernel(), monkeypatch, {101: program})
    held = native.port.create(9, 101, before_effect=lambda: None)
    port, _, _ = pin_emulation(monkeypatch, tmp_path, native)
    order.clear()
    try:
        port.pin(held, before_effect=lambda: None)
        assert order[:2] == ["original", "pin"]
    finally:
        held.close()


@pytest.mark.parametrize("collision", ["regular", "symlink"])
def test_existing_pin_never_adopted(original, collision):
    port, state, directory, _, held = original
    path = directory / port.leaf
    if collision == "regular":
        path.touch(mode=0o600)
    else:
        path.symlink_to("/dev/null")
    with pytest.raises(DevicePolicyError):
        port.pin(held, before_effect=lambda: None)
    assert state["calls"] == []


def test_pin_response_loss_never_retried_or_discovered(original):
    port, state, directory, _, held = original
    state["fault"] = "pin-result"
    with pytest.raises(OSError):
        port.pin(held, before_effect=lambda: None)
    assert (directory / port.leaf).exists()  # Still Unknown, not a Known receipt.
    with pytest.raises(DevicePolicyError):
        port.pin(held, before_effect=lambda: None)
    assert state["calls"] == [6]


def test_permission_revocation_before_pin_has_no_native_effect(original):
    port, state, _, _, held = original

    def denied():
        raise PermissionError("TEST revoked")

    with pytest.raises(PermissionError):
        port.pin(held, before_effect=denied)
    assert state["calls"] == [] and port.attempted


@pytest.mark.parametrize("field", list(pinmod.LinkFilePin.__dataclass_fields__))
def test_changed_original_file_pin_rejected_before_get(original, field):
    port, state, _, _, held = original
    receipt = port.pin(held, before_effect=lambda: None)
    data = asdict(receipt)
    data[field] += 1
    state["calls"].clear()
    with pytest.raises(DevicePolicyError):
        port.restore(
            pinmod.LinkFilePin(**data), held.program, held.link, 9, before_read=lambda: None
        )
    assert state["calls"] == []


@pytest.mark.parametrize("change", ["replace", "symlink", "chmod", "hardlink", "directory"])
def test_missing_or_replaced_path_rejected(original, change):
    port, state, directory, _, held = original
    receipt = port.pin(held, before_effect=lambda: None)
    path = directory / port.leaf
    if change in {"replace", "symlink"}:
        path.rename(directory / "saved_original")
        if change == "replace":
            path.touch(mode=0o600)
        else:
            path.symlink_to(directory / "saved_original")
    elif change == "chmod":
        path.chmod(0o644)
    elif change == "hardlink":
        os.link(path, directory / "extra")
    else:
        directory.rename(directory.parent / "saved_directory")
        directory.mkdir(mode=0o700)
    state["calls"].clear()
    with pytest.raises((DevicePolicyError, ValueError, FileNotFoundError)):
        port.restore(receipt, held.program, held.link, 9, before_read=lambda: None)
    assert state["calls"] == []


def test_swap_after_final_path_read_never_gets_foreign_object_and_closes_candidate(original):
    port, state, directory, native, held = original
    receipt = port.pin(held, before_effect=lambda: None)
    expected = native.state["links"][held.fd]
    path = directory / port.leaf

    def swap():
        path.rename(directory / "old")
        path.touch(mode=0o600)
        value = path.stat()
        state["objects"][(value.st_dev, value.st_ino)] = (999, 999, 1, 6)

    state["race"] = swap
    with pytest.raises(DevicePolicyError):
        port.restore(receipt, held.program, held.link, 9, before_read=lambda: None)
    fd = state["obtained"][-1]
    assert native.state["links"][fd] == expected
    with pytest.raises(OSError):
        os.fstat(fd)


def test_wrong_link_identity_closes_only_candidate_and_keeps_pin(original):
    port, state, directory, _, held = original
    receipt = port.pin(held, before_effect=lambda: None)
    with pytest.raises(DevicePolicyError):
        port.restore(
            receipt, held.program, replace(held.link, link_id=999), 9, before_read=lambda: None
        )
    assert (directory / port.leaf).exists()
    with pytest.raises(OSError):
        os.fstat(state["obtained"][-1])
    held.current()


def test_new_port_known_receipt_recovery_without_pin_retry(original):
    port, state, _, _, held = original
    receipt = port.pin(held, before_effect=lambda: None)
    # New owner gets only the explicit original signed receipt in real caller.
    restored = pinmod.OriginalLinkPinPort(
        port.link_port,
        port.directory,
        port.directory_pin,
        "b" * 64,
    )
    restored._object = port._object  # Explicit TEST syscall emulation.
    original_calls = state["calls"].count(6)
    recovered = restored.restore(receipt, held.program, held.link, 9, before_read=lambda: None)
    recovered.close()
    assert state["calls"].count(6) == original_calls
    with pytest.raises(DevicePolicyError):
        restored.pin(held, before_effect=lambda: None)


def test_closed_uapi_attrs_and_sanitized_kernel_failure(original, monkeypatch):
    port, _, _, _, _ = original
    call = pinmod.OriginalLinkPinPort._object
    seen = []

    def syscall(number, command, address, size):
        assert size.value == 16
        path, fd, flags = struct.unpack("=QII", ctypes.string_at(address, size.value))
        seen.append((command.value, ctypes.string_at(path).decode(), fd, flags))
        return -1

    monkeypatch.setattr(port.link_port.kernel.libc, "syscall", syscall)
    with pytest.raises(DevicePolicyError, match="^CgroupDevicePolicyRejected$"):
        call(port, 6, "/proc/self/fd/3/gpu_root_" + "b" * 64, fd=17)
    assert seen == [(6, "/proc/self/fd/3/gpu_root_" + "b" * 64, 17, 0)]
    for command in (5, 9, 28, 29, 30, 34, True):
        with pytest.raises(DevicePolicyError):
            call(port, command, "/proc/self/fd/3")


def test_actual_non_bpffs_fixture_is_rejected_before_any_effect(tmp_path, monkeypatch):
    kernel = BpfDeviceKernel()
    directory = tmp_path / "private"
    directory.mkdir(mode=0o700)
    with pytest.raises(DevicePolicyError):
        pinmod.OriginalLinkPinPort(
            pinmod.BpfCgroupDeviceLink(kernel),
            str(directory),
            DirectoryPin.capture(str(directory)),
            "b" * 64,
        )


def test_new_process_reopens_known_inode_but_cannot_reuse_old_owner_port(original):
    port, state, _, _, held = original
    receipt = port.pin(held, before_effect=lambda: None)
    program, link = held.program, held.link
    held.close()
    read_fd, write_fd = os.pipe()
    pid = os.fork()  # TEST BPF remains emulated; no kernel privilege is exercised.
    if pid == 0:
        os.close(read_fd)
        status = 1
        try:
            try:
                port.current(receipt)
            except DevicePolicyError:
                pass
            else:
                raise AssertionError("Old owner port accepted")
            fresh = pinmod.OriginalLinkPinPort(
                port.link_port,
                port.directory,
                port.directory_pin,
                "b" * 64,
            )
            fresh._object = port._object  # Inherited explicit TEST UAPI emulator.
            reopened = fresh.restore(receipt, program, link, 9, before_read=lambda: None)
            try:
                assert reopened.current() == link
            finally:
                reopened.close()
            os.write(
                write_fd, json.dumps(dict(current=True, pin_calls=state["calls"].count(6))).encode()
            )
            status = 0
        finally:
            os.close(write_fd)
            os._exit(status)
    os.close(write_fd)
    try:
        payload = os.read(read_fd, 4096)
    finally:
        os.close(read_fd)
    _, status = os.waitpid(pid, 0)
    assert os.waitstatus_to_exitcode(status) == 0
    assert json.loads(payload) == dict(current=True, pin_calls=1)


def test_actual_local_header_obj_attr_layout(tmp_path):
    code = """#include <linux/bpf.h>
#include <stddef.h>
_Static_assert(BPF_OBJ_PIN == 6 && BPF_OBJ_GET == 7, "command ABI");
_Static_assert(offsetof(union bpf_attr, pathname) == 0, "path offset");
_Static_assert(offsetof(union bpf_attr, bpf_fd) == 8, "fd offset");
_Static_assert(offsetof(union bpf_attr, file_flags) == 12, "flags offset");
int main(void) { return 0; }
"""
    output = tmp_path / "obj_attr_abi"
    result = subprocess.run(
        ["cc", "-x", "c", "-", "-o", str(output)],
        input=code.encode(),
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0, "Local UAPI ABI compile failed"
    assert subprocess.run([str(output)], capture_output=True, timeout=5).returncode == 0
