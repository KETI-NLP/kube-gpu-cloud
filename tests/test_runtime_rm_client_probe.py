"""TEST ioctl emulator on real local /dev/null FD, never physical GPU proof."""

import ctypes as c
import errno
import fcntl
import os
import stat
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_client_probe as module
from gpu_platform_evidence import runtime_gpu_driver as inventory_contract

BOOT = "740756ad-e5bb-4547-8f43-85c3dba85604"
GPU = "GPU-00000000-0000-0000-0000-000000000001"


@pytest.fixture
def backend(monkeypatch):
    state = dict(
        calls=[], opened=[], closed=[], frees=[], current=0, fault=None, lists=0, gpu_fds=[]
    )
    device = SimpleNamespace(st_mode=stat.S_IFCHR | 0o666, st_uid=0, st_rdev=os.makedev(195, 255))

    def opening(path, flags):
        assert path in ("/dev/nvidiactl", "/dev/nvidia0")
        assert flags == os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW
        if path == "/dev/nvidia0" and state["fault"] == "gpu_denied":
            raise PermissionError("TEST normal GPU file access denied")
        original = os.open("/dev/null", flags)
        try:
            # Counts do not bound actual FD numbers under process pressure.
            # Unique TEST session IDs retain strict unknown/duplicate-close checks.
            minimum = max(state["opened"], default=99) + 1
            fd = fcntl.fcntl(original, fcntl.F_DUPFD_CLOEXEC, minimum)
        finally:
            os.close(original)
        state["opened"].append(fd)
        if path == "/dev/nvidia0":
            state["gpu_fds"].append(fd)
        return fd

    def close(fd):
        assert fd in state["opened"] and fd not in state["closed"]
        state["closed"].append(fd)
        os.close(fd)

    def fake_stat(path):
        assert path in ("/proc/self/ns/pid", "/proc/1/ns/pid")
        inode = 42 if state["fault"] != "namespace" or path.endswith("/1/ns/pid") else 99
        return SimpleNamespace(st_ino=inode)

    fake_os = SimpleNamespace(
        **{
            k: getattr(os, k)
            for k in ("getpid", "major", "minor", "O_RDWR", "O_CLOEXEC", "O_NOFOLLOW")
        },
        getuid=lambda: 1000 if state["fault"] == "nonroot" else 0,
        geteuid=lambda: 0,
        getgid=lambda: 0,
        open=opening,
        close=close,
        fstat=lambda fd: (
            SimpleNamespace(
                st_mode=stat.S_IFCHR | 0o666,
                st_uid=0,
                st_rdev=os.makedev(195, 1 if state["fault"] == "gpu_wrong" else 0),
            )
            if fd in state["gpu_fds"]
            else device
        ),
        stat=fake_stat,
    )
    monkeypatch.setattr(module, "os", fake_os)

    class TestPath:
        def __init__(self, path):
            self.path = path

        def read_text(self):
            if self.path == "/proc/sys/kernel/random/boot_id":
                return "changed" if state["fault"] == "boot" else BOOT
            assert self.path == "/proc/driver/nvidia/version"
            return "NVRM version: 580.178.04" if state["fault"] != "driver" else "999.0"

    monkeypatch.setattr(module, "Path", TestPath)
    pids = sorted([os.getpid(), 2000000000])
    births = []

    def birth(pid):
        births.append(pid)
        return pid + 100 + (1 if state["fault"] == "birth" and len(births) > 2 else 0)

    monkeypatch.setattr(module, "_birth", birth)

    def ioctl(fd, request, value):
        assert fd in state["opened"] and fd not in state["closed"]
        number = request & 0xFF
        assert request == (3 << 30) | (c.sizeof(value) << 16) | (ord("F") << 8) | number
        state["calls"].append((number, getattr(value, "cmd", None)))
        value.status = 0
        if number == 0x2B:
            assert value.klass in (0x41, 0x80, 0x2080)
            if value.klass == 0x41:
                assert value.root == value.parent == value.new == 0
                value.new = 0xCAFE
            elif value.klass == 0x80:
                assert value.root == value.parent == 0xCAFE and value.new == 0x1001
                body = module.Device.from_address(value.params)
                assert body.id == 0 and body.flags == body.va_size == 0 and body.va_mode == 2
                if state["fault"] == "alloc":
                    value.status = 1
            else:
                assert value.root == 0xCAFE and value.parent == 0x1001 and value.new == 0x1002
        elif number == 0x29:
            assert value.root == value.object == 0xCAFE and value.parent == 0
            state["frees"].append(value.root)
            if state["fault"] == "free":
                value.status = 1
        else:
            assert number == 0x2A and value.flags == 0 and value.root == 0xCAFE
            types = {
                0x201: module.Attached,
                0x205: module.IdInfo,
                0x2080014A: module.Gid,
                0x20800102: module.Infos,
                0x2080018D: module.Pids,
                0x2080018E: module.PidInfos,
            }
            body = types[value.cmd].from_address(value.params)
            assert value.size == c.sizeof(body)
            assert value.object == (0xCAFE if value.cmd in (0x201, 0x205) else 0x1002)
            if value.cmd == 0x201:
                body.ids[0] = 1234
                if state["fault"] == "multi_gpu":
                    body.ids[1] = 5678
            elif value.cmd == 0x205:
                assert body.id == 1234
                body.device = body.subdevice = 0
            elif value.cmd == 0x2080014A:
                raw = (GPU if state["fault"] != "uuid" else "GPU-foreign").encode() + b"\0"
                body.data[: len(raw)] = raw
                body.length = len(raw)
            elif value.cmd == 0x20800102:
                assert body.count == 1 and body.rows[0].index == 0x2A
                body.rows[0].data = 1 if state["fault"] == "MIG" else 2
                if state["fault"] == "MIG_pending":
                    body.rows[0].data = 3
                if state["fault"] == "MIG_unknown":
                    body.rows[0].data = module.BAD
                if state["fault"] == "MIG_unsupported":
                    body.rows[0].data = 0
            elif value.cmd == 0x2080018D:
                assert body.id_type == 0 and body.id == 0x2080
                state["lists"] += 1
                values = pids[:]
                if state["fault"] == "changed_pids" and state["lists"] == 2:
                    values = [os.getpid()]
                if state["fault"] == "duplicate":
                    values = [os.getpid()] * 2
                if state["fault"] == "no_self":
                    values = [2000000000]
                if state["fault"] == "zero_pid":
                    values = [0, os.getpid()]
                body.count = len(values)
                body.pids[: len(values)] = values
                if state["fault"] == "saturated":
                    body.count = 950
            else:
                for row in body.rows[: body.count]:
                    assert row.index == 0 and row.result == module.BAD
                    row.result = 1 if state["fault"] == "per_pid_error" else 0
                    row.compute_instance = row.gpu_instance = module.BAD
                    if state["fault"] == "unknown_memory":
                        row.memory[0] = 2**64 - 1
                    if state["fault"] == "instance":
                        row.compute_instance = 0
                    if state["fault"] == "row_pid":
                        row.pid = 1
            if state["fault"] == "control":
                value.status = 1
            if state["fault"] == "lost_reply":
                raise OSError(errno.EIO, "TEST response lost")
        return 0

    monkeypatch.setattr(module.fcntl, "ioctl", ioctl)

    def current():
        state["current"] += 1
        if state["fault"] == "current_loss" and state["current"] >= 3:
            raise OSError("TEST current lost after own root allocated")

    return state, current, device


def run(current):
    return module.probe(
        boot_id=BOOT, driver_version=module.ABI_DRIVER, gpu_uuid=GPU, current=current
    )


def test_closed_rm_census_preserves_explicit_scope_and_never_authority(backend):
    state, current, _ = backend
    result = run(current)
    assert result["profile"] == module.PROFILE and result["gpu_uuid"] == GPU
    assert result["query_class"] == 0x2080 and result["metadata_session_closed"]
    assert not result["physical_or_execution_or_accounting_authority"]
    assert not result["internal_kernel_clients_included"]
    assert len(result["user_clients"]) == 2 and state["lists"] == 2
    assert state["frees"] == [0xCAFE] and sorted(state["opened"]) == sorted(state["closed"])
    assert all(n in (0x29, 0x2A, 0x2B) for n, _ in state["calls"])


@pytest.mark.parametrize("pressure", [0, 160])
def test_repeated_probe_preserves_strict_FD_custody_under_process_pressure(backend, pressure):
    state, current, _ = backend
    held = []
    try:
        # Only own real /dev/null FDs. Driver ioctls/metadata remain TEST.
        for _ in range(pressure):
            held.append(os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC))
        for _ in range(32):
            value = run(current)
            assert value["metadata_session_closed"]
            assert not value["physical_or_execution_or_accounting_authority"]
        assert len(state["opened"]) == len(set(state["opened"])) == 64
        assert sorted(state["opened"]) == sorted(state["closed"])
        assert state["frees"] == [0xCAFE] * 32
        assert all(fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC for fd in held)
    finally:
        while held:
            os.close(held.pop())


@pytest.mark.parametrize(
    "fault",
    [
        "alloc",
        "uuid",
        "MIG",
        "duplicate",
        "saturated",
        "no_self",
        "zero_pid",
        "changed_pids",
        "birth",
        "per_pid_error",
        "unknown_memory",
        "instance",
        "row_pid",
        "control",
        "lost_reply",
        "current_loss",
        "free",
        "multi_gpu",
        "gpu_denied",
        "gpu_wrong",
        "MIG_pending",
        "MIG_unknown",
    ],
)
def test_failures_close_same_session_no_retry_or_partial_success(backend, fault):
    state, current, _ = backend
    state["fault"] = fault
    with pytest.raises((ValueError, OSError)):
        run(current)
    assert sorted(state["opened"]) == sorted(state["closed"]) and state["frees"] == [0xCAFE]
    assert sum(n == 0x29 for n, _ in state["calls"]) == 1


@pytest.mark.parametrize("fault", ["nonroot", "boot", "driver", "namespace"])
def test_wrong_host_or_credential_never_opens_driver(backend, fault):
    state, current, _ = backend
    state["fault"] = fault
    with pytest.raises(ValueError):
        run(current)
    assert not state["opened"] and not state["calls"]


@pytest.mark.parametrize("cached", [True, {}, {"ready": True}])
def test_cached_current_denied_before_open(backend, cached):
    state, _, _ = backend
    with pytest.raises(ValueError):
        run(lambda: cached)
    assert not state["opened"]


def test_metadata_only_own_client_does_not_become_physical_return(backend):
    state, current, _ = backend
    first, second = run(current), run(current)
    assert first == second
    assert state["frees"] == [0xCAFE, 0xCAFE]
    assert len(state["closed"]) == 4
    assert all(not r["physical_or_execution_or_accounting_authority"] for r in (first, second))


def test_wrong_device_is_closed_before_root_alloc(backend):
    state, current, device = backend
    device.st_rdev = os.makedev(1, 3)
    with pytest.raises(ValueError):
        run(current)
    assert state["opened"] == state["closed"] and not state["calls"]


def test_positive_MIG_unsupported_is_not_api_failure_default(backend):
    state, current, _ = backend
    state["fault"] = "MIG_unsupported"
    assert run(current)["MIG_mode"] == 0


def test_probe_is_not_accepted_as_existing_physical_driver_inventory(backend):
    _, current, _ = backend
    result = run(current)
    with pytest.raises(ValueError):
        inventory_contract.inventory(result)


@pytest.mark.parametrize("command", [0x20800130, 0x20800192, 0xFFFFFFFF])
def test_setter_fault_and_unknown_control_not_in_closed_query_whitelist(backend, command):
    state, current, _ = backend
    session = module._Session(123, current)
    session.root = 0xCAFE  # TEST only; no real RM handle or driver FD.
    with pytest.raises(ValueError):
        session.get(0x1002, command, module.Infos())
    assert not state["calls"] and not state["opened"]


@pytest.mark.parametrize("klass", [0x90F1, 0xC06F, 0xDEAD])
def test_vaspace_channel_and_unknown_allocations_are_not_allowed(backend, klass):
    state, current, _ = backend
    session = module._Session(123, current)
    session.root = 0xCAFE
    with pytest.raises(ValueError):
        session.alloc(0x1001, 0x1002, klass, module.Device())
    assert not state["calls"] and not state["opened"]
