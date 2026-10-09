"""Frozen event wire/scope fixtures are TEST, never allocation/return proof."""

from dataclasses import replace

import pytest
import test_runtime_cri_views as old
import test_runtime_kubelet_queries as query
from gpu_platform_evidence import runtime_cri_events as events
from gpu_platform_evidence import runtime_cri_packets as packets
from gpu_platform_evidence.runtime_cri_queries import wire
from gpu_platform_evidence.runtime_cri_wire import message

target = old.target
declaration = old.declaration
scope = old.scope


def event(scope, kind=0, timestamp=1):
    value = message("ContainerEventResponse")()
    value.container_id = scope.original.container_id
    value.container_event_type, value.created_at = kind, timestamp
    state = dict(sandbox=0, container=1)
    value.pod_sandbox_status.CopyFrom(
        query.reply(
            "PodSandboxStatus",
            query.query_wire("PodSandboxStatus", scope.original),
            scope.original,
            state,
        ).status
    )
    value.containers_statuses.add().CopyFrom(
        query.reply(
            "ContainerStatus",
            query.query_wire("ContainerStatus", scope.original),
            scope.original,
            state,
        ).status
    )
    return value


@pytest.mark.parametrize("kind", range(4))
def test_original_scoped_events_preserve_first_bytes_receive_order_not_authority(scope, kind):
    raw = wire(event(scope, kind))
    assert events.select(scope.original, raw, scoped=True) is raw
    for timestamp in (5, 2, 2, 1):
        raw = wire(event(scope, kind, timestamp))
        assert events.select(scope.original, raw, scoped=True) is raw


@pytest.mark.parametrize(
    "failure",
    [
        "CID",
        "SID",
        "metadata",
        "labels",
        "annotations",
        "foreign-child",
        "duplicate-child",
        "missing-pod",
        "time",
        "type",
        "unissued",
        "unknown",
        "duplicate-ID",
    ],
)
def test_event_cannot_enroll_adopt_or_rewrite_original_member(scope, failure):
    value, original = event(scope), scope.original
    if failure == "CID":
        value.container_id = "f" * 64
    elif failure == "SID":
        value.pod_sandbox_status.id = "f" * 64
    elif failure == "metadata":
        value.pod_sandbox_status.metadata.name = "foreign"
    elif failure == "labels":
        value.pod_sandbox_status.labels["TEST"] = "foreign"
    elif failure == "annotations":
        value.pod_sandbox_status.annotations["TEST"] = "foreign"
    elif failure == "foreign-child":
        value.containers_statuses[0].id = "f" * 64
    elif failure == "duplicate-child":
        value.containers_statuses.add().CopyFrom(value.containers_statuses[0])
    elif failure == "missing-pod":
        value.ClearField("pod_sandbox_status")
    elif failure == "time":
        value.created_at = 0
    elif failure == "type":
        value.container_event_type = 9
    elif failure == "unissued":
        original = replace(original, sandbox_id=None, container_id=None)
    raw = wire(value)
    if failure == "unknown":
        raw += b"\xa0\x06\x01"
    elif failure == "duplicate-ID":
        raw += b"\x0a\x40" + b"2" * 64
    with pytest.raises(ValueError):
        events.select(original, raw, scoped=True)


def test_scoped_foreign_store_filtered_but_primary_original_raw_preserved(scope):
    value = event(scope)
    value.container_id = value.pod_sandbox_status.id = "f" * 64
    value.pod_sandbox_status.metadata.uid = "TEST-foreign"
    value.ClearField("containers_statuses")
    raw = wire(value)
    assert events.select(scope.original, raw, scoped=True) is None
    assert events.select(scope.original, raw, scoped=False) is raw


@pytest.mark.parametrize("claim", ["CID", "SID", "UID", "child"])
def test_primary_cannot_be_second_authority_for_original_scope(scope, claim):
    value = event(scope)
    value.container_id = value.pod_sandbox_status.id = "f" * 64
    value.pod_sandbox_status.metadata.uid = "TEST-foreign"
    value.ClearField("containers_statuses")
    if claim == "CID":
        value.container_id = scope.original.container_id
    elif claim == "SID":
        value.pod_sandbox_status.id = scope.original.sandbox_id
    elif claim == "UID":
        value.pod_sandbox_status.metadata.uid = scope.original.original()[0].config.metadata.uid
    else:
        value.containers_statuses.add().id = scope.original.container_id
    with pytest.raises(ValueError):
        events.select(scope.original, wire(value), scoped=False)


@pytest.mark.parametrize("raw", [b"\x08\x01", b"\x00", b"\x0a\x00"])
def test_empty_frozen_request_does_not_open_unknown_subscription(raw):
    assert events.request(b"") == b""
    with pytest.raises(ValueError):
        events.request(raw)


@pytest.mark.parametrize("size", [32768, 16 << 20])
def test_ordinary_full_original_boundary_does_not_expand_scoped_approval(scope, size):
    value = message("ContainerEventResponse")(container_id="TEST-ordinary", created_at=1)
    value.pod_sandbox_status.network.ip = "x" * size
    overhead = len(value.SerializeToString()) - size
    value.pod_sandbox_status.network.ip = "x" * (size - overhead)
    raw = value.SerializeToString()
    # Nested length varint may shorten after trimming at a boundary.
    value.pod_sandbox_status.network.ip += "x" * (size - len(raw))
    raw = value.SerializeToString()
    assert len(raw) == size and events.select(scope.original, raw, scoped=False) is raw
    if size > 32768:
        with pytest.raises(ValueError):
            events.select(scope.original, raw, scoped=True)


def test_previous_unary_only_whole_protocol_not_adopted_as_event_contract():
    raw = packets.encode(b"n" * 16, packets.EVENT_OPEN, 0, 0, b"")
    assert raw[:8] == b"GPCRID05"
    with pytest.raises(ValueError):
        packets.decode(b"GPCRID04" + raw[8:])
