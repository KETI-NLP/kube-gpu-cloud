"""Actual isolated product child -> first serve -> manager SCM_RIGHTS custody.

Native startup is intentionally denied by the real unprivileged envelope.
Bootstrap/native declarations are TEST, never actual allocation/fence authority.
"""

import fcntl
import json
import os
import signal
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path

import pytest
import test_runtime_kubelet_whole_resources as fixtures
from gpu_platform_agent import runtime_kubelet_command as command
from gpu_platform_agent import runtime_kubelet_fd_custody as publication
from gpu_platform_agent import runtime_kubelet_manager as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from test_runtime_kubelet_resources import custody

target = fixtures.target
declaration = fixtures.declaration
coordinator = fixtures.coordinator
prepared = fixtures.prepared
bridge_binary = fixtures.bridge_binary
envelope = fixtures.envelope
bound = fixtures.bound
whole = fixtures.whole


@pytest.fixture
def managed(whole, prepared, tmp_path):
    value, write, primary, _ = whole
    os.chmod(primary[0].getpeername(), 0o600)
    # Actual development-host credentials lack rootful SYS_ADMIN. Never relax
    # the original native preflight or inject a positive native/current port.
    assert not module.envelope(os.getpid())[b"CapEff"] & (1 << 21)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        kubelet = prepared["values"]["kubelet"]
        manager = module.OriginalKubeletManager(
            value,
            guard,
            kubelet=kubelet,
            primary=primary,
            publication_path=str(tmp_path / "publish.sock"),
            child_inputs_file=str(tmp_path / "child.json"),
        )
        yield dict(manager=manager, guard=guard, value=value, primary=primary, kubelet=kubelet)
        # Only own disposable TEST process; never a node/daemon/GPU signal.
        if manager.child is not None and not manager.closed and not manager.observe():
            if manager.raw_pidfd is not None:
                signal.pidfd_send_signal(manager.raw_pidfd, signal.SIGTERM)
            else:
                manager.child.stdin.close()  # Denied pre-entry gate, no PID signal fallback.
            manager.child.wait(10)
        manager.close()


def test_actual_product_child_first_serve_publishes_originals_before_native_denial(managed):
    s = managed
    manager = s["manager"]
    flags = fcntl.fcntl(s["primary"][0].fileno(), fcntl.F_GETFL)
    original_parent = module.canonical(s["value"])
    held = manager.start()
    assert held is manager.resources
    assert manager.observe(milliseconds=5000)
    assert manager.child.returncode == 1  # Real rootful preflight denies, not a readiness success.
    held.current()
    inherited = held.inherited()
    assert module.identity(inherited["kubelet"]["identity"]) == s["kubelet"].inspect()
    assert module.identity(inherited["primary_origin"]["identity"]) == s["primary"][1].inspect()
    assert manager.record == original_parent and module.canonical(s["value"]) == original_parent
    first = json.loads(Path(manager.child_inputs_file).read_bytes())
    assert first["actor"]["pid"] == manager.child.pid
    assert first["resource_publication"]["manager_identity"] == json.loads(
        module.canonical(asdict(s["guard"].actor))
    )
    assert first["startup"] == json.loads(original_parent)["startup"]
    assert not list(Path(s["value"]["startup"]["journal"]["directory"]).glob("*.sqlite"))
    assert fcntl.fcntl(s["primary"][0].fileno(), fcntl.F_GETFL) == flags
    with pytest.raises(ValueError):
        manager.start()
    manager.close()
    assert Path(manager.publication_path).is_socket()
    assert Path(manager.child_inputs_file).is_file()
    assert Path(s["value"]["listener"]["path"]).is_socket()
    s["kubelet"].inspect()
    s["primary"][1].inspect()


def test_32_competing_manager_starts_launch_one_actual_child(managed):
    manager = managed["manager"]

    def attempt():
        try:
            return manager.start()
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(lambda _: attempt(), range(32)))
    assert sum(r is not None for r in results) == 1
    assert manager.resources is next(r for r in results if r is not None)
    assert manager.observe(milliseconds=5000)
    manager.current()


@pytest.mark.parametrize("leaf", ["publication", "inputs"])
def test_original_metadata_leaf_is_preserved_no_retry_or_adoption(managed, leaf):
    manager = managed["manager"]
    path = Path(manager.publication_path if leaf == "publication" else manager.child_inputs_file)
    path.write_bytes(b"TEST original unknown bytes")
    path.chmod(0o600)
    before = path.lstat()
    with pytest.raises(OSError):
        manager.start()
    assert path.lstat() == before and path.read_bytes() == b"TEST original unknown bytes"
    assert manager.resources is None and manager.attempted
    if manager.child is not None:
        assert manager.child.stdin.closed
        manager.child.wait(10)  # Bootstrap EOF before connect/first serve.
        assert manager.observe()
    with pytest.raises(ValueError):
        manager.start()


def test_pidfd_capture_failure_closes_gate_without_numeric_PID_signal(managed, monkeypatch):
    manager = managed["manager"]
    monkeypatch.setattr(module.os, "pidfd_open", lambda *a: (_ for _ in ()).throw(OSError("TEST")))
    monkeypatch.setattr(module.signal, "pidfd_send_signal", lambda *a: pytest.fail("no pidfd"))
    with pytest.raises(OSError):
        manager.start()
    assert manager.raw_pidfd is None and manager.child.stdin.closed
    manager.child.wait(10)
    assert manager.observe() and manager.resources is None
    manager.close()


def test_lost_publication_ACK_retains_copies_and_prevents_first_native_start(managed, monkeypatch):
    manager = managed["manager"]
    original = publication.send

    def lost(channel, value, limit, fds=()):
        if "metadata_only" in value:
            raise OSError("TEST lost publication ACK")
        return original(channel, value, limit, fds)

    monkeypatch.setattr(publication, "send", lost)
    with pytest.raises(OSError):
        manager.start()
    assert manager.resources is not None
    assert manager.observe(milliseconds=5000)
    manager.resources.current()
    assert manager.child.returncode == 1
    assert not list(Path(managed["value"]["startup"]["journal"]["directory"]).glob("*.sqlite"))


@pytest.mark.parametrize("bad", ["record", "path", "parent", "closed-kubelet"])
def test_manager_current_mutation_rejects_before_spawn(managed, monkeypatch, bad):
    manager = managed["manager"]
    monkeypatch.setattr(module.subprocess, "Popen", lambda *a, **k: pytest.fail("spawn"))
    if bad == "record":
        manager.value["frontend"]["timeout"] += 1
    elif bad == "path":
        manager.publication_path += "-foreign"
    elif bad == "parent":
        manager.parent = module.DirectoryPin(
            manager.parent.device,
            manager.parent.inode + 1,
            manager.parent.owner,
            manager.parent.mode,
        )
    else:
        # Own copied handle only; preserve the independently supplied fixture's original.
        with KernelProcessHandle(manager.kubelet.inspect(), kernel_fd=manager.kubelet.fd) as copy:
            manager.kubelet = copy
        with pytest.raises((ValueError, OSError)):
            manager.start()
        return
    with pytest.raises(ValueError):
        manager.start()
    assert manager.child is None and not manager.attempted


def test_unknown_stop_is_not_retried_and_live_close_cannot_discard_custody(managed, monkeypatch):
    manager = managed["manager"]
    monkeypatch.setattr(
        module,
        "_BOOTSTRAP",
        "import os,time\nif os.read(0,1)!=b'1':raise SystemExit(1)\ntime.sleep(30)\n",
    )
    with pytest.raises(TimeoutError):
        manager.start()  # TEST gate opens but producer never connects/starts native.
    assert not manager.observe() and manager.resources is None
    original_signal = signal.pidfd_send_signal
    calls = []

    def unknown(fd, sig):
        calls.append((fd, sig))
        raise OSError("TEST unknown signal")

    with monkeypatch.context() as changed:
        changed.setattr(module.signal, "pidfd_send_signal", unknown)
        with pytest.raises(OSError):
            manager.stop()
        assert manager.stop() is False
        with pytest.raises(ValueError):
            manager.close()
    assert calls == [(manager.raw_pidfd, signal.SIGTERM)] and not manager.closed
    original_signal(manager.raw_pidfd, signal.SIGTERM)  # Only explicitly disposable TEST child.
    assert manager.observe(milliseconds=5000)


def test_substituted_pidfd_rejects_before_signal_and_does_not_close_foreign_FD(managed, tmp_path):
    manager = managed["manager"]
    manager.start()
    assert manager.observe(milliseconds=5000)
    with (tmp_path / "foreign").open("w+b") as file:
        original = os.fstat(file.fileno())
        os.dup2(file.fileno(), manager.raw_pidfd)
        try:
            with pytest.raises(ValueError):
                manager.observe()
            with pytest.raises(ValueError):
                manager.stop()
            with pytest.raises(ValueError):
                manager.close()
            assert os.fstat(manager.raw_pidfd) == original
            assert os.fstat(file.fileno()) == original
        finally:
            os.dup2(manager.publisher.fd, manager.raw_pidfd)  # Same still-held own PID object only.
    assert manager.observe()


@pytest.mark.parametrize("bad", ["type", "mixed", "profile"])
def test_official_original_kubelet_parameter_rejects_mixed_modes_before_S1(
    whole, prepared, monkeypatch, capfd, bad
):
    value, write, _, _ = whole
    kwargs = dict(original_kubelet=prepared["values"]["kubelet"])
    if bad == "type":
        kwargs["original_kubelet"] = object()
    elif bad == "mixed":
        kwargs.update(
            route_directory="/tmp/TEST",
            kubelet_fd=prepared["values"]["kubelet"].fd,
            kubelet_identity=value["kubelet"]["identity"],
        )
    else:
        value["profile"] = command.WHOLE_PROFILE
    monkeypatch.setattr(command, "_configured", lambda *a, **k: pytest.fail("S1"))
    assert command.run("--serve-kubelet", write(value), **kwargs) == 1
    assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
    prepared["values"]["kubelet"].inspect()
