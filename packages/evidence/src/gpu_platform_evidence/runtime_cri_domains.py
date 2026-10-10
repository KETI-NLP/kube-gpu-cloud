"""Deny-only whole CRI domain selection, not execution or ownership authority.

Routing uses protobuf's parsed meaning, preserving the FIRST original bytes.
Scoped effect approval remains the existing strict full packet/current gate.
No fallback after a scoped or unresolved merged request is rejected.
"""

from dataclasses import dataclass

from google.protobuf import message_factory
from google.protobuf.descriptor import FieldDescriptor
from google.protobuf.message import DecodeError

from gpu_platform_evidence.node_observation import require, sha
from gpu_platform_evidence.runtime_cri_queries import QueryScope
from gpu_platform_evidence.runtime_cri_wire import _varint, method_descriptor

MAX_PRIMARY_WIRE = 16 << 20
IDENTITY_FIELDS = frozenset(
    {
        "runtime_handler",
        "container_id",
        "pod_sandbox_id",
        "id",
        "metadata",
        "uid",
        "namespace",
        "image",
        "filter",
        "config",
        "sandbox_config",
    }
)


def _identity_fields(raw, descriptor, depth=0):
    """Only routing carriers: no silently merged duplicate/invalid identity.

    Preserve ordinary unknown fields and non-routing map/field semantics for
    the original primary. This is NOT the scoped full packet approval parser.
    """
    require(depth <= 16)
    offset, seen = 0, set()
    while offset < len(raw):
        tag, offset = _varint(raw, offset)
        number, kind = tag >> 3, tag & 7
        require(number > 0)
        field = descriptor.fields_by_number.get(number)
        carrier = field is not None and field.name in IDENTITY_FIELDS
        if carrier:
            require(number not in seen and not field.is_repeated)
            seen.add(number)
            require(kind == 2)  # All frozen routing carriers are messages or strings.
        if kind == 0:
            _, offset = _varint(raw, offset)
        elif kind == 1:
            offset += 8
        elif kind == 5:
            offset += 4
        elif kind == 2:
            length, offset = _varint(raw, offset)
            end = offset + length
            require(end <= len(raw))
            if carrier and field.type == FieldDescriptor.TYPE_MESSAGE:
                _identity_fields(raw[offset:end], field.message_type, depth + 1)
            offset = end
        else:
            require(False)
        require(offset <= len(raw))


@dataclass(frozen=True)
class DomainScope:
    original: QueryScope
    image_aliases: tuple[str, ...] = ()

    def inspect(self):
        require(type(self.original) is QueryScope and type(self.image_aliases) is tuple)
        sandbox, create = self.original.original()
        require(bool(sandbox.runtime_handler))
        require(bool(sandbox.config.metadata.namespace) and bool(sandbox.config.metadata.uid))
        ids = frozenset(
            value
            for value in (self.original.sandbox_id, self.original.container_id)
            if value is not None
        )
        require(
            self.original.container_id is None
            or self.original.container_id != self.original.sandbox_id
        )
        for alias in self.image_aliases:
            require(type(alias) is str and alias.startswith("sha256:"))
            sha(alias.removeprefix("sha256:"))
        images = frozenset(
            (self.original.sandbox_image, self.original.application_image().image)
            + self.image_aliases
        )
        return sandbox, create, ids, images


@dataclass(frozen=True, repr=False)
class DomainRoute:
    kind: str  # primary / scoped / merge; NOT a grant to invoke any backend.
    method: str
    raw: bytes
    scoped_raw: bytes | None = None


def select(scope, method, raw):
    """Parse-only route. Caller validates SAME original owner before/after.

    Fields here detect a protected domain, never grant central/native approval.
    Malformed wire/unknown method fail closed; ordinary primary wire need not
    satisfy the scoped 32 KiB approval or its no-unknown-field contract.
    """
    require(type(scope) is DomainScope)
    sandbox, create, ids, images = scope.inspect()
    descriptor = method_descriptor(method)
    require(type(raw) is bytes and len(raw) <= MAX_PRIMARY_WIRE)
    _identity_fields(raw, descriptor.input_type)
    try:
        query = message_factory.GetMessageClass(descriptor.input_type).FromString(raw)
    except DecodeError:
        raise ValueError("RuntimeCRIDomainRejected") from None
    name = descriptor.name
    kind = "primary"
    scoped_raw = None

    def protected_metadata(metadata):
        original = sandbox.config.metadata
        return metadata.namespace == original.namespace or metadata.uid == original.uid

    def protected_id(value):
        # containerd resolves unique short IDs. A prefix is not an ownership
        # grant: the original scoped effect validator still requires full IDs.
        return bool(value) and any(identifier.startswith(value) for identifier in ids)

    def protected_image(value):
        # The original verified config IDs may also be resolved by a digest
        # prefix, with or without its algorithm. Never turn that into approval.
        return value in images or (
            bool(value)
            and any(
                alias.startswith(value) or alias.removeprefix("sha256:").startswith(value)
                for alias in scope.image_aliases
            )
        )

    if name == "RunPodSandbox":
        if query.runtime_handler == sandbox.runtime_handler or protected_metadata(
            query.config.metadata
        ):
            kind = "scoped"
    elif name == "CreateContainer":
        if protected_id(query.pod_sandbox_id) or protected_metadata(query.sandbox_config.metadata):
            kind = "scoped"
    elif descriptor.containing_service.name == "ImageService":
        if name in {"ImageStatus", "PullImage", "RemoveImage"}:
            if protected_image(query.image.image):
                kind = "merge" if name == "ImageStatus" else "scoped"
        elif name == "ListImages":
            if protected_image(query.filter.image.image):
                kind = "merge"
            elif not query.filter.image.image:
                kind = "merge"
    elif name in {"ListPodSandbox", "ListContainers", "ListContainerStats", "ListPodSandboxStats"}:
        pod = name in {"ListPodSandbox", "ListPodSandboxStats"}
        own = scope.original.sandbox_id if pod else scope.original.container_id
        filt = query.filter
        token = filt.id
        parent = getattr(filt, "pod_sandbox_id", "")
        if token in ids or parent in ids:
            kind = "scoped"
        elif (
            own is not None
            and (not token or own.startswith(token))
            and (
                not parent
                or (
                    scope.original.sandbox_id is not None
                    and scope.original.sandbox_id.startswith(parent)
                )
            )
            and all(
                (sandbox.config.labels if pod else scope.original.container_labels()).get(key)
                == value
                for key, value in filt.label_selector.items()
            )
        ):
            # Labels/short IDs are not exclusive. All filter constraints are AND.
            # Preserve primary bytes, narrowing only the scoped read.
            kind = "merge"
            if token or parent:
                filt.id = own
                if parent:
                    filt.pod_sandbox_id = scope.original.sandbox_id
                scoped_raw = query.SerializeToString(deterministic=True)
    elif name in {"Status", "GetContainerEvents", "ListMetricDescriptors", "ListPodSandboxMetrics"}:
        kind = "merge"  # Do not silently hide the scoped runtime's global view.
    else:
        # Direct operations, including currently unsupported scoped Exec/stats/
        # resource-update/checkpoint. Caller MUST NOT fall back on Unimplemented.
        if any(
            protected_id(getattr(query, field, "")) for field in ("container_id", "pod_sandbox_id")
        ):
            kind = "scoped"
    if kind == "scoped":
        scoped_raw = raw
    elif kind == "merge" and scoped_raw is None:
        scoped_raw = raw
    return DomainRoute(kind, method, raw, scoped_raw)
