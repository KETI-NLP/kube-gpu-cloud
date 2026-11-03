"""Real Unix peer/SCM_RIGHTS/ELF/journal; provider/OS/CRI authority are fixtures."""

import array
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, replace
from pathlib import Path

import pytest
import test_runtime_cri as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_transport as ipc
from gpu_platform_agent.runtime_cri_stdio import CRIStdioError, bind_stdio, bound_descriptors
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical, digest

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
cri_elf = f.cri_elf
setup = f.setup


@contextmanager
def endpoint(h, *, authorize=None):
    with tempfile.TemporaryDirectory(prefix="gcri-", dir="/tmp") as directory:
        path = directory + "/ipc"
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
            listener.bind(path)
            os.chmod(path, 0o600)
            listener.listen(64)
            listener.settimeout(5)
            calls = []

            def auth(*args):
                calls.append(args)
                if authorize is not None:
                    return authorize(*args)
                assert args[0] == (os.getpid(), os.getuid(), os.getgid())
                assert args[1:3] == (h.target_sha256, h.custody_sha256)

            server = ipc.CRIServer(resolve_handler=lambda _: h, authorize=auth)
            client = ipc.CRIClient(
                path,
                DirectoryPin.capture(directory),
                ipc.SocketPin.capture(path),
                peer_uid=os.getuid(),
                peer_gid=os.getgid(),
            )

            def serve():
                channel, _ = listener.accept()
                return server.handle(channel)

            yield client, server, serve, calls


def exchange(client, serve, argv, **kwargs):
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(serve)
        try:
            value = client.invoke(argv, **kwargs)
        finally:
            future.result(timeout=15)
    return value


def handles():
    return len(os.listdir("/proc/self/fd"))


def test_real_three_fds_to_same_native_without_global_dup2_and_closed_state(setup, tmp_path):
    h = setup[0]
    original = h.native.custody_sha256
    setup[-1].joinpath("behavior").write_text("echo")
    source = tmp_path / "stdin"
    source.write_bytes(b"literal caller input $(no shell)\n")
    before = tuple(os.fstat(fd).st_ino for fd in (0, 1, 2))
    with (
        endpoint(h) as (client, _, serve, auth),
        source.open("rb") as stdin,
        (tmp_path / "stdout").open("wb") as stdout,
        (tmp_path / "stderr").open("wb") as stderr,
    ):
        fds = stdin.fileno(), stdout.fileno(), stderr.fileno()
        result, output = exchange(client, serve, f.args(h), stdio=fds)
        assert result["native_invoked"] and output == b""
        assert not exchange(client, serve, f.args(h), stdio=fds)[0]["native_invoked"]
        assert len(auth) == 4
        assert h.native.custody_sha256 == original
        assert tuple(os.fstat(fd).st_ino for fd in (0, 1, 2)) == before
        assert h.native._cri_stdio.get() is None
        for fd in fds:
            os.fstat(fd)  # Client handles still belong to client, not receiver.
        setup[-1].joinpath("state-output").write_bytes(
            canonical(
                {
                    "id": h.native.target.container_id,
                    "bundle": h.native.bundle,
                    "status": "created",
                    "pid": 12345,
                    "annotations": {"private": "exclude"},
                }
            )
        )
        state, projection = exchange(client, serve, f.args(h, "state"))
        assert state["state"]["pid"] == 12345 and b"private" not in projection
        assert not any(
            state[k]
            for k in (
                "allocation_authority_verified",
                "independent_deadline_verified",
                "physical_release_verified",
                "settlement_authorized",
            )
        )
    assert (tmp_path / "stdout").read_bytes() == source.read_bytes()
    assert (tmp_path / "stderr").read_bytes() == b"fixture-user-stderr"
    assert f.calls(setup) == ["create", "state"]


@pytest.mark.parametrize(
    "which", ["permission_current", "ownership_current", "allocation_current", "launch_fenced"]
)
def test_original_current_reader_still_denies_and_no_effect(setup, which):
    setup[5][0] = replace(setup[5][0], **{which: which == "launch_fenced"})
    with endpoint(setup[0]) as (client, _, serve, _), open(os.devnull, "rb+") as null:
        with ThreadPoolExecutor(max_workers=1) as pool:
            task = pool.submit(serve)
            with pytest.raises(ipc.CRITransportError, match="^RuntimeCRIOutcomeUnavailable$"):
                client.invoke(f.args(setup[0]), stdio=(null.fileno(),) * 3)
            with pytest.raises(ipc.CRITransportError):
                task.result(timeout=10)
    assert not f.calls(setup)


@pytest.mark.parametrize("after", [False, True])
def test_peer_revocation_before_or_after_effect_preserves_original_journal(setup, after):
    count = []

    def authorize(*_):
        count.append(1)
        if not after or len(count) == 2:
            raise ValueError("private credential detail must not escape")

    with (
        endpoint(setup[0], authorize=authorize) as (client, _, serve, _),
        open(os.devnull, "rb+") as null,
    ):
        with ThreadPoolExecutor(max_workers=1) as pool:
            task = pool.submit(serve)
            with pytest.raises(ipc.CRITransportError, match="^RuntimeCRIOutcomeUnavailable$"):
                client.invoke(f.args(setup[0]), stdio=(null.fileno(),) * 3)
            with pytest.raises(ipc.CRITransportError):
                task.result(timeout=10)
    assert f.calls(setup) == (["create"] if after else [])
    assert ("create" in setup[1].journal.state()["operations"]) is after
    if after:
        assert setup[1].journal.state()["operations"]["create"]["exit_code"] == 0


def test_32_competitors_use_lifetime_owned_journal_not_reopen_or_new_custody(setup):
    h = setup[0]
    with endpoint(h) as (client, _, serve, _), open(os.devnull, "rb+") as null:
        with ThreadPoolExecutor(max_workers=40) as pool:
            servers = [pool.submit(serve) for _ in range(32)]
            clients = [
                pool.submit(client.invoke, f.args(h), stdio=(null.fileno(),) * 3) for _ in range(32)
            ]
            values = [v.result(timeout=20)[0] for v in clients]
            assert sum(v["native_invoked"] for v in values) == 1
            assert all(v.result(timeout=20)["native_exit_code"] == 0 for v in servers)
    assert f.calls(setup) == ["create"]


@pytest.mark.parametrize("lost", ["response", "receipt"])
def test_response_or_native_receipt_loss_and_original_restart_no_create_reexecution(
    setup, tmp_path, monkeypatch, lost
):
    h = setup[0]
    bootstrap_sha, directory = f.retained(setup, tmp_path)
    original_append, original_send = setup[1].journal.append, ipc.send
    if lost == "receipt":

        def append(kind, *args):
            if kind == "Receipt":
                raise OSError("private detail")
            return original_append(kind, *args)

        setup[1].journal.append = append
    else:

        def send(channel, value, limit, fds=()):
            if "result" in value:
                raise OSError("response lost")
            return original_send(channel, value, limit, fds)

        monkeypatch.setattr(ipc, "send", send)
    with endpoint(h) as (client, _, serve, _), open(os.devnull, "rb+") as null:
        with ThreadPoolExecutor(max_workers=1) as pool:
            task = pool.submit(serve)
            with pytest.raises(ipc.CRITransportError):
                client.invoke(f.args(h), stdio=(null.fileno(),) * 3)
            with pytest.raises(ipc.CRITransportError):
                task.result(timeout=10)
    setup[1].journal.append = original_append
    monkeypatch.setattr(ipc, "send", original_send)
    setup[1].close()
    with bootstrap.restore(
        directory,
        bootstrap_sha,
        current_reader=lambda *_: setup[5][0],
        head_reader=setup[4],
        os_reader=setup[3].reader,
        clock=lambda: setup[6][0],
    ) as restored:
        with endpoint(restored) as (client, _, serve, _), open(os.devnull, "rb+") as null:
            if lost == "response":
                assert not exchange(client, serve, f.args(restored), stdio=(null.fileno(),) * 3)[0][
                    "native_invoked"
                ]
            else:
                with ThreadPoolExecutor(max_workers=1) as pool:
                    task = pool.submit(serve)
                    with pytest.raises(ipc.CRITransportError):
                        client.invoke(f.args(restored), stdio=(null.fileno(),) * 3)
                    with pytest.raises(ipc.CRITransportError):
                        task.result(timeout=10)
            assert exchange(client, serve, f.args(restored, "kill"))[0]["native_invoked"]
            assert exchange(client, serve, f.args(restored, "delete"))[0]["native_invoked"]
    assert f.calls(setup) == ["create", "kill", "delete"]


@pytest.mark.parametrize("extra", [0, 1, 2, 4, 16, 20])
def test_wrong_rights_count_or_truncation_closed_without_native_or_fd_leak(setup, extra):
    h = setup[0]
    with endpoint(h) as (client, _, serve, _), open(os.devnull, "rb+") as null:
        baseline = handles()
        with (
            ThreadPoolExecutor(max_workers=1) as pool,
            socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as channel,
        ):
            task = pool.submit(serve)
            channel.connect(client.path)
            value = {
                "profile": ipc.PROFILE,
                "nonce": "11111111-1111-4111-8111-111111111111",
                "argv": f.args(h),
            }
            ipc.send(channel, value, ipc.REQUEST_LIMIT, (null.fileno(),) * extra)
            with pytest.raises(ipc.CRITransportError):
                task.result(timeout=10)
        assert handles() == baseline
    assert not f.calls(setup)


@pytest.mark.parametrize(
    "change",
    [
        "noncanonical",
        "duplicate",
        "unknown",
        "extra-field",
        "oversize",
        "wrong-profile",
        "bad-nonce",
    ],
)
def test_untrusted_wire_not_generic_native_passthrough_and_fds_closed(setup, change):
    h = setup[0]
    query = {
        "profile": ipc.PROFILE,
        "nonce": "11111111-1111-4111-8111-111111111111",
        "argv": f.args(h),
    }
    if change == "unknown":
        query["argv"] = ["run", h.native.target.container_id]
    if change == "extra-field":
        query["provider"] = "untrusted.import"
    if change == "wrong-profile":
        query["profile"] = "other"
    if change == "bad-nonce":
        query["nonce"] = "bad"
    raw = canonical(query)
    if change == "noncanonical":
        raw = json.dumps(query, indent=2).encode()
    if change == "duplicate":
        raw = b'{"profile":"bad",' + raw[1:]
    if change == "oversize":
        raw = b" " * (ipc.REQUEST_LIMIT + 1)
    with endpoint(h) as (client, _, serve, _), open(os.devnull, "rb+") as null:
        baseline = handles()
        with (
            ThreadPoolExecutor(max_workers=1) as pool,
            socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as channel,
        ):
            task = pool.submit(serve)
            channel.connect(client.path)
            channel.sendmsg(
                [raw],
                [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", (null.fileno(),) * 3))],
            )
            with pytest.raises(ipc.CRITransportError):
                task.result(timeout=10)
        assert handles() == baseline
    assert not f.calls(setup)


@pytest.mark.parametrize(
    "which",
    [
        "stdin-writeonly",
        "stdout-readonly",
        "directory",
        "opath",
        "zero-device",
        "tty",
        "closed",
        "extra",
    ],
)
def test_invalid_stdio_never_becomes_GPU_or_extra_inherited_handle(setup, tmp_path, which):
    import pty

    with open(os.devnull, "rb+") as null:
        fds = [null.fileno()] * 3
        originals = []
        if which == "stdin-writeonly":
            fd = os.open(os.devnull, os.O_WRONLY)
            fds[0] = fd
            originals.append(fd)
        elif which == "stdout-readonly":
            fd = os.open(os.devnull, os.O_RDONLY)
            fds[1] = fd
            originals.append(fd)
        elif which == "directory":
            fd = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY)
            fds[0] = fd
            originals.append(fd)
        elif which == "opath":
            fd = os.open(os.devnull, os.O_PATH)
            fds[0] = fd
            originals.append(fd)
        elif which == "zero-device":
            fd = os.open("/dev/zero", os.O_RDONLY)
            fds[0] = fd
            originals.append(fd)
        elif which == "tty":
            a, b = pty.openpty()
            fds[0] = b
            originals.extend([a, b])
        elif which == "closed":
            fds[0] = -1
        else:
            fds.append(null.fileno())
        baseline = handles()
        try:
            with pytest.raises(CRIStdioError):
                with bind_stdio(setup[0].native, tuple(fds)):
                    pytest.fail("untrusted stdio accepted")
            assert handles() == baseline and setup[0].native._cri_stdio.get() is None
        finally:
            for fd in originals:
                os.close(fd)
    assert not f.calls(setup)


def test_context_thread_isolation_nested_rejection_and_cleanup(setup):
    native = setup[0].native
    with open(os.devnull, "rb+") as null:
        baseline = handles()
        with bind_stdio(native, (null.fileno(),) * 3):
            assert bound_descriptors(native) is not None
            with pytest.raises(CRIStdioError):
                with bind_stdio(native, (null.fileno(),) * 3):
                    pass
            with ThreadPoolExecutor(max_workers=1) as pool:
                assert pool.submit(bound_descriptors, native).result() is None
        assert handles() == baseline and bound_descriptors(native) is None


@pytest.mark.parametrize(
    "change", ["socket-mode", "socket-link", "replacement", "parent-mode", "wrong-peer"]
)
def test_client_never_rebases_socket_or_parent_and_never_sends_to_unknown_peer(setup, change):
    with endpoint(setup[0]) as (client, _, _, _):
        path = Path(client.path)
        if change == "socket-mode":
            path.chmod(0o666)
        elif change == "parent-mode":
            path.parent.chmod(0o755)
        elif change in {"socket-link", "replacement"}:
            path.rename(path.with_name("retained"))
            if change == "socket-link":
                path.symlink_to(path.with_name("retained"))
            else:
                with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as other:
                    other.bind(str(path))
                    path.chmod(0o600)
        else:
            client.peer_uid += 1
        with pytest.raises(ipc.CRITransportError):
            client.invoke(f.args(setup[0], "state"))
    assert not f.calls(setup)


def test_existing_private_client_receipt_and_help_no_automatic_install(setup, tmp_path, capsys):
    with endpoint(setup[0]) as (client, _, _, _):
        p = tmp_path / "installed-client.json"
        p.write_bytes(
            canonical(
                {
                    "profile": ipc.PROFILE,
                    "socket_path": client.path,
                    "parent_pin": asdict(client.parent_pin),
                    "socket_pin": asdict(client.socket_pin),
                    "peer_uid": client.peer_uid,
                    "peer_gid": client.peer_gid,
                }
            )
        )
        p.chmod(0o600)
        loaded = ipc.client_from_receipt(str(p))
        assert loaded.socket_pin == client.socket_pin
        p.chmod(0o644)
        with pytest.raises(ipc.CRITransportError):
            ipc.client_from_receipt(str(p))
    absent = tmp_path / "must-not-create"
    assert ipc.main(["--help"], receipt_path=str(absent)) == 0
    assert "no fallback" in capsys.readouterr().out and not absent.exists()
    assert ipc.main(["--provider=untrusted", "create"], receipt_path=str(absent)) == 1
    assert not absent.exists()


def test_separate_BinaryName_process_real_peer_and_original_stdio_no_global_fd_swap(setup):
    h = setup[0]
    setup[-1].joinpath("behavior").write_text("echo")
    peers = []

    def authorize(identity, *args):
        assert identity[1:] == (os.getuid(), os.getgid())
        assert identity[0] != os.getpid()
        peers.append(identity[0])  # Fixture only, NOT actual installed shim authorization.

    with endpoint(h, authorize=authorize) as (client, _, serve, _):
        receipt = Path(client.path).with_name("client.json")
        receipt.write_bytes(
            canonical(
                {
                    "profile": ipc.PROFILE,
                    "socket_path": client.path,
                    "parent_pin": asdict(client.parent_pin),
                    "socket_pin": asdict(client.socket_pin),
                    "peer_uid": client.peer_uid,
                    "peer_gid": client.peer_gid,
                }
            )
        )
        receipt.chmod(0o600)
        with ThreadPoolExecutor(max_workers=1) as pool:
            task = pool.submit(serve)
            with subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    "import sys; from gpu_platform_agent.runtime_cri_transport import main; raise SystemExit(main(sys.argv[2:],receipt_path=sys.argv[1]))",
                    str(receipt),
                    *f.args(h),
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            ) as child:
                out, error = child.communicate(b"same separate shim caller\n", timeout=15)
                assert child.returncode == 0 and out == b"same separate shim caller\n"
                assert error == b"fixture-user-stderr"
                assert peers == [child.pid, child.pid]
            assert task.result(timeout=15)["native_invoked"]
    assert f.calls(setup) == ["create"]


def test_client_timeout_does_not_cancel_native_or_erase_original_Known(setup, monkeypatch):
    setup[-1].joinpath("behavior").write_text("sleep")
    # Original fixture uses a 1s native timeout. This case needs the 2s ELF
    # sleep INSIDE native's deadline, but outside the shorter transport timeout.
    monkeypatch.setattr(setup[0].native, "timeout", 4)
    monkeypatch.setattr(ipc, "IO_SECONDS", 0.5)
    monkeypatch.setattr(ipc, "RESPONSE_SECONDS", 0.5)
    with endpoint(setup[0]) as (client, _, serve, _), open(os.devnull, "rb+") as null:
        with ThreadPoolExecutor(max_workers=1) as pool:
            task = pool.submit(serve)
            with pytest.raises(ipc.CRITransportError):
                client.invoke(f.args(setup[0]), stdio=(null.fileno(),) * 3)
            with pytest.raises(ipc.CRITransportError):
                task.result(timeout=5)
        # A fresh client retains the original receipt pins and observes Known;
        # response loss never grants a second native dispatch after restart.
        resumed = ipc.CRIClient(
            client.path,
            client.parent_pin,
            client.socket_pin,
            peer_uid=client.peer_uid,
            peer_gid=client.peer_gid,
        )
        result, _ = exchange(resumed, serve, f.args(setup[0]), stdio=(null.fileno(),) * 3)
        assert not result["native_invoked"] and result["native_exit_code"] == 0
    assert f.calls(setup) == ["create"]
    assert setup[1].journal.state()["operations"]["create"]["exit_code"] == 0


def test_client_waits_for_processing_response_without_extending_request_IO(setup, monkeypatch):
    setup[-1].joinpath("behavior").write_text("sleep")
    monkeypatch.setattr(setup[0].native, "timeout", 4)
    monkeypatch.setattr(ipc, "IO_SECONDS", 0.1)
    monkeypatch.setattr(ipc, "RESPONSE_SECONDS", 5)
    with endpoint(setup[0]) as (client, _, serve, _), open(os.devnull, "rb+") as null:
        result, _ = exchange(client, serve, f.args(setup[0]), stdio=(null.fileno(),) * 3)
    assert result["native_invoked"] and result["native_exit_code"] == 0
    assert f.calls(setup) == ["create"]


def test_client_connect_send_and_response_use_separate_fixed_bounds(setup, monkeypatch):
    actor = threading.get_ident()
    observed = []
    original_connect, original_send, original_receive = socket.socket.connect, ipc.send, ipc.receive

    def connect(channel, address):
        if threading.get_ident() == actor:
            observed.append(("connect", channel.gettimeout()))
        return original_connect(channel, address)

    def send(channel, *args, **kwargs):
        if threading.get_ident() == actor:
            observed.append(("send", channel.gettimeout()))
        return original_send(channel, *args, **kwargs)

    @contextmanager
    def receive(channel, *args, **kwargs):
        if threading.get_ident() == actor:
            observed.append(("receive", channel.gettimeout()))
        with original_receive(channel, *args, **kwargs) as value:
            yield value

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(ipc, "send", send)
    monkeypatch.setattr(ipc, "receive", receive)
    monkeypatch.setattr(ipc, "IO_SECONDS", 0.75)
    monkeypatch.setattr(ipc, "RESPONSE_SECONDS", 3)
    with endpoint(setup[0]) as (client, _, serve, _), open(os.devnull, "rb+") as null:
        result, _ = exchange(client, serve, f.args(setup[0]), stdio=(null.fileno(),) * 3)
    assert observed == [("connect", 0.75), ("send", 0.75), ("receive", 3)]
    assert result["native_invoked"] and f.calls(setup) == ["create"]


@pytest.mark.parametrize("value", [True, False, {}])
def test_authorizer_must_recheck_and_return_None_not_a_permission_bool(setup, value):
    with endpoint(setup[0], authorize=lambda *_: value) as (client, _, serve, _):
        with ThreadPoolExecutor(max_workers=1) as pool:
            task = pool.submit(serve)
            with pytest.raises(ipc.CRITransportError):
                client.invoke(f.args(setup[0], "kill"))
            with pytest.raises(ipc.CRITransportError):
                task.result(timeout=10)
    assert not f.calls(setup)


def test_state_cannot_carry_any_stdio_rights(setup):
    with endpoint(setup[0]) as (client, _, serve, _), open(os.devnull, "rb+") as null:
        with (
            ThreadPoolExecutor(max_workers=1) as pool,
            socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as channel,
        ):
            task = pool.submit(serve)
            channel.connect(client.path)
            query = {
                "profile": ipc.PROFILE,
                "nonce": "11111111-1111-4111-8111-111111111111",
                "argv": f.args(setup[0], "state"),
            }
            ipc.send(channel, query, ipc.REQUEST_LIMIT, (null.fileno(),) * 3)
            with pytest.raises(ipc.CRITransportError):
                task.result(timeout=10)
    assert not f.calls(setup)


@pytest.mark.parametrize("change", ["pid", "thread", "other-native"])
def test_stdio_custody_cannot_cross_process_thread_or_native_instance(setup, change):
    native = setup[0].native
    with open(os.devnull, "rb+") as null, bind_stdio(native, (null.fileno(),) * 3):
        value = native._cri_stdio.get()
        if change == "pid":
            value.pid = -1
        elif change == "thread":
            value.thread = -1
        else:
            value.native = object()
        with pytest.raises(CRIStdioError):
            bound_descriptors(native)


def test_unexpected_reply_rights_closed_by_client_without_replay_or_fd_leak(setup, monkeypatch):
    original = ipc.send
    with endpoint(setup[0]) as (client, _, serve, _), open(os.devnull, "rb+") as null:

        def send(channel, value, limit, fds=()):
            return original(channel, value, limit, (null.fileno(),) if "result" in value else fds)

        monkeypatch.setattr(ipc, "send", send)
        before = handles()
        with ThreadPoolExecutor(max_workers=1) as pool:
            task = pool.submit(serve)
            with pytest.raises(ipc.CRITransportError):
                client.invoke(f.args(setup[0], "kill"))
            assert task.result(timeout=10)["native_exit_code"] == 0
        assert handles() == before
    assert f.calls(setup) == ["kill"]


@pytest.mark.parametrize("index", [1, 2])
def test_closed_later_slot_cannot_be_filled_by_dup_and_accepted(setup, index):
    with open(os.devnull, "rb+") as null:
        closed = os.dup(null.fileno())
        os.close(closed)
        fds = [null.fileno()] * 3
        fds[index] = closed
        before = handles()
        with pytest.raises(CRIStdioError):
            with bind_stdio(setup[0].native, tuple(fds)):
                pytest.fail("dup silently filled a CLOSED caller FD")
        assert handles() == before
        with endpoint(setup[0]) as (client, _, _, _):
            # Listener setup may reuse the old hole. Close a NEW slot only
            # after all endpoint descriptors exist, so this is truly closed.
            closed = os.dup(null.fileno())
            os.close(closed)
            fds[index] = closed
            # No accept/resolver/effect: reject before opening internal sockets.
            with pytest.raises(ipc.CRITransportError):
                client.invoke(f.args(setup[0]), stdio=tuple(fds))
    assert not f.calls(setup)


@pytest.mark.parametrize("field", ["profile", "request_sha256", "result", "output"])
def test_reply_binding_and_authority_ceiling_not_escalated(setup, field):
    h = setup[0]
    query = {
        "profile": ipc.PROFILE,
        "nonce": "11111111-1111-4111-8111-111111111111",
        "argv": f.args(h, "kill"),
    }
    result, output = f.invoke(h, "kill")
    reply = {
        "profile": ipc.PROFILE,
        "request_sha256": digest(query),
        "result": result,
        "output": output.decode(),
    }
    if field == "result":
        reply[field] = result | {"physical_release_verified": True}
    else:
        reply[field] = "wrong"
    with pytest.raises(ipc.CRITransportError):
        ipc.response(reply, query)
