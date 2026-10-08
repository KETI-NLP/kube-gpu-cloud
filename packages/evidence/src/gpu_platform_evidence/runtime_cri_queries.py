"""Scoped CRI read wire, never native/Ready/fence/release/settlement authority.

Use the unchanged pinned descriptor. Native protobuf map/field ordering may
differ: check complete parsed scope and unknown fields, not serializer order.
Every forwarded request is canonical and bound BEFORE IO to original IDs/images.
"""

import re
from dataclasses import dataclass

from google.protobuf.message import DecodeError

from gpu_platform_evidence.node_observation import require, sha
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE, decode, message

RUNTIME = "/runtime.v1.RuntimeService/"
IMAGE = "/runtime.v1.ImageService/"
METHODS = tuple(
    RUNTIME + n
    for n in (
        "Version",
        "Status",
        "PodSandboxStatus",
        "ListPodSandbox",
        "ContainerStatus",
        "ListContainers",
    )
) + tuple(IMAGE + n for n in ("ImageStatus", "ListImages"))


def wire(value):
    raw = value.SerializeToString(deterministic=True)
    require(len(raw) <= MAX_WIRE)
    return raw


def closed(raw, name):
    require(type(raw) is bytes and len(raw) <= MAX_WIRE)
    try:
        value = message(name).FromString(raw)
        full = wire(value)
        value.DiscardUnknownFields()
        require(wire(value) == full)
        return value
    except DecodeError:
        raise ValueError("RuntimeCRIQueryRejected") from None


@dataclass(frozen=True)
class QueryScope:
    sandbox_raw: bytes
    create_raw: bytes
    sandbox_image: str
    sandbox_id: str | None
    container_id: str | None

    def original(self):
        sandbox = decode(self.sandbox_raw, "RunPodSandboxRequest")
        create = decode(self.create_raw, "CreateContainerRequest")
        require(sandbox.HasField("config") and sandbox.config.HasField("metadata"))
        require(create.HasField("config") and create.config.HasField("metadata"))
        require(create.sandbox_config == sandbox.config and not create.pod_sandbox_id)
        require(type(self.sandbox_image) is str and bool(self.sandbox_image))
        for value in (self.sandbox_id, self.container_id):
            if value is not None:
                sha(value)
        require(self.container_id is None or self.sandbox_id is not None)
        return sandbox, create


@dataclass(frozen=True)
class QueryPlan:
    scope: QueryScope
    name: str
    requests: tuple[bytes, ...]
    images: tuple[str, ...] = ()


def prepare(scope, method, raw):
    require(type(scope) is QueryScope and type(method) is str and method in METHODS)
    sandbox, create = scope.original()
    name = method.rsplit("/", 1)[1]
    q = closed(raw, name + "Request")
    if hasattr(q, "verbose"):
        require(not q.verbose)  # No native debug info/config/env/path disclosure.
    if name == "Version":
        require(re.fullmatch(r"[A-Za-z0-9_.+-]{1,64}", q.version) is not None)
    elif name == "PodSandboxStatus":
        require(scope.sandbox_id is not None and q.pod_sandbox_id == scope.sandbox_id)
    elif name == "ContainerStatus":
        require(scope.container_id is not None and q.container_id == scope.container_id)
    elif name in {"ListPodSandbox", "ListContainers"}:
        f = q.filter
        sandbox_query = name == "ListPodSandbox"
        own = scope.sandbox_id if sandbox_query else scope.container_id
        require(not f.id or (own is not None and f.id == own))
        if not sandbox_query:
            require(not f.pod_sandbox_id or f.pod_sandbox_id == scope.sandbox_id)
        original = sandbox.config if sandbox_query else create.config
        require(all(original.labels.get(k) == v for k, v in f.label_selector.items()))
        if f.HasField("state"):
            require(f.state.state in (range(2) if sandbox_query else range(4)))
        if own is None:
            return QueryPlan(scope, name, ())  # Locally unissued ONLY; not daemon absence proof.
        f.id = own  # Never query the daemon's foreign/unfiltered store.
        if not sandbox_query:
            f.pod_sandbox_id = scope.sandbox_id
    elif name in {"ImageStatus", "ListImages"}:
        image = q.image if name == "ImageStatus" else q.filter.image
        specs = (message("ImageStatusRequest")().image, create.config.image)
        specs[0].image = scope.sandbox_image
        approved = {s.image: s for s in specs}
        if image.image:
            require(image.image in approved and image == approved[image.image])
            refs = (image.image,)
        else:
            require(name == "ListImages" and not wire(image))
            refs = tuple(approved)
        queries = []
        for reference in refs:
            bound = message(name + "Request")()
            selected = bound.image if name == "ImageStatus" else bound.filter.image
            selected.CopyFrom(approved[reference])
            queries.append(wire(bound))
        return QueryPlan(scope, name, tuple(queries), refs)
    return QueryPlan(scope, name, (wire(q),))


def sandbox_record(record, scope):
    original, _ = scope.original()
    require(scope.sandbox_id is not None and record.id == scope.sandbox_id)
    require(record.HasField("metadata") and record.metadata == original.config.metadata)
    require(record.state in range(2) and record.created_at > 0)
    require(dict(record.labels) == dict(original.config.labels))
    require(dict(record.annotations) == dict(original.config.annotations))
    require(record.runtime_handler in {"", original.runtime_handler})


def container_record(record, scope):
    _, original = scope.original()
    require(scope.container_id is not None and record.id == scope.container_id)
    require(record.HasField("metadata") and record.metadata == original.config.metadata)
    require(record.state in range(4) and record.created_at > 0)
    require(record.image == original.config.image)
    require(dict(record.labels) == dict(original.config.labels))
    require(dict(record.annotations) == dict(original.config.annotations))
    if hasattr(record, "pod_sandbox_id"):
        require(record.pod_sandbox_id == scope.sandbox_id)


def image_record(record, reference):
    require(re.fullmatch(r"sha256:[0-9a-f]{64}", record.id) is not None and record.size > 0)
    require(reference in record.repo_digests)


def verify(plan, index, raw):
    """Complete scoped reply; CRI state/absence is never physical authority."""
    require(type(plan) is QueryPlan and type(index) is int and 0 <= index < len(plan.requests))
    value = closed(raw, plan.name + "Response")
    if hasattr(value, "info"):
        require(not value.info)
    if plan.name == "Version":
        query = closed(plan.requests[index], "VersionRequest")
        require(value.version == query.version and value.runtime_api_version == "v1")
        require(0 < len(value.runtime_name) <= 128 and 0 < len(value.runtime_version) <= 128)
    elif plan.name == "Status":
        require(value.HasField("status"))
        types = [c.type for c in value.status.conditions]
        require(2 <= len(types) <= 64 and len(types) == len(set(types)))
        require({"RuntimeReady", "NetworkReady"} <= set(types))
        require(all(0 < len(t) <= 128 for t in types))
    elif plan.name == "PodSandboxStatus":
        require(value.HasField("status"))
        sandbox_record(value.status, plan.scope)
        require(len(value.containers_statuses) <= 1)
        for record in value.containers_statuses:
            container_record(record, plan.scope)
    elif plan.name == "ContainerStatus":
        require(value.HasField("status"))
        container_record(value.status, plan.scope)
    elif plan.name == "ListPodSandbox":
        require(len(value.items) <= 1)
        for record in value.items:
            sandbox_record(record, plan.scope)
        _filter(value.items, closed(plan.requests[index], "ListPodSandboxRequest").filter)
    elif plan.name == "ListContainers":
        require(len(value.containers) <= 1)
        for record in value.containers:
            container_record(record, plan.scope)
        _filter(value.containers, closed(plan.requests[index], "ListContainersRequest").filter)
    elif plan.name == "ImageStatus":
        if value.HasField("image"):
            image_record(value.image, plan.images[index])
    elif plan.name == "ListImages":
        require(len(value.images) <= 1)
        for record in value.images:
            image_record(record, plan.images[index])
    return value


def _filter(records, criteria):
    for record in records:
        if criteria.HasField("state"):
            require(record.state == criteria.state.state)
        require(all(record.labels.get(k) == v for k, v in criteria.label_selector.items()))


def result(plan, replies):
    require(type(replies) is tuple and len(replies) == len(plan.requests))
    parsed = [verify(plan, index, raw) for index, raw in enumerate(replies)]
    if plan.name == "ListImages":
        value = message("ListImagesResponse")()
        seen: dict[str, bytes] = {}
        for response in parsed:
            for record in response.images:
                if record.id in seen:
                    require(wire(record) == seen[record.id])
                else:
                    seen[record.id] = wire(record)
                    value.images.add().CopyFrom(record)
        return wire(value)
    if not replies:
        require(plan.name in {"ListPodSandbox", "ListContainers"})
        return b""
    require(len(replies) == 1)
    # Preserve verified daemon semantics, not ignored duplicate wire fields or
    # a serializer's map order. Never add/synthesize Ready/Running/Exited.
    return wire(parsed[0])
