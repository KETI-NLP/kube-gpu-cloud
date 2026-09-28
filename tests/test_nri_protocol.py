"""Wire fragmentation, independent logical channels, callback order and redaction."""

import copy
import socket
import struct
from uuid import uuid4

import pytest
from gpu_platform_agent.nri_observer import EVENT_MASK, NriObserverSession
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.nri_wire import PLUGIN, RUNTIME, Decoder, Frame, decode, message, pack


class Sink:
    def __init__(self):
        self.records = []
        self.fail = False

    def append(self, record):
        if self.fail:
            raise OSError("private-storage-error")
        self.records.append(copy.deepcopy(record))


@pytest.fixture
def peer():
    observer, runtime = socket.socketpair()
    runtime.settimeout(0.3)
    uid = str(uuid4())
    sink = Sink()
    session = NriObserverSession(
        observer, sink, frozenset({uid}), runtime_name="containerd", runtime_version="test-build"
    )
    session.start()
    request = Decoder().feed(runtime.recv(4096))[0]
    assert request.channel == RUNTIME and request.stream == 1 and request.kind == 1
    assert decode("ttrpc.Request", request.payload).method == "RegisterPlugin"
    pod = message("PodSandbox")(
        id="a" * 64,
        uid=uid,
        name="rank-0",
        namespace="fixture",
        runtime_handler="nvidia",
        annotations={"token": "secret"},
    )
    container = message("Container")(
        id="b" * 64,
        pod_sandbox_id=pod.id,
        name="worker",
        state=1,
        env=["TOKEN=secret"],
        args=["secret-arg"],
        status_message="secret-message",
    )
    yield session, runtime, sink, pod, container
    observer.close()
    runtime.close()


def callback(runtime, stream, method, body):
    request = message("ttrpc.Request")(
        service="nri.pkg.api.v1alpha1.Plugin",
        method=method,
        payload=body.SerializeToString(),
        timeout_nano=100000000,
    )
    runtime.sendall(pack(Frame(PLUGIN, stream, 1, request.SerializeToString())))


def response(runtime, name):
    frame = Decoder().feed(runtime.recv(8192))[0]
    result = decode("ttrpc.Response", frame.payload)
    assert result.status.code == 0
    return decode(name, result.payload)


def configure(peer):
    session, runtime, _, _, _ = peer
    callback(
        runtime,
        1,
        "Configure",
        message("ConfigureRequest")(
            runtime_name="containerd", runtime_version="test-build", config="secret-config"
        ),
    )
    session.poll(timeout=0.3)
    assert response(runtime, "ConfigureResponse").events == EVENT_MASK


def test_containerd_wire_v_prefix_maps_only_to_registered_runtime_pin(peer):
    session, runtime, sink, _, _ = peer
    callback(
        runtime,
        1,
        "Configure",
        message("ConfigureRequest")(
            runtime_name="containerd", runtime_version="vtest-build", config="secret-config"
        ),
    )
    session.poll(timeout=0.3)
    assert response(runtime, "ConfigureResponse").events == EVENT_MASK
    assert sink.records[0]["body"]["projection"] == [
        {"runtime_name": "containerd", "runtime_version": "test-build"}
    ]


@pytest.mark.parametrize("runtime_version", ["vvtest-build", "Vtest-build", "vtest-build+drift"])
def test_containerd_wire_version_normalization_rejects_other_drift(peer, runtime_version):
    session, runtime, _, _, _ = peer
    callback(
        runtime,
        1,
        "Configure",
        message("ConfigureRequest")(runtime_name="containerd", runtime_version=runtime_version),
    )
    with pytest.raises(ValueError, match="RuntimePinMismatch"):
        session.poll(timeout=0.3)


def ready(peer):
    session, runtime, _, _, _ = peer
    configure(peer)
    runtime.sendall(pack(Frame(RUNTIME, 1, 2, message("ttrpc.Response")().SerializeToString())))
    session.poll(timeout=0.3)
    callback(runtime, 3, "Synchronize", message("SynchronizeRequest")())
    session.poll(timeout=0.3)
    assert not response(runtime, "SynchronizeResponse").more
    assert session.ready


@pytest.mark.parametrize("size", [1, 2, 3, 7, 8, 9, 10, 11, 17, 32, 128, 4096])
def test_every_network_fragment_size_preserves_both_channels(size):
    expected = [
        Frame(PLUGIN, 1, 1, b"payload"),
        Frame(RUNTIME, 1, 2, b"other"),
        Frame(PLUGIN, 3, 1, b""),
    ]
    wire = b"".join(pack(f) for f in expected)
    decoder = Decoder()
    actual = []
    for start in range(0, len(wire), size):
        actual.extend(decoder.feed(wire[start : start + size]))
    assert actual == expected
    decoder.eof()


def test_mux_chunks_may_split_rpc_headers_and_interleave_channels():
    first = pack(Frame(PLUGIN, 1, 1, b"abcd"))[8:]
    other = pack(Frame(RUNTIME, 1, 2, b"efgh"))
    wire = (
        struct.pack(">II", 1, 5)
        + first[:5]
        + other
        + struct.pack(">II", 1, len(first) - 5)
        + first[5:]
    )
    assert Decoder().feed(wire) == [Frame(RUNTIME, 1, 2, b"efgh"), Frame(PLUGIN, 1, 1, b"abcd")]


@pytest.mark.parametrize(
    "wire",
    [
        struct.pack(">II", 0, 0),
        struct.pack(">II", 3, 0),
        struct.pack(">II", 1, 4 * 1024 * 1024 + 11),
        struct.pack(">II", 1, 10) + struct.pack(">IIBB", 4 * 1024 * 1024 + 1, 1, 1, 0),
        struct.pack(">II", 1, 10) + struct.pack(">IIBB", 0, 2, 1, 0),
        struct.pack(">II", 1, 10) + struct.pack(">IIBB", 0, 1, 3, 0),
        struct.pack(">II", 1, 10) + struct.pack(">IIBB", 0, 1, 1, 1),
    ],
)
def test_invalid_headers_poison_decoder_before_payload_allocation(wire):
    decoder = Decoder()
    with pytest.raises(ValueError):
        decoder.feed(wire)
    with pytest.raises(ValueError, match="DecoderClosed"):
        decoder.feed(b"")


@pytest.mark.parametrize("cut", [1, 7, 8, 9, 17, 18])
def test_eof_with_truncated_header_or_payload_is_gap(cut):
    decoder = Decoder()
    decoder.feed(pack(Frame(PLUGIN, 1, 1, b"abcd"))[:cut])
    with pytest.raises(ValueError, match="TruncatedFrame"):
        decoder.eof()


def test_callback_batch_limit_and_protobuf_corruption():
    with pytest.raises(ValueError, match="FrameBatchLimit"):
        Decoder().feed(pack(Frame(PLUGIN, 1, 1, b"")) * 65)
    with pytest.raises(ValueError, match="InvalidProtobuf"):
        decode("StateChangeEvent", b"\xff")


def test_registration_response_can_follow_configure_without_deadlock(peer):
    ready(peer)
    assert peer[0].state == "Observing" and len(peer[2].records) == 2


def test_chunked_sync_containers_before_pods_and_redaction(peer):
    session, runtime, sink, pod, container = peer
    configure(peer)
    callback(
        runtime, 3, "Synchronize", message("SynchronizeRequest")(containers=[container], more=True)
    )
    session.poll(timeout=0.3)
    assert response(runtime, "SynchronizeResponse").more and len(sink.records) == 1
    callback(runtime, 5, "Synchronize", message("SynchronizeRequest")(pods=[pod]))
    session.poll(timeout=0.3)
    assert not response(runtime, "SynchronizeResponse").more
    projected = sink.records[-1]["body"]["projection"]
    assert projected[0]["assessment"] == "RecoveredUnproven"
    assert projected[0]["container"]["started_at"] is None
    assert b"secret" not in canonical(sink.records)
    assert not session.ready  # Runtime RegisterPlugin response still absent.


@pytest.mark.parametrize(
    "kind,method,wire_type,event",
    [
        ("Create", "CreateContainer", "CreateContainerRequest", None),
        ("PostCreate", "StateChange", "StateChangeEvent", 5),
        ("Start", "StateChange", "StateChangeEvent", 6),
        ("PostStart", "StateChange", "StateChangeEvent", 7),
        ("Stop", "StopContainer", "StopContainerRequest", None),
        ("Remove", "StateChange", "StateChangeEvent", 11),
    ],
)
def test_callbacks_never_request_mutations_or_publish_accounting(
    peer, kind, method, wire_type, event
):
    ready(peer)
    session, runtime, sink, pod, container = peer
    body = message(wire_type)(pod=pod, container=container)
    if event:
        body.event = event
    callback(runtime, 5, method, body)
    session.poll(timeout=0.3)
    reply = response(runtime, method + "Response" if method != "StateChange" else "Empty")
    assert not reply.ListFields()
    record = sink.records[-1]
    assert record["body"]["kind"] == kind and record["head"] == digest(record["body"])
    assert record["body"]["previous_hash"] == sink.records[-2]["head"]
    assert not any(
        record["body"][k]
        for k in ("execution_enabled", "release_verified", "accounting_eligible", "wire_preserved")
    )
    assert b"secret" not in canonical(record)


@pytest.mark.parametrize(
    "failure",
    [
        "before_sync",
        "wrong_runtime",
        "unknown_method",
        "repeated_stream",
        "sandbox",
        "negative_time",
        "invalid_event",
        "registration_error",
    ],
)
def test_bad_callback_causes_gap_and_no_success_response(peer, failure):
    session, runtime, sink, pod, container = peer
    if failure == "wrong_runtime":
        callback(
            runtime,
            1,
            "Configure",
            message("ConfigureRequest")(runtime_name="wrong", runtime_version="test-build"),
        )
    elif failure == "before_sync":
        configure(peer)
        callback(
            runtime,
            3,
            "StateChange",
            message("StateChangeEvent")(event=6, pod=pod, container=container),
        )
    elif failure == "registration_error":
        result = message("ttrpc.Response")()
        result.status.code = 7
        runtime.sendall(pack(Frame(RUNTIME, 1, 2, result.SerializeToString())))
    else:
        ready(peer)
        if failure == "sandbox":
            container.pod_sandbox_id = "c" * 64
        if failure == "negative_time":
            container.started_at = -1
        callback(
            runtime,
            3 if failure == "repeated_stream" else 5,
            "UpdateContainer" if failure == "unknown_method" else "StateChange",
            message("StateChangeEvent")(
                event=99 if failure == "invalid_event" else 6, pod=pod, container=container
            ),
        )
    with pytest.raises(ValueError):
        session.poll(timeout=0.3)
    assert session.state == "Gap" and not session.ready
    assert runtime.recv(8192) == b""
    assert b"secret" not in canonical(sink.records)


def test_sink_failure_closes_without_ack(peer):
    ready(peer)
    session, runtime, sink, pod, container = peer
    sink.fail = True
    callback(
        runtime,
        5,
        "StateChange",
        message("StateChangeEvent")(event=6, pod=pod, container=container),
    )
    with pytest.raises(OSError):
        session.poll(timeout=0.3)
    assert session.state == "Gap" and runtime.recv(8192) == b""


@pytest.mark.parametrize("mode", ["timeout", "eof", "partial"])
def test_connection_loss_preserves_gap_and_requires_new_session(peer, mode):
    ready(peer)
    session, runtime, sink, _, _ = peer
    if mode == "partial":
        runtime.sendall(b"\x00\x00")
    if mode != "timeout":
        runtime.shutdown(socket.SHUT_WR)
    with pytest.raises((TimeoutError, EOFError, ValueError)):
        session.poll(timeout=0.02)
    assert session.state == "Gap" and sink.records[-1]["body"]["kind"] == "Gap"
    with pytest.raises(ValueError):
        session.start()
    with pytest.raises(ValueError):
        session.poll()


def test_ready_idle_does_not_invent_gap_or_lose_next_callback(peer):
    ready(peer)
    session, runtime, sink, pod, container = peer
    previous = session.head
    for _ in range(2):
        assert session.poll(timeout=0.01, allow_idle=True) == 0
    assert session.ready and session.head == previous and len(sink.records) == 2
    callback(
        runtime,
        5,
        "StateChange",
        message("StateChangeEvent")(event=6, pod=pod, container=container),
    )
    assert session.poll(timeout=0.3, allow_idle=True) == 1
    assert not response(runtime, "Empty").ListFields()
    assert sink.records[-1]["body"]["previous_hash"] == previous


def test_idle_policy_never_accepts_partial_frame_or_handshake_timeout(peer):
    session, runtime, sink, _, _ = peer
    assert not session.ready
    with pytest.raises(TimeoutError):
        session.poll(timeout=0.01, allow_idle=True)
    assert session.state == "Gap" and sink.records[-1]["body"]["kind"] == "Gap"


@pytest.mark.parametrize("cut", [2, 8, 17])
def test_idle_policy_treats_incomplete_wire_as_gap(peer, cut):
    ready(peer)
    session, runtime, sink, _, _ = peer
    runtime.sendall(pack(Frame(PLUGIN, 5, 1, b"abc"))[:cut])
    with pytest.raises(TimeoutError):
        session.poll(timeout=0.01, allow_idle=True)
    assert session.state == "Gap" and sink.records[-1]["body"]["kind"] == "Gap"
    assert sink.records[-1]["body"]["projection"] == [{"reason": "TransportTimeout"}]


def test_idle_policy_does_not_hide_sink_timeout_or_ack(peer):
    ready(peer)
    session, runtime, sink, pod, container = peer
    prior = len(sink.records)

    def unavailable(_record):
        raise TimeoutError("sink commit outcome unknown")

    sink.append = unavailable
    callback(
        runtime,
        5,
        "StateChange",
        message("StateChangeEvent")(event=6, pod=pod, container=container),
    )
    with pytest.raises(TimeoutError, match="sink commit outcome unknown"):
        session.poll(timeout=0.3, allow_idle=True)
    assert session.state == "Gap" and session.sink_uncertain
    assert session.pending_record is not None and len(sink.records) == prior
    assert runtime.recv(8192) == b""


def test_new_connection_has_new_session_and_no_synthesized_history(peer):
    ready(peer)
    previous = peer[0].session_id
    peer[0].close()
    a, b = socket.socketpair()
    try:
        new = NriObserverSession(
            a, Sink(), peer[0].pod_uids, runtime_name="containerd", runtime_version="test-build"
        )
        assert new.session_id != previous and new.sequence == 0 and not new.ready
    finally:
        a.close()
        b.close()


def test_unselected_pod_is_not_persisted(peer):
    ready(peer)
    session, runtime, sink, pod, container = peer
    pod.uid = str(uuid4())
    callback(
        runtime,
        5,
        "StateChange",
        message("StateChangeEvent")(event=6, pod=pod, container=container),
    )
    session.poll(timeout=0.3)
    response(runtime, "Empty")
    assert sink.records[-1]["body"]["projection"] == []
    assert pod.uid.encode() not in canonical(sink.records)


def test_sync_limit_before_unbounded_retention(peer):
    configure(peer)
    session, runtime, _, pod, _ = peer
    callback(runtime, 3, "Synchronize", message("SynchronizeRequest")(pods=[pod] * 1025))
    with pytest.raises(ValueError):
        session.poll(timeout=0.3)
    assert session.state == "Gap"


def test_sink_commit_then_lost_ack_does_not_reuse_sequence_for_gap(peer):
    ready(peer)
    session, runtime, sink, pod, container = peer
    original = sink.append

    def commit_then_fail(record):
        original(record)
        raise OSError("lost storage acknowledgement")

    sink.append = commit_then_fail
    callback(
        runtime,
        5,
        "StateChange",
        message("StateChangeEvent")(event=6, pod=pod, container=container),
    )
    with pytest.raises(OSError):
        session.poll(timeout=0.3)
    assert session.state == "Gap" and session.sink_uncertain
    assert len(sink.records) == 3 and sink.records[-1]["body"]["kind"] == "Start"
    assert session.pending_record == sink.records[-1]
    assert session.sequence == 2 and runtime.recv(8192) == b""


def test_empty_mux_chunk_and_multiple_rpc_messages_in_one_mux_chunk():
    raw = pack(Frame(PLUGIN, 1, 1, b"one"))[8:] + pack(Frame(PLUGIN, 3, 1, b"two"))[8:]
    wire = struct.pack(">II", PLUGIN, 0) + struct.pack(">II", PLUGIN, len(raw)) + raw
    assert Decoder().feed(wire) == [Frame(PLUGIN, 1, 1, b"one"), Frame(PLUGIN, 3, 1, b"two")]
