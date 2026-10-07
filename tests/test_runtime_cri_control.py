"""Real Go/Python wire and kernel peers; creator/current/GPU remain fixtures."""

import hashlib
import json
import os
import select
import socket
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import pytest
import test_runtime_cri_first_create as f
import test_runtime_cri_genesis as g
import test_runtime_cri_origin as o
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_control as control
from gpu_platform_agent import runtime_cri_transport as ipc
from gpu_platform_agent.runtime_cri_origin import ManagedShimEndpoint
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical

target = g.target
elf = g.elf
native_setup = g.native_setup
native_os = g.native_os
head = g.head
handler_setup = g.handler_setup
gpu_setup = g.gpu_setup
image_native = g.image_native
inputs = g.inputs
incoming = g.incoming
genesis = g.genesis

# TEST client's response observation cap, not the product/native deadline.
CLIENT = r"""import array,json,os,socket,sys,uuid
record=json.load(open(sys.argv[1]))
query={'profile':'gpu-platform-runtime-cri-unix/v1','nonce':str(uuid.uuid4()),'argv':sys.argv[2:]}
raw=json.dumps(query,sort_keys=True,separators=(',',':')).encode()
with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as channel:
 channel.settimeout(60);channel.connect(record['socket_path'])
 fd=os.open('/dev/null',os.O_RDWR|os.O_CLOEXEC)
 try:channel.sendmsg([raw],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[fd]*3))])
 finally:os.close(fd)
 channel.recv(65537)
"""


def command(p, *, response_timeout=60, **value):
    # TEST command completion can contain multiple bounded metadata exchanges.
    # This observation cap never cancels effects or changes native/RPC authority.
    p.stdin.write(json.dumps(value) + "\n")
    p.stdin.flush()
    return json.loads(o.line(p, timeout=response_timeout))


@pytest.fixture(scope="module")
def oracle(tmp_path_factory):
    directory = tmp_path_factory.mktemp("native-control-oracle")
    repo = Path(__file__).resolve().parents[1]
    path = directory / "controlfixture"
    # Official dependencies already fetched/locked; test itself is OFFLINE.
    env = dict(
        os.environ,
        GOPROXY="off",
        GOSUMDB="off",
        GOTOOLCHAIN="local",
        GOMODCACHE=os.environ.get(
            "GPU_PLATFORM_NATIVE_GO_MODCACHE", str(repo / ".local/runtime-native-go-mod")
        ),
        # Optional private TEST build cache avoids recompiling the same locked
        # dependencies per module. Each oracle ELF and runtime stay original.
        GOCACHE=os.environ.get("GPU_PLATFORM_NATIVE_GO_BUILD_CACHE", str(directory / "cache")),
    )
    subprocess.run(
        [
            str(repo / ".local/serving-v045/research/go/bin/go"),
            "build",
            "-mod=readonly",
            "-o",
            str(path),
            "./internal/controlfixture",
        ],
        cwd=repo / "packages/agent/native",
        env=env,
        check=True,
        capture_output=True,
        timeout=180,
    )
    path.chmod(0o755)  # Go inherited umask may produce group-writable ELF; never weaken guard.
    return path


@pytest.fixture(autouse=True)
def original_go_manager(oracle, monkeypatch):
    @contextmanager
    def managed(tmp_path, *, container_id, bundle):
        parent = tmp_path / "endpoint"
        parent.mkdir(mode=0o700)
        path = parent / "shim.sock"
        bootstrap = bundle / "bootstrap.json"
        raw = canonical({"version": 3, "protocol": "ttrpc", "address": "unix://" + str(path)})
        bootstrap.write_bytes(raw)
        bootstrap.chmod(0o644)
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
            listener.bind(str(path))
            path.chmod(0o600)
            listener.listen(8)
            p = subprocess.Popen(
                [str(oracle), str(listener.fileno()), container_id, str(bundle)],
                pass_fds=(listener.fileno(),),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
            )
            try:
                assert json.loads(o.line(p)) == {"ready": True}
                listener.close()
                identity = ShimIdentity.inspect(p.pid)
                endpoint = ManagedShimEndpoint(
                    container_id,
                    str(bundle),
                    DirectoryPin.capture(str(bundle)),
                    hashlib.sha256(raw).hexdigest(),
                    str(path),
                    DirectoryPin.capture(str(parent)),
                    ipc.SocketPin.capture(str(path)),
                    identity.boot_id,
                    identity.executable_sha256,
                    identity.namespaces,
                )
                yield endpoint, p, identity
            finally:
                if p.poll() is None:
                    p.stdin.write('{"operation":"stop"}\n')
                    p.stdin.flush()
                p.wait(timeout=15)
                p.stdin.close()
                p.stdout.close()

    monkeypatch.setattr(g, "managed", managed)


@contextmanager
def installed(genesis, *, group_origin=None, input_plan=None):
    with tempfile.TemporaryDirectory(prefix="gp-control-", dir="/tmp") as directory:
        path, ctrl = directory + "/native", directory + "/control"
        with (
            socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as native,
            socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener,
        ):
            native.bind(path)
            os.chmod(path, 0o600)
            native.listen(8)
            native.setblocking(False)
            listener.bind(ctrl)
            os.chmod(ctrl, 0o600)
            listener.listen(8)
            listener.settimeout(5)
            receipt = Path(directory) / "client.json"
            pin = ipc.SocketPin.capture(path)
            parent = DirectoryPin.capture(directory)
            record = {
                "profile": ipc.PROFILE,
                "socket_path": path,
                "parent_pin": parent.__dict__,
                "socket_pin": pin.__dict__,
                "peer_uid": os.getuid(),
                "peer_gid": os.getgid(),
            }
            receipt.write_bytes(canonical(record))
            receipt.chmod(0o600)
            server = control.PreCreateControl(
                genesis[3].endpoint,
                hashlib.sha256(Path("/usr/bin/python3").read_bytes()).hexdigest(),
                ("/usr/bin/python3", "-I", "-c", CLIENT, str(receipt)),
                target=genesis[0],
                handoff=genesis[1],
                factory=genesis[2],
                listener=native,
                path=path,
                parent_pin=parent,
                socket_pin=pin,
                group_origin=group_origin,
                input_plan=input_plan,
            )
            try:
                yield server, listener, ctrl, receipt
            finally:
                server.close()
                if server.first is not None and server.first.node is not None:
                    server.first.node.handler.authority.close()


def state(p, expected):
    # TEST preparation can traverse multiple independently bounded metadata
    # exchanges. Observe only; never cancel work or extend native deadlines.
    until = time.monotonic() + 60
    while True:
        result = command(p, operation="status")
        if result["state"] == expected:
            return result
        assert result["state"] != "error" and time.monotonic() < until, result
        select.select([], [], [], 0.005)


def test_control_prepared_ack_waits_for_original_initial_accept_validation(genesis, monkeypatch):
    with installed(genesis) as (server, listener, path, receipt):
        entered, continue_, premature = threading.Event(), threading.Event(), threading.Event()
        accept, reply = control.CRIOwner._accept_current, control.PreCreateControl._reply

        def paused(self):
            if self is server.owner and not entered.is_set():
                entered.set()
                assert continue_.wait(10)  # TEST pause only; same product startup bound.
            return accept(self)

        def observe(channel, query, value):
            if value == "prepared" and not server.owner.accept_ready.is_set():
                premature.set()
            return reply(channel, query, value)

        monkeypatch.setattr(control.CRIOwner, "_accept_current", paused)
        monkeypatch.setattr(control.PreCreateControl, "_reply", staticmethod(observe))
        with ThreadPoolExecutor(max_workers=1) as pool:
            command(genesis[4], operation="control", path=path)
            channel, _ = listener.accept()
            with channel:
                task = pool.submit(server.handle, channel)
                try:
                    assert entered.wait(5)
                    assert server.owner.running.locked() and not server.owner.accept_ready.is_set()
                    assert not premature.wait(0.5)
                    continue_.set()
                    state(genesis[4], "prepared")
                    dispatch(genesis, receipt)
                    until = time.monotonic() + 60  # TEST observation, never effect cancellation.
                    while server.owner.completed < 1:
                        assert time.monotonic() < until
                        select.select([], [], [], 0.005)
                finally:
                    continue_.set()
                    command(genesis[4], operation="finish")
                    task.result(timeout=15)
                state(genesis[4], "finished")
                assert not premature.is_set() and server.owner.rejected == 1
                assert server.first.node.handler.authority.journal.state()["sequence"] == 0


def test_control_initial_validation_failure_is_consumed_without_prepared_ack(genesis, monkeypatch):
    with installed(genesis) as (server, listener, path, _):

        def rejected(self):
            if self is server.owner:
                raise ValueError("TEST initial control validation failed")
            raise AssertionError("unexpected TEST owner")

        monkeypatch.setattr(control.CRIOwner, "_accept_current", rejected)
        with ThreadPoolExecutor(max_workers=1) as pool:
            command(genesis[4], operation="control", path=path)
            channel, _ = listener.accept()
            with channel:
                task = pool.submit(server.handle, channel)
                with pytest.raises(control.CRIControlError):
                    task.result(timeout=15)
                state(genesis[4], "error")
                assert server.used and not server.owner.accept_ready.is_set()
                assert not server.first.started and server.first.node is None
                failure = server.failure
                assert failure.stage == "owner-start" and not failure.finish_received
                with pytest.raises(control.CRIControlError):
                    server.handle(object())
                assert server.failure is failure


def dispatch(genesis, receipt):
    result = command(
        genesis[4], operation="spawn", code=CLIENT, args=[str(receipt), *f.argv(genesis)]
    )
    assert result["child"] > 0


@pytest.mark.parametrize("replay, delay", [(False, 0), (True, 0), (False, 5.2)])
def test_go_original_shim_prepare_same_owner_factory_then_bound_lifetime(genesis, replay, delay):
    with installed(genesis) as (server, listener, path, receipt):
        with ThreadPoolExecutor(max_workers=1) as pool:
            command(genesis[4], operation="control", path=path)
            channel, _ = listener.accept()
            with channel:
                task = pool.submit(server.handle, channel)
                state(genesis[4], "prepared")
                assert server.first.node is None and not server.first.started
                if delay:
                    select.select([], [], [], delay)  # TEST slow native work; no timeout authority.
                dispatch(genesis, receipt)
                until = time.monotonic() + 10
                while server.owner.completed < 1:
                    assert time.monotonic() < until
                    select.select([], [], [], 0.005)
                assert server.first.node is not None
                # Same original factory is reached, but unproven GPU/current
                # allocation still rejects native effects; not positive authority.
                assert server.owner.rejected == 1
                command(genesis[4], operation="finish")
                task.result(timeout=10)
                state(genesis[4], "finished")
            first = server.first
            assert first.origin.closed and not first.closed and server.thread.is_alive()
            history = first.node.handler.authority.journal.bundle()
            if replay:
                with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
                    client.connect(path)
                    repeat, _ = listener.accept()
                    with repeat, pytest.raises(control.CRIControlError):
                        server.handle(repeat)
                assert server.first is first and server.thread.is_alive() and not first.closed
            dispatch(genesis, receipt)
            until = time.monotonic() + 10
            while server.owner.completed < 2:
                assert time.monotonic() < until
                select.select([], [], [], 0.005)
            assert (
                server.first is first and first.node.handler.authority.journal.bundle() == history
            )
            assert server.owner.rejected == 2


def test_finish_ack_loss_retains_same_bootstrap_for_original_recovery(genesis, monkeypatch):
    original = control.PreCreateControl._reply

    def lost(channel, query, state):
        if state == "finished":
            raise OSError("private control response loss")
        return original(channel, query, state)

    monkeypatch.setattr(control.PreCreateControl, "_reply", staticmethod(lost))
    with installed(genesis) as (server, listener, path, receipt):
        with ThreadPoolExecutor(max_workers=1) as pool:
            command(genesis[4], operation="control", path=path)
            channel, _ = listener.accept()
            with channel:
                task = pool.submit(server.handle, channel)
                state(genesis[4], "prepared")
                dispatch(genesis, receipt)
                until = time.monotonic() + 10
                while server.owner.completed < 1:
                    assert time.monotonic() < until
                    select.select([], [], [], 0.005)
                first = server.first
                history = first.node.handler.authority.journal.bundle()
                command(genesis[4], operation="finish")
                with pytest.raises(control.CRIControlError):
                    task.result(timeout=10)
            assert first.closed and first.origin.closed and server.owner.closed and server.used
            assert first.node.handler.authority.journal.bundle() == history
            first.node.handler.authority.close()
            factory = genesis[2]
            with bootstrap.restore(
                str(factory["journal_directory"]),
                first.receipt,
                current_reader=factory["current_reader"],
                head_reader=factory["head_reader"],
                os_reader=factory["os_reader"],
                clock=factory["clock"],
            ) as restored:
                assert restored.original_shim == first.original
                assert restored.authority.journal.bundle() == history


@pytest.mark.parametrize("bad", ["peer", "cid", "bundle", "operation", "sequence", "fd", "extra"])
def test_foreign_or_bad_control_never_enrolls_or_replaces_owner(genesis, bad):
    with installed(genesis) as (server, listener, path, receipt):
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
            client.connect(path)
            channel, _ = listener.accept()
            query = {
                "profile": control.PROFILE,
                "sequence": 0,
                "operation": "prepare",
                "container_id": genesis[0].container_id,
                "bundle": genesis[1]["directory"],
            }
            if bad == "cid":
                query["container_id"] = "b" * 64
            if bad == "bundle":
                query["bundle"] = "/foreign"
            if bad == "operation":
                query["operation"] = "check"
            if bad == "sequence":
                query["sequence"] = True
            if bad == "extra":
                query["adopt"] = True
            with open(os.devnull, "rb") as null:
                ipc.send(client, query, control.LIMIT, fds=(null.fileno(),) if bad == "fd" else ())
                with channel, pytest.raises(control.CRIControlError):
                    server.handle(channel)
        assert not server.used and server.first is None and server.owner is None
        f.unclaimed(genesis)
