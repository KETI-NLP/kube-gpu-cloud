"""Original two-feed event metadata, never lifecycle/fence/physical authority.

Keep each native feed's receive order. There is no cross-feed clock ordering,
new membership, replay journal, accounting, or return proof in these records.
"""

from google.protobuf.message import DecodeError

from gpu_platform_evidence.node_observation import require
from gpu_platform_evidence.runtime_cri_domains import MAX_PRIMARY_WIRE
from gpu_platform_evidence.runtime_cri_queries import (
    QueryScope,
    closed,
    container_record,
    sandbox_record,
)
from gpu_platform_evidence.runtime_cri_views import _carriers
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE, message

METHOD = "/runtime.v1.RuntimeService/GetContainerEvents"


def request(raw):
    value = closed(raw, "GetEventsRequest")
    require(not value.SerializeToString())
    return b""  # Frozen empty request, not a subscription grant.


def select(scope, raw, *, scoped):
    """Return the FIRST bytes or None for a foreign scoped-store event only.

    Primary claiming the protected ID/Pod is a routing conflict, not a second
    event authority. A scoped event cannot enroll a locally unissued member.
    """
    require(type(scope) is QueryScope and type(scoped) is bool)
    original, _ = scope.original()
    require(type(raw) is bytes and len(raw) <= (MAX_WIRE if scoped else MAX_PRIMARY_WIRE))
    descriptor = message("ContainerEventResponse").DESCRIPTOR
    _carriers(raw, descriptor)
    try:
        event = (
            closed(raw, "ContainerEventResponse")
            if scoped
            else message("ContainerEventResponse").FromString(raw)
        )
    except DecodeError:
        raise ValueError("RuntimeCRIEventRejected") from None
    require(bool(event.container_id) and event.created_at > 0)
    require(event.container_event_type in range(4))
    own_ids = {v for v in (scope.sandbox_id, scope.container_id) if v is not None}
    pod = event.pod_sandbox_status
    claimed = (
        event.container_id in own_ids
        or (scope.sandbox_id is not None and pod.id == scope.sandbox_id)
        or (
            pod.HasField("metadata")
            and (pod.metadata.namespace, pod.metadata.uid)
            == (original.config.metadata.namespace, original.config.metadata.uid)
        )
        or any(c.id in own_ids for c in event.containers_statuses)
    )
    if not scoped:
        require(not claimed)
        return raw  # Original ordinary raw, not a normalized/adopted event.
    if not claimed:
        return None  # Foreign store filtering only; not absence/return proof.
    require(event.HasField("pod_sandbox_status") and event.container_id in own_ids)
    sandbox_record(pod, scope)
    require(len(event.containers_statuses) <= 1)
    for container in event.containers_statuses:
        container_record(container, scope)
    return raw
