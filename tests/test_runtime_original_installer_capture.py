"""Explicit TEST kernel/Root/view operations, disposable FDs, no actual rights."""

import os
import stat
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_runtime_cgroup_view as view_fixtures
from gpu_platform_agent import runtime_sandbox_installation as module
from gpu_platform_agent.runtime_cgroup_view import OriginalCgroupView
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.scoped_runc import DirectoryPin

view_setup = view_fixtures.setup


@pytest.fixture
def setup(view_setup, monkeypatch):
    state, policy = view_setup
    original = ShimIdentity(
        1, 0, 10, policy.boot_id, 0, 0, policy.manager_sha256, "/init", ((4, 1), (4, 2), (4, 3))
    )
    controller = replace(original, pid=os.getpid(), parent_pid=1, cgroup="/controller")
    reads = []

    def inspect(pid):
        reads.append(pid)
        return original if pid == 1 else controller

    monkeypatch.setattr(module.ShimIdentity, "inspect_kernel", inspect)
    values = dict(
        library="/approved/libsystemd.so",
        library_sha256="b" * 64,
        binary="/approved/runc",
        binary_sha256="c" * 64,
        root="/approved/runtime",
        root_pin=DirectoryPin(4, 44, 0, stat.S_IFDIR | 0o700),
    )
    return state, policy, original, controller, reads, values


def test_capture_uses_original_kernel_and_existing_installer_without_authority(setup):
    state, policy, original, controller, reads, values = setup
    with OriginalCgroupView(policy) as view:
        installer = module.OriginalSandboxInstaller.capture_original(view, **values)
        assert type(installer) is module.OriginalSandboxInstaller and not callable(installer)
        assert installer.controller == controller and installer.manager.original == original
        assert installer.manager.manager_sha256 == policy.manager_sha256
        assert reads == [1, os.getpid(), 1, os.getpid()]
        installer.current()
        assert (
            installer.identity()
            == module.OriginalSandboxInstaller(
                controller,
                installer.manager,
                values["binary"],
                values["binary_sha256"],
                values["root"],
                values["root_pin"],
            ).identity()
        )  # Same signed descriptor/legacy constructor, no extra state.
    assert view.closed and state["view"] == (4, 101)


@pytest.mark.parametrize("cause", ["wrong-type", "unentered", "closed", "thread"])
def test_invalid_view_never_reads_or_enters_a_kernel_identity(setup, cause):
    state, policy, _original, _controller, reads, values = setup
    view = OriginalCgroupView(policy)
    if cause == "wrong-type":
        view = object()
    elif cause == "closed":
        with view:
            pass
    elif cause == "thread":
        with view, ThreadPoolExecutor(1) as pool:
            with pytest.raises(module.SandboxCurrentError):
                pool.submit(
                    module.OriginalSandboxInstaller.capture_original, view, **values
                ).result()
        assert not reads
        return
    calls = list(state["calls"])
    with pytest.raises(module.SandboxCurrentError):
        module.OriginalSandboxInstaller.capture_original(view, **values)
    assert not reads and state["calls"] == calls


@pytest.mark.parametrize(
    "cause",
    ["boot", "ELF", "root", "PID-namespace", "manager-parent", "manager-drift", "controller-drift"],
)
def test_wrong_kernel_incarnation_is_not_adopted(setup, monkeypatch, cause):
    state, policy, original, controller, reads, values = setup
    if cause == "boot":
        original = replace(original, boot_id="22222222-2222-4222-8222-222222222222")
    elif cause == "ELF":
        original = replace(original, executable_sha256="d" * 64)
    elif cause == "root":
        controller = replace(controller, uid=1000)
    elif cause == "PID-namespace":
        controller = replace(controller, namespaces=((4, 1), (4, 99), (4, 3)))
    elif cause == "manager-parent":
        original = replace(original, parent_pid=99)

    def inspect(pid):
        reads.append(pid)
        value = original if pid == 1 else controller
        if reads.count(pid) > 1 and cause == ("manager-drift" if pid == 1 else "controller-drift"):
            value = replace(value, start_ticks=value.start_ticks + 1)
        return value

    monkeypatch.setattr(module.ShimIdentity, "inspect_kernel", inspect)
    with OriginalCgroupView(policy) as view:
        with pytest.raises(module.SandboxCurrentError) as caught:
            module.OriginalSandboxInstaller.capture_original(view, **values)
        assert str(caught.value) == "InstalledSandboxCurrentRejected"
        view.current()
    assert state["view"] == (4, 101)


@pytest.mark.parametrize("field", ["library", "library_sha256", "binary_sha256", "root_pin"])
def test_invalid_independent_inputs_remain_redacted_and_no_fallback(setup, field):
    _state, policy, _original, _controller, _reads, values = setup
    values[field] = "TEST-secret-must-not-be-exported"
    with OriginalCgroupView(policy) as view:
        with pytest.raises(module.SandboxCurrentError) as caught:
            module.OriginalSandboxInstaller.capture_original(view, **values)
        assert str(caught.value) == "InstalledSandboxCurrentRejected"
        view.current()
