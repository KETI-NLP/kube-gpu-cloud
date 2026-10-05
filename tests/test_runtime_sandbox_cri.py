"""Real CPU ELF/CRI/SCM_RIGHTS/pidfd/journal, NOT runc or GPU authority.

Central/TLS/native current/boot/network/image policy are explicit fixtures.
No native container, OS deadline provider, owner installer or pilot is installed.
"""

import json
import multiprocessing
import os
import socket
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace

import pytest
import test_runtime_cri as cri_f
import test_runtime_cri_peer as peer_f
import test_runtime_sandbox_execution as f
from gpu_platform_agent import runtime_cri as cri
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent import runtime_cri_transport as ipc
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_handler import RuntimeHandlerError, SandboxRuntimeHandler
from gpu_platform_agent.scoped_runc import ScopedRunc
from gpu_platform_evidence import canonical
from test_workload_compiler import NOW

target = f.target
elf = cri_f.cri_elf


@pytest.fixture
def setup(target, tmp_path, elf, monkeypatch):
    options = cri.CRINativeOptions("/run/containerd/runc/k8s.io")
    fixture = f.setup.__wrapped__(target, tmp_path, elf, cri_options=options)
    s = next(fixture)
    s["unbound_GPU_fixture_target"] = target
    # The kernel process/FD checks are real. This explicit simulated boot is
    # NOT a native source/deadline/allocation authority or actual Pod identity.
    monkeypatch.setattr(peer, "local_boot", lambda: s["target"].member.boot_id)
    s["handler"] = SandboxRuntimeHandler(
        s["authority"], s["adapter"], peer.ShimIdentity.inspect(os.getpid()), clock=lambda: NOW
    )
    try:
        yield s
    finally:
        s["authority"].close()
        fixture.close()


def invoke(s, operation="create"):
    return cri.invoke(cri_f.args(s["handler"], operation), resolve_handler=lambda _: s["handler"])


def reopened(s, original=None):
    before = s["authority"].journal.bundle()
    s["authority"].close()
    s["authority"] = RuntimeDispatchAuthority(
        s["authority"].journal.directory,
        s["target"],
        s["adapter"].custody_sha256,
        s["key"],
        current_reader=lambda *_: s["state"][0],
        sandbox_preparation=s["original"],
    )
    s["adapter"] = ScopedRunc(s["target"], authority=s["authority"], **s["options"])
    s["handler"] = SandboxRuntimeHandler(
        s["authority"],
        s["adapter"],
        original or peer.ShimIdentity.inspect(os.getpid()),
        clock=lambda: NOW,
    )
    assert s["authority"].journal.bundle() == before


@contextmanager
def original_caller(s, argv=None):
    args = cri_f.args(s["handler"]) if argv is None else argv
    with peer_f.shim(argv=args) as (process, child, prefix):
        original = peer.ShimIdentity.inspect(process.pid)
        s["handler"] = SandboxRuntimeHandler(
            s["authority"], s["adapter"], original, clock=lambda: NOW
        )
        with peer.ProcessHandle(original) as held:
            authorizer = peer.SandboxCRIShimAuthorizer(
                s["handler"], original.executable_sha256, prefix, original_handle=held
            )
            try:
                yield authorizer, (child, os.getuid(), os.getgid()), args, held
            finally:
                authorizer.close()
                assert held.inspect() == original  # Our duplicate only was closed.


@contextmanager
def scope(authorizer, identity, argv, resolver=None, *, kernel_pid=None):
    with peer.ProcessHandle(peer.ShimIdentity.inspect(kernel_pid or identity[0])) as kernel:
        with authorizer.resolve_scope(
            identity,
            cri.CRIInvocation.parse(argv),
            resolver or (lambda _: authorizer.handler),
            peer_fd=kernel.fd,
        ) as resolved:
            yield resolved


def test_CPU_CRI_create_start_state_and_known_journal_reopen_without_gpu(setup):
    s = setup
    assert invoke(s)[0]["native_invoked"]
    assert not invoke(s)[0]["native_invoked"]
    reopened(s)
    assert not invoke(s)[0]["native_invoked"]
    assert invoke(s, "start")[0]["native_invoked"]
    (s["root"] / "state-output").write_bytes(
        canonical(
            {
                "id": s["target"].container_id,
                "bundle": str(s["bundle"]),
                "status": "created",
                "pid": 12345,
                "annotations": {"PRIVATE": "excluded"},
            }
        )
    )
    result, output = invoke(s, "state")
    assert json.loads(output)["pid"] == 12345 and b"PRIVATE" not in output
    assert all(result[k] is False for k in result if k.endswith(("_verified", "_authorized")))
    assert f.native_fixture.calls(s["root"]) == ["create", "start", "state"]
    assert not s["authority"].journal.state().get("allocation_snapshots", [])


@pytest.mark.parametrize(
    "field",
    [
        "permission_current",
        "ownership_current",
        "source_current",
        "independent_deadline_current",
        "launch_fenced",
    ],
)
def test_CPU_current_denies_before_installed_resolver_or_intent(setup, field):
    s = setup
    with original_caller(s) as (authorizer, identity, argv, _):
        s["state"][0] = replace(s["state"][0], **{field: field == "launch_fenced"})
        calls = []
        with (
            pytest.raises(peer.CRIPeerError),
            scope(authorizer, identity, argv, lambda _: calls.append(1)),
        ):
            pytest.fail("denied current reached resolver")
        assert not calls and s["authority"].journal.state()["sequence"] == 0
        assert f.native_fixture.calls(s["root"]) == []


@pytest.mark.parametrize("bad", ["parent", "exe", "argv", "kernel", "resolver", "target"])
def test_CPU_original_caller_and_handler_identity_cannot_be_adopted(setup, bad):
    s = setup
    with original_caller(s) as (authorizer, identity, argv, held):
        calls = []
        kernel_pid = None
        if bad == "parent":
            identity = (os.getpid(), os.getuid(), os.getgid())
        elif bad == "exe":
            authorizer.caller_sha256 = "0" * 64
        elif bad == "argv":
            argv = [*argv[:-1], "f" * 64]
        elif bad == "kernel":
            kernel_pid = held.original.pid
        elif bad == "target":
            authorizer.handler.target_sha256 = "0" * 64

        def resolver(_):
            calls.append(1)
            return object() if bad == "resolver" else s["handler"]

        with (
            pytest.raises(peer.CRIPeerError),
            scope(authorizer, identity, argv, resolver, kernel_pid=kernel_pid),
        ):
            pytest.fail("foreign caller or custody accepted")
        assert calls == ([1] if bad == "resolver" else [])
        assert f.native_fixture.calls(s["root"]) == []
        assert s["authority"].journal.state()["sequence"] == 0


def test_CPU_32_original_callers_one_existing_signed_dispatch_effect(setup):
    s = setup
    with original_caller(s) as (authorizer, identity, argv, _):
        barrier = threading.Barrier(32)

        def dispatch(_):
            barrier.wait()
            with scope(authorizer, identity, argv) as (handler, current):
                result = cri.invoke(argv, resolve_handler=lambda _: handler)[0]
                current()
                return result["native_invoked"]

        with ThreadPoolExecutor(max_workers=32) as pool:
            assert list(pool.map(dispatch, range(32))).count(True) == 1
        assert f.native_fixture.calls(s["root"]) == ["create"]


def test_CPU_new_call_cannot_downgrade_current_after_its_own_known_receipt(setup):
    s = setup
    with original_caller(s) as (authorizer, identity, argv, _):
        with pytest.raises(peer.CRIPeerError):
            with scope(authorizer, identity, argv) as (handler, _):
                assert cri.invoke(argv, resolve_handler=lambda _: handler)[0]["native_invoked"]
                s["state"][0] = replace(s["state"][0], source_current=False)
        # Post-effect loss invalidates this response, not the retained Known.
        assert s["authority"].journal.state()["operations"]["create"]["exit_code"] == 0
        s["original"].lost = True
        with scope(authorizer, identity, argv) as (handler, _):
            assert not cri.invoke(argv, resolve_handler=lambda _: handler)[0]["native_invoked"]
        assert f.native_fixture.calls(s["root"]) == ["create"]


@pytest.mark.parametrize(
    "field",
    [
        "permission_current",
        "ownership_current",
        "source_current",
        "independent_deadline_current",
        "launch_fenced",
    ],
)
def test_CPU_current_loss_during_real_native_IO_preserves_unresolved(setup, monkeypatch, field):
    import gpu_platform_agent.scoped_runc as native

    s = setup
    popen = native.subprocess.Popen

    def effect(*args, **kwargs):
        process = popen(*args, **kwargs)
        s["state"][0] = replace(s["state"][0], **{field: field == "launch_fenced"})
        return process

    monkeypatch.setattr(native.subprocess, "Popen", effect)
    with pytest.raises(cri.CRIRuntimeError):
        invoke(s)
    assert s["authority"].journal.state()["operations"]["create"]["exit_code"] is None
    before = s["authority"].journal.bundle()
    s["state"][0] = replace(s["state"][0], **{field: field != "launch_fenced"})
    reopened(s)
    with pytest.raises(cri.CRIRuntimeError):
        invoke(s)
    assert s["authority"].journal.bundle() == before
    assert f.native_fixture.calls(s["root"]) == ["create"]


@pytest.mark.parametrize("mode", ["sleep", "signal", "nopid", "badpid"])
def test_CPU_unknown_native_or_pid_handoff_keeps_original_unresolved_after_reopen(setup, mode):
    s = setup
    (s["root"] / "behavior").write_text(mode)
    if mode == "sleep":
        s["adapter"].timeout = 0.05
    with pytest.raises(cri.CRIRuntimeError):
        invoke(s)
    assert s["authority"].journal.state()["operations"]["create"]["exit_code"] is None
    before = s["authority"].journal.bundle()
    reopened(s)
    with pytest.raises(cri.CRIRuntimeError):
        invoke(s)
    assert s["authority"].journal.bundle() == before
    assert f.native_fixture.calls(s["root"]) == ["create"]


@pytest.mark.parametrize("operation", ["create", "kill", "delete", "state"])
def test_CPU_known_and_owned_calls_do_not_reapply_new_admission_graph(setup, operation):
    s = setup
    invoke(s)
    with original_caller(s, cri_f.args(s["handler"], operation)) as (authorizer, identity, argv, _):
        s["original"].lost = True
        s["state"][0] = replace(
            s["state"][0],
            source_current=False,
            independent_deadline_current=False,
            launch_fenced=True,
        )
        if operation != "create":
            (s["bundle"] / "config.json").unlink()
        if operation == "state":
            (s["root"] / "state-output").write_bytes(
                canonical(
                    {
                        "id": s["target"].container_id,
                        "bundle": str(s["bundle"]),
                        "status": "stopped",
                        "pid": 0,
                    }
                )
            )
        with scope(authorizer, identity, argv) as (handler, _):
            result = cri.invoke(argv, resolve_handler=lambda _: handler)[0]
        assert result["native_invoked"] is (operation != "create")
        assert result["physical_release_verified"] is result["settlement_authorized"] is False


@pytest.mark.parametrize("operation", ["create", "kill", "delete", "state"])
@pytest.mark.parametrize("field", ["permission_current", "ownership_current"])
def test_CPU_known_and_owned_permission_revocation_still_denies_before_resolver(
    setup, field, operation
):
    s = setup
    invoke(s)
    before = s["authority"].journal.bundle()
    with original_caller(s, cri_f.args(s["handler"], operation)) as (authorizer, identity, argv, _):
        s["original"].lost = True
        s["state"][0] = replace(
            s["state"][0],
            **{field: False},
            source_current=False,
            independent_deadline_current=False,
            launch_fenced=True,
        )
        calls = []
        with (
            pytest.raises(peer.CRIPeerError),
            scope(authorizer, identity, argv, lambda _: calls.append(1)),
        ):
            pytest.fail("Owned current revocation was bypassed")
        assert not calls and s["authority"].journal.bundle() == before
    assert f.native_fixture.calls(s["root"]) == ["create"]


@pytest.mark.parametrize(
    "bad",
    ["GPU-target", "missing-CRI", "boot", "missing-original-handle", "closed-original-handle"],
)
def test_CPU_installer_cannot_default_missing_identity_or_GPU_authority(setup, bad):
    s = setup
    original = s["handler"].original_shim
    if bad == "GPU-target":
        s["adapter"].target = s["unbound_GPU_fixture_target"]
    elif bad == "missing-CRI":
        s["adapter"].cri = None
    elif bad == "boot":
        original = replace(original, boot_id="99999999-9999-4999-8999-999999999999")
    if bad in {"GPU-target", "missing-CRI", "boot"}:
        with pytest.raises(RuntimeHandlerError):
            SandboxRuntimeHandler(s["authority"], s["adapter"], original, clock=lambda: NOW)
    else:
        with peer.ProcessHandle(original) as handle:
            if bad == "closed-original-handle":
                handle.close()
            with pytest.raises(peer.CRIPeerError):
                peer.SandboxCRIShimAuthorizer(
                    s["handler"],
                    original.executable_sha256,
                    (peer_f.PYTHON, "-I", "-c", peer_f.SLEEP),
                    original_handle=None if bad == "missing-original-handle" else handle,
                )
    assert s["authority"].journal.state()["sequence"] == 0
    assert f.native_fixture.calls(s["root"]) == []


def test_CPU_fork_inheritance_rejects_before_original_locked_journal(setup):
    s = setup
    parent, child = multiprocessing.get_context("fork").Pipe(duplex=False)

    def inherited():
        try:
            invoke(s)
        except cri.CRIRuntimeError:
            child.send(True)
        else:
            child.send(False)
        finally:
            child.close()

    process = multiprocessing.get_context("fork").Process(target=inherited)
    try:
        with s["authority"].mutex:
            process.start()
            child.close()
            assert parent.poll(5) and parent.recv() is True
            process.join(timeout=5)
            assert process.exitcode == 0
        assert f.native_fixture.calls(s["root"]) == []
        assert s["authority"].journal.state()["sequence"] == 0
    finally:
        if process.is_alive():
            process.terminate()  # This exact disposable Python child ONLY.
            process.join(timeout=5)
        parent.close()
        child.close()


def test_CPU_generic_callback_IPC_port_cannot_bypass_original_kernel_authorizer(setup):
    s = setup
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with left, right, open(os.devnull, "rb+") as null:
        ipc.send(
            right,
            {
                "profile": ipc.PROFILE,
                "nonce": "11111111-1111-4111-8111-111111111111",
                "argv": cri_f.args(s["handler"]),
            },
            ipc.REQUEST_LIMIT,
            (null.fileno(),) * 3,
        )
        server = ipc.CRIServer(resolve_handler=lambda _: s["handler"], authorize=lambda *_: None)
        with pytest.raises(ipc.CRITransportError):
            server.handle(left)
    assert f.native_fixture.calls(s["root"]) == []
    assert s["authority"].journal.state()["sequence"] == 0


@pytest.mark.parametrize("loss", [False, True])
def test_CPU_actual_kernel_IPC_three_fds_and_reply_loss_keep_same_journal(setup, monkeypatch, loss):
    s = setup
    with tempfile.TemporaryDirectory(prefix="gp-cpu-cri-", dir="/tmp") as directory:
        path = directory + "/ipc"
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
            listener.bind(path)
            listener.listen(4)
            listener.settimeout(10)
            code = (
                "import array,json,os,socket,sys,time,uuid;"
                "q={'profile':'gpu-platform-runtime-cri-unix/v1','nonce':str(uuid.uuid4()),'argv':sys.argv[1:]};"
                "s=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);s.connect("
                + repr(path)
                + ");"
                "fd=os.open('/dev/null',os.O_RDWR);"
                "s.sendmsg([json.dumps(q,sort_keys=True,separators=(',',':')).encode()],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[fd]*3))]);os.close(fd);"
                "print('ready',flush=True);r=s.recv(65537);print(json.dumps({'reply':json.loads(r) if r else None}),flush=True);time.sleep(60)"
            )
            with peer_f.shim(code, cri_f.args(s["handler"])) as (process, child, prefix):
                assert peer_f.line(process) == "ready"
                original = peer.ShimIdentity.inspect(process.pid)
                handler = SandboxRuntimeHandler(
                    s["authority"], s["adapter"], original, clock=lambda: NOW
                )
                with peer.ProcessHandle(original) as held:
                    authorizer = peer.SandboxCRIShimAuthorizer(
                        handler, original.executable_sha256, prefix, original_handle=held
                    )
                    before_stdio = tuple(os.fstat(fd).st_ino for fd in (0, 1, 2))
                    server = ipc.CRIServer(resolve_handler=lambda _: handler, authorize=authorizer)
                    original_send = ipc.send

                    def send(channel, value, limit, fds=()):
                        if loss and "result" in value:
                            raise OSError("fixture private credential/ACK loss")
                        original_send(channel, value, limit, fds)

                    monkeypatch.setattr(ipc, "send", send)
                    try:
                        channel, _ = listener.accept()
                        assert ipc.peer(channel) == (child, os.getuid(), os.getgid())
                        if loss:
                            with pytest.raises(ipc.CRITransportError):
                                server.handle(channel)
                        else:
                            assert server.handle(channel)["native_invoked"]
                        reply = json.loads(peer_f.line(process))["reply"]
                        if loss:
                            assert reply is None
                        else:
                            assert (
                                reply["result"]["native_invoked"]
                                and not reply["result"]["settlement_authorized"]
                            )
                        assert tuple(os.fstat(fd).st_ino for fd in (0, 1, 2)) == before_stdio
                        assert s["adapter"]._cri_stdio.get() is None
                        assert f.native_fixture.calls(s["root"]) == ["create"]
                        assert (
                            s["authority"].journal.state()["operations"]["create"]["exit_code"] == 0
                        )
                        before = s["authority"].journal.bundle()
                        authorizer.close()
                        restarted = peer.SandboxCRIShimAuthorizer(
                            handler, original.executable_sha256, prefix, original_handle=held
                        )
                        restarted.close()
                        assert s["authority"].journal.bundle() == before
                    finally:
                        authorizer.close()


@pytest.mark.parametrize(
    "field", ["current-reader", "allocation-reader", "deadline-gate", "device-gate", "CRI", "clock"]
)
def test_CPU_mutated_installer_ports_never_select_GPU_or_native_fallback(setup, field):
    s = setup
    if field == "current-reader":
        s["authority"].current_reader = lambda *_: s["state"][0]
    elif field in {"allocation-reader", "deadline-gate", "device-gate"}:
        setattr(
            s["authority"],
            {
                "allocation-reader": "allocation_head_reader",
                "deadline-gate": "native_deadline_gate",
                "device-gate": "device_gate",
            }[field],
            object(),
        )
    elif field == "CRI":
        s["adapter"].cri = replace(s["adapter"].cri, no_pivot=True)
    else:
        s["handler"].clock = lambda: NOW
    with pytest.raises(cri.CRIRuntimeError):
        invoke(s)
    assert s["authority"].journal.state()["sequence"] == 0
    assert f.native_fixture.calls(s["root"]) == []
