"""Real sealed Go/Unix/pidfds/FD retention; signed/native/current ports TEST.

The metadata fixture is explicitly a TEST shell, not signed Owned admission.
Independent joint signed/broker tests exercise that boundary separately.
No actual cluster, live kubelet, GPU, physical return or settlement proof.
"""

import base64
import hashlib
import json
import os
import select
import signal
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import asdict
from threading import RLock
from types import SimpleNamespace

import grpc
import pytest
import test_runtime_cri_views as views_test
import test_runtime_kubelet_ingress as kernel
import test_runtime_kubelet_queries as queries
from google.protobuf import message_factory
from gpu_platform_agent import runtime_host_owned_command as command
from gpu_platform_agent import runtime_kubelet_frontend as launcher
from gpu_platform_agent import runtime_kubelet_recovery as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_kubelet_outcome import KubeletIngressError
from gpu_platform_agent.runtime_kubelet_owned import METHODS
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import runtime_cri_packets as packets
from gpu_platform_evidence import runtime_cri_queries as wire
from gpu_platform_evidence.runtime_cri_wire import message, method_descriptor

target = views_test.target
declaration = views_test.declaration
scope = views_test.scope
bridge_binary = kernel.bridge_binary
R = "/runtime.v1.RuntimeService/"


@pytest.fixture
def metadata(scope, bridge_binary, tmp_path):
    creator = KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid()))
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    path = str(tmp_path / "retained.sock")
    listener.bind(path)
    os.chmod(path, 0o600)
    listener.listen(16)
    listener.setblocking(False)
    pin = DirectoryPin.capture(str(tmp_path))
    leaf = DaemonGRPCSocketPin.capture(path, pin)
    client = subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", kernel.CLIENT, path],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    calls, effects, state = (
        [],
        [],
        dict(permission=True, primary_reply=lambda *a: b"TEST-primary-response", completed=True),
    )

    class Backend(grpc.GenericRpcHandler):
        def service(self, detail):
            def reply(raw, context):
                calls.append((detail.method, raw))
                return state["primary_reply"](detail.method, raw, context)

            return grpc.unary_unary_rpc_method_handler(reply)

    server = grpc.server(ThreadPoolExecutor(max_workers=2))
    server.add_generic_rpc_handlers((Backend(),))
    primary_path = str(tmp_path / "primary.sock")
    assert server.add_insecure_port("unix:" + primary_path)
    os.chmod(primary_path, 0o600)
    server.start()
    primary = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    primary.connect(primary_path)
    primary.setblocking(False)
    primary_handle = KernelProcessHandle(creator.original)
    kubelet = None
    owners = []
    try:
        assert kernel.line(client) == "ready"
        kubelet = KernelProcessHandle(ShimIdentity.inspect_kernel(client.pid))
        values = dict(
            creator=creator,
            kubelet=kubelet,
            listener=listener,
            path=path,
            parent_pin=pin,
            socket_pin=leaf,
            binary=str(bridge_binary),
            binary_sha256=hashlib.sha256(bridge_binary.read_bytes()).hexdigest(),
            timeout=5,
            primary=(primary, primary_handle),
        )

        def build():
            # Explicit TEST original signature/current/native metadata ports.
            # REAL creator/kubelet/child PID objects, sealed ELF and FD transport.
            port = object.__new__(module.OriginalOwnedCRIPort)
            port.actor, port.pid, port.closed = creator.original, os.getpid(), False
            port.domain, port.snapshot_sha256 = scope, "a" * 64
            port.plan = SimpleNamespace(scope=SimpleNamespace(boot_id=creator.original.boot_id))
            port.lock, port.kubelet_ingress, port.ingress_pin = RLock(), None, None

            def local():
                if port.closed:
                    raise ValueError("TEST closed original metadata")

            def current():
                local()
                if not state["permission"]:
                    raise ValueError("TEST revoked original Owned")

            def invoke(method, raw):
                current()
                effects.append((method, raw))
                if method in METHODS:
                    return b""
                name = method.rsplit("/", 1)[1]
                if name in {"ListPodSandbox", "ListContainers"}:
                    return views_test.scoped_reply(scope, name, raw)
                return wire.wire(
                    queries.reply(
                        name, raw, scope.original, dict(ready=False, sandbox=1, container=3)
                    )
                )

            port._local, port.current, port.invoke = local, current, invoke
            owner = module.OriginalOwnedKubeletFrontend(port, **values)
            owners.append(owner)
            return owner, port

        def query(owner, method, raw):
            with ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(owner.ingress.handle_whole_once)
                kernel.send_client(client, method, raw)
                response = json.loads(kernel.line(client))
                return response, pending.result(20)

        yield dict(
            build=build,
            query=query,
            values=values,
            scope=scope,
            state=state,
            calls=calls,
            effects=effects,
            client=client,
            listener=listener,
            primary=primary,
            kubelet=kubelet,
            primary_handle=primary_handle,
            primary_path=primary_path,
            primary_socket_pin=DaemonGRPCSocketPin.capture(primary_path, pin),
            creator=creator,
        )
    finally:
        for owner in reversed(owners):
            if owner.closed:
                continue
            if owner.child is not None and owner.child.poll() is None:
                owner.stop()
            owner.close()
        if client.poll() is None:
            client.terminate()  # Only own disposable TEST client, not a node kubelet.
        client.wait(10)
        for stream in (client.stdin, client.stdout, client.stderr):
            stream.close()
        if kubelet is not None:
            kubelet.close()
        creator.close()
        primary_handle.close()
        primary.close()
        listener.close()
        server.stop(0).wait(5)


def test_whole_recovery_sealed_child_original_listener_primary_and_scoped_stop(metadata):
    s = metadata
    owner, port = s["build"]()
    owner.start()
    envelope = launcher.envelope(owner.child.pid)
    assert all(envelope[k] == 0 for k in (b"CapEff", b"CapPrm", b"CapInh", b"CapAmb"))
    assert envelope[b"NoNewPrivs"] == 1
    raw = b"\x0a\x02v1"
    result, outcome = s["query"](owner, R + "Version", raw)
    assert (
        outcome == packets.PRIMARY and base64.b64decode(result["raw"]) == b"TEST-primary-response"
    )
    assert s["calls"] == [(R + "Version", raw)]
    stop = wire.wire(message("StopContainerRequest")(container_id=s["scope"].original.container_id))
    assert s["query"](owner, R + "StopContainer", stop) == ({"raw": ""}, 0)
    assert s["effects"] == [(R + "StopContainer", stop)] and port.kubelet_ingress is owner.ingress
    owner.stop()
    owner.close()
    s["listener"].getsockname()
    assert s["kubelet"].inspect() == s["kubelet"].original
    assert s["primary_handle"].inspect() == s["primary_handle"].original


def test_complete_metadata_child_restart_same_retained_FDs_no_creation_replay(metadata):
    s = metadata
    original = os.fstat(s["listener"].fileno())
    first, _ = s["build"]()
    first.start()
    os.kill(
        first.child.pid, 15
    )  # TEST metadata child crash only; actual held pidfd remains checked.
    first.child.wait(10)
    first.close()
    fresh, _ = s["build"]()
    fresh.start()
    result, outcome = s["query"](fresh, R + "Version", b"")
    assert "raw" in result and outcome == packets.PRIMARY
    assert os.fstat(s["listener"].fileno()) == original and not s["effects"]
    assert first.child.pid != fresh.child.pid


PROCESS_WORKER = r"""import json,os,signal,sys
from contextlib import ExitStack
from threading import Event,RLock,Thread
from types import SimpleNamespace
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle,ShimIdentity
from gpu_platform_agent import runtime_kubelet_recovery as m
from gpu_platform_evidence.runtime_cri_domains import DomainScope
from gpu_platform_evidence.runtime_cri_queries import QueryScope
import base64
v=json.load(open(sys.argv[1]))
with ExitStack() as stack:
 creator=KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid()));stack.callback(creator.close)
 inherited=m.inherited_values(stack,v['resources'])
 q=v['scope'];q['sandbox_raw']=base64.b64decode(q['sandbox_raw']);q['create_raw']=base64.b64decode(q['create_raw'])
 p=object.__new__(m.OriginalOwnedCRIPort) # TEST signature/central/native ports ONLY.
 p.actor,p.pid,p.closed=creator.original,os.getpid(),False
 p.domain=DomainScope(QueryScope(**q));p.snapshot_sha256='a'*64
 p.plan=SimpleNamespace(scope=SimpleNamespace(boot_id=creator.original.boot_id))
 p.lock,p.kubelet_ingress,p.ingress_pin=RLock(),None,None
 p._local=p.current=lambda:None
 p.invoke=lambda method,raw:b'' # TEST metadata response, never native execution.
 owner=m.OriginalOwnedKubeletFrontend(p,creator=creator,**inherited)
 stop=Event();signal.signal(signal.SIGTERM,lambda *a:stop.set())
 owner.start()
 def serve():
  try:
   while not stop.is_set():owner.ingress.handle_whole_once()
  except Exception:stop.set()
 thread=Thread(target=serve,daemon=True);thread.start()
 from dataclasses import asdict
 print(json.dumps({'ready':True,'metadata_child':asdict(owner.frontend.inspect())}),flush=True)
 try:
  stop.wait()
 finally:
  stop.set()
  if owner.child.poll() is None:owner.stop()
  thread.join(20)
  if thread.is_alive():raise RuntimeError('TEST accepted metadata not drained')
  owner.close()
"""


def test_actual_Python_owner_process_loss_new_process_same_retained_kernel_FDs(metadata, tmp_path):
    s = metadata
    config = tmp_path / "process-owner-TEST.json"
    query = asdict(s["scope"].original)
    for field in ("sandbox_raw", "create_raw"):
        query[field] = base64.b64encode(query[field]).decode()
    config.write_text(json.dumps(dict(resources=record(s), scope=query)))
    config.chmod(0o600)
    handles = []
    processes = []

    def start():
        p = subprocess.Popen(
            [sys.executable, "-B", "-c", PROCESS_WORKER, str(config)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            pass_fds=(
                s["listener"].fileno(),
                s["kubelet"].fd,
                s["primary_handle"].fd,
            ),
            env=dict(os.environ, PYTHONPATH=os.pathsep.join(sys.path)),
        )
        processes.append(p)
        assert select.select([p.stdout], [], [], 15)[0]
        raw = p.stdout.readline()
        assert raw, p.stderr.read().decode()
        ready = json.loads(raw)
        assert ready["ready"]
        owner = KernelProcessHandle(ShimIdentity.inspect_kernel(p.pid))
        handles.append(owner)
        child = KernelProcessHandle(module.identity(ready["metadata_child"]))
        handles.append(child)
        return p, owner, child

    original = os.fstat(s["listener"].fileno())
    try:
        first, owner, child = start()
        kernel.send_client(s["client"], R + "Version", b"")
        assert "raw" in json.loads(kernel.line(s["client"]))
        signal.pidfd_send_signal(owner.fd, signal.SIGKILL)  # Only this TEST metadata Python owner.
        assert first.wait(10) < 0
        # Exact held metadata child only, even after its parent died/reparented.
        poll = select.poll()
        poll.register(child.fd, select.POLLIN)
        if not poll.poll(100):
            signal.pidfd_send_signal(child.fd, signal.SIGTERM)
        assert poll.poll(10000)
        second, new_owner, new_child = start()
        assert second.pid != first.pid and new_child.original.pid != child.original.pid
        kernel.send_client(s["client"], R + "Version", b"")
        assert "raw" in json.loads(kernel.line(s["client"]))
        signal.pidfd_send_signal(new_owner.fd, signal.SIGTERM)
        assert second.wait(20) == 0
        assert os.fstat(s["listener"].fileno()) == original
        assert s["kubelet"].inspect() == s["kubelet"].original
        assert s["primary_handle"].inspect() == s["primary_handle"].original
        assert not s["effects"]
    finally:
        for p in processes:
            if p.poll() is None:
                handle = next((h for h in handles if h.original.pid == p.pid), None)
                if handle is not None:
                    signal.pidfd_send_signal(handle.fd, signal.SIGTERM)
                p.wait(20)
            p.stdout.close()
            p.stderr.close()
        for h in handles:
            h.close()


@pytest.mark.parametrize(
    "name", ["StartContainer", "Exec", "UpdateContainerResources", "GetContainerEvents"]
)
def test_protected_unsupported_or_creation_never_primary_fallback(metadata, name):
    s = metadata
    owner, _ = s["build"]()
    owner.start()
    request = message_factory.GetMessageClass(method_descriptor(R + name).input_type)()
    if name != "GetContainerEvents":
        request.container_id = s["scope"].original.container_id
    result, outcome = s["query"](owner, R + name, wire.wire(request))
    assert outcome == 3 and result == {"error": "FAILED_PRECONDITION"}
    assert not s["calls"] and not s["effects"]


@pytest.mark.parametrize("name", ["ListPodSandbox", "ListContainers", "Status"])
def test_common_composition_and_revocation_never_primary_only_success(metadata, name):
    s = metadata
    s["state"]["primary_reply"] = lambda *a: b""
    if name == "Status":
        s["state"]["primary_reply"] = lambda *a: wire.wire(
            queries.reply(name, b"", s["scope"].original, dict(ready=True))
        )
    owner, _ = s["build"]()
    owner.start()
    result, outcome = s["query"](owner, R + name, b"")
    assert "raw" in result and outcome == packets.COMPOSED
    s["state"]["permission"] = False
    result, outcome = s["query"](owner, R + name, b"")
    assert result == {"error": "UNAVAILABLE"} and outcome == 1
    assert len(s["calls"]) == 2  # A denied scoped side never returns primary alone.


@pytest.mark.parametrize("bad", ["malformed", "foreign-peer", "source", "socket"])
def test_lost_original_metadata_or_malformed_request_does_not_adopt_or_create(metadata, bad):
    s = metadata
    owner, port = s["build"]()
    owner.start()
    if bad == "malformed":
        result, outcome = s["query"](owner, R + "StopContainer", b"\xff")
        assert result == {"error": "UNAVAILABLE"} and outcome == 1
        assert not owner.ingress.whole_lost
        assert s["query"](owner, R + "Version", b"")[1] == packets.PRIMARY
    else:
        if bad == "foreign-peer":
            owner.ingress.frontend_identity = owner.ingress.kubelet_identity
        elif bad == "source":
            port.closed = True
        else:
            os.unlink(owner.path)
        with pytest.raises((ValueError, KubeletIngressError)):
            owner.current()
    assert not s["effects"]


def record(s):
    def descriptor(channel):
        i = os.fstat(channel.fileno())
        return dict(device=i.st_dev, inode=i.st_ino, mode=i.st_mode)

    return dict(
        rpc=dict(
            parent_pin=asdict(s["values"]["parent_pin"]),
            socket_pin=asdict(s["values"]["socket_pin"]),
            sandbox_image=s["scope"].original.sandbox_image,
            timeout=5,
        ),
        kubelet=dict(fd=s["kubelet"].fd, identity=asdict(s["kubelet"].original)),
        listener=dict(
            fd=s["listener"].fileno(),
            descriptor_pin=descriptor(s["listener"]),
            path=s["values"]["path"],
            parent_pin=asdict(s["values"]["parent_pin"]),
            socket_pin=asdict(s["values"]["socket_pin"]),
        ),
        primary_origin=dict(
            peer_fd=s["primary_handle"].fd,
            identity=asdict(s["primary_handle"].original),
            path=s["primary_path"],
            parent_pin=asdict(s["values"]["parent_pin"]),
            socket_pin=asdict(s["primary_socket_pin"]),
        ),
        frontend={n: s["values"][n] for n in ("binary", "binary_sha256", "timeout")},
    )


@pytest.mark.parametrize(
    "bad", [None, "blocking", "fd-alias", "descriptor", "kubelet-birth", "primary-birth"]
)
def test_actual_inherited_FD_kernel_identity_and_shared_flags_never_repaired(metadata, bad):
    import fcntl

    s = metadata
    value = record(s)
    if bad == "blocking":
        s["listener"].setblocking(True)
    elif bad == "fd-alias":
        value["listener"]["fd"] = value["primary_origin"]["peer_fd"]
    elif bad == "descriptor":
        value["primary_origin"]["socket_pin"]["inode"] += 1
    elif bad == "kubelet-birth":
        value["kubelet"]["identity"]["start_ticks"] += 1
    elif bad == "primary-birth":
        value["primary_origin"]["identity"]["start_ticks"] += 1
    original_flags = fcntl.fcntl(s["listener"].fileno(), fcntl.F_GETFL)
    with ExitStack() as stack:
        if bad:
            with pytest.raises(ValueError):
                module.inherited_values(stack, value)
        else:
            inherited = module.inherited_values(stack, value)
            assert inherited["kubelet"].inspect() == s["kubelet"].original
    assert fcntl.fcntl(s["listener"].fileno(), fcntl.F_GETFL) == original_flags
    assert s["primary_handle"].inspect() == s["primary_handle"].original
    assert s["listener"].fileno() >= 0


@pytest.mark.parametrize("bad", ["peer", "replaced-leaf", "unlinked-after-connect"])
def test_fresh_wire_never_adopts_another_original_peer_or_socket(metadata, tmp_path, bad):
    s = metadata
    path = s["primary_path"]
    peer = s["kubelet"] if bad == "peer" else s["primary_handle"]
    if bad == "replaced-leaf":
        os.rename(path, str(tmp_path / "old-primary.sock"))
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as replacement:
            replacement.bind(path)
            replacement.listen(1)
            os.chmod(path, 0o600)
            with pytest.raises(ValueError):
                with module.fresh_primary_connection(
                    peer,
                    path=path,
                    parent_pin=s["values"]["parent_pin"],
                    socket_pin=s["primary_socket_pin"],
                ):
                    pytest.fail("adopted replacement original server socket")
    else:
        with pytest.raises((ValueError, OSError)):
            with module.fresh_primary_connection(
                peer,
                path=path,
                parent_pin=s["values"]["parent_pin"],
                socket_pin=s["primary_socket_pin"],
            ):
                assert bad == "unlinked-after-connect"
                os.unlink(path)
    assert s["primary_handle"].inspect() == s["primary_handle"].original
    assert not s["effects"]


@pytest.mark.parametrize("changed", ["none", "rpc", "snapshot", "remote", "closed"])
def test_owned_port_rechecks_original_immutable_policy_without_lifetime_grant(
    scope, monkeypatch, changed
):
    # TEST domain/authority transport. Production port detachment, policy and
    # per-call fresh reviewer are exercised, not signed/native positives.
    from gpu_platform_evidence import digest

    state = dict(snapshot={"TEST": "original"}, reviews=0)
    journal = SimpleNamespace(host_read=lambda: dict(state["snapshot"]))
    plan, actor, clock, remote = object(), object(), lambda: None, object()
    monkeypatch.setattr(module.broker, "rpc_inputs", lambda value: None)

    def review(*args, **kwargs):
        state["reviews"] += 1
        return scope

    monkeypatch.setattr(module.broker, "domain_scope", review)
    rpc = {"TEST": "original"}
    remotes = {"TEST": remote}
    port = module.OriginalOwnedCRIPort(
        journal,
        plan,
        execution_sha256="a" * 64,
        rpc=rpc,
        expected_snapshot_sha256=digest(state["snapshot"]),
        actor=actor,
        clock=clock,
        permission_remotes=remotes,
        sandbox_permission_remote=remote,
    )
    rpc["TEST"] = "external mutation"
    remotes.clear()
    assert port.rpc == {"TEST": "original"} and port.recovery["permission_remotes"]
    if changed == "rpc":
        port.rpc["TEST"] = "changed"
    elif changed == "snapshot":
        state["snapshot"]["TEST"] = "changed"
    elif changed == "remote":
        port.recovery["permission_remotes"]["TEST"] = object()
    elif changed == "closed":
        port.close()
    before = state["reviews"]
    if changed == "none":
        port.current()
        assert state["reviews"] == before + 1
    else:
        with pytest.raises(ValueError):
            port.current()
        assert state["reviews"] == before


@pytest.mark.parametrize(
    "failure",
    ["none", "revoked-final", "serve", "start", "start-before-child", "stop", "accepted-drain"],
)
def test_official_service_stop_drain_final_review_and_uncertain_custody(monkeypatch, failure):
    # Explicit TEST metadata child/custody: unit test of the official command
    # control path. Real Go/process loss/pidfd evidence is in separate tests.
    from threading import Event

    from gpu_platform_agent import runtime_kubelet_command as original_command
    from gpu_platform_agent.runtime_kubelet_command import _uncertain_originals

    def TEST_retention(retained):
        assert retained is _uncertain_originals[-1]
        raise ValueError("TEST disposable ports only; real process retention tested separately")

    monkeypatch.setattr(original_command, "_retain_uncertain_originals", TEST_retention)

    log, handlers = [], {}
    accepted, release = Event(), Event()
    child = SimpleNamespace(poll=lambda: None)

    class Port:
        def __init__(self, *args, **kwargs):
            log.append("port")

        def current(self):
            log.append("final")
            if failure == "revoked-final":
                raise ValueError("TEST final revocation")

        def close(self):
            log.append("port-close")

    class Owner:
        def __init__(self, *args, **kwargs):
            self.child, self.ingress = None if failure == "start-before-child" else child, self

        def start(self):
            log.append("start")
            if failure in {"start", "start-before-child"}:
                raise ValueError("TEST child startup")

        def current(self):
            log.append("metadata-current")

        def handle_whole_once(self):
            accepted.set()
            if failure == "serve":
                raise ValueError("TEST metadata transport loss before signal")
            handlers[signal.SIGTERM](signal.SIGTERM, None)
            if failure == "accepted-drain":
                assert release.wait(5)
                log.append("drained")

        def stop(self):
            log.append("own-metadata-stop")
            release.set()
            if failure == "stop":
                raise ValueError("TEST uncertain child stop")

        def close(self):
            log.append("owner-close")

    monkeypatch.setattr(module, "inherited_values", lambda *args: {})
    monkeypatch.setattr(module, "OriginalOwnedCRIPort", Port)
    monkeypatch.setattr(module, "OriginalOwnedKubeletFrontend", Owner)
    monkeypatch.setattr(command.signal, "getsignal", lambda s: "TEST-original-handler")

    def register(s, handler):
        handlers[s] = handler
        if handler == "TEST-original-handler":
            log.append("restore-handler")

    monkeypatch.setattr(command.signal, "signal", register)
    custody = SimpleNamespace(handle=object(), current=lambda: log.append("custody"))
    value = dict(
        owned_frontend={"rpc": {}}, cri_execution_sha256="a" * 64, expected_snapshot_sha256="b" * 64
    )
    before = len(_uncertain_originals)
    try:
        with ExitStack() as stack:
            stack.callback(lambda: log.append("original-duplicate-close"))
            if failure in {"start", "start-before-child", "stop", "serve", "revoked-final"}:
                with pytest.raises(ValueError):
                    command._serve_owned_frontend(stack, custody, object(), object(), {}, value, {})
            else:
                result = command._serve_owned_frontend(
                    stack, custody, object(), object(), {}, value, {}
                )
                assert result["current_owned_verified"]
                assert result["owned_frontend"] == dict(
                    original_fds_preserved=True,
                    metadata_child_stopped=True,
                    native_startup=False,
                    creation_replay=False,
                    whole_unary=True,
                    evented_PLEG_supported=False,
                )
        assert ("own-metadata-stop" in log) == (failure != "start-before-child")
        if failure == "stop":
            assert len(_uncertain_originals) == before + 1
            assert "original-duplicate-close" not in log and "owner-close" not in log
        else:
            assert len(_uncertain_originals) == before
            assert log.index("owner-close") < log.index("restore-handler")
            assert log[-1] == "original-duplicate-close"
        if failure == "accepted-drain":
            assert accepted.is_set() and log.index("drained") < log.index("owner-close")
        if failure in {"none", "accepted-drain", "revoked-final"}:
            assert log.index("owner-close") < log.index("final")
    finally:
        # Close only this test's retained mock duplicate context, not any
        # existing uncertain production custody and never native cleanup.
        while len(_uncertain_originals) > before:
            _uncertain_originals.pop()[-1].close()
