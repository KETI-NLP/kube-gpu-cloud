"""Actual sealed Go/Python unary flow; central/scoped daemon replies are TEST."""

import base64
import json
from concurrent.futures import ThreadPoolExecutor

import grpc
import pytest
import test_runtime_cri_views as pure
import test_runtime_kubelet_routed as routed_tests
from gpu_platform_agent import runtime_kubelet_packet as transport
from gpu_platform_agent import runtime_kubelet_queries as agent_queries
from gpu_platform_agent.runtime_kubelet_outcome import KubeletIngressError
from gpu_platform_evidence import runtime_cri_packets as packet
from gpu_platform_evidence import runtime_cri_views as views
from gpu_platform_evidence.runtime_cri_wire import message

target = routed_tests.target
declaration = routed_tests.declaration
coordinator = routed_tests.coordinator
bridge_binary = routed_tests.bridge_binary
prepared = routed_tests.prepared
routed = routed_tests.routed


def configure(routed, monkeypatch, method):
    s, _, _, _, _, _, _ = routed
    scoped_calls = []
    name = method.rsplit("/", 1)[1]
    response = pure.scoped_reply(s["view_scope"], name)

    def scoped(frame, method, raw):
        assert frame is s["frame"]
        # Real query/Owned ports lock this SAME non-reentrant original frame.
        # Fail promptly instead of allowing a TEST stub to conceal deadlock.
        assert frame.lock.acquire(timeout=1), "nested original query lock"
        try:
            scoped_calls.append((method, raw))
            return response
        finally:
            frame.lock.release()

    monkeypatch.setattr(agent_queries, "query", scoped)  # Explicit TEST daemon port only.
    primary = message(name + "Response")()
    row = getattr(primary, views.FIELDS[name]).add()
    row.id = "TEST-ordinary"
    if name == "ListContainers":
        row.pod_sandbox_id = "TEST-ordinary-parent"
    s["primary_reply"] = lambda method, raw, context: primary.SerializeToString()
    return s, scoped_calls, response, primary


@pytest.mark.parametrize("method", views.METHODS)
def test_actual_original_channel_round_trip_common_lists(routed, monkeypatch, method):
    s, scoped_calls, response, primary = configure(routed, monkeypatch, method)
    _, owner, _, primary_calls, call, _, _ = routed
    for create_method, raw in zip(
        routed_tests.frontend.original.module.METHODS[:3],
        routed_tests.frontend.original.requests(s["frame"]),
        strict=True,
    ):
        assert "raw" in call(create_method, raw)[0]
    effects = [e for e in s["events"] if e.endswith(".run")]
    for _ in range(2):
        result, code = call(method, b"")
        assert code == packet.COMPOSED
        expected = views.compose(
            s["view_scope"], method, b"", primary.SerializeToString(), response
        )
        assert base64.b64decode(result["raw"]) == expected
        s["frame"].restart_workers()
    assert primary_calls == [(method, b"")] * 2 and len(scoped_calls) == 2
    assert owner.ingress is s["frame"].kubelet_ingress
    assert [e for e in s["events"] if e.endswith(".run")] == effects


@pytest.mark.parametrize("failure", ["primary", "scoped", "conflict", "current"])
def test_either_side_refusal_no_primary_only_reply_or_replay(routed, monkeypatch, failure):
    method = "/runtime.v1.RuntimeService/ListContainers"
    s, scoped_calls, response, _ = configure(routed, monkeypatch, method)
    _, _, _, primary_calls, call, _, _ = routed
    if failure == "primary":

        def refused(method, raw, context):
            context.abort(grpc.StatusCode.PERMISSION_DENIED, "TEST-native-denial")

        s["primary_reply"] = refused
    elif failure == "scoped":
        monkeypatch.setattr(
            agent_queries,
            "query",
            lambda *args: (_ for _ in ()).throw(ValueError("TEST-scoped-loss")),
        )
    elif failure == "current":

        def revoked(method, raw, context):
            s["frame"].source.current = lambda: (_ for _ in ()).throw(ValueError("TEST-revoked"))
            return b""

        s["primary_reply"] = revoked
    else:
        invalid = message("ListContainersResponse").FromString(response)
        invalid.containers[0].state = 0
        s["primary_reply"] = lambda *args: invalid.SerializeToString()
    result, code = call(method, b"")
    assert result == {"error": "PERMISSION_DENIED" if failure == "primary" else "UNAVAILABLE"}
    assert code == 1 and len(primary_calls) == 1
    if failure in {"primary", "current"}:
        assert scoped_calls == []
    assert not any(e.endswith(".run") for e in s["events"])


def test_large_ordinary_reply_is_not_reduced_to_scoped_32k_limit(routed, monkeypatch):
    method = "/runtime.v1.RuntimeService/ListContainers"
    _, _, _, primary = configure(routed, monkeypatch, method)
    for i in range(2048):
        row = primary.containers.add()
        row.id = "TEST-ordinary-" + str(i)
        row.pod_sandbox_id = "TEST-ordinary-parent"
    result, code = routed[4](method, b"")
    assert code == packet.COMPOSED and len(base64.b64decode(result["raw"])) > 32768


def test_short_ID_keeps_primary_first_raw_and_scoped_bound_copy(routed, monkeypatch):
    method = "/runtime.v1.RuntimeService/ListContainers"
    s, scoped_calls, response, _ = configure(routed, monkeypatch, method)
    request = message("ListContainersRequest")()
    request.filter.id = "2" * 8
    raw = request.SerializeToString()
    s["primary_reply"] = lambda *args: b""
    result, code = routed[4](method, raw)
    assert code == packet.COMPOSED and base64.b64decode(result["raw"]) == response
    assert routed[3] == [(method, raw)]
    assert message("ListContainersRequest").FromString(scoped_calls[0][1]).filter.id == "2" * 64


def test_final_permission_recheck_denies_even_after_both_successful_replies(routed, monkeypatch):
    method = "/runtime.v1.RuntimeService/ListContainers"
    s, scoped_calls, _, _ = configure(routed, monkeypatch, method)
    compose = views.compose

    def revoked(*args):
        value = compose(*args)
        s["frame"].source.current = lambda: (_ for _ in ()).throw(ValueError("TEST-revoked"))
        return value

    monkeypatch.setattr(views, "compose", revoked)
    result, code = routed[4](method, b"")
    assert result == {"error": "UNAVAILABLE"} and code == 1
    assert len(routed[3]) == len(scoped_calls) == 1


@pytest.mark.parametrize("failure", ["nonce", "phase", "abort-with-data"])
def test_bad_second_phase_latches_transport_without_closing_original_execution(
    routed, monkeypatch, failure
):
    s, _, ingress, calls, _, _, _ = routed
    method = "/runtime.v1.RuntimeService/ListContainers"
    nonce = b"TEST-correlation"
    replies = iter(
        [
            (nonce, packet.METHODS.index(method) + 1, b""),
            (
                b"changed-nonce-16" if failure == "nonce" else nonce,
                packet.PRIMARY if failure == "phase" else packet.PRIMARY_ABORT,
                b"bad" if failure == "abort-with-data" else b"",
            ),
        ]
    )
    monkeypatch.setattr(transport, "receive", lambda *args: next(replies))
    monkeypatch.setattr(transport, "send", lambda *args: None)
    with pytest.raises(KubeletIngressError):
        ingress.handle_whole_once()
    assert ingress.whole_lost and not calls and not s["frame"].closed


def test_merge_transport_loss_does_not_send_second_reply_or_repeat_native_IO(routed, monkeypatch):
    s, _, ingress, calls, _, _, _ = routed
    method = "/runtime.v1.RuntimeService/ListContainers"
    received = []
    sent = []

    def receive(*args):
        received.append(True)
        if len(received) == 1:
            return b"TEST-correlation", packet.METHODS.index(method) + 1, b""
        raise KubeletIngressError()

    monkeypatch.setattr(transport, "receive", receive)
    monkeypatch.setattr(transport, "send", lambda *args: sent.append(args[2]))
    with pytest.raises(KubeletIngressError):
        ingress.handle_whole_once()
    assert ingress.whole_lost and sent == [packet.MERGE] and not calls and not s["frame"].closed


def test_concurrent_common_lists_never_mix_phase_or_original_nonce(routed, monkeypatch):
    method = "/runtime.v1.RuntimeService/ListContainers"
    s, scoped_calls, _, _ = configure(routed, monkeypatch, method)

    def serve():
        return [routed[2].handle_whole_once() for _ in range(16)]

    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(serve)
        client = s["client"]
        client.stdin.write((json.dumps(dict(method=method, raw="", parallel=16)) + "\n").encode())
        client.stdin.flush()
        result = json.loads(routed_tests.frontend.original.line(client))
        assert len(result["responses"]) == 16
        assert len(set(result["responses"])) == 1
        assert pending.result(20) == [packet.COMPOSED] * 16
    assert len(routed[3]) == len(scoped_calls) == 16


def test_primary_refusal_is_drained_before_next_original_request(routed, monkeypatch):
    method = "/runtime.v1.RuntimeService/ListContainers"
    s, scoped_calls, _, primary = configure(routed, monkeypatch, method)

    def refused(method, raw, context):
        context.abort(grpc.StatusCode.NOT_FOUND, "TEST-original-refusal")

    s["primary_reply"] = refused
    assert routed[4](method, b"") == ({"error": "NOT_FOUND"}, 1)
    assert not scoped_calls and not routed[2].whole_lost
    s["primary_reply"] = lambda *args: primary.SerializeToString()
    assert routed[4](method, b"")[1] == packet.COMPOSED
    assert len(routed[3]) == 2 and len(scoped_calls) == 1 and not routed[2].whole_lost
