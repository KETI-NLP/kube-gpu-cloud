"""Real local inherited Go/gRPC/Unix/pidfd; daemon/source/native are TEST ports."""

import base64
import hashlib
import os
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict

import grpc
import pytest
import test_runtime_gpu_host_execution as fixtures
import test_runtime_kubelet_ingress as ingress_tests
from gpu_platform_agent import runtime_kubelet_queries as agent
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import runtime_cri_queries as wire
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE, message
from test_runtime_gpu_host_execution_stages import requests

target = fixtures.target
bridge_binary = ingress_tests.bridge_binary
pipeline = ingress_tests.pipeline
REAL_CAPTURE = DaemonGRPCSocketPin.capture


@pytest.fixture
def declaration(target, tmp_path_factory):
    value = ingress_tests.declaration.__wrapped__(target)
    root = tmp_path_factory.mktemp("d")
    root.chmod(0o700)
    parent = root / "state"
    parent.mkdir(mode=0o700)
    value["rpc"]["path"] = str(parent / "containerd.sock")
    value["rpc"]["parent_pin"] = asdict(DirectoryPin.capture(str(parent)))
    value["network"]["directory"] = str(parent / "netns")
    return value


def scope(value, issued=True):
    return wire.QueryScope(
        base64.b64decode(value["rpc"]["sandbox_request_base64"]),
        base64.b64decode(value["rpc"]["create_template_base64"]),
        value["sandbox"]["reference"],
        "1" * 64 if issued else None,
        "2" * 64 if issued else None,
    )


def query_wire(kind, original):
    q = message(kind + "Request")()
    if kind == "Version":
        q.version = "0.1.0"
    elif kind == "PodSandboxStatus":
        q.pod_sandbox_id = original.sandbox_id or "1" * 64
    elif kind == "ContainerStatus":
        q.container_id = original.container_id or "2" * 64
    elif kind == "ImageStatus":
        q.image.image = original.sandbox_image
    return wire.wire(q)


def reply(kind, raw, original, state):
    """Explicit TEST daemon reply, NOT actual native/GPU or authority proof."""
    value = message(kind + "Response")()
    q = wire.closed(raw, kind + "Request")
    sandbox, create = original.original()
    if kind == "Version":
        value.version, value.runtime_name = q.version, "TEST-containerd"
        value.runtime_version, value.runtime_api_version = "2.2.3-TEST", "v1"
    elif kind == "Status":
        for name in ("RuntimeReady", "NetworkReady"):
            c = value.status.conditions.add()
            c.type, c.status = name, state["ready"]
    elif kind in {"PodSandboxStatus", "ListPodSandbox"}:
        r = value.status if kind == "PodSandboxStatus" else value.items.add()
        r.id, r.created_at, r.state = "1" * 64, 1, state["sandbox"]
        r.metadata.CopyFrom(sandbox.config.metadata)
        r.labels.update(sandbox.config.labels)
        r.annotations.update(sandbox.config.annotations)
        r.runtime_handler = sandbox.runtime_handler
        if (
            kind == "ListPodSandbox"
            and q.filter.HasField("state")
            and q.filter.state.state != r.state
        ):
            value.ClearField("items")
    elif kind in {"ContainerStatus", "ListContainers"}:
        r = value.status if kind == "ContainerStatus" else value.containers.add()
        r.id, r.created_at, r.state = "2" * 64, 1, state["container"]
        r.metadata.CopyFrom(create.config.metadata)
        r.image.CopyFrom(create.config.image)
        r.labels.update(create.config.labels)
        r.annotations.update(create.config.annotations)
        if kind == "ListContainers":
            r.pod_sandbox_id = "1" * 64
            if q.filter.HasField("state") and q.filter.state.state != r.state:
                value.ClearField("containers")
    else:
        image = q.image if kind == "ImageStatus" else q.filter.image
        r = value.image if kind == "ImageStatus" else value.images.add()
        r.id, r.size = "sha256:" + hashlib.sha256(image.image.encode()).hexdigest(), 1
        r.repo_digests.append(image.image)
    return value


@pytest.fixture
def daemon(declaration):
    original = scope(declaration)
    state = dict(ready=False, sandbox=1, container=3, fail=None, entered=None, release=None)
    calls = []

    def serve(method, raw, context):
        calls.append((method, raw))
        if state["entered"] is not None:
            state["entered"].set()
            assert state["release"].wait(10)
        kind = method.rsplit("/", 1)[1]
        value = reply(kind, raw, original, state)
        failure = state["fail"]
        if callable(failure):
            return failure(kind, value, context)
        return wire.wire(value)

    class Service(grpc.GenericRpcHandler):
        def service(self, detail):
            if detail.method in wire.METHODS:
                return grpc.unary_unary_rpc_method_handler(
                    lambda raw, ctx: serve(detail.method, raw, ctx)
                )

    with ThreadPoolExecutor(max_workers=4) as pool:
        server = grpc.server(pool)
        server.add_generic_rpc_handlers((Service(),))
        assert server.add_insecure_port("unix:" + declaration["rpc"]["path"])
        os.chmod(declaration["rpc"]["path"], 0o600)
        server.start()
        try:
            REAL_CAPTURE(
                declaration["rpc"]["path"], DirectoryPin(**declaration["rpc"]["parent_pin"])
            )
            yield state, calls
        finally:
            server.stop(0).wait(10)


@pytest.fixture
def coordinator(declaration, monkeypatch, daemon):
    frame = fixtures.coordinator.__wrapped__(declaration, monkeypatch)
    value = next(frame)
    value[1].process.prefix = declaration["rpc"]["path"].removesuffix("/state/containerd.sock")
    monkeypatch.setattr(DaemonGRPCSocketPin, "capture", REAL_CAPTURE)
    try:
        yield value
    finally:
        frame.close()


def started(pipeline):
    ingress, frame, _, _, _, query, *_ = pipeline
    for method, raw in zip(ingress_tests.module.METHODS[:3], requests(frame), strict=True):
        assert "raw" in query(method, raw)
    return ingress, frame, query


@pytest.mark.parametrize("method", wire.METHODS)
def test_actual_ingress_query_same_original_native_socket_and_scope(pipeline, daemon, method):
    ingress, frame, query = started(pipeline)
    kind = method.rsplit("/", 1)[1]
    raw = query_wire(kind, scope(frame.value))
    before = tuple(ingress.responses_pin)
    response = query(method, raw)
    body = base64.b64decode(response["raw"])
    assert wire.closed(body, kind + "Response") is not None
    calls = daemon[1]
    assert len(calls) == (2 if kind == "ListImages" else 1)
    for _, request in calls:
        q = wire.closed(request, kind + "Request")
        if kind in {"ListPodSandbox", "ListContainers"}:
            assert q.filter.id == ("1" * 64 if kind == "ListPodSandbox" else "2" * 64)
        if kind == "ListContainers":
            assert q.filter.pod_sandbox_id == "1" * 64
        if kind == "ListImages":
            assert q.filter.image.image in {
                frame.value["sandbox"]["reference"],
                scope(frame.value).original()[1].config.image.image,
            }
    assert tuple(ingress.responses_pin) == before and not frame.failed
    assert frame.status()["physical_release_verified"] is False


@pytest.mark.parametrize("kind", ["ListPodSandbox", "ListContainers"])
def test_unissued_empty_is_local_metadata_never_daemon_absence_or_effect(pipeline, daemon, kind):
    ingress, frame, events, _, _, query, *_ = pipeline
    before = [e for e in events if e.endswith(".run")]
    assert query(wire.RUNTIME + kind, b"") == {"raw": ""}
    assert daemon[1] == [] and [e for e in events if e.endswith(".run")] == before
    assert not ingress.responses and not frame.failed


def test_native_states_not_cached_promoted_or_synthesized_after_worker_restart(pipeline, daemon):
    ingress, frame, query = started(pipeline)
    method = wire.RUNTIME + "Status"
    first = base64.b64decode(query(method, b"")["raw"])
    assert all(not c.status for c in wire.closed(first, "StatusResponse").status.conditions)
    daemon[0]["ready"] = True
    frame.restart_workers()
    second = base64.b64decode(query(method, b"")["raw"])
    assert all(c.status for c in wire.closed(second, "StatusResponse").status.conditions)
    assert len(daemon[1]) == 2 and first != second
    assert method not in ingress.responses and not frame.status()["execution_authority_verified"]


@pytest.mark.parametrize(
    "kind",
    [
        "Version",
        "Status",
        "PodSandboxStatus",
        "ContainerStatus",
        "ListPodSandbox",
        "ListContainers",
        "ImageStatus",
        "ListImages",
    ],
)
def test_unknown_wire_rejected_before_native_read_and_no_poison(pipeline, daemon, kind):
    _, frame, query = started(pipeline)
    method = next(m for m in wire.METHODS if m.endswith("/" + kind))
    raw = query_wire(kind, scope(frame.value)) + b"\x98\x06\x01"
    assert query(method, raw) == {"error": "INVALID_ARGUMENT"}
    assert not daemon[1] and not frame.failed
    assert "raw" in query(method, query_wire(kind, scope(frame.value)))


@pytest.mark.parametrize("kind", ["PodSandboxStatus", "ContainerStatus", "ImageStatus", "Status"])
def test_verbose_native_debug_never_exposed(pipeline, daemon, kind):
    _, frame, query = started(pipeline)
    method = next(m for m in wire.METHODS if m.endswith("/" + kind))
    q = wire.closed(query_wire(kind, scope(frame.value)), kind + "Request")
    q.verbose = True
    assert query(method, wire.wire(q)) == {"error": "INVALID_ARGUMENT"}
    assert not daemon[1] and not frame.failed


@pytest.mark.parametrize(
    "kind",
    [
        "PodSandboxStatus",
        "ContainerStatus",
        "ListPodSandbox",
        "ListContainers",
        "ImageStatus",
        "ListImages",
    ],
)
def test_foreign_query_denied_before_native_or_current_members_poison(pipeline, daemon, kind):
    _, frame, query = started(pipeline)
    method = next(m for m in wire.METHODS if m.endswith("/" + kind))
    q = wire.closed(query_wire(kind, scope(frame.value)), kind + "Request")
    if kind == "PodSandboxStatus":
        q.pod_sandbox_id = "f" * 64
    elif kind == "ContainerStatus":
        q.container_id = "f" * 64
    elif kind in {"ListPodSandbox", "ListContainers"}:
        q.filter.id = "f" * 64
    elif kind == "ImageStatus":
        q.image.image = "foreign"
    else:
        q.filter.image.image = "foreign"
    assert query(method, wire.wire(q)) == {"error": "INVALID_ARGUMENT"}
    assert not daemon[1] and not frame.failed


@pytest.mark.parametrize(
    "kind",
    [
        "PodSandboxStatus",
        "ContainerStatus",
        "ListPodSandbox",
        "ListContainers",
        "ImageStatus",
        "ListImages",
    ],
)
def test_native_foreign_response_never_returned_or_used_as_release(pipeline, daemon, kind):
    ingress, frame, query = started(pipeline)
    method = next(m for m in wire.METHODS if m.endswith("/" + kind))

    def foreign(name, value, _):
        record = (
            value.status
            if kind.endswith("Status") and kind != "ImageStatus"
            else (
                value.image
                if kind == "ImageStatus"
                else value.items[0]
                if kind == "ListPodSandbox"
                else value.containers[0]
                if kind == "ListContainers"
                else value.images[0]
            )
        )
        if kind in {"ImageStatus", "ListImages"}:
            record.repo_digests[:] = ["foreign"]
        else:
            record.id = "f" * 64
        return wire.wire(value)

    daemon[0]["fail"] = foreign
    assert query(method, query_wire(kind, scope(frame.value))) == {"error": "UNAVAILABLE"}
    assert method not in ingress.responses and not frame.failed
    assert frame.status()["physical_release_verified"] is False


def test_source_revoke_during_read_rejects_response_without_consuming_execution(pipeline, daemon):
    ingress, frame, _, _, _, query, *_ = pipeline

    def revoke(_, value, __):
        frame.source.current = lambda: (_ for _ in ()).throw(ValueError("TEST-revoke"))
        return wire.wire(value)

    daemon[0]["fail"] = revoke
    assert query(wire.RUNTIME + "Version", query_wire("Version", scope(frame.value))) == {
        "error": "UNAVAILABLE"
    }
    assert len(daemon[1]) == 1 and not frame.failed and not ingress.responses


def test_query_response_loss_has_no_automatic_read_retry_or_native_failed_latch(pipeline, daemon):
    ingress, frame, _, _, _, query, *_ = pipeline

    def lost(_, value, context):
        context.abort(grpc.StatusCode.UNAVAILABLE, "TEST-private")

    daemon[0]["fail"] = lost
    method, raw = wire.RUNTIME + "Version", query_wire("Version", scope(frame.value))
    assert query(method, raw) == {"error": "UNAVAILABLE"}
    assert len(daemon[1]) == 1 and not frame.failed and not ingress.responses
    daemon[0]["fail"] = None
    assert "raw" in query(method, raw) and len(daemon[1]) == 2


@pytest.mark.parametrize("kind", ["ListPodSandbox", "ListContainers"])
def test_original_run_uncertainty_never_becomes_unissued_empty_list(pipeline, daemon, kind):
    ingress, frame, events, _, port, query, *_ = pipeline
    original = port.run

    def lost(self):
        value = original(self)
        if self.name == "sandbox-rpc":
            raise TimeoutError("TEST-original-effect-response-lost")
        return value

    port.run = lost
    assert query(ingress_tests.module.METHODS[0], requests(frame)[0]) == {"error": "UNAVAILABLE"}
    assert frame.failed and frame.sandbox_target is None
    assert query(wire.RUNTIME + kind, b"") == {"error": "UNAVAILABLE"}
    assert not ingress.responses and not daemon[1] and events.count("sandbox-rpc.run") == 1


def test_32_reads_serialized_with_same_stage_lock_no_creation_or_status_cache(pipeline, daemon):
    ingress, frame, _ = started(pipeline)
    before = tuple(ingress.responses_pin)
    raw = query_wire("Version", scope(frame.value))
    with ThreadPoolExecutor(max_workers=16) as pool:
        replies = list(
            pool.map(lambda _: agent.query(frame, wire.RUNTIME + "Version", raw), range(32))
        )
    assert len(daemon[1]) == 32 and len(set(replies)) == 1
    assert tuple(ingress.responses_pin) == before and not frame.failed


def test_query_holds_same_stage_lock_close_waits_no_stale_return(pipeline, daemon):
    _, frame, *_ = pipeline
    entered, release = threading.Event(), threading.Event()
    daemon[0].update(entered=entered, release=release)
    with ThreadPoolExecutor(max_workers=2) as pool:
        reading = pool.submit(
            agent.query, frame, wire.RUNTIME + "Version", query_wire("Version", scope(frame.value))
        )
        assert entered.wait(5)
        closing = pool.submit(frame.close)
        assert not closing.done()
        release.set()
        assert reading.result(10)
        closing.result(10)
    assert frame.closed and len(daemon[1]) == 1


def test_socket_replacement_during_native_read_rejects_original_response(pipeline, daemon):
    _, frame, _, _, _, query, *_ = pipeline
    path = frame.value["rpc"]["path"]
    retained = path + ".retained"
    replacement = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    moved = False

    def replace_socket(_, value, __):
        nonlocal moved
        os.rename(path, retained)  # Only this original disposable TEST socket.
        moved = True
        replacement.bind(path)
        os.chmod(path, 0o600)
        return wire.wire(value)

    daemon[0]["fail"] = replace_socket
    try:
        assert query(wire.RUNTIME + "Version", query_wire("Version", scope(frame.value))) == {
            "error": "UNAVAILABLE"
        }
        assert not frame.failed and len(daemon[1]) == 1
    finally:
        replacement.close()
        if moved:
            os.unlink(path)  # Remove the TEST replacement, restore the original.
            os.rename(retained, path)


@pytest.mark.parametrize("kind", ["ListPodSandbox", "ListContainers"])
def test_response_filter_state_and_label_constraints_checked(declaration, kind):
    original = scope(declaration)
    q = message(kind + "Request")()
    q.filter.state.state = 0
    plan = wire.prepare(original, wire.RUNTIME + kind, wire.wire(q))
    value = reply(kind, plan.requests[0], original, dict(ready=False, sandbox=1, container=3))
    assert wire.result(plan, (wire.wire(value),)) == b""
    q.filter.label_selector["foreign"] = "foreign"
    with pytest.raises(ValueError):
        wire.prepare(original, wire.RUNTIME + kind, wire.wire(q))


def test_query_decoder_accepts_native_field_order_but_rejects_unknown(declaration):
    original = scope(declaration)
    plan = wire.prepare(original, wire.RUNTIME + "Version", query_wire("Version", original))
    # Same native semantics with reversed field order, not a synthetic status.
    raw = b"\x22\x02v1\x1a\x0a2.2.3-TEST\x12\x0fTEST-containerd\x0a\x050.1.0"
    assert wire.result(plan, (raw,)) == wire.wire(wire.closed(raw, "VersionResponse"))
    # A field discarded by protobuf's last-value semantics is not forwarded.
    prefix = b"\x0a\x0cTEST-private"
    assert wire.result(plan, (prefix + raw,)) == wire.result(plan, (raw,))
    assert b"TEST-private" not in wire.result(plan, (prefix + raw,))
    with pytest.raises(ValueError):
        wire.result(plan, (raw + b"\x98\x06\x01",))


@pytest.mark.parametrize("raw", [b"\x0a", bytearray(), "text", None, b"x" * (MAX_WIRE + 1)])
def test_closed_invalid_native_wire_rejected(declaration, raw):
    with pytest.raises(ValueError):
        wire.closed(raw, "StatusResponse")


@pytest.mark.parametrize("change", ["info", "duplicate", "missing", "unknown"])
def test_runtime_status_conditions_and_no_debug_validation(declaration, change):
    original = scope(declaration)
    plan = wire.prepare(original, wire.RUNTIME + "Status", b"")
    value = reply("Status", b"", original, dict(ready=False))
    if change == "info":
        value.info["TEST-private"] = "TEST-secret"
    elif change == "duplicate":
        value.status.conditions.add().CopyFrom(value.status.conditions[0])
    elif change == "missing":
        del value.status.conditions[1]
    raw = wire.wire(value) + (b"\x98\x06\x01" if change == "unknown" else b"")
    with pytest.raises(ValueError):
        wire.result(plan, (raw,))
