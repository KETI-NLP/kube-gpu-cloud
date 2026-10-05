"""Real kernel/IPC/journal; current/CRI/native/GPU authority remain fixtures."""

import os
import socket
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import uuid4

import pytest
import test_runtime_cri as f
import test_runtime_cri_peer as p
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent import runtime_cri_transport as ipc
from gpu_platform_agent.runtime_cri import CRIInvocation
from gpu_platform_evidence import canonical

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
cri_elf = f.cri_elf
setup = f.setup


@pytest.mark.parametrize(
    "change", ["uid", "gid", "parent", "container", "argv", "prefix", "permission", "closed"]
)
def test_untrusted_call_never_reaches_resolver(setup, monkeypatch, change):
    h = setup[0]
    p.patch_scope(monkeypatch, h)
    argv = f.args(h)
    original_history = canonical(h.authority.journal.state())
    with p.shim(argv=argv) as (parent, child, prefix):
        a = p.authorizer(h, parent, prefix)
        identity = (child, os.getuid(), os.getgid())
        call = CRIInvocation.parse(argv)
        if change == "uid":
            identity = (child, os.getuid() + 1, os.getgid())
        elif change == "gid":
            identity = (child, os.getuid(), os.getgid() + 1)
        elif change == "parent":
            identity = (parent.pid, os.getuid(), os.getgid())
        elif change == "container":
            call = CRIInvocation.parse([*argv[:-1], "a" * 64])
        elif change == "argv":
            call = CRIInvocation.parse(f.args(h, "start"))
        elif change == "prefix":
            a.argv_prefix = ("/not-installed",)
        elif change == "permission":
            monkeypatch.setattr(a.permissions, "authorize", deny)
        else:
            a.close()
        resolved = []
        before = len(os.listdir("/proc/self/fd"))
        try:
            with (
                peer.ProcessHandle(peer.ShimIdentity.inspect(child)) as handle,
                pytest.raises(peer.CRIPeerError, match="^RuntimeCRIShimPeerRejected$"),
                a.resolve_scope(identity, call, resolved.append, peer_fd=handle.fd),
            ):
                pytest.fail("untrusted resolver called")
            assert resolved == [] and f.calls(setup) == []
            assert canonical(h.authority.journal.state()) == original_history
            assert len(os.listdir("/proc/self/fd")) == before
        finally:
            a.close()


def deny(*_):
    raise ValueError("private credential/body/path must not escape")


@pytest.mark.parametrize(
    "loss",
    ["child", "parent", "permission", "policy", "closed", "target", "custody", "type", "error"],
)
def test_resolver_io_cannot_carry_stale_peer_or_permission_into_native(setup, monkeypatch, loss):
    h = setup[0]
    p.patch_scope(monkeypatch, h)
    original_history = canonical(h.authority.journal.state())
    with p.shim(argv=f.args(h)) as (parent, child, prefix):
        a = p.authorizer(h, parent, prefix)
        resolved = []

        def resolve(cid):
            resolved.append(cid)
            if loss == "child":
                os.kill(child, 9)
                assert p.select.select([handle.fd], [], [], 5)[0]
            elif loss == "parent":
                parent.terminate()
                parent.wait(timeout=5)
            elif loss == "permission":
                monkeypatch.setattr(a.permissions, "authorize", deny)
            elif loss == "policy":
                a.argv_prefix = ("/replacement",)
            elif loss == "closed":
                a.close()
            elif loss == "target":
                monkeypatch.setattr(h, "target_sha256", "a" * 64)
            elif loss == "custody":
                monkeypatch.setattr(h, "custody_sha256", "a" * 64)
            elif loss == "type":
                return None
            else:
                deny()
            return h

        try:
            with peer.ProcessHandle(peer.ShimIdentity.inspect(child)) as handle:
                with (
                    pytest.raises(peer.CRIPeerError, match="^RuntimeCRIShimPeerRejected$"),
                    a.resolve_scope(
                        (child, os.getuid(), os.getgid()),
                        CRIInvocation.parse(f.args(h)),
                        resolve,
                        peer_fd=handle.fd,
                    ),
                ):
                    pytest.fail("stale resolver result admitted")
            assert resolved == [h.native.target.container_id] and f.calls(setup) == []
            assert canonical(h.authority.journal.state()) == original_history
        finally:
            a.close()


def test_resolution_holds_same_lease_and_original_kernel_handles(setup, monkeypatch):
    h = setup[0]
    p.patch_scope(monkeypatch, h)
    with p.shim(argv=f.args(h)) as (parent, child, prefix):
        a = p.authorizer(h, parent, prefix)
        entered, acquired = Event(), Event()

        def writer():
            entered.set()
            with h.authority.lease(h.native.target, "state"):
                acquired.set()

        with ThreadPoolExecutor(max_workers=1) as pool:
            task = None

            def resolve(cid):
                nonlocal task
                assert cid == h.native.target.container_id
                assert a.shim.inspect().pid == parent.pid
                task = pool.submit(writer)
                assert entered.wait(5)
                assert not acquired.wait(0.05)
                return h

            try:
                with peer.ProcessHandle(peer.ShimIdentity.inspect(child)) as handle:
                    with a.resolve_scope(
                        (child, os.getuid(), os.getgid()),
                        CRIInvocation.parse(f.args(h)),
                        resolve,
                        peer_fd=handle.fd,
                    ) as (selected, again):
                        assert selected is h and not acquired.is_set()
                        assert f.invoke(h)[0]["native_invoked"]
                        again()
                        assert not acquired.is_set()
                task.result(timeout=5)
                assert acquired.is_set() and f.calls(setup) == ["create"]
            finally:
                a.close()


@pytest.mark.parametrize("revoke", ["kernel", "same-uid-stranger"])
def test_socket_server_rejects_before_lookup_and_closes_received_stdio(setup, monkeypatch, revoke):
    h = setup[0]
    p.patch_scope(monkeypatch, h)
    with p.shim(argv=f.args(h)) as (parent, _, prefix):
        a = p.authorizer(h, parent, prefix)
        if revoke == "kernel":
            monkeypatch.setattr(peer, "_socket_pidfd", deny)
        resolved = []
        server = ipc.CRIServer(resolve_handler=resolved.append, authorize=a)
        before = len(os.listdir("/proc/self/fd"))
        try:
            client, accepted = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
            with client, open(os.devnull, "rb+") as null:
                ipc.send(
                    client,
                    {"profile": ipc.PROFILE, "nonce": str(uuid4()), "argv": f.args(h)},
                    ipc.REQUEST_LIMIT,
                    (null.fileno(),) * 3,
                )
                with pytest.raises(ipc.CRITransportError, match="^RuntimeCRIOutcomeUnavailable$"):
                    server.handle(accepted)
                assert accepted.fileno() == -1
            assert resolved == [] and f.calls(setup) == []
            assert len(os.listdir("/proc/self/fd")) == before
        finally:
            a.close()


@pytest.mark.parametrize("outcome", ["Known", "Unresolved"])
def test_original_history_survives_resolver_failure_and_same_authorizer_restart(
    setup, monkeypatch, outcome
):
    h = setup[0]
    p.patch_scope(monkeypatch, h)
    if outcome == "Known":
        assert f.invoke(h)[0]["native_invoked"]
    else:
        with h.authority.lease(h.native.target, "create") as lease:
            lease.intent()
    original_history = canonical(h.authority.journal.state())
    with p.shim(argv=f.args(h)) as (parent, child, prefix):
        a = p.authorizer(h, parent, prefix)
        original, permissions = a.shim.original, a.permissions
        try:
            with peer.ProcessHandle(peer.ShimIdentity.inspect(child)) as handle:
                with (
                    pytest.raises(peer.CRIPeerError),
                    a.resolve_scope(
                        (child, os.getuid(), os.getgid()),
                        CRIInvocation.parse(f.args(h)),
                        deny,
                        peer_fd=handle.fd,
                    ),
                ):
                    pytest.fail("resolver error ignored")
            assert canonical(h.authority.journal.state()) == original_history
        finally:
            a.close()
        b = peer.CRIShimAuthorizer(
            original, original.executable_sha256, prefix, permissions=permissions
        )
        try:
            with peer.ProcessHandle(peer.ShimIdentity.inspect(child)) as handle:
                with b.resolve_scope(
                    (child, os.getuid(), os.getgid()),
                    CRIInvocation.parse(f.args(h)),
                    lambda _: h,
                    peer_fd=handle.fd,
                ) as (_, again):
                    if outcome == "Known":
                        assert not f.invoke(h)[0]["native_invoked"]
                        again()
                    else:
                        with pytest.raises(ValueError):
                            f.invoke(h)
            assert canonical(h.authority.journal.state()) == original_history
        finally:
            b.close()
