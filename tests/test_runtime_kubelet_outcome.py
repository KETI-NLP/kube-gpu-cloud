"""Actual local pinned Go/HTTP2/Unix/pidfds; creator/native/rights TEST ports.

Refusal codes are not effects, physical return, durable Unknown reconciliation
or actual cluster/GPU acceptance. Reuse the original ingress/Owned fixtures.
"""

import json

import grpc
import pytest
import test_runtime_kubelet_ingress as original
import test_runtime_kubelet_owned as retained_tests
import test_runtime_kubelet_queries as queries
from gpu_platform_agent import runtime_kubelet_outcome as outcome

target = retained_tests.target
declaration = retained_tests.declaration
bridge_binary = retained_tests.bridge_binary
coordinator = retained_tests.coordinator
pipeline = retained_tests.pipeline
daemon = retained_tests.daemon
retained = retained_tests.retained


@pytest.mark.parametrize("operation", [1, 2])
def test_out_of_order_is_recovery_required_no_poison_or_native_dispatch(pipeline, operation):
    _, frame, events, _, _, query, *_ = pipeline
    before = list(events)
    assert query(original.module.METHODS[operation], queries.requests(frame)[operation]) == {
        "error": "FAILED_PRECONDITION"
    }
    assert events == before and not frame.failed and frame.stage == "prepared"
    assert "raw" in query(original.module.METHODS[0], queries.requests(frame)[0])


@pytest.mark.parametrize("state", ["failed", "retiring"])
@pytest.mark.parametrize("operation", range(3))
def test_retained_terminal_stage_not_transient_unavailable_or_new_start(pipeline, state, operation):
    _, frame, events, _, _, query, *_ = pipeline
    setattr(frame, state, True)
    setattr(frame, state + "_pin", True)  # Explicit TEST retained stage only.
    before = list(events)
    for _ in range(2):
        assert query(original.module.METHODS[operation], queries.requests(frame)[operation]) == {
            "error": "FAILED_PRECONDITION"
        }
    assert events == before and frame.status()[state]
    assert not frame.status()["physical_release_verified"]


@pytest.mark.parametrize("operation", range(3))
def test_native_exception_text_cannot_claim_invalid_argument_and_never_reissues(
    pipeline, operation
):
    _, frame, events, _, port, query, *_ = pipeline
    for i in range(operation):
        assert "raw" in query(original.module.METHODS[i], queries.requests(frame)[i])
    run = port.run
    name = ("sandbox-rpc", "create", "start")[operation]

    def lost(self):
        result = run(self)
        if self.name == name:
            raise ValueError("RuntimeKubeletRequestRejected TEST-private-message")
        return result

    port.run = lost
    method, raw = original.module.METHODS[operation], queries.requests(frame)[operation]
    assert query(method, raw) == {"error": "UNAVAILABLE"}
    assert query(method, raw) == {"error": "FAILED_PRECONDITION"}
    assert events.count(name + ".run") == 1 and frame.failed


@pytest.mark.parametrize(
    "code",
    [
        grpc.StatusCode.INVALID_ARGUMENT,
        grpc.StatusCode.FAILED_PRECONDITION,
        grpc.StatusCode.PERMISSION_DENIED,
        grpc.StatusCode.NOT_FOUND,
    ],
)
def test_native_daemon_error_code_not_forwarded_or_interpreted_as_authority(pipeline, daemon, code):
    ingress, frame, query = queries.started(pipeline)
    state, calls, _ = daemon

    def fail(_value, context):
        context.abort(code, "TEST private daemon status, not caller/permission proof")

    state["fail"] = fail
    method = queries.wire.RUNTIME + "Version"
    raw = queries.query_wire("Version", queries.scope(frame.value))
    assert query(method, raw) == {"error": "UNAVAILABLE"}
    assert len(calls) == 1 and not frame.failed and method not in ingress.responses
    state["fail"] = None
    assert "raw" in query(method, raw) and len(calls) == 2


@pytest.mark.parametrize("bit", ["permission", "ownership"])
def test_validated_owned_denial_not_transport_loss_and_same_frontend_can_recheck(retained, bit):
    _, frame, query, state, calls, rights, _ = retained
    method = retained_tests.owned.METHODS[0]
    raw = retained_tests.request(method)
    state[bit] = False
    assert query(method, raw) == {"error": "PERMISSION_DENIED"}
    assert not calls and rights and not frame.retiring
    state[bit] = True
    assert query(method, raw) == {"raw": ""} and len(calls) == 1
    assert frame.retiring and not frame.status()["settlement_authorized"]


@pytest.mark.parametrize("bad", [None, 1, "false", "missing"])
def test_unvalidated_owned_snapshot_not_specific_permission_denial(retained, bad):
    _, frame, query, _, calls, _, members = retained

    def broken(_operation):
        return (
            {"permission_current": True}
            if bad == "missing"
            else {"permission_current": bad, "ownership_current": True}
        )

    members[1][7]._inspect = broken  # Explicit TEST original permissions port.
    method = retained_tests.owned.METHODS[0]
    assert query(method, retained_tests.request(method)) == {"error": "UNAVAILABLE"}
    assert not calls and not frame.retiring


@pytest.mark.parametrize("refusal", [2, 3, 4])
def test_error_payload_is_protocol_loss_not_refusal_or_secret_forwarding(pipeline, refusal):
    ingress, frame, events, _, _, _, client, *_ = pipeline
    method, raw = original.module.METHODS[0], queries.requests(frame)[0]
    original.send_client(client, method, raw)
    packet = ingress.channel.recv(original.module.HEADER + original.module.MAX_WIRE + 1)
    ingress.channel.send(
        original.module.MAGIC + packet[8:24] + bytes([refusal]) + b"TEST-private-error-body"
    )
    assert json.loads(original.line(client)) == {"error": "UNAVAILABLE"}
    original.send_client(client, method, raw)
    assert json.loads(original.line(client)) == {"error": "UNAVAILABLE"}
    ingress.channel.settimeout(0.05)
    with pytest.raises(TimeoutError):
        ingress.channel.recv(1)
    assert not any(e.endswith(".run") for e in events) and not frame.failed


def test_local_policy_tamper_does_not_become_request_or_permission_fault(pipeline):
    ingress, frame, events, *_ = pipeline
    frame.failed = True  # Deliberately NOT the original pinned stage.
    before = list(events)
    with pytest.raises(outcome.KubeletIngressError) as rejected:
        ingress.dispatch(original.module.METHODS[0], queries.requests(frame)[0])
    assert type(rejected.value) is outcome.KubeletIngressError and rejected.value.outcome == 1
    assert events == before
