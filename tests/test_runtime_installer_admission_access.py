"""TEST Root/capability/kernel projections; real disposable FD/ELF checks.

Not actual source/CPU/GPU/OS authority. Existing native checks run earlier only.
"""

import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_original_installer_capture as capture
from gpu_platform_agent import runtime_sandbox_current as native
from gpu_platform_agent.runtime_cgroup_view import OriginalCgroupView
from gpu_platform_agent.runtime_sandbox_installation import OriginalSandboxInstaller
from gpu_platform_agent.scoped_runc import DirectoryPin

view_setup = capture.view_setup
capture_setup = capture.setup


@pytest.fixture
def prepared(capture_setup, monkeypatch, tmp_path):
    _state, policy, _manager, controller, _reads, values = capture_setup
    root = tmp_path / "root"
    root.mkdir(mode=0o700)
    owner, group = root.stat().st_uid, root.stat().st_gid
    binary = Path("/usr/bin/true")
    # Capture real disposable file ownership, not the TEST view's getuid(0).
    with monkeypatch.context() as actual_owner:
        actual_owner.setattr(os, "getuid", lambda: owner)
        root_pin = DirectoryPin.capture(str(root))
    values.update(
        binary=str(binary),
        binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
        root=str(root),
        root_pin=root_pin,
    )
    with OriginalCgroupView(policy) as view:
        installer = OriginalSandboxInstaller.capture_original(view, **values)
    for name in ("getuid", "geteuid"):
        monkeypatch.setattr(os, name, lambda: owner)
    for name in ("getgid", "getegid"):
        monkeypatch.setattr(os, name, lambda: group)
    state = {"caps": (native.ADMISSION_CAPS,) * 3, "view": controller.namespaces, "reads": 0}
    held = []

    class Handle:
        def __init__(self, identity):
            assert identity == controller
            self.closed = False
            held.append(self)

        def inspect(self):
            assert not self.closed
            state["reads"] += 1
            if state.get("kernel-error"):
                raise RuntimeError("TEST-secret-kernel-detail")
            return (
                replace(controller, start_ticks=controller.start_ticks + 1)
                if state.get("drift")
                else controller
            )

        def close(self):
            self.closed = True

    monkeypatch.setattr(native, "KernelProcessHandle", Handle)
    monkeypatch.setattr(native, "capabilities", lambda: state["caps"])
    monkeypatch.setattr(native, "thread_namespaces", lambda: state["view"])
    monkeypatch.setattr(native, "root_directory", lambda _fd: None)  # Explicit TEST Root only.
    return installer, state, held


def test_effects_free_access_reuses_existing_mask_binary_root_and_closes_handle(prepared):
    installer, state, held = prepared
    before = len(os.listdir("/proc/self/fd"))
    pin = installer.identity()
    assert installer.admission_access() is None  # No positive current/grant result.
    assert installer.identity() == pin and state["reads"] == 2
    assert len(held) == 1 and held[0].closed
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("slot", [0, 1, 2])
def test_each_effective_permitted_bounding_mask_denies_before_kernel_or_binary(prepared, slot):
    installer, state, held = prepared
    state["caps"] = tuple(0 if n == slot else native.ADMISSION_CAPS for n in range(3))
    with pytest.raises(native.SandboxCurrentError, match="^InstalledSandboxCurrentRejected$"):
        installer.admission_access()
    assert not held and state["reads"] == 0


@pytest.mark.parametrize("cause", ["view", "drift", "kernel-error", "binary", "root-pin"])
def test_current_access_failure_redacts_and_releases_only_its_own_handle(prepared, cause):
    installer, state, held = prepared
    if cause == "view":
        state["view"] = ((4, 999), *state["view"][1:])
    elif cause in {"drift", "kernel-error"}:
        state[cause] = True
    elif cause == "binary":
        installer = replace(installer, binary_sha256="f" * 64)
    else:
        installer = replace(installer, root_pin=replace(installer.root_pin, inode=0))
    before = len(os.listdir("/proc/self/fd"))
    with pytest.raises(native.SandboxCurrentError, match="^InstalledSandboxCurrentRejected$"):
        installer.admission_access()
    assert len(held) == 1 and held[0].closed
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("cause", ["caps", "view", "drift", "policy", "interrupt"])
def test_drift_or_interrupt_during_local_IO_is_not_adopted(prepared, monkeypatch, cause):
    installer, state, held = prepared
    original = native.sealed_binary

    @contextmanager
    def interrupted(*args):
        with original(*args) as fd:
            yield fd
        if cause == "caps":
            state["caps"] = (0,) * 3
        elif cause == "view":
            state["view"] = ((4, 999), *state["view"][1:])
        elif cause == "drift":
            state["drift"] = True
        elif cause == "policy":
            object.__setattr__(installer, "binary_sha256", "f" * 64)
        else:
            raise KeyboardInterrupt()

    monkeypatch.setattr(native, "sealed_binary", interrupted)
    before = len(os.listdir("/proc/self/fd"))
    error = KeyboardInterrupt if cause == "interrupt" else native.SandboxCurrentError
    with pytest.raises(error):
        installer.admission_access()
    assert len(held) == 1 and held[0].closed
    assert len(os.listdir("/proc/self/fd")) == before


def test_foreign_process_rejects_before_capability_read_or_fd(prepared, monkeypatch):
    installer, state, held = prepared
    monkeypatch.setattr(os, "getpid", lambda: 1)
    with pytest.raises(native.SandboxCurrentError):
        installer.admission_access()
    assert not held and state["reads"] == 0


def test_32_access_contenders_do_not_publish_or_leak_any_own_fd(prepared):
    installer, state, held = prepared
    before = len(os.listdir("/proc/self/fd"))
    pin = installer.identity()
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: installer.admission_access(), range(32)))
    assert results == [None] * 32 and installer.identity() == pin
    assert len(held) == 32 and all(h.closed for h in held) and state["reads"] == 64
    assert len(os.listdir("/proc/self/fd")) == before
