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
    image_record,
    prepare,
    sandbox_record,
    verify,
)
from gpu_platform_evidence.runtime_cri_wire import _varint, message

FIELDS = {"ListPodSandbox": "items", "ListContainers": "containers", "ListImages": "images"}
METHODS = tuple(
    ("/runtime.v1.ImageService/" if name == "ListImages" else "/runtime.v1.RuntimeService/") + name
    for name in FIELDS
)


def _carriers(raw, descriptor, field):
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
            if tag >> 3 == field.number:
                _identity_fields(raw[offset:end], field.message_type)
            offset = end


def compose(scope, method, raw, primary, scoped):
    """Both completed replies, same original scope. Refusal never becomes primary-only."""
    require(type(scope) is DomainScope and method in METHODS)
    route = select(scope, method, raw)
    require(route.kind == "merge")
    require(type(primary) is bytes and len(primary) <= MAX_PRIMARY_WIRE)
    name = method.rsplit("/", 1)[1]
    descriptor = message(name + "Response").DESCRIPTOR
    _carriers(primary, descriptor, descriptor.fields_by_name[FIELDS[name]])
    try:
        value = message(name + "Response").FromString(primary)
    except DecodeError:
        raise ValueError("RuntimeCRIViewRejected") from None
    original = scope.original
    plan = prepare(original, method, route.scoped_raw)
    # ListImages is already a verified union of the approved per-reference
    # queries. The other lists each have one original-ID-bound request.
    own = closed(scoped, name + "Response") if name == "ListImages" else verify(plan, 0, scoped)
    sandbox, create, _, references = scope.inspect()
    expected_images: dict[str, str] = {}
    if scope.image_aliases:
        require(len(scope.image_aliases) == 2)
        for reference, alias in zip(
            (original.sandbox_image, create.config.image.image), scope.image_aliases, strict=True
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
