"""Actual sealed Go/Python/original FD flow; snapshot/central/native are TEST."""

import base64
import json
import os
import socket
from concurrent.futures import ThreadPoolExecutor

import grpc
import pytest
import test_runtime_kubelet_frontend as frontend
import test_runtime_kubelet_queries as queries
from google.protobuf import message_factory
from gpu_platform_agent import runtime_kubelet_domains as domains
from gpu_platform_agent import runtime_kubelet_frontend as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_evidence import runtime_cri_packets as wire
from gpu_platform_evidence.runtime_cri_wire import method_descriptor

target = frontend.target
declaration = frontend.declaration
coordinator = frontend.coordinator
bridge_binary = frontend.bridge_binary
R = "/runtime.v1.RuntimeService/"


@pytest.fixture
def prepared(coordinator, bridge_binary, tmp_path, monkeypatch):
    client = frontend.original.CLIENT.replace(
        "options=[",
        "options=[('grpc.max_receive_message_length',16<<20),('grpc.max_send_message_length',16<<20),",
    )
    monkeypatch.setattr(frontend.original, "CLIENT", client)
    yield from frontend.prepared.__wrapped__(coordinator, bridge_binary, tmp_path)


@pytest.fixture
def routed(prepared, monkeypatch, tmp_path):
    s = prepared
    calls = []

    class Backend(grpc.GenericRpcHandler):
        def service(self, details):
            def invoke(raw, context):
                calls.append((details.method, raw))
                if "primary_reply" in s:
                    return s["primary_reply"](details.method, raw, context)
                return b"TEST-primary-response"

            return grpc.unary_unary_rpc_method_handler(
                invoke, request_deserializer=lambda raw: raw, response_serializer=lambda raw: raw
            )

    server = grpc.server(
        ThreadPoolExecutor(max_workers=2),
        options=[
            ("grpc.max_receive_message_length", wire.MAX_PRIMARY_WIRE),
            ("grpc.max_send_message_length", wire.MAX_PRIMARY_WIRE),
        ],
    )
    server.add_generic_rpc_handlers((Backend(),))
    path = str(tmp_path / "p.sock")
    assert server.add_insecure_port("unix:" + path)
    server.start()
    raw = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    raw.connect(path)
    raw.setblocking(False)  # This TEST owns the original; product never changes its flags.
    handle = KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid()))
    owner = module.OriginalKubeletFrontend(s["frame"], **s["values"], primary=(raw, handle))
    # Explicit TEST original snapshot; actual bound member resolver independently
    # covered in original domain tests. Never installed as a production provider.
    snapshot = domains.DomainScope(queries.scope(s["frame"].value))
    s["view_scope"] = snapshot
    monkeypatch.setattr(domains, "snapshot", lambda *a, **kw: (snapshot, ("TEST-original-graph",)))
    try:
        ingress = owner.start()

        def query(method, raw, *, service=True):
            with ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(ingress.handle_whole_once) if service else None
                frontend.original.send_client(s["client"], method, raw)
                result = json.loads(frontend.original.line(s["client"]))
                outcome = pending.result(20) if pending is not None else None
                return result, outcome

        yield s, owner, ingress, calls, query, raw, handle
    finally:
        if owner.child is not None:
            if owner.child.poll() is None:
                owner.stop()
            owner.close()
        raw.close()
        handle.close()
        server.stop(0).wait(5)


def test_sealed_whole_frontend_same_owner_scoped_lifecycle_and_no_primary_fallback(routed):
    s, owner, ingress, calls, query, _, _ = routed
    for method, raw in zip(
        frontend.original.module.METHODS[:3], frontend.original.requests(s["frame"]), strict=True
    ):
        result, code = query(method, raw)
        assert "raw" in result and code == 0
    s["frame"].restart_workers()
    before = [e for e in s["events"] if e.endswith(".run")]
    for method, raw in zip(
        frontend.original.module.METHODS[:3], frontend.original.requests(s["frame"]), strict=True
    ):
        assert query(method, raw)[0].get("raw") is not None
    assert before == [e for e in s["events"] if e.endswith(".run")] and not calls
    assert all(
        module.envelope(owner.child.pid)[k] == 0
        for k in (b"CapEff", b"CapPrm", b"CapInh", b"CapAmb")
    )
    assert ingress is s["frame"].kubelet_ingress


def test_original_primary_actual_FD_flow_first_raw_and_borrowed_handles_preserved(routed):
    _, owner, _, calls, query, raw, handle = routed
    request = b"\x0a\x02v1"
    result, code = query(R + "Version", request)
    assert code == wire.PRIMARY and base64.b64decode(result["raw"]) == b"TEST-primary-response"
    assert calls == [(R + "Version", request)]
    owner.stop()
    owner.close()
    raw.getpeername()
    assert handle.inspect() == handle.original


@pytest.mark.parametrize(
    "method,raw,expected",
    [
        (R + "GetContainerEvents", b"", "UNAVAILABLE"),
        (R + "Exec", b"\x0a\x40" + b"2" * 64, "UNAVAILABLE"),
        (R + "StartContainer", b"\x0a\x08" + b"2" * 8, "FAILED_PRECONDITION"),
    ],
)
def test_merge_unsupported_or_short_scoped_refusal_never_falls_back(routed, method, raw, expected):
    s, _, _, calls, query, _, _ = routed
    before = [e for e in s["events"] if e.endswith(".run")]
    result, _ = query(method, raw)
    assert (
        result == {"error": expected}
        and not calls
        and [e for e in s["events"] if e.endswith(".run")] == before
    )


def test_parent_graph_or_transport_loss_after_classification_never_primary(routed, monkeypatch):
    _, _, _, calls, query, _, _ = routed
    snapshot = domains.snapshot
    checks = []

    def lost(*args, **kwargs):
        checks.append(True)
        if len(checks) > 1:
            raise ValueError("TEST-original-graph-lost")
        return snapshot(*args, **kwargs)

    monkeypatch.setattr(domains, "snapshot", lost)
    result, code = query(R + "Version", b"")
    assert result == {"error": "UNAVAILABLE"} and code == 1 and not calls


def test_unknown_method_or_extra_unary_message_no_Python_dispatch(routed):
    s, _, _, calls, query, _, _ = routed
    assert query("/foreign.Service/Run", b"", service=False)[0] == {"error": "UNIMPLEMENTED"}
    assert not calls and not any(e.endswith(".run") for e in s["events"])


def test_confirmed_extra_unary_message_before_original_owner_and_primary(routed):
    s, _, _, calls, _, _, _ = routed
    client = s["client"]
    client.stdin.write(
        (json.dumps(dict(method=R + "Version", raw="", stream=True)) + "\n").encode()
    )
    client.stdin.flush()
    assert json.loads(frontend.original.line(client)) == {"error": "INVALID_ARGUMENT"}
    assert not calls


@pytest.mark.parametrize("size", [1 << 20, wire.MAX_PRIMARY_WIRE])
def test_actual_primary_large_framed_request_preserves_first_raw(routed, size):
    s, _, ingress, calls, _, _, _ = routed
    q = message_factory.GetMessageClass(method_descriptor(R + "ExecSync").input_type)()
    q.container_id = "f" * 64
    q.cmd.append("x" * size)
    overhead = len(q.SerializeToString(deterministic=True)) - size
    q.cmd[0] = "x" * (size - overhead)
    raw = q.SerializeToString(deterministic=True)
    assert len(raw) == size
    result, code = routed[4](R + "ExecSync", raw)
    assert code == wire.PRIMARY and "raw" in result and calls == [(R + "ExecSync", raw)]


def test_lost_whole_reply_latches_transport_preserves_original_execution_and_no_retry(
    routed, monkeypatch
):
    state, _, ingress, calls, _, _, _ = routed
    from gpu_platform_agent import runtime_kubelet_packet as packet

    execution = ingress.execution
    before = [e for e in state["events"] if e.endswith(".run")]
    attempted = []

    def lost(*_args, **_kwargs):
        attempted.append(True)
        raise OSError("TEST-reply-lost")

    monkeypatch.setattr(packet, "send", lost)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(ingress.handle_whole_once)
        frontend.original.send_client(routed[0]["client"], R + "Version", b"", timeout=1)
        result = json.loads(frontend.original.line(routed[0]["client"]))
        with pytest.raises(ValueError):
            pending.result(5)
    assert ingress.whole_lost is ingress.whole_lost_pin is True
    with pytest.raises(ValueError):
        ingress.handle_whole_once()
    assert len(attempted) == 1 and not calls
    assert ingress.execution is execution and not execution.closed
    assert [e for e in state["events"] if e.endswith(".run")] == before
    # grpc-go's deadline timer sends RST_STREAM(CANCEL); it can beat the
    # client's own deadline alarm. Neither terminal error permits redispatch.
    assert result in ({"error": "DEADLINE_EXCEEDED"}, {"error": "CANCELLED"})


def test_revoked_original_admission_never_falls_back_even_on_confirmed_metadata(routed):
    s, _, _, calls, query, _, _ = routed
    method = frontend.original.module.METHODS[0]
    raw = frontend.original.requests(s["frame"])[0]
    assert query(method, raw)[1] == 0
    before = [e for e in s["events"] if e.endswith(".run")]
    s["frame"].source.current = lambda: (_ for _ in ()).throw(ValueError("TEST-revoked"))
    assert query(method, raw)[0] == {"error": "UNAVAILABLE"}
    assert not calls and [e for e in s["events"] if e.endswith(".run")] == before


def test_original_primary_connection_loss_never_reconnects_or_calls_native(routed):
    _, _, _, calls, query, raw, _ = routed
    raw.shutdown(socket.SHUT_RDWR)  # TEST-owned original description, not node/containerd.
    for _ in range(2):
        result, code = query(R + "Version", b"")
        assert code == wire.PRIMARY and result == {"error": "UNAVAILABLE"}
    assert not calls


def test_large_scoped_packet_still_requires_original_32KiB_full_approval(routed):
    _, _, _, calls, query, _, _ = routed
    raw = b"\x0a\x40" + b"2" * 64 + b"\x12\x80\x80\x04" + b"x" * 65536
    result, code = query(R + "StartContainer", raw)
    assert code == 2 and result == {"error": "INVALID_ARGUMENT"} and not calls


def test_same_original_channel_concurrent_native_calls_do_not_mix_nonces(routed):
    s, _, ingress, calls, _, _, _ = routed

    def serve():
        return [ingress.handle_whole_once() for _ in range(16)]

    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(serve)
        client = s["client"]
        client.stdin.write(
            (json.dumps(dict(method=R + "Version", raw="", parallel=16)) + "\n").encode()
        )
        client.stdin.flush()
        result = json.loads(frontend.original.line(client))
        assert len(result["responses"]) == 16
        assert pending.result(20) == [wire.PRIMARY] * 16
    assert calls == [(R + "Version", b"")] * 16
