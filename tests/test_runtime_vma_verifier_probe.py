"""LOCAL fake syscall/loader tests, not actual kernel verifier acceptance."""

import ctypes as c
import errno
import hashlib
import os
import struct
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_vma_custody_capture as capture

from scripts import runtime_vma_verifier_probe as m

BOOT = "740756ad-e5bb-4547-8f43-85c3dba85604"


def test_plan_uses_exact_production_capture_builders_and_actual_map_shapes():
    value = m.plan()
    assert value == m.plan() and len(value["maps"]) == 14
    assert m.MAP_SHAPES[:7] == (
        (2, 4, 328, 1, 0),
        (2, 4, 128, 1024, 0),
        (1, 8, 128, 1024, 0),
        (1, 8, 16, 128, 0),
        (2, 4, 32, 1, 0),
        (2, 4, 16, 64, 0),
        (2, 4, 4, 1024, 0),
    )
    assert m.MAP_SHAPES[7] == (1, 8, 48, 64, 0)
    assert m.MAP_SHAPES[8:] == capture.EXTRA_SHAPES
    native = SimpleNamespace(
        scope=windows.Scope(
            *(f"00000000-0000-0000-0000-{i:012d}" for i in range(1, 7)), 1, 1, 1, 1
        ),
        map_fd=100,
        records_fd=101,
        active_fd=102,
        file_maps=(103, 104, 105),
        task_binding=(998, 999, 106),
    )
    owner = object.__new__(capture._VMATrace)
    owner.event, owner.native, owner.threads_fd, owner.extra = (
        "mmap",
        native,
        107,
        tuple(range(108, 114)),
    )
    owner.capture = SimpleNamespace(joint=False, mapping_context=False)
    for p in value["programs"]:
        event, kind = p["name"].split(":")
        trace = owner if event == "mmap" else object.__new__(capture._VMATrace)
        if event != "mmap":
            trace.event, trace.native, trace.shared = event, native, owner
            trace.capture = owner.capture
        assert bytes.fromhex(p["instructions"]) == trace.instructions(kind)
        assert hashlib.sha256(bytes.fromhex(p["instructions"])).hexdigest() == p["sha256"]


def test_relocation_changes_only_map_immediates_not_scope_constants():
    owned = {fd: fd + 900 for fd in range(100, 114)}
    for p in m.plan()["programs"]:
        raw = bytes.fromhex(p["instructions"])
        relocated = m.relocate(raw, owned)
        assert m.relocate(relocated, {v: k for k, v in owned.items()}) == raw
        changed = [i for i in range(len(raw)) if raw[i] != relocated[i]]
        assert changed and all(i % 8 in {4, 5, 6, 7} for i in changed)
    # A 64-bit constant with the same low word as a symbolic FD is NOT a map.
    constant = struct.pack("=BBhiBBhi", 0x18, 1, 0, 100, 0, 0, 0, 77)
    assert m.relocate(constant, owned) == constant


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"x",
        bytes(8),
        struct.pack("=BBhi", 0x18, 0x11, 0, 100),
        struct.pack("=BBhiBBhi", 0x18, 0x11, 0, 100, 0, 0, 0, 1),
        struct.pack("=BBhiBBhi", 0x18, 0x21, 0, 100, 0, 0, 0, 0),
        struct.pack("=BBhiBBhi", 0x18, 0x11, 1, 100, 0, 0, 0, 0),
        struct.pack("=BBhiBBhi", 0x18, 0x11, 0, 999, 0, 0, 0, 0),
    ],
)
def test_bad_relocation_rejected(raw):
    with pytest.raises(ValueError):
        m.relocate(raw, {100: 30})


def fake_backend(monkeypatch, *, map_fail=None, load_fail=None, current=None):
    events = []

    class Backend:
        def __init__(self, callback):
            self.current, self.close_ok = callback, None

        def map(self, shape):
            count = sum(e[0] == "map" for e in events)
            events.append(("map", tuple(shape)))
            self.current()
            if count == map_fail:
                raise OSError(errno.EPERM, "TEST map denied")
            return count + 30

        def load(self, raw):
            count = sum(e[0] == "load" for e in events)
            events.append(("load", raw))
            self.current()
            if count == load_fail:
                raise OSError(errno.EACCES, "TEST verifier rejected")

        def close(self):
            events.append(("close",))
            self.close_ok = True

    monkeypatch.setattr(m, "_Verifier", Backend)
    return events


def test_local_qualified_report_is_not_hook_sample_or_authority(monkeypatch):
    events = fake_backend(monkeypatch)
    value = m.plan()
    result = m.qualify(value, lambda: None)
    assert result["verifier_accepted"] and result["owned_FDs_closed"]
    assert result["maps_qualified"] == 14 and result["failure"] is None
    assert result["plan_sha256"] == hashlib.sha256(m.canonical(value)).hexdigest()
    assert len(result["programs"]) == 6
    assert (
        result["synthetic_scope"]
        and result["attached_hooks"] == result["VMA_samples"] == result["GPU_calls"] == 0
    )
    assert result["physical_or_accounting_authority"] is False
    assert [e[0] for e in events] == ["map"] * 14 + ["load"] * 6 + ["close"]


@pytest.mark.parametrize("index", [0, 5, 13])
def test_map_denial_no_load_retry_and_cleanup(monkeypatch, index):
    events = fake_backend(monkeypatch, map_fail=index)
    result = m.qualify(m.plan(), lambda: None)
    assert result["maps_qualified"] == index and result["programs"] == []
    assert result["failure"] == dict(stage="map-create-or-info", errno=errno.EPERM)
    assert not result["verifier_accepted"] and result["owned_FDs_closed"]
    assert [e[0] for e in events] == ["map"] * (index + 1) + ["close"]


@pytest.mark.parametrize("index", range(6))
def test_load_denial_stops_at_original_program_without_retry(monkeypatch, index):
    events = fake_backend(monkeypatch, load_fail=index)
    result = m.qualify(m.plan(), lambda: None)
    assert result["programs"][-1] == dict(
        name=m.plan()["programs"][index]["name"], accepted=False, errno=errno.EACCES
    )
    assert len(result["programs"]) == index + 1
    assert not result["verifier_accepted"] and result["owned_FDs_closed"]
    assert [e[0] for e in events][-2:] == ["load", "close"]


@pytest.mark.parametrize("where", [0, 13, 14, 19, 20])
def test_current_loss_always_cleans_no_acceptance(monkeypatch, where):
    events = fake_backend(monkeypatch)
    calls = 0

    def current():
        nonlocal calls
        calls += 1
        if calls > where:
            raise ValueError("TEST current lost")

    with pytest.raises(ValueError, match="current lost"):
        m.qualify(m.plan(), current)
    assert events[-1] == ("close",)


@pytest.mark.parametrize("change", ["profile", "scope", "maps", "shape", "name", "hash", "symbol"])
def test_plan_rejected_before_creating_kernel_objects(monkeypatch, change):
    events = fake_backend(monkeypatch)
    value = m.plan()
    if change == "profile":
        value["profile"] = "actual-authority"
    if change == "scope":
        value["synthetic_scope"] = False
    if change == "maps":
        value["maps"].pop()
    if change == "shape":
        value["maps"][0]["shape"][2] -= 1
    if change == "name":
        value["programs"][0]["name"] = "other"
    if change == "hash":
        value["programs"][-1]["sha256"] = "0" * 64
    if change == "symbol":
        value["maps"][0]["symbol"] = 999
    with pytest.raises(ValueError):
        m.qualify(value, lambda: None)
    assert not events


def low_level(monkeypatch, *, deny=None):
    events = []
    next_fd = 30
    shapes = {}

    def syscall(number, command, data, size):
        nonlocal next_fd
        assert number.value == 280
        kind = command.value
        events.append(("syscall", kind))
        if kind == deny:
            c.set_errno(errno.EACCES)
            return -1
        if kind == 15:
            fd, length, address = struct.unpack("=IIQ", c.string_at(data, size.value))
            assert length == 88
            shape = shapes[fd]
            c.memmove(address, struct.pack("=6I", shape[0], fd + 1000, *shape[1:]), 24)
            return 0
        if kind == 0:
            shapes[next_fd] = struct.unpack("=5I", c.string_at(data, size.value))
        elif kind == 5:
            values = struct.unpack("=IIQQIIQII16s", c.string_at(data, size.value))
            assert values[0] == 2 and values[4:9] == (0, 0, 0, 0, 0)
        else:
            pytest.fail("unexpected kernel operation")
        fd = next_fd
        next_fd += 1
        return fd

    class Syscall:
        def __call__(self, *args):
            return syscall(*args)

    monkeypatch.setattr(m.platform, "system", lambda: "Linux")
    monkeypatch.setattr(m.platform, "machine", lambda: "aarch64")
    monkeypatch.setattr(m.c, "CDLL", lambda *args, **kwargs: SimpleNamespace(syscall=Syscall()))
    monkeypatch.setattr(m.os, "close", lambda fd: events.append(("close", fd)))
    return events


def test_syscall_surface_only_create_info_load_reverse_cleanup(monkeypatch):
    events = low_level(monkeypatch)
    result = m.qualify(m.plan(), lambda: None)
    assert result["verifier_accepted"]
    assert [e[1] for e in events if e[0] == "syscall"] == [0, 15] * 14 + [5] * 6
    assert [e[1] for e in events if e[0] == "close"] == list(range(49, 29, -1))


@pytest.mark.parametrize("command", [0, 15, 5])
def test_syscall_failure_preserves_owned_fd_before_cleanup(monkeypatch, command):
    events = low_level(monkeypatch, deny=command)
    result = m.qualify(m.plan(), lambda: None)
    assert not result["verifier_accepted"] and result["owned_FDs_closed"]
    closed = [e[1] for e in events if e[0] == "close"]
    assert closed == ([] if command == 0 else [30] if command == 15 else list(range(43, 29, -1)))


def test_post_create_current_loss_cannot_leak_new_fd(monkeypatch):
    events = low_level(monkeypatch)
    calls = 0

    def current():
        nonlocal calls
        calls += 1
        if calls == 2:
            raise ValueError("TEST after create")

    with pytest.raises(ValueError, match="after create"):
        m.qualify(m.plan(), current)
    assert events == [("syscall", 0), ("close", 30)]


def test_close_failure_attempts_remaining_fds_and_never_retries(monkeypatch):
    events = low_level(monkeypatch)
    backend = m._Verifier(lambda: None)
    backend.fds = [30, 31, 32]

    def close(fd):
        events.append(("close", fd))
        if fd == 31:
            raise OSError(errno.EIO, "TEST uncertain close")

    monkeypatch.setattr(m.os, "close", close)
    with pytest.raises(ValueError):
        backend.close()
    with pytest.raises(ValueError):
        backend.close()
    assert events == [("close", 32), ("close", 31), ("close", 30)]
    assert backend.closed and backend.close_ok is False


@pytest.mark.parametrize("command", [1, 2, 3, 6, 28, True])
def test_map_read_update_attach_pin_commands_rejected_before_syscall(monkeypatch, command):
    events = low_level(monkeypatch)
    backend = m._Verifier(lambda: None)
    with pytest.raises(ValueError):
        backend.syscall(command, b"x")
    backend.close()
    assert not events


def test_foreign_thread_owner_cannot_load_or_close(monkeypatch):
    events = low_level(monkeypatch)
    backend = m._Verifier(lambda: None)
    backend.owner = (os.getpid(), -1)
    with pytest.raises(ValueError):
        backend.syscall(0, bytes(20))
    with pytest.raises(ValueError):
        backend.close()
    assert not events


def test_frozen_packet_is_self_contained_no_import_time_kernel_io(monkeypatch):
    def reject(*args, **kwargs):
        pytest.fail("packet executed kernel IO")

    monkeypatch.setattr(m.c, "CDLL", reject)
    first, second = m.packet(BOOT), m.packet(BOOT)
    assert first == second
    assert first["bytes"] == len(first["code"].encode()) < 128 * 1024
    assert first["sha256"] == hashlib.sha256(first["code"].encode()).hexdigest()
    namespace = {"__name__": "TEST_unattached_probe"}
    exec(compile(first["code"], "<TEST fixed packet>", "exec"), namespace)
    assert namespace["PLAN"] == m.plan() and namespace["BOOT"] == BOOT
    assert namespace["qualify"] is not m.qualify
    assert "perf_event_open" not in first["code"] and "source365" not in first["code"]


@pytest.mark.parametrize("boot", ["", "unknown", 1])
def test_bad_boot_cannot_create_packet(boot):
    with pytest.raises(ValueError):
        m.packet(boot)
