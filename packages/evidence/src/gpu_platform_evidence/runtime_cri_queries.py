"""Scoped CRI read wire, never native/Ready/fence/release/settlement authority.

Use the unchanged pinned descriptor. Native protobuf map/field ordering may
differ: check complete parsed scope and unknown fields, not serializer order.
Every forwarded request is canonical and bound BEFORE IO to original IDs/images.
"""

import re
from dataclasses import dataclass

from google.protobuf.message import DecodeError

from gpu_platform_evidence.node_observation import require, sha
from gpu_platform_evidence.runtime_cri_pending import PendingSandboxIdentity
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
ADDITIONAL_METHODS = tuple(
    RUNTIME + n
    for n in (
        "ContainerStats",
        "PodSandboxStats",
        "ListContainerStats",
        "ListPodSandboxStats",
        "ListMetricDescriptors",
        "ListPodSandboxMetrics",
    )
)
ALL_METHODS = METHODS + ADDITIONAL_METHODS  # Legacy eight/15-method indexes are unchanged.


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
    sandbox_raw: bytes | None
    create_raw: bytes | None
    sandbox_image: str
    sandbox_id: str | None
    container_id: str | None
    pending_image_raw: bytes | None = None
    pending_sandbox: PendingSandboxIdentity | None = None

    def original(self):
        if self.sandbox_raw is None:
            require(type(self.pending_sandbox) is PendingSandboxIdentity)
            assert self.pending_sandbox is not None
            require(self.sandbox_id is self.container_id is self.create_raw is None)
            sandbox = self.pending_sandbox
            sandbox.validate()
        else:
            require(self.pending_sandbox is None)
            sandbox = decode(self.sandbox_raw, "RunPodSandboxRequest")
            require(sandbox.HasField("config") and sandbox.config.HasField("metadata"))
        image = None
        if self.pending_image_raw is not None:
            image = decode(self.pending_image_raw, "ImageStatusRequest")
            require(image.HasField("image") and bool(image.image.image) and not image.verbose)
        if self.create_raw is None:
            require(self.container_id is None and image is not None)
            create = None  # An unissued Create has no invented request/config/CID.
        else:
            create = decode(self.create_raw, "CreateContainerRequest")
            require(create.HasField("config") and create.config.HasField("metadata"))
            require(create.sandbox_config == sandbox.config and not create.pod_sandbox_id)
            if image is not None:
                actual = create.config.image
                require(actual.user_specified_image in {"", image.image.image})
                require(
                    actual.image == image.image.image
                    or (
                        actual.user_specified_image == image.image.image
                        and re.fullmatch(r"sha256:[0-9a-f]{64}", actual.image) is not None
                    )
                )
        require(type(self.sandbox_image) is str and bool(self.sandbox_image))
        for value in (self.sandbox_id, self.container_id):
            if value is not None:
                sha(value)
        require(self.container_id is None or self.sandbox_id is not None)
        return sandbox, create

    def container_labels(self):
        sandbox, create = self.original()
        if create is not None:
            return dict(create.config.labels)
        m = sandbox.config.metadata
        return {
            "io.kubernetes.pod.name": m.name,
            "io.kubernetes.pod.namespace": m.namespace,
            "io.kubernetes.pod.uid": m.uid,
            "io.kubernetes.container.name": "engine",
        }

    def application_image(self):
        _, create = self.original()
        if self.pending_image_raw is not None:
            return decode(self.pending_image_raw, "ImageStatusRequest").image
        if create is not None:
            return create.config.image
        raise ValueError("RuntimeCRIQueryRejected")


@dataclass(frozen=True)
class QueryPlan:
    scope: QueryScope
    name: str
    requests: tuple[bytes, ...]
    images: tuple[str, ...] = ()
    image_ids: tuple[str, ...] = ()


def prepare(scope, method, raw, *, image_aliases=()):
    require(type(scope) is QueryScope and type(method) is str and method in ALL_METHODS)
    sandbox, create = scope.original()
    name = method.rsplit("/", 1)[1]
    q = closed(raw, name + "Request")
    if hasattr(q, "verbose"):
        require(not q.verbose)  # No native debug info/config/env/path disclosure.
    if name == "Version":
        require(re.fullmatch(r"[A-Za-z0-9_.+-]{1,64}", q.version) is not None)
    elif name in {"PodSandboxStatus", "PodSandboxStats"}:
        require(scope.sandbox_id is not None and q.pod_sandbox_id == scope.sandbox_id)
    elif name in {"ContainerStatus", "ContainerStats"}:
        require(scope.container_id is not None and q.container_id == scope.container_id)
    elif name in {"ListPodSandbox", "ListContainers", "ListPodSandboxStats", "ListContainerStats"}:
        f = q.filter
        sandbox_query = name in {"ListPodSandbox", "ListPodSandboxStats"}
        own = scope.sandbox_id if sandbox_query else scope.container_id
        require(not f.id or (own is not None and f.id == own))
        if not sandbox_query:
            require(not f.pod_sandbox_id or f.pod_sandbox_id == scope.sandbox_id)
        labels = dict(sandbox.config.labels) if sandbox_query else scope.container_labels()
        require(all(labels.get(k) == v for k, v in f.label_selector.items()))
        if "state" in f.DESCRIPTOR.fields_by_name and f.HasField("state"):
            require(f.state.state in (range(2) if sandbox_query else range(4)))
        if own is None:
            return QueryPlan(scope, name, ())  # Locally unissued ONLY; not daemon absence proof.
        f.id = own  # Never query the daemon's foreign/unfiltered store.
        if not sandbox_query:
            f.pod_sandbox_id = scope.sandbox_id
    elif name in {"ImageStatus", "ListImages"}:
        image = q.image if name == "ImageStatus" else q.filter.image
        specs = (message("ImageStatusRequest")().image, scope.application_image())
        specs[0].image = scope.sandbox_image
        approved = {s.image: s for s in specs}
        if image_aliases:
            require(type(image_aliases) is tuple and len(image_aliases) == 2)
            for alias in image_aliases:
                require(type(alias) is str and alias.startswith("sha256:"))
                sha(alias[7:])
            require(specs[0].image != specs[1].image or image_aliases[0] == image_aliases[1])
        if image.image:
            if image.image in approved:
                require(image == approved[image.image])
                refs = (image.image,)
            else:
                require(type(image_aliases) is tuple and len(image_aliases) == 2)
                for alias in image_aliases:
                    require(alias.startswith("sha256:"))
                    sha(alias[7:])
                matches = tuple(
                    (r, a)
                    for r, a in zip(
                        (scope.sandbox_image, scope.application_image().image),
                        image_aliases,
                        strict=True,
                    )
                    if a.startswith(image.image) or a[7:].startswith(image.image)
                )
                require(matches and len({a for _, a in matches}) == 1)
                plain = message("ImageStatusRequest")().image
                plain.image = image.image
                require(image == plain)  # No annotations/spec can be adopted from alias input.
                refs = tuple(dict.fromkeys(r for r, _ in matches))
        else:
            require(name == "ListImages" and not wire(image))
            refs = tuple(approved)
        queries = []
        for reference in refs:
            bound = message(name + "Request")()
            selected = bound.image if name == "ImageStatus" else bound.filter.image
            selected.CopyFrom(approved[reference])
            queries.append(wire(bound))
        ids = ()
        if image_aliases:
            require(type(image_aliases) is tuple and len(image_aliases) == 2)
            mapping = dict(
                zip(
                    (scope.sandbox_image, scope.application_image().image),
                    image_aliases,
                    strict=True,
                )
            )
            ids = tuple(mapping[r] for r in refs)
        return QueryPlan(scope, name, tuple(queries), refs, ids)
    elif name == "ListPodSandboxMetrics" and scope.sandbox_id is None:
        return QueryPlan(scope, name, ())  # Locally unissued, not native absence/return proof.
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
    require(original is not None)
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


def stats_record(record, scope, *, pod):
    require(record.HasField("attributes"))
    a = record.attributes
    sandbox, create = scope.original()
    require(pod or create is not None)
    original = sandbox.config if pod else create.config
    require(a.id == (scope.sandbox_id if pod else scope.container_id))
    require(a.HasField("metadata") and a.metadata == original.metadata)
    require(
        dict(a.labels) == dict(original.labels)
        and dict(a.annotations) == dict(original.annotations)
    )
    if pod:
        require(not (record.HasField("linux") and record.HasField("windows")))
        for platform in ("linux", "windows"):
            if record.HasField(platform):
                values = getattr(record, platform)
                require(len(values.containers) <= 1)
                for child in values.containers:
                    require(scope.container_id is not None)
                    stats_record(child, scope, pod=False)

    # Native samples are informational only. Frozen CRI requires >0 sample
    # timestamps (Metric below separately permits live timestamp=0).
    def samples(value):
        if "timestamp" in value.DESCRIPTOR.fields_by_name:
            require(value.timestamp > 0)
        for field, child in value.ListFields():
            if field.message_type is not None:
                if field.is_repeated and field.message_type.GetOptions().map_entry:
                    continue
                for item in child if field.is_repeated else (child,):
                    samples(item)

    samples(record)


def descriptors(value):
    seen = set()
    for record in value.descriptors:
        require(0 < len(record.name) <= 256 and record.name not in seen)
        require(len(record.help) <= 4096 and len(record.label_keys) <= 64)
        require(len(set(record.label_keys)) == len(record.label_keys))
        require(all(0 < len(k) <= 256 for k in record.label_keys))
        seen.add(record.name)


def metrics(record, scope):
    require(record.pod_sandbox_id == scope.sandbox_id and scope.sandbox_id is not None)
    require(len(record.container_metrics) <= 1)
    for child in record.container_metrics:
        require(child.container_id == scope.container_id and scope.container_id is not None)
    for entries in (record.metrics, *(c.metrics for c in record.container_metrics)):
        seen = set()
        for metric in entries:
            require(0 < len(metric.name) <= 256 and metric.timestamp >= 0)
            require(metric.metric_type in (0, 1) and metric.HasField("value"))
            require(
                len(metric.label_values) <= 64 and all(len(v) <= 4096 for v in metric.label_values)
            )
            key = (metric.name, tuple(metric.label_values))
            require(key not in seen)
            seen.add(key)


def health(value):
    require(not value.info and value.HasField("status"))
    types = [c.type for c in value.status.conditions]
    require(2 <= len(types) <= 64 and len(types) == len(set(types)))
    require({"RuntimeReady", "NetworkReady"} <= set(types))
    require(all(0 < len(t) <= 128 for t in types))
    names = [h.name for h in value.runtime_handlers]
    require(len(names) <= 64 and len(set(names)) == len(names))


def metric_definitions(raw, descriptor_raw):
    """Same live scoped read's definitions; no cache/registry or accounting."""
    value = closed(raw, "ListPodSandboxMetricsResponse")
    definitions = closed(descriptor_raw, "ListMetricDescriptorsResponse")
    descriptors(definitions)
    keys = {d.name: len(d.label_keys) for d in definitions.descriptors}
    for pod in value.pod_metrics:
        for entries in (pod.metrics, *(c.metrics for c in pod.container_metrics)):
            for metric in entries:
                require(metric.name in keys and len(metric.label_values) == keys[metric.name])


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
        health(value)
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
            if plan.image_ids:
                require(value.image.id == plan.image_ids[index])
    elif plan.name == "ListImages":
        require(len(value.images) <= 1)
        for record in value.images:
            image_record(record, plan.images[index])
            if plan.image_ids:
                require(record.id == plan.image_ids[index])
    elif plan.name in {"ContainerStats", "PodSandboxStats"}:
        require(value.HasField("stats"))
        stats_record(value.stats, plan.scope, pod=plan.name == "PodSandboxStats")
    elif plan.name in {"ListContainerStats", "ListPodSandboxStats"}:
        require(len(value.stats) <= 1)
        pod = plan.name == "ListPodSandboxStats"
        criteria = closed(plan.requests[index], plan.name + "Request").filter
        for record in value.stats:
            stats_record(record, plan.scope, pod=pod)
            require(
                all(
                    record.attributes.labels.get(k) == v for k, v in criteria.label_selector.items()
                )
            )
    elif plan.name == "ListMetricDescriptors":
        descriptors(value)
    elif plan.name == "ListPodSandboxMetrics":
        selected = [r for r in value.pod_metrics if r.pod_sandbox_id == plan.scope.sandbox_id]
        require(len(selected) <= 1)
        for record in selected:
            metrics(record, plan.scope)
        del value.pod_metrics[:]
        value.pod_metrics.extend(selected)  # Never disclose foreign unfiltered store records.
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
        require(
            plan.name
            in {
                "ListPodSandbox",
                "ListContainers",
                "ListPodSandboxStats",
                "ListContainerStats",
                "ListPodSandboxMetrics",
            }
        )
        return b""
    if plan.name == "ImageStatus" and len(parsed) > 1:
        require(all(wire(value) == wire(parsed[0]) for value in parsed))
        return wire(parsed[0])
    require(len(replies) == 1)
    # Preserve verified daemon semantics, not ignored duplicate wire fields or
    # a serializer's map order. Never add/synthesize Ready/Running/Exited.
    return wire(parsed[0])
