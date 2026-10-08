"""Actual sealed Go exec, inherited sockets/pidfds/caps/NNP; execution TEST."""

import hashlib
import json
import os
import socket
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_runtime_kubelet_ingress as original
from gpu_platform_agent import runtime_kubelet_frontend as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin

target = original.target
declaration = original.declaration
bridge_binary = original.bridge_binary
coordinator = original.coordinator


@pytest.fixture
def prepared(coordinator, bridge_binary, tmp_path):
    frame, runtime, events, objects, port = coordinator
    frame.prepare()
    creator = KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid()))
    runtime.owner.creator = creator
    runtime.owner.creator_identity = creator.original  # TEST execution, real current creator.
    path = str(tmp_path / "original.sock")
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(path)
    os.chmod(path, 0o600)
    listener.listen(16)
    parent = DirectoryPin.capture(str(tmp_path))
    # Coordinator replaces the daemon's capture port globally; retain the
    # real inherited frontend's separate socket, not that TEST daemon pin.
    info = os.lstat(path)
    socket_pin = DaemonGRPCSocketPin(
        info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode
    )
    client = subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", original.CLIENT, path],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    kubelet = frontend = None
    try:
        assert original.line(client) == "ready"
        kubelet = KernelProcessHandle(ShimIdentity.inspect_kernel(client.pid))
        values = dict(
            creator=creator,
            kubelet=kubelet,
            binary=str(bridge_binary),
            binary_sha256=hashlib.sha256(bridge_binary.read_bytes()).hexdigest(),
            listener=listener,
            path=path,
            parent_pin=parent,
            socket_pin=socket_pin,
            timeout=5,
        )
        frontend = module.OriginalKubeletFrontend(frame, **values)

        def query(method, raw):
            with ThreadPoolExecutor(max_workers=1) as pool:
                serving = pool.submit(frontend.ingress.handle_once)
                original.send_client(client, method, raw)
                result = json.loads(original.line(client))
                assert serving.result(10) is ("raw" in result)
                return result

        yield dict(
            frontend=frontend,
            frame=frame,
            events=events,
            objects=objects,
            port=port,
            values=values,
            client=client,
            query=query,
        )
    finally:
        if frontend is not None:
            if frontend.child is not None and frontend.raw_pidfd is not None:
                if frontend.child.poll() is None:
                    frontend.stop()
                frontend.close()
            elif frontend.child is None:
                frontend.close()
            else:
                frontend.child.wait(timeout=10)  # Bootstrap EOF if pidfd capture failed.
                frontend.close()
        if client.poll() is None:
            client.terminate()  # Only this fixture's original disposable TEST client.
        client.wait(timeout=10)
        for pipe in (client.stdin, client.stdout, client.stderr):
            pipe.close()
        if kubelet is not None:
            kubelet.close()
        creator.close()
        listener.close()


def test_product_launcher_real_sealed_child_caps_nnp_and_three_original_stages(prepared):
    s = prepared
    owner = s["frontend"]
    before = module.envelope(os.getpid())
    ingress = owner.start()
    assert owner.ingress is ingress and s["frame"].kubelet_ingress is ingress
    child = module.envelope(owner.child.pid)
    assert all(child[k] == 0 for k in (b"CapEff", b"CapPrm", b"CapInh", b"CapAmb"))
    assert child[b"NoNewPrivs"] == 1 and child[b"CapBnd"] == before[b"CapBnd"]
    assert module.envelope(os.getpid()) == before
    for method, raw in zip(original.module.METHODS[:3], original.requests(s["frame"]), strict=True):
        assert "raw" in s["query"](method, raw)
    effects = [e for e in s["events"] if e.endswith(".run")]
    for method, raw in zip(original.module.METHODS[:3], original.requests(s["frame"]), strict=True):
        assert "raw" in s["query"](method, raw)
    assert effects == [e for e in s["events"] if e.endswith(".run")]
    owner.current()
    with pytest.raises(module.KubeletFrontendError):
        owner.start()
    assert s["frame"].status()["execution_authority_verified"] is False


def test_competing_start_spawns_exactly_one_original_child(prepared):
    owner = prepared["frontend"]

    def start():
        try:
            return owner.start()
        except module.KubeletFrontendError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: start(), range(2)))
    assert sum(r is owner.ingress for r in results) == 1
    assert results.count(None) == 1 and owner.child is owner.spawned_child
    assert not any(e.endswith(".run") for e in prepared["events"])


@pytest.mark.parametrize("change", ["listener", "kubelet", "policy", "channel"])
def test_lost_original_input_denies_current_but_original_child_can_drain(prepared, change):
    owner = prepared["frontend"]
    owner.start()
    before = list(prepared["events"])
    if change == "listener":
        os.unlink(owner.path)
    elif change == "kubelet":
        prepared["client"].terminate()
        prepared["client"].wait(timeout=10)
    elif change == "policy":
        owner.timeout += 1
    else:
        owner.channel.close()
    with pytest.raises(module.KubeletFrontendError):
        owner.current()
    owner.stop()
    owner.close()
    assert prepared["events"] == before
    with pytest.raises(module.KubeletFrontendError):
        owner.start()


def test_reject_child_privilege_envelope_before_ingress_bind(prepared, monkeypatch):
    owner = prepared["frontend"]
    real = module.envelope

    def envelope(pid):
        result = real(pid)
        if pid != os.getpid():
            result[b"NoNewPrivs"] = 0  # TEST corruption; actual child is still reduced.
        return result

    monkeypatch.setattr(module, "envelope", envelope)
    with pytest.raises(module.KubeletFrontendError):
        owner.start()
    assert prepared["frame"].kubelet_ingress is None and owner.attempted
    owner.stop()


def test_partial_startup_marker_never_blocks_unbounded_read(prepared, monkeypatch):
    owner = prepared["frontend"]
    real_read, real_select = module.os.read, module.select.select
    supplied = []

    def read(fd, count):
        if owner.child is not None and fd == owner.child.stdout.fileno():
            supplied.append(True)
            return b"original-"
        return real_read(fd, count)

    def select(reads, writes, errors, timeout):
        if supplied and reads == [owner.child.stdout]:
            return [], [], []  # TEST readiness timeout after a partial marker.
        return real_select(reads, writes, errors, timeout)

    monkeypatch.setattr(module.os, "read", read)
    monkeypatch.setattr(module.select, "select", select)
    with pytest.raises(module.KubeletFrontendError):
        owner.start()
    assert supplied == [True] and prepared["frame"].kubelet_ingress is None
    owner.stop()


def test_stop_then_close_drains_inflight_original_io_without_native_cleanup(prepared):
    owner, frame = prepared["frontend"], prepared["frame"]
    owner.start()
    entered, release, closed = threading.Event(), threading.Event(), threading.Event()
    original_run = prepared["port"].run

    def held(port):
        if port.name == "sandbox-rpc":
            entered.set()
            assert release.wait(10)
        return original_run(port)

    prepared["port"].run = held
    with ThreadPoolExecutor(max_workers=2) as pool:
        dispatch = pool.submit(
            owner.ingress.dispatch, original.module.METHODS[0], original.requests(frame)[0]
        )
        assert entered.wait(5)
        owner.stop()  # Metadata helper only, while the original native call is pending.

        def close():
            owner.close()
            closed.set()

        closing = pool.submit(close)
        try:
            assert not closed.wait(0.05)
        finally:
            release.set()
        with pytest.raises(original.module.KubeletIngressError):
            dispatch.result(10)  # Lost frontend/current AFTER effect is not zero-effect proof.
        closing.result(10)
    assert prepared["events"].count("sandbox-rpc.run") == 1
    assert owner.closed and not frame.closed and not frame.source.closed
    assert not any(e.endswith(".close") for e in prepared["events"])


def test_frontend_stop_closes_only_child_not_borrowed_handles_native_or_socket(prepared):
    s = prepared
    owner = s["frontend"]
    owner.start()
    before = list(s["events"])
    s["frame"].source.current = lambda: (_ for _ in ()).throw(ValueError("TEST revoked"))
    owner.current()  # Metadata/Owned transport needs no vanished NewAdmission.
    with pytest.raises(module.KubeletFrontendError):
        owner.close()  # Do not close a running original child behind its lifetime.
    owner.stop()
    owner.close()
    assert s["events"] == before and owner.closed
    assert owner.creator.inspect() == owner.original
    assert owner.kubelet.inspect() == owner.kubelet_identity
    assert owner.listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1


@pytest.mark.parametrize("change", ["binary", "path", "creator", "kubelet", "timeout"])
def test_bad_installer_inputs_before_child_or_ingress(prepared, change):
    s = prepared
    value = dict(s["values"])
    if change == "binary":
        value["binary_sha256"] = "0" * 64
    elif change == "path":
        value["path"] += ".foreign"
    elif change == "creator":
        value["creator"] = value["kubelet"]
    elif change == "kubelet":
        value["kubelet"] = value["creator"]
    else:
        value["timeout"] = 31
    bad = None
    try:
        bad = module.OriginalKubeletFrontend(s["frame"], **value)
        with pytest.raises(module.KubeletFrontendError):
            bad.start()
        assert bad.child is None and not bad.attempted
    except module.KubeletFrontendError:
        assert change != "binary"
    finally:
        if bad is not None:
            bad.close()
    assert s["frame"].kubelet_ingress is None


def test_failed_original_pidfd_capture_never_releases_bootstrap_or_respawns(prepared, monkeypatch):
    owner = prepared["frontend"]
    monkeypatch.setattr(
        module.os, "pidfd_open", lambda *_: (_ for _ in ()).throw(OSError("TEST pidfd"))
    )
    with pytest.raises(module.KubeletFrontendError):
        owner.start()
    owner.child.wait(timeout=10)
    owner.stop()  # EOF-only reap; no numeric PID signal fallback.
    assert owner.attempted and owner.frontend is None and prepared["frame"].kubelet_ingress is None
    with pytest.raises(module.KubeletFrontendError):
        owner.start()
