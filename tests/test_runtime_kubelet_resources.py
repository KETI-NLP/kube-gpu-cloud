"""Actual pidfd/private Unix listener/Go transport; original execution ports TEST."""

import json
import os
import socket
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path

import pytest
import test_runtime_kubelet_ingress as wire
from gpu_platform_agent import runtime_kubelet_command as module
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_kubelet_frontend import OriginalKubeletFrontend
from test_runtime_kubelet_command import (
    envelope as envelope,
)
from test_runtime_kubelet_command import (
    test_official_supervision_prepares_never_eagerly_executes_and_drains_originals as _supervision,
)
from test_runtime_kubelet_frontend import (
    bridge_binary as bridge_binary,
)
from test_runtime_kubelet_frontend import (
    coordinator as coordinator,
)
from test_runtime_kubelet_frontend import (
    declaration as declaration,
)
from test_runtime_kubelet_frontend import (
    prepared as prepared,
)
from test_runtime_kubelet_frontend import (
    target as target,
)

_capture = module.DaemonGRPCSocketPin.capture  # Original real OS reader, before TEST fixtures.


@pytest.fixture
def bound(envelope, monkeypatch):
    value, write = envelope
    value["profile"] = module.BOUND_PROFILE
    del value["kubelet"]["fd"]
    value["listener"] = dict(
        path=str(Path(value["listener"]["path"]).with_name("bound.sock")),
        parent_pin=value["listener"]["parent_pin"],
    )
    monkeypatch.setattr(module.DaemonGRPCSocketPin, "capture", _capture)
    return value, write


def custody(stack, value, write):
    guard = module._Custody(stack)
    guard.retain(write(value), 2 * 1024**2)
    guard.approve(module.identity(value["actor"]))
    return guard


def test_fdless_inspection_is_detached_metadata_without_kernel_or_socket_io(
    bound, monkeypatch, capsys
):
    value, write = bound
    path = write(value)
    expected = json.loads(json.dumps(value))
    result, *_ = module.inputs(value)
    value["frontend"]["timeout"] += 1
    assert result == expected
    monkeypatch.setattr(module, "OriginalKubeletResources", lambda *_: pytest.fail("FD provision"))
    monkeypatch.setattr(module, "_configured", lambda *_a, **_kw: pytest.fail("S1"))
    assert module.run("--inspect-kubelet", path) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["profile"] == module.BOUND_PROFILE
    assert not report["inherited_descriptors_validated"]
    assert not report["execution_authority_verified"]
    assert not report["physical_release_verified"]
    assert not report["settlement_authorized"]
    assert not os.path.lexists(expected["listener"]["path"])


@pytest.mark.parametrize(
    "change",
    [
        "kubelet_fd",
        "listener_fd",
        "socket_pin",
        "callback",
        "profile",
        "parent_mode",
        "parent_owner",
        "parent_inode",
        "boolean",
        "native_path",
        "same_actor",
        "extra",
    ],
)
def test_bound_shape_rejects_adoption_or_wrong_scope_before_resource_or_S1(
    bound, monkeypatch, capfd, change
):
    value, write = bound
    path = value["listener"]["path"]
    if change == "kubelet_fd":
        value["kubelet"]["fd"] = 3
    elif change in {"listener_fd", "socket_pin"}:
        value["listener"]["fd" if change == "listener_fd" else change] = 3
    elif change == "callback":
        value["listener"]["provider"] = "TEST fake authority must not print"
    elif change == "profile":
        value["profile"] = "unsupported"
    elif change in {"parent_mode", "parent_owner", "parent_inode", "boolean"}:
        name = {
            "parent_mode": "mode",
            "parent_owner": "owner",
            "parent_inode": "inode",
            "boolean": "inode",
        }[change]
        value["listener"]["parent_pin"][name] = {
            "parent_mode": 0o40755,
            "parent_owner": os.getuid() + 1,
            "parent_inode": 0,
            "boolean": True,
        }[change]
    elif change == "native_path":
        value["listener"]["path"] = value["startup"]["execution"]["rpc"]["path"]
    elif change == "same_actor":
        value["kubelet"]["identity"] = value["actor"]
    else:
        value["authority"] = True
    monkeypatch.setattr(module, "OriginalKubeletResources", lambda *_: pytest.fail("FD provision"))
    monkeypatch.setattr(module, "_configured", lambda *_a, **_kw: pytest.fail("S1"))
    assert module.run("--serve-kubelet", write(value)) == 1
    assert capfd.readouterr().err == "RuntimeOriginalKubeletStartupRejected\n"
    assert not os.path.lexists(path)


def test_first_listener_hands_original_descriptors_to_v1_and_close_never_unlinks_or_signals(
    bound, prepared
):
    value, write = bound
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        owner = module.OriginalKubeletResources(value, guard)
        path = value["listener"]["path"]
        inode = os.lstat(path).st_ino
        inherited = owner.inherited()
        assert inherited["profile"] == module.PROFILE
        assert inherited["kubelet"]["fd"] == owner.kubelet.fd
        assert inherited["listener"]["fd"] == owner.listener.fileno()
        assert not os.get_inheritable(owner.kubelet.fd)
        assert not os.get_inheritable(owner.listener.fileno())
        assert os.lstat(path).st_mode & 0o777 == 0o600
        owner.current()
        owner.close()
        owner.close()  # Own already-closed descriptors only; still never unlink.
        assert os.lstat(path).st_ino == inode
        with pytest.raises(OSError):
            module.OriginalKubeletResources(value, guard)
        assert os.lstat(path).st_ino == inode
    prepared["values"]["kubelet"].inspect()
    prepared["values"]["creator"].inspect()
    os.fstat(prepared["values"]["listener"].fileno())


@pytest.mark.parametrize("kind", ["file", "directory", "symlink", "socket"])
def test_any_existing_inode_is_preserved_not_adopted_or_rebound(bound, kind):
    value, write = bound
    path = Path(value["listener"]["path"])
    existing = None
    if kind == "file":
        path.write_bytes(b"OriginalUnknownMustNotBeAdopted")
    elif kind == "directory":
        path.mkdir()
    elif kind == "symlink":
        path.symlink_to("absent-original")
    else:
        existing = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        existing.bind(str(path))
    before = path.lstat()
    try:
        with ExitStack() as stack:
            guard = custody(stack, value, write)
            with pytest.raises(OSError):
                module.OriginalKubeletResources(value, guard)
        assert path.lstat() == before
        if kind == "file":
            assert path.read_bytes() == b"OriginalUnknownMustNotBeAdopted"
    finally:
        if existing is not None:
            existing.close()


@pytest.mark.parametrize("change", ["ticks", "exe", "parent_pin", "binary", "dead"])
def test_wrong_original_kernel_parent_or_ELF_rejects_before_bind(bound, prepared, change):
    value, write = bound
    if change == "ticks":
        value["kubelet"]["identity"]["start_ticks"] += 1
    elif change == "exe":
        value["kubelet"]["identity"]["executable_sha256"] = "0" * 64
    elif change == "parent_pin":
        value["listener"]["parent_pin"]["inode"] += 1
    elif change == "binary":
        value["frontend"]["binary_sha256"] = "0" * 64
    else:
        prepared["client"].terminate()  # This fixture's original disposable TEST client only.
        prepared["client"].wait(timeout=10)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        with pytest.raises(ValueError):
            module.OriginalKubeletResources(value, guard)
    assert not os.path.lexists(value["listener"]["path"])


@pytest.mark.parametrize(
    "change", ["record", "parent", "path", "descriptor", "kubelet", "listener"]
)
def test_current_resources_never_rebases_mutated_identity_or_local_pin(bound, prepared, change):
    value, write = bound
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        owner = stack.enter_context(module.OriginalKubeletResources(value, guard))
        if change == "record":
            owner.value["frontend"]["timeout"] += 1
        elif change == "parent":
            owner.parent = module.DirectoryPin(
                owner.parent.device, owner.parent.inode + 1, owner.parent.owner, owner.parent.mode
            )
        elif change == "path":
            owner.path += ".foreign"
        elif change == "descriptor":
            owner.descriptor_pin["inode"] += 1
        elif change == "kubelet":
            owner.kubelet = prepared["values"]["kubelet"]
        else:
            owner.listener = prepared["values"]["listener"]
        with pytest.raises(ValueError):
            owner.inherited()
    prepared["values"]["kubelet"].inspect()
    os.fstat(prepared["values"]["listener"].fileno())


def test_competing_first_resources_bind_once_and_never_retry_after_original_close(bound):
    value, write = bound
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        barrier = threading.Barrier(2)

        def first():
            barrier.wait(timeout=10)
            try:
                return module.OriginalKubeletResources(value, guard)
            except Exception:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            objects = list(pool.map(lambda _: first(), range(2)))
        owners = [obj for obj in objects if obj is not None]
        assert len(owners) == 1
        owners[0].current()
        owners[0].close()
        inode = os.lstat(value["listener"]["path"]).st_ino
        with pytest.raises(OSError):
            module.OriginalKubeletResources(value, guard)
        assert os.lstat(value["listener"]["path"]).st_ino == inode


@pytest.mark.parametrize(
    "change", ["input", "socket_mode", "socket_replacement", "blocking_fd", "dead_original"]
)
def test_original_custody_or_kernel_loss_after_bind_never_exports_new_wire(bound, prepared, change):
    value, write = bound
    replacement = None
    try:
        with ExitStack() as stack:
            guard = custody(stack, value, write)
            owner = stack.enter_context(module.OriginalKubeletResources(value, guard))
            path = value["listener"]["path"]
            if change == "input":
                data = dict(value, profile="TEST changed declaration")
                Path(guard.files[0][0]).write_text(json.dumps(data))
            elif change == "socket_mode":
                os.chmod(path, 0o660)
            elif change == "socket_replacement":
                os.unlink(path)  # Only this fixture's newly created disposable metadata socket.
                replacement = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                replacement.bind(path)
                os.chmod(path, 0o600)
                replacement.listen(8)
            elif change == "blocking_fd":
                os.set_blocking(owner.listener.fileno(), True)
                assert owner.listener.getblocking() is False  # Python cached flag is insufficient.
            else:
                prepared["client"].terminate()  # Only the original disposable TEST client.
                prepared["client"].wait(timeout=10)
            with pytest.raises(ValueError):
                owner.inherited()
    finally:
        if replacement is not None:
            replacement.close()


def test_failure_after_bind_preserves_partial_leaf_without_source_or_new_attempt(
    bound, monkeypatch
):
    value, write = bound
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        original = module.OriginalKubeletResources.current
        monkeypatch.setattr(
            module.OriginalKubeletResources,
            "current",
            lambda *_: (_ for _ in ()).throw(ValueError("TEST partial failure")),
        )
        with pytest.raises(ValueError, match="TEST partial failure"):
            module.OriginalKubeletResources(value, guard)
        inode = os.lstat(value["listener"]["path"]).st_ino
        monkeypatch.setattr(module.OriginalKubeletResources, "current", original)
        with pytest.raises(OSError):
            module.OriginalKubeletResources(value, guard)
        assert os.lstat(value["listener"]["path"]).st_ino == inode


@pytest.mark.parametrize(
    "failure",
    [
        None,
        "constructor",
        "runtime.start",
        "prepare",
        "frontend.construct",
        "frontend.start",
        "frontend.stop",
    ],
)
def test_bound_official_command_hands_real_FDs_to_existing_supervisor(
    bound, prepared, monkeypatch, capfd, failure
):
    _supervision(bound, prepared, monkeypatch, capfd, failure)
    assert os.path.lexists(bound[0]["listener"]["path"])


def test_new_original_listener_with_real_Go_and_same_kernel_caller_three_stages(bound, prepared):
    value, write = bound
    path = value["listener"]["path"]
    client = subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", wire.CLIENT, path],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    frontend = None
    try:
        assert wire.line(client) == "ready"
        value["kubelet"]["identity"] = asdict(ShimIdentity.inspect_kernel(client.pid))
        with ExitStack() as stack:
            guard = custody(stack, value, write)
            owner = stack.enter_context(module.OriginalKubeletResources(value, guard))
            frontend = OriginalKubeletFrontend(
                prepared["frame"],
                creator=prepared["values"]["creator"],
                kubelet=owner.kubelet,
                listener=owner.listener,
                path=path,
                parent_pin=owner.parent,
                socket_pin=owner.socket_pin,
                **value["frontend"],
            )
            frontend.start()
            for method, raw in zip(
                wire.module.METHODS[:3], wire.requests(prepared["frame"]), strict=True
            ):
                with ThreadPoolExecutor(max_workers=1) as pool:
                    serving = pool.submit(frontend.ingress.handle_once)
                    wire.send_client(client, method, raw)
                    result = json.loads(wire.line(client))
                    assert "raw" in result and serving.result(10) is True
                owner.current()
            frontend.stop()
            frontend.close()
            frontend = None
        assert os.path.lexists(path)
    finally:
        if frontend is not None:
            if frontend.child is not None:
                frontend.stop()
            frontend.close()
        if client.poll() is None:
            client.terminate()  # Original disposable TEST process, not a cluster kubelet.
        client.wait(timeout=10)
        for pipe in (client.stdin, client.stdout, client.stderr):
            pipe.close()
