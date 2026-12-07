"""Real Unix/pidfd/Go first-listener flow; execution/source/accounting ports TEST."""

import base64
import fcntl
import json
import os
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import asdict

import grpc
import pytest
import test_runtime_kubelet_ingress as wire
import test_runtime_kubelet_queries as queries
from gpu_platform_agent import runtime_kubelet_command as module
from gpu_platform_agent import runtime_kubelet_domains as domains
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_kubelet_frontend import OriginalKubeletFrontend
from gpu_platform_evidence import runtime_cri_packets
from test_runtime_kubelet_command import (
    test_official_supervision_prepares_never_eagerly_executes_and_drains_originals as supervise,
)
from test_runtime_kubelet_resources import (
    bound as bound,
)
from test_runtime_kubelet_resources import (
    bridge_binary as bridge_binary,
)
from test_runtime_kubelet_resources import (
    coordinator as coordinator,
)
from test_runtime_kubelet_resources import (
    custody,
)
from test_runtime_kubelet_resources import (
    declaration as declaration,
)
from test_runtime_kubelet_resources import (
    envelope as envelope,
)
from test_runtime_kubelet_resources import (
    prepared as prepared,
)
from test_runtime_kubelet_resources import (
    target as target,
)


@pytest.fixture
def whole(bound, tmp_path):
    value, write = bound
    calls = []

    class Backend(grpc.GenericRpcHandler):
        def service(self, details):
            def invoke(raw, context):
                calls.append((details.method, raw))
                return b"TEST-original-primary"

            return grpc.unary_unary_rpc_method_handler(
                invoke, request_deserializer=lambda raw: raw, response_serializer=lambda raw: raw
            )

    server = grpc.server(ThreadPoolExecutor(max_workers=2))
    server.add_generic_rpc_handlers((Backend(),))
    origin = tmp_path / "primary"
    origin.mkdir(mode=0o700)
    path = str(origin / "primary.sock")
    assert server.add_insecure_port("unix:" + path)
    server.start()
    os.chmod(path, 0o660)
    channel = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    handle = None
    try:
        channel.connect(path)
        channel.setblocking(False)  # TEST owns the original FD; product may not change flags.
        handle = KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid()))
        info = os.fstat(channel.fileno())
        value["profile"] = module.WHOLE_BOUND_PROFILE
        value["primary"] = dict(
            fd=channel.fileno(),
            peer_fd=handle.fd,
            identity=asdict(handle.original),
            descriptor_pin=dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode),
        )
        yield value, write, (channel, handle), calls
    finally:
        channel.close()
        if handle is not None:
            handle.close()
        server.stop(0).wait(5)


def test_inspection_never_uses_descriptors_or_provisions_first_leaf(whole, monkeypatch, capfd):
    value, write, _, _ = whole
    value["primary"]["fd"], value["primary"]["peer_fd"] = 900000, 900001
    monkeypatch.setattr(module, "OriginalKubeletResources", lambda *a, **k: pytest.fail("bind"))
    monkeypatch.setattr(module, "KernelProcessHandle", lambda *a, **k: pytest.fail("pidfd"))
    monkeypatch.setattr(module, "_configured", lambda *a, **k: pytest.fail("S1"))
    assert module.run("--inspect-kubelet", write(value)) == 0
    report = json.loads(capfd.readouterr().out)
    assert report["profile"] == module.WHOLE_BOUND_PROFILE
    assert all(
        not report[k]
        for k in (
            "inherited_descriptors_validated",
            "execution_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    assert not os.path.lexists(value["listener"]["path"])


@pytest.mark.parametrize(
    "change",
    [
        "no_primary",
        "callback",
        "duplicate",
        "boolean",
        "peer_kubelet",
        "peer_boot",
        "peer_uid",
        "peer_gid",
        "kubelet_fd",
        "listener_fd",
        "socket_pin",
        "authority",
        "closed",
        "closed_peer",
        "blocking",
        "wrong_inode",
        "wrong_start",
        "wrong_exe",
        "wrong_peer_fd",
        "listener_as_primary",
    ],
)
def test_bad_whole_original_rejects_before_bind_or_writable_S1(
    whole, prepared, monkeypatch, capfd, change
):
    value, write, (channel, handle), calls = whole
    p = value["primary"]
    if change == "no_primary":
        del value["primary"]
    elif change in {"callback", "authority"}:
        p[change] = "TEST private must not print"
    elif change == "duplicate":
        p["peer_fd"] = p["fd"]
    elif change == "boolean":
        p["fd"] = True
    elif change == "peer_kubelet":
        p["identity"] = value["kubelet"]["identity"]
    elif change in {"peer_boot", "peer_uid", "peer_gid", "wrong_start", "wrong_exe"}:
        key = {
            "peer_boot": "boot_id",
            "peer_uid": "uid",
            "peer_gid": "gid",
            "wrong_start": "start_ticks",
            "wrong_exe": "executable_sha256",
        }[change]
        p["identity"][key] = (
            "0" * 64
            if change == "wrong_exe"
            else (
                "00000000-0000-4000-8000-000000000000"
                if change == "peer_boot"
                else p["identity"][key] + 1
            )
        )
    elif change == "kubelet_fd":
        value["kubelet"]["fd"] = prepared["values"]["kubelet"].fd
    elif change in {"listener_fd", "socket_pin"}:
        value["listener"]["fd" if change == "listener_fd" else change] = 3
    elif change == "closed":
        channel.close()
    elif change == "closed_peer":
        handle.close()
    elif change == "blocking":
        channel.setblocking(True)
    elif change == "wrong_inode":
        p["descriptor_pin"]["inode"] += 1
    elif change == "wrong_peer_fd":
        p["peer_fd"] = prepared["values"]["kubelet"].fd
    else:
        p["fd"] = prepared["values"]["listener"].fileno()
    monkeypatch.setattr(module, "_configured", lambda *a, **k: pytest.fail("S1"))
    assert module.run("--serve-kubelet", write(value)) == 1
    output = capfd.readouterr()
    assert output.err == "RuntimeOriginalKubeletStartupRejected\n" and not output.out
    assert not os.path.lexists(value["listener"]["path"]) and not calls
    prepared["values"]["kubelet"].inspect()


def test_v4_exports_v3_borrows_same_primary_and_never_adopts_restart_leaf(whole, prepared):
    value, write, primary, calls = whole
    channel, handle = primary
    flags = fcntl.fcntl(channel, fcntl.F_GETFL)
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        owner = module.OriginalKubeletResources(value, guard, primary=primary)
        inherited = owner.inherited()
        assert inherited["profile"] == module.WHOLE_PROFILE
        assert module.canonical(inherited["primary"]) == module.canonical(value["primary"])
        assert (
            len(
                {
                    inherited["primary"]["fd"],
                    inherited["primary"]["peer_fd"],
                    inherited["listener"]["fd"],
                    inherited["kubelet"]["fd"],
                }
            )
            == 4
        )
        assert not os.get_inheritable(owner.listener.fileno())
        assert not os.get_inheritable(owner.kubelet.fd)
        leaf = os.lstat(owner.path)
        owner.close()
        owner.close()
        assert os.lstat(owner.path) == leaf
        with pytest.raises(OSError):
            module.OriginalKubeletResources(value, guard, primary=primary)
    assert fcntl.fcntl(channel, fcntl.F_GETFL) == flags and channel.getpeername()
    handle.inspect()
    prepared["values"]["kubelet"].inspect()
    assert not calls


@pytest.mark.parametrize(
    "change", ["blocking", "channel_closed", "peer_closed", "value", "body", "pair"]
)
def test_late_original_change_is_denial_without_reconnect_or_unlink(whole, change):
    value, write, primary, calls = whole
    with ExitStack() as stack:
        guard = custody(stack, value, write)
        owner = stack.enter_context(module.OriginalKubeletResources(value, guard, primary=primary))
        inode = os.lstat(owner.path).st_ino
        if change == "blocking":
            primary[0].setblocking(True)
        elif change == "channel_closed":
            primary[0].close()
        elif change == "peer_closed":
            primary[1].close()
        elif change == "value":
            owner.value["primary"]["descriptor_pin"]["inode"] += 1
        elif change == "body":
            value["frontend"]["timeout"] += 1
            write(value)
        else:
            owner.primary = (primary[0], object())
        with pytest.raises((ValueError, OSError)):
            owner.current()
        with pytest.raises((ValueError, OSError)):
            owner.inherited()
        assert os.lstat(owner.path).st_ino == inode and not calls


def test_two_whole_provisions_bind_once_and_preserve_original_pair(whole):
    value, write, primary, calls = whole
    with ExitStack() as stack:
        guard = custody(stack, value, write)

        def bind():
            try:
                return module.OriginalKubeletResources(value, guard, primary=primary)
            except OSError:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            owners = list(pool.map(lambda _: bind(), range(2)))
        winner = [o for o in owners if o is not None]
        assert len(winner) == 1
        winner[0].current()
        winner[0].close()
    primary[1].inspect()
    assert primary[0].getpeername() and not calls


@pytest.mark.parametrize("kind", ["file", "directory", "symlink", "socket"])
def test_existing_whole_leaf_preserved_without_adoption_or_primary_io(whole, kind):
    value, write, primary, calls = whole
    path = value["listener"]["path"]
    existing = None
    if kind == "file":
        with open(path, "xb") as output:
            output.write(b"TEST-original-unknown")
    elif kind == "directory":
        os.mkdir(path)
    elif kind == "symlink":
        os.symlink("TEST-absent", path)
    else:
        existing = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        existing.bind(path)
    before = os.lstat(path)
    try:
        with ExitStack() as stack:
            guard = custody(stack, value, write)
            with pytest.raises(OSError):
                module.OriginalKubeletResources(value, guard, primary=primary)
        assert os.lstat(path) == before and not calls
        primary[1].inspect()
        assert primary[0].getpeername()
    finally:
        if existing is not None:
            existing.close()


def test_original_primary_peer_exit_is_denial_not_recaptured_or_reconnected(whole, tmp_path):
    value, write, _, _ = whole
    path = str(tmp_path / "peer.sock")
    peer = subprocess.Popen(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            "import socket,sys; s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); "
            "s.bind(sys.argv[1]); s.listen(); print('ready',flush=True); "
            "c,_=s.accept(); sys.stdin.readline()",
            path,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        assert wire.line(peer) == "ready"
        with ExitStack() as stack:
            channel = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_STREAM))
            channel.connect(path)
            channel.setblocking(False)
            handle = stack.enter_context(KernelProcessHandle(ShimIdentity.inspect_kernel(peer.pid)))
            pin = module.primary_pin((channel, handle))
            value["primary"] = dict(
                fd=channel.fileno(),
                peer_fd=handle.fd,
                identity=asdict(handle.original),
                descriptor_pin=dict(device=pin[1], inode=pin[2], mode=pin[3]),
            )
            guard = custody(stack, value, write)
            owner = stack.enter_context(
                module.OriginalKubeletResources(value, guard, primary=(channel, handle))
            )
            inode = os.lstat(owner.path).st_ino
            peer.stdin.write(b"exit\n")
            peer.stdin.flush()
            peer.wait(timeout=10)
            with pytest.raises(ValueError):
                owner.current()
            with pytest.raises(ValueError):
                owner.inherited()
            assert os.lstat(owner.path).st_ino == inode
    finally:
        if peer.poll() is None:
            peer.terminate()  # This test's exact original disposable peer, not containerd.
        peer.wait(timeout=10)
        for pipe in (peer.stdin, peer.stdout, peer.stderr):
            pipe.close()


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
def test_official_whole_supervisor_uses_first_listener_and_drains_owned_only(
    whole, prepared, monkeypatch, capfd, failure
):
    value, write, primary, calls = whole
    # Existing supervisor TEST port checks order/failure/uncertain retention;
    # additionally inspect its whole borrowed descriptors, without replacing guards.
    original_setattr = monkeypatch.setattr

    def setattr_checked(obj, name, replacement, *args, **kwargs):
        if obj is module and name == "OriginalKubeletFrontend":
            port = replacement

            def checked(*a, **kw):
                pair = kw["primary"]
                assert module.primary_pin(pair)[1:] == module.primary_pin(primary)[1:]
                assert pair[0].fileno() != primary[0].fileno()
                assert pair[1].fd != primary[1].fd
                return port(*a, **kw)

            replacement = checked
        return original_setattr(obj, name, replacement, *args, **kwargs)

    monkeypatch.setattr = setattr_checked
    try:
        supervise((value, write), prepared, monkeypatch, capfd, failure)
    finally:
        monkeypatch.setattr = original_setattr
    assert os.path.lexists(value["listener"]["path"]) and not calls
    primary[1].inspect()
    assert primary[0].getpeername()


@pytest.mark.parametrize("prebound", [False, True])
def test_new_whole_listener_real_Go_primary_and_scoped_restart_no_fallback(
    whole, prepared, monkeypatch, prebound
):
    value, write, primary, calls = whole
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
        snapshot = domains.DomainScope(queries.scope(prepared["frame"].value))
        monkeypatch.setattr(domains, "snapshot", lambda *a, **kw: (snapshot, ("TEST-graph",)))
        with ExitStack() as stack:
            guard = custody(stack, value, write)
            request = b"\x0a\x02v1"
            declaration = value["listener"]
            inherited = None
            if prebound:
                original = module.OriginalRouteListener(stack, declaration)
                inherited = original.inherited(declaration)
                wire.send_client(client, "/runtime.v1.RuntimeService/Version", request)
            owner = stack.enter_context(
                module.OriginalKubeletResources(
                    value, guard, primary=primary, route_listener=inherited
                )
            )
            frontend = OriginalKubeletFrontend(
                prepared["frame"],
                creator=prepared["values"]["creator"],
                kubelet=owner.kubelet,
                listener=owner.listener,
                path=path,
                parent_pin=owner.parent,
                socket_pin=owner.socket_pin,
                primary=primary,
                **value["frontend"],
            )
            ingress = frontend.start()

            def query(method, raw):
                with ThreadPoolExecutor(max_workers=1) as pool:
                    serving = pool.submit(ingress.handle_whole_once)
                    wire.send_client(client, method, raw)
                    result = json.loads(wire.line(client))
                    return result, serving.result(15)

            if prebound:
                code = ingress.handle_whole_once()
                result = json.loads(wire.line(client))
            else:
                result, code = query("/runtime.v1.RuntimeService/Version", request)
            assert code == runtime_cri_packets.PRIMARY
            assert base64.b64decode(result["raw"]) == b"TEST-original-primary"
            assert calls == [("/runtime.v1.RuntimeService/Version", request)]
            for repeat in range(2):
                before = [e for e in prepared["events"] if e.endswith(".run")]
                if repeat:
                    prepared["frame"].restart_workers()
                for method, raw in zip(
                    wire.module.METHODS[:3], wire.requests(prepared["frame"]), strict=True
                ):
                    result, code = query(method, raw)
                    assert "raw" in result and code == 0
                    owner.current()
                if repeat:
                    assert before == [e for e in prepared["events"] if e.endswith(".run")]
            assert len(calls) == 1
            frontend.stop()
            frontend.close()
            frontend = None
        assert os.path.lexists(path)
        primary[1].inspect()
        assert primary[0].getpeername()
    finally:
        if frontend is not None:
            if frontend.child is not None:
                frontend.stop()
            frontend.close()
        if client.poll() is None:
            client.terminate()  # Disposable original TEST process, never a cluster kubelet.
        client.wait(timeout=10)
        for pipe in (client.stdin, client.stdout, client.stderr):
            pipe.close()
