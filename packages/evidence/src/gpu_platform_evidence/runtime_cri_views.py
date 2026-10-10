"""Common unary lists, not Ready/allocation/fence/return/accounting evidence.

Keep ordinary primary fields and order. Original scoped identities are checked
with the existing query verifier; contradictory duplicate IDs are NOT replaced
by whichever backend happened to answer last. No owner discovery or adoption.
"""

from google.protobuf.message import DecodeError

from gpu_platform_evidence.node_observation import require
from gpu_platform_evidence.runtime_cri_domains import (
    MAX_PRIMARY_WIRE,
    DomainScope,
    _identity_fields,
    select,
)
from gpu_platform_evidence.runtime_cri_queries import (
    _filter,
    closed,
    container_record,
    descriptors,
    health,
    image_record,
    metrics,
    prepare,
    sandbox_record,
    stats_record,
    verify,
)
from gpu_platform_evidence.runtime_cri_wire import _varint, message

FIELDS = {"ListPodSandbox": "items", "ListContainers": "containers", "ListImages": "images"}
METHODS = tuple(
    ("/runtime.v1.ImageService/" if name == "ListImages" else "/runtime.v1.RuntimeService/") + name
    for name in FIELDS
)
COMMON_METHODS = (
    METHODS
    + tuple(
        "/runtime.v1.RuntimeService/" + n
        for n in (
            "Status",
            "ListContainerStats",
            "ListPodSandboxStats",
            "ListMetricDescriptors",
            "ListPodSandboxMetrics",
        )
    )
    + ("/runtime.v1.ImageService/ImageStatus",)
)


def _carriers(raw, descriptor, field=None, depth=0):
    require(depth <= 16)
    _identity_fields(raw, descriptor)
    offset = 0
    while offset < len(raw):
        tag, offset = _varint(raw, offset)
        kind = tag & 7
        if kind == 0:
            _, offset = _varint(raw, offset)
        elif kind in (1, 5):
            offset += 8 if kind == 1 else 4
        elif kind == 2:
            size, offset = _varint(raw, offset)
            end = offset + size
            child = descriptor.fields_by_number.get(tag >> 3)
            if child is not None and child.message_type is not None:
                _carriers(raw[offset:end], child.message_type, depth=depth + 1)
            offset = end


def compose(scope, method, raw, primary, scoped):
    """Both completed replies, same original scope. Refusal never becomes primary-only."""
    require(type(scope) is DomainScope and method in COMMON_METHODS)
    route = select(scope, method, raw)
    require(route.kind == "merge")
    require(type(primary) is bytes and len(primary) <= MAX_PRIMARY_WIRE)
    name = method.rsplit("/", 1)[1]
    descriptor = message(name + "Response").DESCRIPTOR
    _carriers(primary, descriptor)
    try:
        value = message(name + "Response").FromString(primary)
    except DecodeError:
        raise ValueError("RuntimeCRIViewRejected") from None
    original = scope.original
    plan = prepare(
        original,
        method,
        route.scoped_raw,
        image_aliases=scope.image_aliases if method.startswith("/runtime.v1.ImageService/") else (),
    )
    if name not in FIELDS:
        return _extra(scope, name, value, scoped, plan, raw)
    # ListImages is already a verified union of the approved per-reference
    # queries. The other lists each have one original-ID-bound request.
    own = closed(scoped, name + "Response") if name == "ListImages" else verify(plan, 0, scoped)
    sandbox, create, _, references = scope.inspect()
    expected_images: dict[str, str] = {}
    if scope.image_aliases:
        require(len(scope.image_aliases) == 2)
        for reference, alias in zip(
            (original.sandbox_image, original.application_image().image),
            scope.image_aliases,
            strict=True,
        ):
            require(reference not in expected_images or expected_images[reference] == alias)
            expected_images[reference] = alias
    if name == "ListImages":
        require(len(own.images) <= len(plan.images))
        for record in own.images:
            approved = [r for r in plan.images if r in record.repo_digests]
            require(bool(approved))
            image_record(record, approved[0])
            if scope.image_aliases:
                require(all(record.id == expected_images[r] for r in approved))
    criteria = closed(raw, name + "Request").filter
    field = FIELDS[name]
    records = getattr(value, field)
    seen: dict[str, bytes] = {}
    image_ids: dict[str, str] = {}
    for response, is_scoped in ((value, False), (own, True)):
        local = set()
        for record in getattr(response, field):
            require(bool(record.id) and record.id not in local)
            local.add(record.id)
            if name == "ListPodSandbox":
                if record.id == original.sandbox_id:
                    sandbox_record(record, original)
                else:
                    require(not is_scoped)
                    require(record.id != original.container_id)
                    require(
                        not record.HasField("metadata")
                        or (record.metadata.namespace, record.metadata.uid)
                        != (sandbox.config.metadata.namespace, sandbox.config.metadata.uid)
                    )
            elif name == "ListContainers":
                if record.id == original.container_id:
                    container_record(record, original)
                else:
                    require(not is_scoped and record.id != original.sandbox_id)
                    require(record.pod_sandbox_id != original.sandbox_id)
            elif not is_scoped and (
                record.id in scope.image_aliases
                or bool(references.intersection(record.repo_digests))
            ):
                approved = [r for r in plan.images if r in record.repo_digests]
                require(bool(approved))
                image_record(record, approved[0])
                if scope.image_aliases:
                    require(all(record.id == expected_images[r] for r in approved))
            if name == "ListImages":
                for reference in plan.images:
                    if reference in record.repo_digests:
                        require(reference not in image_ids or image_ids[reference] == record.id)
                        image_ids[reference] = record.id
            if name != "ListImages":
                _filter((record,), criteria)
                require(not criteria.id or record.id.startswith(criteria.id))
                if name == "ListContainers":
                    require(
                        not criteria.pod_sandbox_id
                        or record.pod_sandbox_id.startswith(criteria.pod_sandbox_id)
                    )
            encoded = record.SerializeToString(deterministic=True)
            if record.id in seen:
                require(seen[record.id] == encoded)
            else:
                seen[record.id] = encoded
                if is_scoped:
                    records.add().CopyFrom(record)
    # A protected short ID must not resolve to both an original and a foreign
    # record. No implicit preference makes an ambiguous prefix authoritative.
    if name != "ListImages" and criteria.id:
        require(len(seen) <= 1)
    result = value.SerializeToString(deterministic=True)
    require(len(result) <= MAX_PRIMARY_WIRE)
    return result


def _extra(scope, name, value, scoped, plan, query_raw):
    own = closed(scoped, name + "Response")
    if name == "Status":
        health(value)
        health(own)
        by_type = {c.type: c for c in value.status.conditions}
        for c in own.status.conditions:
            if c.type not in by_type:
                value.status.conditions.add().CopyFrom(c)
            elif not c.status:
                by_type[c.type].CopyFrom(c)  # AND readiness, preserve real negative reason.
        handlers = {h.name: h.SerializeToString(deterministic=True) for h in value.runtime_handlers}
        sandbox, _ = scope.original.original()
        for h in own.runtime_handlers:
            if h.name != sandbox.runtime_handler:
                continue  # scoped default handler is NOT the ordinary default.
            if h.name in handlers:
                require(handlers[h.name] == h.SerializeToString(deterministic=True))
            else:
                value.runtime_handlers.add().CopyFrom(h)
        if own.HasField("features"):
            # Implementation-wide feature cannot be claimed on behalf of an
            # unknown or unsupported backend. Missing is conservatively false.
            value.features.supplemental_groups_policy = (
                value.features.supplemental_groups_policy
                and own.features.supplemental_groups_policy
            )
        else:
            value.ClearField("features")
        health(value)
    elif name == "ImageStatus":
        require(not value.info and not own.info)
        for response in (value, own):
            if response.HasField("image"):
                approved = [r for r in plan.images if r in response.image.repo_digests]
                require(bool(approved))
                image_record(response.image, approved[0])
                if plan.image_ids:
                    require(response.image.id in plan.image_ids)
        if value.HasField("image") and own.HasField("image"):
            require(value.image == own.image)
        elif own.HasField("image"):
            value.image.CopyFrom(own.image)
    else:
        field = {
            "ListContainerStats": "stats",
            "ListPodSandboxStats": "stats",
            "ListMetricDescriptors": "descriptors",
            "ListPodSandboxMetrics": "pod_metrics",
        }[name]
        # Lists are verified again even though dispatch already used the same
        # verifier, including foreign-store filtering for pod metrics.
        if plan.requests:
            own = verify(plan, 0, scoped)
        else:
            require(not getattr(own, field))
        if name == "ListMetricDescriptors":
            descriptors(value)
        seen: dict[str, bytes] = {}
        indexes: dict[str, int] = {}
        rows = getattr(value, field)
        criteria = closed(query_raw, name + "Request").filter if name.endswith("Stats") else None
        for response, is_scoped in ((value, False), (own, True)):
            local = set()
            for row in getattr(response, field):
                if name.endswith("Stats"):
                    require(row.HasField("attributes"))
                    key = row.attributes.id
                    original_id = (
                        scope.original.sandbox_id
                        if name == "ListPodSandboxStats"
                        else scope.original.container_id
                    )
                    if key == original_id:
                        stats_record(row, scope.original, pod=name == "ListPodSandboxStats")
                    else:
                        require(not is_scoped)
                        if name == "ListPodSandboxStats":
                            sandbox, _ = scope.original.original()
                            require(
                                (row.attributes.metadata.namespace, row.attributes.metadata.uid)
                                != (sandbox.config.metadata.namespace, sandbox.config.metadata.uid)
                            )
                        # A foreign pod cannot contain the original container.
                        for platform in ("linux", "windows"):
                            if hasattr(row, platform) and row.HasField(platform):
                                require(
                                    all(
                                        c.attributes.id != scope.original.container_id
                                        for c in getattr(row, platform).containers
                                    )
                                )
                    if criteria is not None:
                        require(not criteria.id or key.startswith(criteria.id))
                        require(
                            all(
                                row.attributes.labels.get(k) == v
                                for k, v in criteria.label_selector.items()
                            )
                        )
                        if name == "ListContainerStats" and criteria.pod_sandbox_id:
                            require(key == scope.original.container_id)
                elif name == "ListPodSandboxMetrics":
                    key = row.pod_sandbox_id
                    if key == scope.original.sandbox_id:
                        metrics(row, scope.original)
                    else:
                        require(
                            not is_scoped
                            and all(
                                c.container_id != scope.original.container_id
                                for c in row.container_metrics
                            )
                        )
                else:
                    key = row.name
                require(key and key not in local)
                local.add(key)
                raw = row.SerializeToString(deterministic=True)
                if key in seen:
                    if seen[key] != raw and name.endswith("Stats"):
                        require(is_scoped)
                        prior = rows[indexes[key]]
                        require(prior.attributes == row.attributes)
                        _newer_stats(prior, row)
                        prior.CopyFrom(row)  # Original owner's newer native sample; no accounting.
                    elif seen[key] != raw and name == "ListPodSandboxMetrics":
                        require(is_scoped)
                        prior = rows[indexes[key]]
                        _newer_metrics(prior, row)
                        prior.CopyFrom(row)
                    else:
                        require(seen[key] == raw)
                else:
                    seen[key] = raw
                    indexes[key] = len(rows) if is_scoped else len(indexes)
                    if is_scoped:
                        rows.add().CopyFrom(row)
        if criteria is not None and criteria.id:
            require(len(seen) <= 1)
    result = value.SerializeToString(deterministic=True)
    require(len(result) <= MAX_PRIMARY_WIRE)
    return result


def _newer_stats(prior, own):
    """Only shared samples; same timestamp contradicts, older scoped sample rejects."""
    if "timestamp" in own.DESCRIPTOR.fields_by_name:
        require(own.timestamp >= prior.timestamp)
        if own.timestamp == prior.timestamp:
            require(own == prior)
    for field, child in own.ListFields():
        if field.name == "containers":
            previous = {c.attributes.id: c for c in getattr(prior, field.name)}
            for c in child:
                if c.attributes.id in previous:
                    _newer_stats(previous[c.attributes.id], c)
            continue
        if field.message_type is None or field.is_repeated or not prior.HasField(field.name):
            continue
        _newer_stats(getattr(prior, field.name), child)


def _newer_metrics(prior, own):
    old_children = {c.container_id: c for c in prior.container_metrics}
    for container in own.container_metrics:
        if container.container_id in old_children:
            _metric_samples(old_children[container.container_id].metrics, container.metrics)
    _metric_samples(prior.metrics, own.metrics)


def _metric_samples(prior, own):
    old = {(m.name, tuple(m.label_values)): m for m in prior}
    for m in own:
        key = (m.name, tuple(m.label_values))
        if key not in old:
            continue
        previous = old[key]
        require(previous.metric_type == m.metric_type)
        if m.timestamp:
            require(previous.timestamp > 0 and m.timestamp >= previous.timestamp)
            if m.timestamp == previous.timestamp:
                require(m == previous)
