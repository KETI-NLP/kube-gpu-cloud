"""Actual original sealed Go/Unix/gRPC two feeds; native/central ports TEST."""

import base64
import hashlib
import json
import os
import queue
import socket
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor

import grpc
import pytest
import test_runtime_cri_events as pure
import test_runtime_kubelet_frontend as frontend
import test_runtime_kubelet_queries as old
from gpu_platform_agent import runtime_kubelet_domains as domains
from gpu_platform_agent import runtime_kubelet_events as feed
from gpu_platform_agent import runtime_kubelet_frontend as module
from gpu_platform_agent import runtime_kubelet_owned as owned
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_kubelet_outcome import (
    KubeletIngressError,
    KubeletOwnedPermissionDenied,
)
from gpu_platform_evidence import runtime_cri_events as events
from gpu_platform_evidence.runtime_cri_domains import DomainScope
from gpu_platform_evidence.runtime_cri_queries import wire
from gpu_platform_evidence.runtime_cri_wire import message

target = old.target
declaration = old.declaration
coordinator = old.coordinator
bridge_binary = frontend.bridge_binary
R = "/runtime.v1.RuntimeService/"

CLIENT_EXTRA = """
import threading,hashlib
active_events=None
def receive_events(call,summary=False):
 try:
  for raw in call:
   value={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)} if summary else {'event':base64.b64encode(raw).decode()}
   print(json.dumps(value),flush=True)
 except grpc.RpcError as e: print(json.dumps({'event_error':e.code().name}),flush=True)
"""
CLIENT_BRANCH = """
  if q.get('cancel_events'):
   active_events.cancel()
   continue
  if q.get('eventstream'):
   active_events=channel.unary_stream(q['method'])(data,timeout=30)
   print(json.dumps({'event_started':True}),flush=True)
   threading.Thread(target=receive_events,args=(active_events,q.get('summary',False)),daemon=True).start()
   continue
"""


def native_feed(rows, context):
    while context.is_active():
        try:
            row = rows.get(timeout=0.05)
        except queue.Empty:
            continue
        if row is None:
            return
        if isinstance(row, grpc.StatusCode):
            context.abort(row, "TEST-native-stream-denial")
        if not context.is_active():
            rows.put(row)  # TEST store: canceled old subscriber cannot steal a new call's row.
            return
        yield row


@pytest.fixture
def daemon(declaration):
    rows, calls = queue.Queue(), []
    state = dict(ready=False, sandbox=1, container=3, rows=rows, closed=[])

    class Backend(grpc.GenericRpcHandler):
        def service(self, detail):
            if detail.method == events.METHOD:

                def stream(raw, context):
                    calls.append((detail.method, raw))
                    closed = threading.Event()
                    state["closed"].append(closed)
                    try:
                        yield from native_feed(rows, context)
                    finally:
                        closed.set()

                return grpc.unary_stream_rpc_method_handler(stream)

            def invoke(raw, context):
                calls.append((detail.method, raw))
                name = detail.method.rsplit("/", 1)[1]
                return wire(old.reply(name, raw, old.scope(declaration), state))

            return grpc.unary_unary_rpc_method_handler(invoke)

    server = grpc.server(ThreadPoolExecutor(max_workers=4))
    server.add_generic_rpc_handlers((Backend(),))
    assert server.add_insecure_port("unix:" + declaration["rpc"]["path"])
    os.chmod(declaration["rpc"]["path"], 0o600)
    server.start()
    try:
        yield state, calls
    finally:
        server.stop(0).wait(5)


@pytest.fixture
def prepared(coordinator, bridge_binary, tmp_path, monkeypatch):
    popen = frontend.subprocess.Popen
    monkeypatch.setattr(
        frontend.subprocess, "Popen", lambda *a, **kw: popen(*a, **(kw | {"bufsize": 0}))
    )
    client = frontend.original.CLIENT.replace(
        "for line in sys.stdin:", CLIENT_EXTRA + "\nfor line in sys.stdin:"
    )
    client = client.replace(
        "  data=base64.b64decode(q['raw'])\n", "  data=base64.b64decode(q['raw'])\n" + CLIENT_BRANCH
    )
    client = client.replace("options=[", "options=[('grpc.max_receive_message_length',16<<20),")
    monkeypatch.setattr(frontend.original, "CLIENT", client)
    yield from frontend.prepared.__wrapped__(coordinator, bridge_binary, tmp_path)


@pytest.fixture
def routed(prepared, daemon, monkeypatch, tmp_path):
    s, rows, calls = prepared, queue.Queue(), []
    review_errors = []
    review = feed.OriginalKubeletEvents._review

    def traced_review(self):
        try:
            return review(self)
        except Exception:
            review_errors.append(traceback.format_exc())
            raise

    monkeypatch.setattr(feed.OriginalKubeletEvents, "_review", traced_review)

    class Backend(grpc.GenericRpcHandler):
        def service(self, detail):
            if detail.method == events.METHOD:

                def stream(raw, context):
                    calls.append((detail.method, raw))
                    yield from native_feed(rows, context)

                return grpc.unary_stream_rpc_method_handler(stream)
            return grpc.unary_unary_rpc_method_handler(lambda raw, ctx: b"TEST-ordinary")

    server = grpc.server(
        ThreadPoolExecutor(max_workers=4), options=[("grpc.max_send_message_length", 16 << 20)]
    )
    server.add_generic_rpc_handlers((Backend(),))
    path = str(tmp_path / "p.sock")
    assert server.add_insecure_port("unix:" + path)
    server.start()
    channel = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    channel.connect(path)
    channel.setblocking(False)
    handle = KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid()))
    owner = module.OriginalKubeletFrontend(s["frame"], **s["values"], primary=(channel, handle))
    scope = DomainScope(old.scope(s["frame"].value))

    def test_snapshot(*_a, **_kw):
        return scope, ("TEST-original",)

    monkeypatch.setattr(domains, "snapshot", test_snapshot)
    monkeypatch.setattr(feed, "snapshot", test_snapshot)  # Same explicit TEST member port.
    ingress = owner.start()
    for method, raw in zip(
        frontend.original.module.METHODS[:3], frontend.original.requests(s["frame"]), strict=True
    ):
        with ThreadPoolExecutor(max_workers=1) as pool:
            turn = pool.submit(ingress.handle_whole_once)
            frontend.original.send_client(s["client"], method, raw)
            assert "raw" in json.loads(frontend.original.line(s["client"])) and turn.result(10) == 0
    errors, outcomes = [], []

    def serve():
        try:
            while True:
                outcomes.append(ingress.handle_whole_once())
        except KubeletIngressError as error:
            errors.append(error)

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    try:
        yield dict(
            s=s,
            owner=owner,
            ingress=ingress,
            scope=scope,
            primary=rows,
            scoped=daemon[0]["rows"],
            calls=calls,
            scoped_calls=daemon[1],
            scoped_closed=daemon[0]["closed"],
            outcomes=outcomes,
            thread=thread,
            review_errors=review_errors,
            errors=errors,
        )
    finally:
        owner.stop()
        thread.join(5)
        assert not thread.is_alive()
        owner.close()
        channel.close()
        handle.close()
        server.stop(0).wait(5)


def command(routed, **kwargs):
    client = routed["s"]["client"]
    client.stdin.write((json.dumps(dict(method=events.METHOD, raw="", **kwargs)) + "\n").encode())
    client.stdin.flush()


def result(routed):
    try:
        return json.loads(frontend.original.line(routed["s"]["client"]))
    except AssertionError:
        event_feed = routed["ingress"].event_feed
        pytest.fail(
            str(
                dict(
                    outcomes=routed["outcomes"],
                    primary_calls=routed["calls"],
                    scoped_calls=routed["scoped_calls"],
                    reader_queue=None if event_feed is None else event_feed.rows.qsize(),
                    reader_live=False if event_feed is None else event_feed.thread.is_alive(),
                    review_errors=routed["review_errors"],
                    owner_errors=routed["errors"],
                )
            )
        )


def start(routed):
    command(routed, eventstream=True)
    assert result(routed) == dict(event_started=True)


def stop(routed):
    command(routed, cancel_events=True)
    assert result(routed) == dict(event_error="CANCELLED")
    assert routed["scoped_closed"][-1].wait(5)  # TEST producer's old subscriber, not GPU return.


def test_two_original_native_feeds_idle_primary_scope_order_restart_and_concurrent_stop(
    routed, monkeypatch
):
    start(routed)
    for kind in range(4):
        raw = wire(pure.event(routed["scope"], kind))
        routed["scoped"].put(raw)
        assert base64.b64decode(result(routed)["event"]) == raw
        routed["s"]["frame"].restart_workers()
    ordinary = message("ContainerEventResponse")(container_id="TEST-ordinary", created_at=1)
    raw = ordinary.SerializeToString()
    routed["primary"].put(raw)
    assert base64.b64decode(result(routed)["event"]) == raw
    effects = [e for e in routed["s"]["events"] if e.endswith(".run")]
    checks = []

    def stop_port(frame, method, raw):
        with frame.lock:
            checks.append((frame, method, raw))
            return b""  # TEST native Owned stop; permission cases in existing regression.

    monkeypatch.setattr(owned, "invoke", stop_port)
    request = message("StopContainerRequest")(container_id="2" * 64).SerializeToString()
    frontend.original.send_client(routed["s"]["client"], R + "StopContainer", request, timeout=2)
    assert result(routed) == dict(raw="") and checks
    assert effects == [e for e in routed["s"]["events"] if e.endswith(".run")]
    stop(routed)
    assert routed["calls"] == [(events.METHOD, b"")]
    assert sum(m == events.METHOD for m, _ in routed["scoped_calls"]) == 1
    assert not routed["s"]["frame"].status()["physical_release_verified"]


def test_late_owned_denial_withholds_already_received_scoped_event(routed, monkeypatch):
    select = events.select
    checks = []

    def deny(frame, method):
        checks.append((frame, method))
        raise KubeletOwnedPermissionDenied()

    def late(scope, raw, *, scoped):
        result = select(scope, raw, scoped=scoped)
        if scoped and result is not None:
            routed["s"]["frame"].source.current = lambda: (_ for _ in ()).throw(
                ValueError("TEST-late-revoke")
            )
        return result

    monkeypatch.setattr(events, "select", late)
    monkeypatch.setattr(feed, "review_read", deny)
    start(routed)
    routed["scoped"].put(wire(pure.event(routed["scope"])))
    assert result(routed) == dict(event_error="PERMISSION_DENIED") and checks


def test_owned_read_after_source_revoke_does_not_reopen_or_grant_creation(routed, monkeypatch):
    checks = []
    monkeypatch.setattr(feed, "review_read", lambda frame, method: checks.append((frame, method)))
    start(routed)
    routed["s"]["frame"].source.current = lambda: (_ for _ in ()).throw(
        ValueError("TEST-source-ended")
    )
    raw = wire(pure.event(routed["scope"]))
    routed["scoped"].put(raw)
    assert base64.b64decode(result(routed)["event"]) == raw and checks
    stop(routed)
    assert routed["calls"] == [(events.METHOD, b"")]
    assert sum(m == events.METHOD for m, _ in routed["scoped_calls"]) == 1


def test_unresolved_original_member_open_refusal_does_not_poison_unary_IPC(routed, monkeypatch):
    monkeypatch.setattr(
        feed,
        "snapshot",
        lambda *_a, **_kw: (_ for _ in ()).throw(ValueError("TEST-original-unresolved")),
    )
    start(routed)
    assert result(routed) == dict(event_error="UNAVAILABLE")
    assert not routed["ingress"].whole_lost and not routed["scoped_calls"]
    frontend.original.send_client(routed["s"]["client"], R + "Version", b"")
    assert result(routed) == dict(raw=base64.b64encode(b"TEST-ordinary").decode())


def test_original_scoped_socket_replacement_closes_read_only_not_native_owner(routed):
    start(routed)
    path = routed["s"]["frame"].value["rpc"]["path"]
    other = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    saved = path + ".old"
    os.rename(path, saved)  # Exact disposable TEST socket only.
    try:
        other.bind(path)
        assert result(routed) == dict(event_error="UNAVAILABLE")
        assert not routed["s"]["frame"].closed
        assert not routed["s"]["frame"].status()["physical_release_verified"]
    finally:
        other.close()
        os.unlink(path)
        os.rename(saved, path)


def test_original_python_queue_backpressure_cancel_no_owner_lock_or_replay():
    stream = feed.OriginalKubeletEvents.__new__(feed.OriginalKubeletEvents)
    stream.closed = threading.Event()
    stream.rows = queue.Queue(maxsize=1)
    stream._put(b"TEST-first")
    finished = threading.Event()

    def put():
        stream._put(b"TEST-second")
        finished.set()

    reader = threading.Thread(target=put)
    reader.start()
    assert not finished.wait(0.02) and stream.rows.qsize() == 1
    stream.closed.set()
    reader.join(1)
    assert not reader.is_alive() and stream.rows.get_nowait() == b"TEST-first"


@pytest.mark.parametrize("side", ["primary", "scoped"])
def test_either_native_feed_EOF_closes_other_without_replay_or_return(routed, side):
    start(routed)
    routed[side].put(None)
    assert result(routed) == dict(event_error="UNAVAILABLE")


@pytest.mark.parametrize("side", ["primary", "scoped"])
def test_either_native_feed_denial_never_becomes_primary_only_success(routed, side):
    start(routed)
    routed[side].put(grpc.StatusCode.PERMISSION_DENIED)
    expected = "PERMISSION_DENIED" if side == "primary" else "UNAVAILABLE"
    assert result(routed) == dict(event_error=expected)


@pytest.mark.parametrize("side", ["primary", "scoped"])
def test_protected_native_collision_or_malformed_scoped_event_never_published(routed, side):
    start(routed)
    raw = wire(pure.event(routed["scope"]))
    if side == "scoped":
        raw += b"\xa0\x06\x01"
    routed[side].put(raw)
    assert result(routed) == dict(event_error="UNAVAILABLE")


def test_idle_source_revoke_uses_current_existing_Owned_review_and_denial(routed, monkeypatch):
    start(routed)
    called = []

    def deny(frame, method):
        called.append((frame, method))
        raise KubeletOwnedPermissionDenied()

    monkeypatch.setattr(feed, "review_read", deny)  # Explicit TEST permission port.
    routed["s"]["frame"].source.current = lambda: (_ for _ in ()).throw(ValueError("TEST-revoked"))
    assert result(routed) == dict(event_error="PERMISSION_DENIED") and called


def test_client_cancel_and_explicit_reopen_do_not_replay_or_create_native_members(routed):
    effects = [e for e in routed["s"]["events"] if e.endswith(".run")]
    for _ in range(2):
        start(routed)
        raw = wire(pure.event(routed["scope"]))
        routed["scoped"].put(raw)
        assert base64.b64decode(result(routed)["event"]) == raw
        stop(routed)
    assert effects == [e for e in routed["s"]["events"] if e.endswith(".run")]


def test_actual_event_control_phase_keeps_complete_ordinary_16MiB_raw(routed):
    command(routed, eventstream=True, summary=True)
    assert result(routed) == dict(event_started=True)
    size = 16 << 20
    value = message("ContainerEventResponse")(container_id="TEST-ordinary", created_at=1)
    value.pod_sandbox_status.network.ip = "x" * size
    overhead = len(value.SerializeToString()) - size
    value.pod_sandbox_status.network.ip = "x" * (size - overhead)
    value.pod_sandbox_status.network.ip += "x" * (size - len(value.SerializeToString()))
    raw = value.SerializeToString()
    assert len(raw) == size
    routed["primary"].put(raw)
    assert result(routed) == dict(sha256=hashlib.sha256(raw).hexdigest(), bytes=size)
    stop(routed)
