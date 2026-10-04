"""Diagnostic effect boundaries; all manager/process/BPF replies below are fixtures."""

import ctypes
import errno
import os
import stat
from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from gpu_platform_agent import device_enforcement_probe as probe
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, ProgramPin

BOOT = "00000000-0000-0000-0000-000000000001"
NONCE = "a" * 32


@pytest.fixture
def setup(tmp_path, monkeypatch):
    group = tmp_path / "cgroup"
    group.mkdir()
    real_open, real_stat = os.open, os.stat
    monkeypatch.setattr(probe, "boot", lambda: BOOT)
    monkeypatch.setattr(probe.os, "getuid", lambda: 0)

    def opened(path, flags):
        assert path.startswith("/sys/fs/cgroup")
        return real_open(group, flags)

    monkeypatch.setattr(probe.os, "open", opened)

    def metadata(path, **kw):
        pairs = {"/dev/null": (1, 3), "/dev/zero": (1, 5), "/dev/nvidia0": (195, 0)}
        if path in pairs:
            return SimpleNamespace(st_mode=stat.S_IFCHR | 0o666, st_rdev=os.makedev(*pairs[path]))
        return real_stat(path, **kw)

    monkeypatch.setattr(probe.os, "stat", metadata)
    state = {"created": False, "retired": False, "signal": 0, "unit": None}
    commands = []

    def command(args):
        commands.append(args)
        if args[0] == "/usr/bin/systemd-run":
            state["created"] = True
            state["unit"] = next(a[7:] for a in args if a.startswith("--unit="))
        elif "stop" in args:
            state["retired"] = True
        else:
            pytest.fail("unexpected control effect")
        return b""

    monkeypatch.setattr(probe, "command", command)

    def show(unit):
        assert unit == "gp-device-probe-" + NONCE + ".service"
        return {
            "Id": unit,
            "LoadState": "loaded" if state["created"] and not state["retired"] else "not-found",
            "InvocationID": "b" * 32,
            "MainPID": "0" if state["signal"] == 2 else "100",
            "ExecMainPID": "100",
            "ControlGroup": "/system.slice/" + unit,
            "ExecMainStatus": "0",
            "Result": "success",
            "ActiveState": "active",
            "User": "65534",
            "Group": "65534",
            "NoNewPrivileges": "yes",
            "CapabilityBoundingSet": "",
            "AmbientCapabilities": "",
        }

    monkeypatch.setattr(probe, "show", show)

    def process(pid):
        assert pid == 100
        return {
            "start": 10,
            "state": "T" if state["signal"] == 1 else "S",
            "exe_device": 5,
            "exe_inode": 6,
            "group": "/system.slice/gp-device-probe-" + NONCE + ".service",
            "SIGUSR1_caught": True,
        }

    monkeypatch.setattr(probe, "process", process)
    monkeypatch.setattr(
        probe.os,
        "pidfd_open",
        lambda pid: real_open(group, os.O_RDONLY | os.O_DIRECTORY),
        raising=False,
    )

    def send(fd, sig):
        state["signal"] += 1

    monkeypatch.setattr(probe.signal, "pidfd_send_signal", send, raising=False)
    monkeypatch.setattr(BpfDeviceKernel, "group", lambda _, fd: (1, 2, 0, stat.S_IFDIR | 0o755))
    attached = []
    monkeypatch.setattr(BpfDeviceKernel, "query", lambda _, fd: (0, ()))

    @contextmanager
    def loaded(_, policy):
        yield 1000 + len(attached), ProgramPin(1000 + len(attached), "a" * 16, 42, 0, 80)

    monkeypatch.setattr(BpfDeviceKernel, "loaded", loaded)

    def attach(_, fd, pfd, *, before_effect):
        before_effect()
        attached.append(pfd)

    monkeypatch.setattr(BpfDeviceKernel, "attach", attach)
    monkeypatch.setattr(BpfDeviceKernel, "current", lambda *_: None)

    class Library:
        def syscall(self, *_):
            ctypes.set_errno(errno.ENOENT)
            return -1

    original = BpfDeviceKernel.__init__

    def init(self):
        original(self)
        self.libc = Library()

    monkeypatch.setattr(BpfDeviceKernel, "__init__", init)
    return state, commands, attached, show


def test_fixture_checks_both_phases_original_IDs_and_owned_unit_cleanup(setup):
    state, commands, attached, _ = setup
    value = probe.probe(BOOT, nonce=NONCE)
    assert len(attached) == 2 and state["retired"] and state["signal"] == 2
    assert value["owned_unit_not_found"] and value["CPU_child_exit_code"] == 0
    assert value["null_r_w_rw_allowed_zero_and_GPU_r_w_rw_EPERM"]
    assert value["deny_all_null_zero_GPU_r_w_rw_EPERM"]
    assert not value["allocation_fence_GPU_return_or_settlement_accepted"]
    first = commands[0]
    assert "--property=RuntimeMaxSec=20s" in first and "--property=NoNewPrivileges=yes" in first
    assert "--property=CapabilityBoundingSet=" in first and "--property=User=65534" in first
    assert first[-1] == probe.CHILD


@pytest.mark.parametrize("nonce", ["", "../other", "a" * 31, "g" * 32, True, 1])
def test_invalid_unit_identity_has_no_manager_or_kernel_effect(setup, nonce):
    with pytest.raises(ValueError):
        probe.probe(BOOT, nonce=nonce)
    assert setup[1:3] == ([], [])


def test_wrong_boot_has_no_manager_or_kernel_effect(setup):
    with pytest.raises(ValueError):
        probe.probe("00000000-0000-0000-0000-000000000002", nonce=NONCE)
    assert setup[1:3] == ([], [])


def test_changed_original_invocation_is_never_stopped_or_replaced(setup, monkeypatch):
    state, commands, attached, show = setup
    n = []

    def changed(unit):
        n.append(1)
        v = show(unit)
        if state["created"] and len(n) > 2:
            v["InvocationID"] = "c" * 32
        return v

    monkeypatch.setattr(probe, "show", changed)
    with pytest.raises(ValueError):
        probe.probe(BOOT, nonce=NONCE)
    assert not state["retired"] and not attached and len(commands) == 1


def test_unknown_kernel_lookup_failure_is_not_reclaimed_ID(setup, monkeypatch):
    original = BpfDeviceKernel.__init__

    def init(self):
        original(self)

        def fail(*_):
            ctypes.set_errno(errno.EPERM)
            return -1

        self.libc.syscall = fail

    monkeypatch.setattr(BpfDeviceKernel, "__init__", init)
    with pytest.raises(ValueError):
        probe.probe(BOOT, nonce=NONCE)
    assert setup[0]["retired"]


def test_MainPID_claim_does_not_replace_exact_process_group_membership(setup, monkeypatch):
    original = probe.process
    monkeypatch.setattr(probe, "process", lambda p: original(p) | {"group": "/different/group"})
    with pytest.raises(ValueError):
        probe.probe(BOOT, nonce=NONCE)
    assert setup[0]["retired"] and not setup[2]
