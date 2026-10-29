"""Original manager loss during host startup; real CPU/pidfd/S1, Root is TEST.

No actual host unit/cgroup/GPU operation, physical return or settlement.
"""

import os
import signal
import socket
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_host_runtime as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_native_fd_custody import OriginalNativePublisher
from test_runtime_gpu_host_runtime import (
    case as case,
)
from test_runtime_gpu_host_runtime import (
    codec as codec,
)
from test_runtime_gpu_host_runtime import (
    daemon_elf as daemon_elf,
)
from test_runtime_gpu_host_runtime import (
    host as host,
)
from test_runtime_gpu_host_runtime import (
    installed as installed,
)
from test_runtime_gpu_host_runtime import (
    startup as startup,
)
from test_runtime_gpu_host_runtime import (
    target as target,
)

SOCKET = socket.socket


@pytest.fixture
def original(startup, tmp_path, monkeypatch):
    s = startup
    # The existing Root/systemd fixture substitutes socket.socket globally.
    # Restore it only for this real private original-manager channel.
    monkeypatch.setattr(socket, "socket", SOCKET)
    with ExitStack() as stack:
        listener = stack.enter_context(SOCKET(socket.AF_UNIX, socket.SOCK_SEQPACKET))
        path = str(tmp_path / "original-manager.sock")
        listener.bind(path)
        listener.listen(1)
        listener.settimeout(5)
        child = subprocess.Popen(
            [
                sys.executable,
                "-I",
                "-B",
                "-c",
                "import socket,sys; s=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);"
                "s.connect(sys.argv[1]);sys.stdin.buffer.read()",
                path,
            ],
            stdin=subprocess.PIPE,
        )
        fd = os.pidfd_open(child.pid)
        stack.callback(os.close, fd)
        connection, _ = listener.accept()
        stack.enter_context(connection)
        held = stack.enter_context(
            KernelProcessHandle(ShimIdentity.inspect_kernel(child.pid), kernel_fd=fd)
        )
        custody = _Custody(stack)
        custody.approve(s.host.plan.controller)
        publisher = OriginalNativePublisher(custody, connection, held)
        runtime = module.OriginalGPUHostRuntime(s.host.owner, native_publisher=publisher)

        def lost():
            if child.poll() is None:
                signal.pidfd_send_signal(fd, signal.SIGKILL)
            child.wait(timeout=5)

        try:
            yield SimpleNamespace(runtime=runtime, fixture=s, publisher=publisher, lost=lost)
        finally:
            # This fixture owns only disposable CPU children; preserve S1/raw.
            proc = runtime.process
            if proc is not None:
                if proc.child is not None and proc.child.poll() is None:
                    signal.pidfd_send_signal(proc.raw_pidfd, signal.SIGKILL)
                    proc.child.wait(timeout=5)
                proc.close()
            if runtime.owner is not None:
                runtime.owner.close()
            if runtime.creator is not None:
                runtime.creator.close()
            lost()
            child.stdin.close()


def test_original_manager_death_after_parent_install_denies_creator(original, monkeypatch):
    c = original
    install = c.fixture.host.owner.install

    def after_parent(role):
        result = install(role)
        if role == "parent":
            c.lost()
        return result

    monkeypatch.setattr(c.fixture.host.owner, "install", after_parent)
    with pytest.raises(ValueError):
        c.runtime.start(self_custody=c.publisher.custody, **c.fixture.inputs)
    assert [x[0] for x in c.fixture.host.controls["starts"]] == ["parent"]
    assert c.runtime.process is c.runtime.owner is None


def test_current_admission_denies_dead_manager_but_owned_stop_still_works(original):
    c = original
    c.runtime.start(self_custody=c.publisher.custody, **c.fixture.inputs)
    before = c.fixture.host.journal.host_status()["event_head"]
    c.lost()
    with pytest.raises(ValueError):
        c.runtime.current()
    assert c.fixture.host.journal.host_status()["event_head"] == before
    assert c.runtime.stop() == 0
    assert c.runtime.status()["daemon_exit_retained"] is True
    assert c.runtime.status()["physical_release_verified"] is False
    c.runtime.close()


def start(c):
    return c.runtime.start(self_custody=c.publisher.custody, **c.fixture.inputs)


@pytest.mark.parametrize("phase", ["before", "creator", "handle", "inputs", "intent", "spawn"])
def test_loss_at_original_startup_boundaries_retains_committed_prefix_no_retry(
    original, monkeypatch, phase
):
    c = original

    def lose_after(function, *, selected=lambda *_: True):
        def call(*args, **kwargs):
            result = function(*args, **kwargs)
            if selected(*args):
                c.lost()
            return result

        return call

    if phase == "before":
        c.lost()
    elif phase == "creator":
        monkeypatch.setattr(
            c.fixture.host.owner,
            "install",
            lose_after(c.fixture.host.owner.install, selected=lambda role: role == "creator"),
        )
    elif phase == "handle":
        monkeypatch.setattr(
            c.fixture.host.owner, "creator_handle", lose_after(c.fixture.host.owner.creator_handle)
        )
    elif phase == "inputs":
        monkeypatch.setattr(
            module, "OriginalDaemonProcess", lose_after(module.OriginalDaemonProcess)
        )
    elif phase == "intent":
        monkeypatch.setattr(
            c.runtime,
            "_event",
            lose_after(c.runtime._event, selected=lambda event, *_: event == "HostDaemonIntent"),
        )
    else:
        monkeypatch.setattr(
            module.OriginalDaemonProcess, "start", lose_after(module.OriginalDaemonProcess.start)
        )
    with pytest.raises(ValueError):
        start(c)
    state = c.fixture.host.journal.host_read()
    assert list(state["operations"]) == (
        []
        if phase == "before"
        else ["parent", "creator"]
        if phase in {"creator", "handle", "inputs"}
        else ["parent", "creator", "daemon"]
    )
    daemon = state["operations"].get("daemon")
    if phase == "intent":
        assert daemon["response"] is None and daemon["stop_requested"] is False
    elif phase == "spawn":
        # Do NOT suppress the durable response to an already-issued spawn.
        assert daemon["response"] is not None and c.runtime.process.child.poll() is None
        assert c.runtime.owner is not None and c.runtime.owner.gpu_claims == {}
        assert c.runtime.stop() == 0
        assert c.runtime.status()["daemon_exit_retained"] is True
    if phase == "creator":
        # Already-issued placement needs its original metadata binding even
        # after parent loss. Deny only the NEXT creator handle/native effect.
        assert c.publisher.custody.self_placement is not None
        c.publisher.custody.current()
        assert c.runtime.creator is c.runtime.process is None
    assert c.runtime.attempted
    head = c.fixture.host.journal.host_status()["event_head"]
    with pytest.raises(ValueError):
        start(c)
    assert c.fixture.host.journal.host_status()["event_head"] == head
    assert c.runtime.status()["physical_release_verified"] is False
    assert c.runtime.status()["settlement_authorized"] is False


def test_known_SELF_transition_uses_parent_only_check_without_weakening_full_current(
    original, monkeypatch
):
    c = original
    install = c.fixture.host.owner.install
    events = []

    def creator(role):
        result = install(role)
        if role == "creator":
            assert c.publisher.custody.self_placement is None
            assert c.publisher.manager_current() is None
            with pytest.raises(ValueError):
                c.publisher.current()  # Original SELF not bound yet, not silently relaxed.
            events.append("original-parent-only")
        return result

    monkeypatch.setattr(c.fixture.host.owner, "install", creator)
    start(c)
    assert events == ["original-parent-only"]
    assert c.publisher.custody.self_placement is not None
    assert c.publisher.current() is None
    assert c.runtime.stop() == 0
    c.runtime.close()


@pytest.mark.parametrize("boundary", ["parent", "creator", "process"])
def test_admission_rechecks_original_manager_after_slow_host_reads(original, monkeypatch, boundary):
    c = original
    start(c)
    if boundary == "process":
        read = c.runtime.process.current

        def call():
            result = read()
            c.lost()
            return result

        monkeypatch.setattr(c.runtime.process, "current", call)
    else:
        read = c.fixture.host.owner.inspect_known

        def call(role):
            result = read(role)
            if role == boundary:
                c.lost()
            return result

        monkeypatch.setattr(c.fixture.host.owner, "inspect_known", call)
    before = c.fixture.host.journal.host_status()["event_head"]
    with pytest.raises(ValueError):
        c.runtime.current()
    assert c.fixture.host.journal.host_status()["event_head"] == before
    assert c.runtime.owner.gpu_claims == {} and c.runtime.boundary is None
    assert c.runtime.stop() == 0
    c.runtime.close()


def test_waiting_admission_32_callers_rechecks_after_original_manager_death(original):
    c = original
    start(c)
    attempted = threading.Event()

    def admit(_):
        attempted.set()
        try:
            c.runtime.current()
        except ValueError:
            return "denied"
        return "accepted"

    before = c.fixture.host.journal.host_status()["event_head"]
    with ThreadPoolExecutor(max_workers=8) as pool:
        with c.runtime.owner.metadata:
            results = [pool.submit(admit, n) for n in range(32)]
            assert attempted.wait(5)
            c.lost()
        assert [r.result(timeout=10) for r in results] == ["denied"] * 32
    assert c.fixture.host.journal.host_status()["event_head"] == before
    assert c.runtime.stop() == 0
    c.runtime.close()


@pytest.mark.parametrize("field", ["manager", "channel", "pid", "lock"])
def test_parent_only_guard_preserves_exact_original_publisher_pin(original, field):
    c = original
    before = c.fixture.host.journal.host_status()["event_head"]
    old = getattr(c.publisher, field)
    setattr(c.publisher, field, os.getpid() + 1 if field == "pid" else object())
    try:
        with pytest.raises((ValueError, AttributeError)):
            start(c)
        assert c.fixture.host.journal.host_status()["event_head"] == before
        assert c.fixture.host.controls["starts"] == [] and c.runtime.process is None
    finally:
        setattr(c.publisher, field, old)


def test_no_publication_keeps_existing_standalone_host_contract(startup, monkeypatch):
    # No unrelated parent requirement is introduced into the non-published path.
    monkeypatch.setattr(
        OriginalNativePublisher, "manager_current", lambda *_: pytest.fail("unrelated parent")
    )
    startup.session.start(**startup.inputs)
    startup.session.current()
    assert startup.session.stop() == 0
    startup.session.close()


@pytest.mark.parametrize("partial", [False, True])
def test_reconstructed_runtime_never_replaces_original_dead_parent_or_partial_start(
    original, monkeypatch, partial
):
    c = original
    if partial:
        install = c.fixture.host.owner.install

        def parent(role):
            result = install(role)
            if role == "parent":
                c.lost()
            return result

        monkeypatch.setattr(c.fixture.host.owner, "install", parent)
        with pytest.raises(ValueError):
            start(c)
    else:
        start(c)
        c.lost()
    before = c.fixture.host.journal.host_read()
    starts = list(c.fixture.host.controls["starts"])
    # TEST reconstruction, not an official adoption/recovery capability.
    replacement = module.OriginalGPUHostRuntime(c.fixture.host.owner, native_publisher=c.publisher)
    with pytest.raises(ValueError):
        replacement.start(**c.fixture.inputs)
    replacement.close()
    assert c.fixture.host.journal.host_read() == before
    assert c.fixture.host.controls["starts"] == starts
    if not partial:
        assert c.runtime.stop() == 0
        c.runtime.close()


def test_fork_cannot_borrow_original_parent_guard_or_issue_new_host_effect(original):
    c = original
    read, write = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(read)
        try:
            try:
                c.publisher.manager_current()
            except ValueError:
                os.write(write, b"original-parent-guard-denied")
                os._exit(0)
            os._exit(1)
        except BaseException:
            os._exit(2)
    os.close(write)
    try:
        assert os.read(read, 128) == b"original-parent-guard-denied"
        assert os.waitpid(pid, 0)[1] == 0
    finally:
        os.close(read)
    assert c.publisher.current() is None
    assert c.fixture.host.controls["starts"] == []
