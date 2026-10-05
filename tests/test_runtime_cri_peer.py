"""Real proc/pidfd/Unix/ELF; shim, boot/current/native authority are fixtures."""

import json
import os
import select
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_cri as f
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent import runtime_cri_transport as ipc
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_cri import CRIInvocation
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
)
from gpu_platform_agent.scoped_runc import DirectoryPin

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
cri_elf = f.cri_elf
setup = f.setup
PYTHON = "/usr/bin/python3"  # Development venv ELF is group-writable: NOT trusted.
PARENT = """import json,subprocess,sys
for line in sys.stdin:
 v=json.loads(line)
 if v is None: break
 c=subprocess.Popen([sys.executable,'-I','-c',v['code'],*v['argv']],stdin=subprocess.DEVNULL)
 print(c.pid,flush=True)
 c.wait()
 print('done',flush=True)
"""
SLEEP = "import time; time.sleep(60)"


def line(process):
    raw = bytearray()
    while not raw.endswith(b"\n"):
        assert select.select([process.stdout], [], [], 15)[0], "fixture response timeout"
        part = os.read(process.stdout.fileno(), 1)
        assert part and len(raw) < 65536
        raw.extend(part)
    return raw.decode().strip()


@contextmanager
def shim(code=SLEEP, argv=()):
    p = subprocess.Popen(
        [PYTHON, "-I", "-c", PARENT],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    child = None
    try:
        p.stdin.write(json.dumps({"code": code, "argv": argv}) + "\n")
        p.stdin.flush()
        child = int(line(p))
        # /proc may still name the pre-exec inherited parent image/argv.
        for _ in range(200):
            raw = peer.bounded_read(f"/proc/{child}/cmdline")
            if raw == b"\x00".join(v.encode() for v in (PYTHON, "-I", "-c", code, *argv)) + b"\x00":
                break
            select.select([], [], [], 0.005)
        else:
            pytest.fail("fixture child did not exec original argv")
        yield p, child, (PYTHON, "-I", "-c", code)
    finally:
        # Only exact disposable fixture processes; never runtime/GPU cleanup.
        if child is not None:
            try:
                os.kill(child, 9)
            except ProcessLookupError:
                pass
        if p.poll() is None:
            p.stdin.write("null\n")
            p.stdin.flush()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        p.stdin.close()
        p.stdout.close()


def authorizer(h, p, prefix):
    original = peer.ShimIdentity.inspect(p.pid)
    permissions = CentralRuntimePermissions(
        h.authority,
        h.native.target,
        RuntimePermissionRemote(AuthorityRemote("allocation", "http://127.0.0.1", "fixture")),
        original.sha256,
    )
    return peer.CRIShimAuthorizer(
        original, original.executable_sha256, prefix, permissions=permissions
    )


def patch_scope(monkeypatch, h):
    # Explicit fixture boot and central API only; all process/FD reads are real.
    monkeypatch.setattr(peer, "local_boot", lambda: h.native.target.boot_id)
    monkeypatch.setattr(CentralRuntimePermissions, "authorize", lambda *a: None)
    monkeypatch.setattr(
        RuntimePermissionRemote,
        "inspect",
        lambda *a: {"permission_current": True, "ownership_current": True},
    )


@contextmanager
def scope(a, identity, h, call):
    # Direct fixture port supplies explicit kernel handle. Real IPC below gets
    # the ORIGINAL peer PID object from the accepted socket, not a numeric PID.
    with peer.ProcessHandle(peer.ShimIdentity.inspect(identity[0])) as handle:
        with a.scope(identity, h, call, peer_fd=handle.fd) as again:
            yield again


def test_real_original_pidfd_restore_is_same_incarnation_and_not_authority():
    before = len(os.listdir("/proc/self/fd"))
    with shim() as (p, child, _):
        original = peer.ShimIdentity.inspect(p.pid)
        with peer.ProcessHandle(original) as handle:
            assert not os.get_inheritable(handle.fd)
            assert handle.inspect() == original
            assert peer.ShimIdentity.inspect(child).parent_pid == p.pid
        with peer.ProcessHandle(original) as restored:
            assert restored.inspect().sha256 == original.sha256
        p.terminate()
        p.wait(timeout=5)
        with pytest.raises(peer.CRIPeerError):
            peer.ProcessHandle(original)
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize(
    "field,value",
    [
        ("pid", True),
        ("start_ticks", True),
        ("uid", -1),
        ("gid", True),
        ("boot_id", "bad"),
        ("executable_sha256", "bad"),
        ("cgroup", "/a/../b"),
        ("namespaces", ()),
    ],
)
def test_closed_identity_fields(field, value):
    with shim() as (p, _, _):
        original = peer.ShimIdentity.inspect(p.pid)
        with pytest.raises(ValueError):
            replace(original, **{field: value})


def zero_tick_PID1():
    return peer.ShimIdentity(
        1,
        0,
        0,
        "aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa",
        0,
        0,
        "a" * 64,
        "/",
        ((1, 2), (3, 4), (5, 6)),
    )


def test_zero_tick_original_root_PID1_shape_does_not_mint_a_permission():
    original = zero_tick_PID1()
    assert original.start_ticks == 0
    assert not hasattr(original, "permission_current")
    assert not hasattr(original, "allocation_id")


@pytest.mark.parametrize(
    "field,value", [("pid", 2), ("parent_pid", 1), ("uid", 1000), ("gid", 1000)]
)
def test_zero_tick_does_not_allow_another_original_process_or_role(field, value):
    with pytest.raises(peer.CRIPeerError):
        replace(zero_tick_PID1(), **{field: value})


@pytest.mark.parametrize("ticks", [-1, True, 2**64])
def test_zero_tick_PID1_still_has_strict_integer_bounds(ticks):
    with pytest.raises(peer.CRIPeerError):
        replace(zero_tick_PID1(), start_ticks=ticks)


@pytest.mark.parametrize(
    "field,value",
    [
        ("start_ticks", 1),
        ("parent_pid", 0),
        ("boot_id", "11111111-1111-4111-8111-111111111111"),
        ("executable_sha256", "a" * 64),
        ("uid", 12345),
        ("gid", 12345),
        ("cgroup", "/different"),
        ("namespaces", ((1, 1),) * 3),
    ],
)
def test_original_incarnation_drift_never_recaptured_and_no_fd_leak(field, value):
    with shim() as (p, _, _):
        original = peer.ShimIdentity.inspect(p.pid)
        before = len(os.listdir("/proc/self/fd"))
        with pytest.raises(peer.CRIPeerError):
            peer.ProcessHandle(replace(original, **{field: value}))
        assert len(os.listdir("/proc/self/fd")) == before
        with peer.ProcessHandle(original) as h:
            assert h.inspect() == original


def test_live_handle_exited_closed_and_inherited_pid_refuse(monkeypatch):
    with shim() as (_, child, _):
        original = peer.ShimIdentity.inspect(child)
        handle = peer.ProcessHandle(original)
        with monkeypatch.context() as m:
            m.setattr(peer.os, "getpid", lambda: handle.owner_pid + 1)
            with pytest.raises(peer.CRIPeerError):
                handle.inspect()
        os.kill(child, 9)
        assert select.select([handle.fd], [], [], 5)[0]
        with pytest.raises(peer.CRIPeerError):
            handle.inspect()
        handle.close()
        handle.close()
        with pytest.raises(peer.CRIPeerError):
            handle.inspect()


def test_same_original_lease_kernel_scope_and_current_permission_recheck(setup, monkeypatch):
    h = setup[0]
    patch_scope(monkeypatch, h)
    argv = f.args(h)
    with shim(argv=argv) as (p, child, prefix):
        a = authorizer(h, p, prefix)
        try:
            calls = []
            monkeypatch.setattr(a.permissions, "authorize", lambda *args: calls.append(args))
            with scope(a, (child, os.getuid(), os.getgid()), h, CRIInvocation.parse(argv)) as again:
                assert a.shim.fd is not None
                again()
            assert len(calls) == 3
            assert calls[0] == (a.shim.original.sha256, h.target_sha256, h.custody_sha256, "create")
            assert not f.calls(setup)  # Authorizing alone never executes native.
            with pytest.raises(peer.CRIPeerError):
                a((child, os.getuid(), os.getgid()), h.target_sha256, h.custody_sha256, "create")
        finally:
            a.close()


@pytest.mark.parametrize(
    "change", ["uid", "gid", "parent", "exe", "prefix", "operation", "target", "custody", "closed"]
)
def test_wrong_peer_scope_rejected_before_native(setup, monkeypatch, change):
    h = setup[0]
    patch_scope(monkeypatch, h)
    argv = f.args(h)
    with shim(argv=argv) as (p, child, prefix):
        a = authorizer(h, p, prefix)
        identity = child, os.getuid(), os.getgid()
        call = CRIInvocation.parse(argv)
        if change == "uid":
            identity = child, os.getuid() + 1, os.getgid()
        elif change == "gid":
            identity = child, os.getuid(), os.getgid() + 1
        elif change == "parent":
            identity = p.pid, os.getuid(), os.getgid()
        elif change == "exe":
            a.caller_sha256 = "a" * 64
        elif change == "prefix":
            a.argv_prefix = ("/not-installed",)
        elif change == "operation":
            call = CRIInvocation.parse(f.args(h, "kill"))
        elif change == "target":
            monkeypatch.setattr(h, "target_sha256", "a" * 64)
        elif change == "custody":
            monkeypatch.setattr(h, "custody_sha256", "a" * 64)
        elif change == "closed":
            a.close()
        try:
            with pytest.raises(peer.CRIPeerError), scope(a, identity, h, call):
                pytest.fail("wrong identity accepted")
            assert not f.calls(setup)
        finally:
            a.close()


@pytest.mark.parametrize("loss", ["child", "shim", "permission", "argv"])
def test_loss_across_current_permission_io_is_closed(setup, monkeypatch, loss):
    h = setup[0]
    patch_scope(monkeypatch, h)
    argv = f.args(h)
    with shim(argv=argv) as (p, child, prefix):
        a = authorizer(h, p, prefix)

        def revoke(*_):
            if loss == "child":
                os.kill(child, 9)
                select.select([], [], [], 0.02)
            elif loss == "shim":
                p.terminate()
                p.wait(timeout=5)
            elif loss == "permission":
                raise ValueError("sensitive credential must not escape")
            else:
                a.argv_prefix = ("/substituted",)

        monkeypatch.setattr(a.permissions, "authorize", revoke)
        try:
            with (
                pytest.raises(peer.CRIPeerError, match="^RuntimeCRIShimPeerRejected$"),
                scope(
                    a, (child, os.getuid(), os.getgid()), h, CRIInvocation.parse(argv)
                ) as recheck,
            ):
                recheck()
            assert not f.calls(setup)
        finally:
            a.close()


@pytest.mark.parametrize("response_loss", [False, True])
def test_real_unix_child_calls_original_handler_and_retains_known_after_peer_loss(
    setup, monkeypatch, tmp_path, response_loss
):
    h = setup[0]
    patch_scope(monkeypatch, h)
    directory = tmp_path / "listener"
    directory.mkdir(mode=0o700)
    path = str(directory / "ipc")
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
        listener.bind(path)
        os.chmod(path, 0o600)
        listener.listen(8)
        listener.settimeout(10)
        pins = DirectoryPin.capture(str(directory)), ipc.SocketPin.capture(path)
        # Fixture child imports explicit development paths; NOT installed code provenance.
        fixture_paths = [str(p / "src") for p in (Path(__file__).parents[1] / "packages").iterdir()]
        code = (
            "import sys,json; sys.path[:0]="
            + repr(fixture_paths + [p for p in sys.path if "site-packages" in p])
            + ";"
            "from gpu_platform_agent.runtime_cri_transport import CRIClient,SocketPin;"
            "from gpu_platform_agent.scoped_runc import DirectoryPin;"
            "print('ready',flush=True);"
            "c=CRIClient("
            + repr(path)
            + ",DirectoryPin(**"
            + repr(vars(pins[0]))
            + "),SocketPin(**"
            + repr(vars(pins[1]))
            + "),peer_uid="
            + str(os.getuid())
            + ",peer_gid="
            + str(os.getgid())
            + ");"
            "r=c.invoke(sys.argv[1:]);print(json.dumps(r[0]),flush=True)"
        )
        with shim(code, f.args(h)) as (p, child, prefix):
            assert line(p) == "ready"
            a = authorizer(h, p, prefix)
            checks = []

            def current_peer(*_):
                checks.append(1)
                if response_loss and len(checks) == 3:
                    raise ValueError("fixture peer permission revoked")

            monkeypatch.setattr(a.permissions, "authorize", current_peer)
            server = ipc.CRIServer(resolve_handler=lambda _: h, authorize=a)
            try:
                channel, _ = listener.accept()
                assert ipc.peer(channel) == (child, os.getuid(), os.getgid())
                with ThreadPoolExecutor(max_workers=1) as pool:
                    task = pool.submit(server.handle, channel)
                    if response_loss:
                        with pytest.raises(ipc.CRITransportError):
                            task.result(timeout=15)
                    else:
                        task.result(timeout=15)
                if not response_loss:
                    result = json.loads(line(p))
                    assert result["native_invoked"] and not result["settlement_authorized"]
                assert f.calls(setup) == ["create"]
                assert line(p) == "done"
                original = a.shim.original
                a.close()
                # Warm authorizer restart keeps original shim digest, no recapture.
                b = peer.CRIShimAuthorizer(
                    original, original.executable_sha256, prefix, permissions=a.permissions
                )
                b.close()
                assert h.authority.journal.state()["operations"]["create"]["exit_code"] == 0
            finally:
                a.close()


@pytest.mark.parametrize("change", ["permissions", "peer", "boot", "exe", "prefix", "relative"])
def test_installer_inputs_are_required_and_rejection_leaks_no_pidfd(setup, monkeypatch, change):
    h = setup[0]
    patch_scope(monkeypatch, h)
    with shim(argv=f.args(h)) as (p, _, prefix):
        a = authorizer(h, p, prefix)
        original, permissions = a.shim.original, a.permissions
        a.close()
        exe = original.executable_sha256
        if change == "permissions":
            permissions = None
        elif change == "peer":
            permissions.peer_sha256 = "a" * 64
        elif change == "boot":
            original = replace(original, boot_id="11111111-1111-4111-8111-111111111111")
        elif change == "exe":
            exe = "bad"
        elif change == "prefix":
            prefix = ()
        else:
            prefix = ("relative",)
        before = len(os.listdir("/proc/self/fd"))
        with pytest.raises(peer.CRIPeerError):
            peer.CRIShimAuthorizer(original, exe, prefix, permissions=permissions)
        assert len(os.listdir("/proc/self/fd")) == before


def test_real_peer_checks_serialize_competing_calls_on_original_journal(setup, monkeypatch):
    h = setup[0]
    patch_scope(monkeypatch, h)
    argv = f.args(h)
    with shim(argv=argv) as (p, child, prefix):
        a = authorizer(h, p, prefix)

        def dispatch(_):
            with scope(a, (child, os.getuid(), os.getgid()), h, CRIInvocation.parse(argv)) as again:
                result = f.invoke(h)[0]
                again()
                return result["native_invoked"]

        try:
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(dispatch, range(8)))
            assert results.count(True) == 1
            assert f.calls(setup) == ["create"]
        finally:
            a.close()


def test_socket_original_pid_object_is_not_numeric_pid_lookup(tmp_path):
    path = str(tmp_path / "peer.sock")
    code = (
        "import socket,time; s=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);"
        "s.connect(" + repr(path) + ");print('connected',flush=True);time.sleep(60)"
    )
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
        listener.bind(path)
        listener.listen(4)
        listener.settimeout(5)
        with shim(code) as (p, child, _):
            assert line(p) == "connected"
            connection, _ = listener.accept()
            with connection, peer.socket_peer_handle(connection) as fd:
                original = peer.ShimIdentity.inspect(child)
                before = len(os.listdir("/proc/self/fd"))
                with peer.ProcessHandle(original, kernel_fd=fd) as handle:
                    assert handle.inspect() == original
                assert len(os.listdir("/proc/self/fd")) == before
                # A real different live PID cannot replace the socket PID object.
                with pytest.raises(peer.CRIPeerError):
                    peer.ProcessHandle(peer.ShimIdentity.inspect(p.pid), kernel_fd=fd)
                os.kill(child, 9)
                assert select.select([fd], [], [], 5)[0]
                with pytest.raises(peer.CRIPeerError):
                    peer.ProcessHandle(original, kernel_fd=fd)
                os.fstat(fd)  # Borrowed socket handle was NOT closed by either failure.
                assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("errno", [1, 92, 95])
def test_denied_or_unsupported_socket_pid_handle_has_no_numeric_fallback(monkeypatch, errno):
    def denied(_):
        raise OSError(errno, "sensitive kernel/path detail")

    monkeypatch.setattr(peer, "_socket_pidfd", denied)
    with socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)[0] as connection:
        before = len(os.listdir("/proc/self/fd"))
        with (
            pytest.raises(peer.CRIPeerError, match="^RuntimeCRIShimPeerRejected$"),
            peer.socket_peer_handle(connection),
        ):
            pytest.fail("numeric fallback")
        assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("value", [None, True, -1])
def test_missing_kernel_peer_fd_cannot_be_a_request_flag(setup, monkeypatch, value):
    h = setup[0]
    patch_scope(monkeypatch, h)
    with shim(argv=f.args(h)) as (p, child, prefix):
        a = authorizer(h, p, prefix)
        try:
            with (
                pytest.raises(peer.CRIPeerError),
                a.scope(
                    (child, os.getuid(), os.getgid()),
                    h,
                    CRIInvocation.parse(f.args(h)),
                    peer_fd=value,
                ),
            ):
                pytest.fail("missing handle accepted")
            assert not f.calls(setup)
        finally:
            a.close()
