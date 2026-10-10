"""Signed joint journals/Unix worker/drain are real; host/native/peer positives TEST.

The original joint fixture's shim has exited. TEST held-handle/caller ports make
NO kernel authorization/actual GPU claim. Existing real-peer regression remains
independent; no dead actual shim is adopted by the production worker.
"""

import fcntl
import os
import socket
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict, replace
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import pytest
import test_runtime_cri as cri_fixture
import test_runtime_host_cri_owned as original
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent import runtime_cri_transport as ipc
from gpu_platform_agent import runtime_host_owned_cri_worker as worker
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.runtime_cri import CRIInvocation
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import digest, runtime_dispatch

target = original.target
elf = original.elf
native_setup = original.native_setup
native_os = original.native_os
head = original.head
handler_setup = original.handler_setup
gpu_setup = original.gpu_setup
image_native = original.image_native
inputs = original.inputs
prepared = original.prepared
setup = original.setup
retained = original.retained
joint = original.joint
declared = original.declared


@pytest.fixture
def ready(joint, monkeypatch, request):
    side = getattr(request, "param", "gpu")
    s = joint
    with original.original.restore(s) as owner:
        h = owner.sandbox.runtime.handler if side == "cpu" else owner.gpu.root_node.handler
        original_shim, cid = h.original_shim, h.native.target.container_id
        argv = {
            op: cri_fixture.args(h, op, log=False)
            for op in ("kill", "delete", "state", "start", "create")
        }
        record = h.authority.journal.bundle()
    port = dict(
        authenticated=True,
        scopes=0,
        restores=0,
        before_restore=lambda: None,
        held_live=True,
        hook=lambda: None,
        side=side,
    )

    class TESTHeld:
        def __init__(self, original, *, kernel_fd=None):
            self.original = original
            self.fd = os.open(os.devnull, os.O_RDONLY) if kernel_fd is None else os.dup(kernel_fd)
            self.closed = False

        def inspect(self):
            if self.closed or not port["held_live"]:
                raise ValueError("TEST original shim unavailable")
            return self.original

        def close(self):
            if not self.closed:
                self.closed = True
                os.close(self.fd)

    @contextmanager
    def TESTCaller(shim, identity, call, executable, prefix, *, peer_fd):
        def current():
            port["scopes"] += 1
            if not port["authenticated"]:
                raise ValueError("TEST kernel peer denied")
            shim.inspect()

        current()
        yield current
        current()

    restore = worker.restore_owned_host

    @contextmanager
    def restored(*args, **kwargs):
        port["restores"] += 1
        port["before_restore"]()
        with restore(*args, **kwargs) as owner:
            owner.sandbox.runtime.handler.installer.run = s["cpu"]["run"]  # TEST native only.
            yield owner

    monkeypatch.setattr(worker, "ProcessHandle", TESTHeld)
    monkeypatch.setattr(peer, "ProcessHandle", TESTHeld)
    monkeypatch.setattr(worker, "_caller_scope", TESTCaller)
    monkeypatch.setattr(peer, "_caller_scope", TESTCaller)
    monkeypatch.setattr(worker, "restore_owned_host", restored)
    held = TESTHeld(original_shim)
    kwargs = dict(
        actor=s["actor"],
        permission_remotes={r["binding"]["target_sha256"]: s["remote"] for r in s["member_refs"]},
        sandbox_permission_remote=s["cpu"]["remote"],
        clock=s["s"]["factory"]["clock"],
        expected_snapshot_sha256=digest(s["s"]["s1"].host_read()),
        container_id=cid,
        original_handle=held,
        caller_executable_sha256=original_shim.executable_sha256,
        argv_prefix=("/approved/TEST-caller",),
    )

    def build(**changes):
        return worker.JointOwnedCRIShimAuthorizer(
            s["s"]["s1"], s["s"]["host_plan"], **(kwargs | changes)
        )

    port.update(s=s, build=build, held=held, kwargs=kwargs, argv=argv, record=record)
    try:
        yield port
    finally:
        held.close()


def flocks_free(p):
    refs = [
        *p["s"]["member_refs"],
        p["s"]["s"]["s1"].host_read()["operations"]["sandbox_reference"]["response"],
    ]
    locks = [str(Path(r["directory"]) / "writer.lock") for r in refs]
    r = subprocess.run(
        [
            sys.executable,
            "-c",
            "import fcntl,os,sys\nfor p in sys.argv[1:]:\n f=os.open(p,os.O_RDWR);fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);os.close(f)",
            *locks,
        ],
        capture_output=True,
    )
    return r.returncode == 0


@contextmanager
def installed(p):
    auth = p["build"]()
    with tempfile.TemporaryDirectory(prefix="owned-native-TEST-") as directory:
        path = directory + "/ipc"
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
            listener.bind(path)
            os.chmod(path, 0o600)
            listener.listen(64)
            listener.setblocking(False)
            pin, leaf = DirectoryPin.capture(directory), ipc.SocketPin.capture(path)
            service = worker.JointOwnedCRIOwner(listener, path, pin, leaf, authorizer=auth)
            client = ipc.CRIClient(path, pin, leaf, peer_uid=os.getuid(), peer_gid=os.getgid())
            try:
                yield auth, service, client, listener
            finally:
                service.close()
                auth.close()


@contextmanager
def running(service):
    stop = Event()
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(service.run, stop)
        try:
            assert service.accept_ready.wait(5)
            yield stop, future
        finally:
            stop.set()
            future.result(timeout=20)


@pytest.mark.parametrize("ready", ["cpu", "gpu"], indirect=True)
@pytest.mark.parametrize("operation", ["kill", "delete"])
def test_actual_signed_native_effect_known_replay_and_idle_flocks_free(ready, operation):
    p = ready
    before = p["s"]["s"]["s1"].host_read()
    with installed(p) as (auth, service, client, listener):
        assert flocks_free(p)
        with running(service):
            assert flocks_free(p)  # Idle accept loop must not restore native journals.
            first, output = client.invoke(p["argv"][operation])
            assert first["native_invoked"] and first["native_exit_code"] == 0 and not output
            assert flocks_free(p)
            again, _ = client.invoke(p["argv"][operation])
            assert not again["native_invoked"] and again["native_exit_code"] == 0
        assert service.active == 0 and service.completed == 2
        assert listener.fileno() >= 0 and not p["held"].closed
    assert flocks_free(p) and not p["held"].closed
    assert p["s"]["s"]["s1"].host_read() == before
    # New worker authorizer/reader, same signed outcome; no cached launch grant.
    with installed(p) as (_, service, client, _):
        with running(service):
            third, _ = client.invoke(p["argv"][operation])
            assert not third["native_invoked"]


@pytest.mark.parametrize("bad", ["peer", "cid", "create", "start", "shim", "resolver"])
def test_rejected_call_before_any_restore_no_callback_fallback(ready, bad):
    p = ready
    auth = p["build"]()
    try:
        before = p["restores"]
        call = CRIInvocation.parse(p["argv"]["kill"])
        resolver = auth.reject_resolver
        if bad == "peer":
            p["authenticated"] = False
        elif bad == "cid":
            call = replace(call, container_id="f" * 64)
        elif bad in {"start", "create"}:
            call = CRIInvocation.parse(p["argv"][bad])
        elif bad == "shim":
            p["held_live"] = False
        else:

            def resolver(_):
                pytest.fail("external resolver used")

        with pytest.raises(ValueError):
            with auth.resolve_scope((1, 0, 0), call, resolver, peer_fd=3):
                pytest.fail("unauthenticated scope yielded")
        assert p["restores"] == before and flocks_free(p)
    finally:
        auth.close()


@pytest.mark.parametrize("side", ["cpu", "gpu"])
def test_central_revocation_after_peer_auth_denies_native_and_releases_flocks(ready, side):
    p = ready
    auth = p["build"]()
    remote = p["s"]["cpu"]["remote"] if side == "cpu" else p["s"]["remote"]
    inspect = remote.inspect
    remote.inspect = lambda *a, **kw: inspect(*a, **kw) | {"permission_current": False}
    try:
        before = p["s"]["s"]["s1"].host_read()
        with pytest.raises(ValueError):
            with auth.resolve_scope(
                (1, 0, 0), CRIInvocation.parse(p["argv"]["kill"]), auth.reject_resolver, peer_fd=3
            ):
                pytest.fail("revoked native scope yielded")
        assert p["scopes"] > 0 and flocks_free(p)
        assert p["s"]["s"]["s1"].host_read() == before
    finally:
        auth.close()


def test_native_original_Unknown_is_not_completed_or_redispatched(ready):
    p = ready
    auth = p["build"]()
    call = CRIInvocation.parse(p["argv"]["kill"])
    try:
        with auth.resolve_scope((1, 0, 0), call, auth.reject_resolver, peer_fd=3) as (h, current):
            with h.authority.lease(h.native.target, "kill") as lease:
                lease.intent()  # TEST uncertainty. Existing guard requires reconciliation.
            current()
        ref = p["s"]["member_refs"][0]
        key = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])[1]

        def history():
            with SignedDispatchJournal(
                ref["directory"], ref["binding"], key, contract=runtime_dispatch, create=False
            ) as journal:
                assert journal.state()["operations"]["kill"]["exit_code"] is None
                return deepcopy(journal.bundle())

        before = history()
        with pytest.raises(ValueError):
            with auth.resolve_scope((1, 0, 0), call, auth.reject_resolver, peer_fd=3) as (
                h,
                current,
            ):
                h.invoke("kill")  # Existing guard must reject before redispatch.
                pytest.fail("Unknown reconciliation bypassed")
        assert history() == before
        assert flocks_free(p)
    finally:
        auth.close()


@pytest.mark.parametrize("bad", ["cid", "snapshot", "handle", "prefix"])
def test_bad_operator_binding_never_creates_or_adopts(ready, bad):
    p = ready
    change = dict(
        cid=dict(container_id="f" * 64),
        snapshot=dict(expected_snapshot_sha256="f" * 64),
        handle=dict(original_handle=SimpleNamespace(inspect=lambda: p["held"].original)),
        prefix=dict(argv_prefix=("relative",)),
    )
    before = p["s"]["s"]["s1"].host_read()
    with pytest.raises(ValueError):
        p["build"](**change[bad])
    assert flocks_free(p) and p["s"]["s"]["s1"].host_read() == before


@pytest.mark.parametrize("changed", ["none", "token", "blocking", "cpu-revoked", "gpu-revoked"])
def test_official_worker_command_inherits_only_same_fds_drains_without_cleanup(
    ready, declared, monkeypatch, capfd, changed
):
    p, d = ready, declared
    assert p["s"] is d["s"]
    with tempfile.TemporaryDirectory(prefix="native-CLI-TEST-") as directory:
        path = directory + "/ipc"
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
            listener.bind(path)
            os.chmod(path, 0o600)
            listener.listen(4)
            listener.setblocking(False)
            pin, leaf = DirectoryPin.capture(directory), ipc.SocketPin.capture(path)
            n = dict(
                container_id=p["kwargs"]["container_id"],
                original_shim=asdict(p["held"].original),
                original_shim_fd=p["held"].fd,
                caller_executable_sha256=p["kwargs"]["caller_executable_sha256"],
                argv_prefix=list(p["kwargs"]["argv_prefix"]),
                listener_fd=listener.fileno(),
                path=path,
                parent_pin=asdict(pin),
                socket_pin=asdict(leaf),
                workers=1,
            )
            d["value"]["native_cri"] = n
            d["write"]()
            if changed == "blocking":
                listener.setblocking(True)  # TEST: reject, never silently fix the shared OFD.

            def serve(service, stop):
                assert flocks_free(p)
                if changed == "token":
                    d["token"].write_bytes(d["token"].read_bytes() + b" ")
                if changed in {"cpu-revoked", "gpu-revoked"}:
                    snapshot = p["s"]["s"]["s1"].host_read()
                    ref = (
                        snapshot["operations"]["sandbox_reference"]["response"]
                        if changed == "cpu-revoked"
                        else p["s"]["member_refs"][0]
                    )
                    target_sha256 = ref["binding"]["target_sha256"]

                    def revoked(query):
                        # The OFFICIAL CLI builds its own original remote.
                        # Revoke its actual TEST HTTP response, not the separate
                        # joint fixture's remote used by direct worker tests.
                        if query["reference"]["target_sha256"] == target_sha256:
                            d["port"]["permission"] = False

                    d["port"]["hook"] = revoked
                stop.set()  # TEST metadata worker stop; no native/GPU cleanup.

            monkeypatch.setattr(worker.JointOwnedCRIOwner, "run", serve)
            flags = fcntl.fcntl(listener.fileno(), fcntl.F_GETFL)
            code, out, err = original.cli.call(d, "--serve-owned-native-cri", capfd)
            if changed == "none":
                assert code == 0 and not err
                result = original.cli.json.loads(out)
                assert result["native_cri_worker"]["original_fds_preserved"]
                assert (
                    not result["physical_release_verified"] and not result["settlement_authorized"]
                )
            else:
                assert (code, out, err) == (1, "", "RuntimeHostOwnedCommandRejected\n")
            if changed in {"cpu-revoked", "gpu-revoked"}:
                assert d["port"]["permission"] is False
            assert listener.fileno() >= 0 and not p["held"].closed and flocks_free(p)
            assert fcntl.fcntl(listener.fileno(), fcntl.F_GETFL) == flags


@pytest.mark.parametrize("failure", ["lost-reply", "revoked-before-publication"])
def test_effect_receipt_survives_publication_failure_and_reopen_does_not_reexecute(
    ready, monkeypatch, failure
):
    p = ready
    send = ipc.send
    publication = worker.JointOwnedCRIShimAuthorizer.publication_scope
    remote = p["s"]["remote"]
    inspect = remote.inspect
    once = dict(armed=True)

    def failed_send(channel, value, limit, fds=()):
        if "result" in value:
            assert flocks_free(p)  # Independent process check at ACTUAL send boundary.
            if failure == "lost-reply" and once["armed"]:
                once["armed"] = False
                raise OSError("TEST ACK loss after original native receipt")
        return send(channel, value, limit, fds)

    @contextmanager
    def publishing(auth, *args, **kwargs):
        if failure == "revoked-before-publication" and once["armed"]:
            once["armed"] = False
            remote.inspect = lambda *a, **kw: inspect(*a, **kw) | {"permission_current": False}
        with publication(auth, *args, **kwargs):
            yield

    monkeypatch.setattr(ipc, "send", failed_send)
    monkeypatch.setattr(worker.JointOwnedCRIShimAuthorizer, "publication_scope", publishing)
    before = p["s"]["s"]["s1"].host_read()
    with installed(p) as (_, service, client, _):
        with running(service):
            with pytest.raises(ipc.CRITransportError):
                client.invoke(p["argv"]["kill"])
        assert service.active == 0 and flocks_free(p)
    remote.inspect = inspect
    with installed(p) as (_, service, client, _):
        with running(service):
            result, _ = client.invoke(p["argv"]["kill"])
            assert not result["native_invoked"] and result["native_exit_code"] == 0
    assert p["s"]["s"]["s1"].host_read() == before


def test_32_competing_native_requests_preserve_one_original_dispatch_and_drain(ready):
    p = ready
    with installed(p) as (_, service, client, _):
        with running(service):

            def request(_):
                try:
                    return client.invoke(p["argv"]["kill"])[0]
                except ipc.CRITransportError:
                    return None  # Original exclusive custody conflict; never retry internally.

            with ThreadPoolExecutor(max_workers=32) as pool:
                answers = list(pool.map(request, range(32)))
        assert len(answers) == 32 and service.active == 0 and 1 <= service.completed <= 32
        assert flocks_free(p)
    ref = p["s"]["member_refs"][0]
    key = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])[1]
    with SignedDispatchJournal(
        ref["directory"], ref["binding"], key, contract=runtime_dispatch, create=False
    ) as journal:
        assert journal.state()["operations"]["kill"]["exit_code"] == 0
        dispatches = [
            r
            for r in journal.bundle()["records"]
            if r["body"]["kind"] == "Dispatch" and r["body"]["payload"]["operation"] == "kill"
        ]
        assert len(dispatches) == 1


@pytest.mark.parametrize("bad", ["prefix", "foreign-parent"])
def test_real_kernel_caller_denial_before_any_native_restore(monkeypatch, bad):
    import test_runtime_cri_peer as kernel_fixture

    cid = "1" * 64
    argv = ["--root", "/TEST/root", "kill", cid, "9"]
    # Metadata-only TEST shell, never a signed/native/current positive.
    # REAL process handles and the real production caller authentication guard.
    with kernel_fixture.shim(argv=argv) as (process, child, prefix):
        with kernel_fixture.shim() as (foreign, _, _):
            original = peer.ShimIdentity.inspect(process.pid if bad == "prefix" else foreign.pid)
            with peer.ProcessHandle(original) as held:
                with peer.ProcessHandle(peer.ShimIdentity.inspect(child)) as caller:
                    auth = object.__new__(worker.JointOwnedCRIShimAuthorizer)
                    auth.current = held.inspect  # TEST metadata only, no native/current grant.
                    auth.shim, auth.cid = held, cid
                    auth.caller_sha256 = original.executable_sha256
                    auth.argv_prefix = prefix + ("foreign",) if bad == "prefix" else prefix
                    auth._restore = lambda: pytest.fail("restored before real peer authentication")
                    with pytest.raises(ValueError):
                        with auth.resolve_scope(
                            (child, os.getuid(), os.getgid()),
                            CRIInvocation.parse(argv),
                            auth.reject_resolver,
                            peer_fd=caller.fd,
                        ):
                            pytest.fail("foreign kernel caller yielded native scope")
