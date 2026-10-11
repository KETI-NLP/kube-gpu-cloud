"""Actual FIRST fd/listener timing; root/cap/central positives are TEST.

Real kernel capability matrix stays in test_runtime_gpu_host_launch_envelope.
No actual host route/signal/native/GPU/allocation/fence/release or accounting.
"""

import os
import socket
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_daemon_process as daemon
from gpu_platform_agent import runtime_gpu_current as gpu
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_kubelet_command as command
from gpu_platform_agent import runtime_kubelet_transition as transition
from gpu_platform_agent import runtime_sandbox_current as sandbox
from test_runtime_kubelet_preflight import first as first
from test_runtime_kubelet_preflight import snapshot
from test_runtime_kubelet_whole_resources import (
    bound as bound,
)
from test_runtime_kubelet_whole_resources import (
    bridge_binary as bridge_binary,
)
from test_runtime_kubelet_whole_resources import (
    coordinator as coordinator,
)
from test_runtime_kubelet_whole_resources import custody
from test_runtime_kubelet_whole_resources import (
    declaration as declaration,
)
from test_runtime_kubelet_whole_resources import (
    envelope as envelope,
)
from test_runtime_kubelet_whole_resources import (
    prepared as prepared,
)
from test_runtime_kubelet_whole_resources import (
    target as target,
)
from test_runtime_kubelet_whole_resources import (
    whole as whole,
)

REQUIRED = gpu.GPU_ADMISSION_CAPS | daemon.CNI_CAPS
SIX = sum(1 << bit for bit in (8, 12, 13, 18, 19, 21))
BITS = tuple(bit for bit in range(64) if REQUIRED & (1 << bit))


def TEST_native_parent(monkeypatch, masks, uid=0):
    # Restore the REAL guard bypassed only by the shared local-positive fixture.
    # Do not fake the first-frame kernel identity, current config, FD or handler.
    monkeypatch.setattr(command, "_validate_launch_envelope", runtime._validate_launch_envelope)
    for module in (runtime, daemon):
        fields = dict(vars(os)) | {"getuid": lambda: uid, "getgid": lambda: uid}
        monkeypatch.setattr(module, "os", SimpleNamespace(**fields))
    monkeypatch.setattr(sandbox, "capabilities", lambda: tuple(masks))


@pytest.mark.parametrize("entry", ["check", "provision"])
@pytest.mark.parametrize("mask", [SIX] + [REQUIRED & ~(1 << bit) for bit in BITS])
def test_missing_native_or_CNI_cap_before_first_listener_and_S1(whole, monkeypatch, entry, mask):
    value, write, primary, calls = whole
    TEST_native_parent(monkeypatch, [mask] * 3)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        before = snapshot(value, primary)
        with pytest.raises(
            ValueError, match="Runtime(GPUHostInstall|OriginalDaemonProcess)Rejected"
        ):
            if entry == "check":
                command.check_first_inputs(value, guard, primary=primary)
            else:
                command.OriginalKubeletResources(value, guard, primary=primary)
        assert snapshot(value, primary) == before
        assert not Path(value["listener"]["path"]).exists()
        assert not list(Path(write(value)).parent.rglob("s1-install.sqlite"))
        assert not calls


def test_non_root_preflight_is_not_a_permission_grant(whole, monkeypatch):
    value, write, primary, _ = whole
    TEST_native_parent(monkeypatch, [REQUIRED] * 3, uid=65532)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        before = snapshot(value, primary)
        with pytest.raises(ValueError):
            command.check_first_inputs(value, guard, primary=primary)
        assert snapshot(value, primary) == before


def test_positive_snapshot_not_lease_repeat_before_atomic_bind(whole, monkeypatch):
    value, write, primary, calls = whole
    masks = [REQUIRED] * 3
    TEST_native_parent(monkeypatch, masks)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        before = snapshot(value, primary)
        assert command.check_first_inputs(value, guard, primary=primary) is None

        def changed(*args, **kwargs):
            listener = socket.socket(*args, **kwargs)
            masks[0] &= ~(1 << 5)
            return listener

        # Change only command's constructor, not the original primary type.
        monkeypatch.setattr(
            command, "socket", SimpleNamespace(**(vars(socket) | {"socket": changed}))
        )
        with pytest.raises(ValueError, match="RuntimeGPUHostInstallRejected"):
            command.OriginalKubeletResources(value, guard, primary=primary)
        assert snapshot(value, primary) == before
        assert not calls


def test_32_restarted_denials_no_listener_adoption_or_original_fd_loss(whole, monkeypatch):
    value, write, primary, calls = whole
    TEST_native_parent(monkeypatch, [SIX] * 3)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        before = snapshot(value, primary)

        def restarted(_):
            with pytest.raises(ValueError, match="RuntimeGPUHostInstallRejected"):
                command.check_first_inputs(value, guard, primary=primary)
            return True

        with ThreadPoolExecutor(8) as pool:
            assert all(pool.map(restarted, range(32)))
        assert snapshot(value, primary) == before
        assert not calls


def test_recorded_resource_read_and_close_need_no_NEW_native_mask(whole, monkeypatch):
    value, write, primary, _ = whole
    TEST_native_parent(monkeypatch, [REQUIRED] * 3)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        resources = command.OriginalKubeletResources(value, guard, primary=primary)
        leaf = Path(value["listener"]["path"])
        before = leaf.lstat()
        monkeypatch.setattr(sandbox, "capabilities", lambda: pytest.fail("NEW admission on read"))
        resources.current()
        assert resources.inherited()["profile"] == command.WHOLE_PROFILE
        resources.close()
        assert leaf.lstat() == before
        os.fstat(primary[0].fileno())
        primary[1].inspect()


@pytest.mark.parametrize("entry", ["check", "activate-checked"])
def test_official_check_rejects_before_route_activation_or_signal(
    first, prepared, monkeypatch, capfd, entry
):
    value, write, primary, calls, events = first
    TEST_native_parent(monkeypatch, [SIX] * 3)
    monkeypatch.setattr(transition, "activate", lambda *_: pytest.fail("route/signal"))
    path = write(value)
    before = snapshot(value, primary)
    if entry == "check":
        code = command.run("--check-kubelet", path)
    else:
        original = prepared["values"]["kubelet"]
        code = command.run(
            command.ACTIVATE_CHECKED,
            path,
            route_directory="/TEST/not-opened",
            kubelet_fd=original.fd,
            kubelet_identity=value["kubelet"]["identity"],
        )
    assert code == 1
    assert "RuntimeOriginalKubeletStartupRejected" in capfd.readouterr().err
    assert snapshot(value, primary) == before
    assert events == ["current"] and not calls
