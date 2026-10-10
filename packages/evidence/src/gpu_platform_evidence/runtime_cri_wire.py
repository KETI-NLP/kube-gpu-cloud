"""Pinned CRI v1 wire; no RPC, ownership or native authority."""

import hashlib
from importlib.resources import files

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
from google.protobuf.descriptor import FieldDescriptor
from google.protobuf.message import DecodeError

from gpu_platform_evidence.node_observation import require, sha

MAX_WIRE = 32768
DESCRIPTOR_SHA256 = "a058171a0347d9b4050bf9ade3e5eaf4778a067d4d33b7fcb44236a4923c6ae6"
_raw = files("gpu_platform_evidence.proto").joinpath("cri/api.pb").read_bytes()
require(hashlib.sha256(_raw).hexdigest() == DESCRIPTOR_SHA256)
_pool = descriptor_pool.DescriptorPool()
for _file in descriptor_pb2.FileDescriptorSet.FromString(_raw).file:
    _pool.Add(_file)


def method_descriptor(path):
    """Whole frozen service metadata only; not approval or an expanded decoder."""
    require(type(path) is str)
    parts = path.split("/")
    require(len(parts) == 3 and not parts[0])
    require(parts[1] in {"runtime.v1.RuntimeService", "runtime.v1.ImageService"})
    require(parts[2] and "." not in parts[2])
    try:
        return _pool.FindMethodByName(parts[1] + "." + parts[2])
    except KeyError:
        raise ValueError("RuntimeCRIMethodRejected") from None


def message(name):
    require(
        name
        in {
            "RunPodSandboxRequest",
            "RunPodSandboxResponse",
            "StartContainerRequest",
            "StartContainerResponse",
            "CreateContainerRequest",
            "CreateContainerResponse",
            "VersionRequest",
            "VersionResponse",
            "StatusRequest",
            "StatusResponse",
            "PodSandboxStatusRequest",
            "PodSandboxStatusResponse",
            "ListPodSandboxRequest",
            "ListPodSandboxResponse",
            "ContainerStatusRequest",
            "ContainerStatusResponse",
            "ListContainersRequest",
            "ListContainersResponse",
            "ImageStatusRequest",
            "ImageStatusResponse",
            "ListImagesRequest",
            "ListImagesResponse",
            "StopContainerRequest",
            "StopContainerResponse",
            "RemoveContainerRequest",
            "RemoveContainerResponse",
            "StopPodSandboxRequest",
            "StopPodSandboxResponse",
            "RemovePodSandboxRequest",
            "RemovePodSandboxResponse",
            "ContainerStatsRequest",
            "ContainerStatsResponse",
            "PodSandboxStatsRequest",
            "PodSandboxStatsResponse",
            "ListContainerStatsRequest",
            "ListContainerStatsResponse",
            "ListPodSandboxStatsRequest",
            "ListPodSandboxStatsResponse",
            "ListMetricDescriptorsRequest",
            "ListMetricDescriptorsResponse",
            "ListPodSandboxMetricsRequest",
            "ListPodSandboxMetricsResponse",
            "GetEventsRequest",
            "ContainerEventResponse",
        }
    )
    return message_factory.GetMessageClass(_pool.FindMessageTypeByName("runtime.v1." + name))


def decode(raw, name):
    require(type(raw) is bytes and len(raw) <= MAX_WIRE)
    require(bool(raw) or name == "StartContainerResponse")
    try:
        value = message(name).FromString(raw)
    except DecodeError:
        raise ValueError("Invalid original CRI wire") from None
    full = value.SerializeToString(deterministic=True)
    value.DiscardUnknownFields()
    require(value.SerializeToString(deterministic=True) == full == raw)
    return value


def _varint(raw, offset):
    start, value = offset, 0
    for shift in range(0, 70, 7):
        require(offset < len(raw))
        byte = raw[offset]
        offset += 1
        require(shift != 63 or byte <= 1)
        value |= (byte & 127) << shift
        if byte < 128:
            require(offset - start == max(1, (value.bit_length() + 6) // 7))
            return value, offset
    raise ValueError("Invalid original CRI wire")


def _ordered_fields(raw, descriptor, depth=0):
    """Closed encoded-field tree; only field/map ordering is insignificant.

    Keep repeated non-map order, encoded defaults and message presence. A
    protobuf parser alone would silently merge duplicate fields/map keys or
    discard representations; comparing to its canonical tree prevents that.
    """
    require(depth <= 16)
    fields: dict[int, list] = {}
    maps: dict[int, set] = {}
    oneofs = set()
    offset = 0
    while offset < len(raw):
        tag, offset = _varint(raw, offset)
        number, kind = tag >> 3, tag & 7
        field = descriptor.fields_by_number.get(number)
        require(field is not None)
        if field.containing_oneof is not None:
            require(field.containing_oneof.name not in oneofs)
            oneofs.add(field.containing_oneof.name)
        require(field.is_repeated or number not in fields)
        length_delimited = (
            field.type
            in {
                FieldDescriptor.TYPE_STRING,
                FieldDescriptor.TYPE_BYTES,
                FieldDescriptor.TYPE_MESSAGE,
            }
            or field.is_packed
        )
        fixed64 = field.type in {
            FieldDescriptor.TYPE_DOUBLE,
            FieldDescriptor.TYPE_FIXED64,
            FieldDescriptor.TYPE_SFIXED64,
        }
        fixed32 = field.type in {
            FieldDescriptor.TYPE_FLOAT,
            FieldDescriptor.TYPE_FIXED32,
            FieldDescriptor.TYPE_SFIXED32,
        }
        require(field.type != FieldDescriptor.TYPE_GROUP)
        require(kind == (2 if length_delimited else 1 if fixed64 else 5 if fixed32 else 0))
        start = offset
        if kind == 0:
            _, offset = _varint(raw, offset)
            value = raw[start:offset]
        else:
            if kind == 2:
                size, start = _varint(raw, offset)
            else:
                size = 8 if kind == 1 else 4
            offset = start + size
            require(offset <= len(raw))
            payload = raw[start:offset]
            if field.type == FieldDescriptor.TYPE_MESSAGE:
                value = _ordered_fields(payload, field.message_type, depth + 1)
                if field.message_type.GetOptions().map_entry:
                    entry = message_factory.GetMessageClass(field.message_type).FromString(payload)
                    keys = maps.setdefault(number, set())
                    require(entry.key not in keys)
                    keys.add(entry.key)
            else:
                value = payload
        fields.setdefault(number, []).append(value)
    return tuple(
        (number, tuple(sorted(values) if number in maps else values))
        for number, values in sorted(fields.items())
    )


def incoming_request(raw, name):
    """Pinned caller wire -> canonical copy, accepting ONLY field/map order.

    This is no semantic approval. Keep the received bytes separately; signed
    originals and execution templates still use strict canonical ``decode``.
    """
    require(type(raw) is bytes and len(raw) <= MAX_WIRE)
    require(type(name) is str and name.endswith("Request"))
    cls = message(name)
    try:
        received = _ordered_fields(raw, cls.DESCRIPTOR)
        canonical = cls.FromString(raw).SerializeToString(deterministic=True)
        require(received == _ordered_fields(canonical, cls.DESCRIPTOR))
    except DecodeError:
        raise ValueError("Invalid original CRI wire") from None
    return canonical


def sandbox_request(raw, *, pod_name, pod_uid, namespace, runtime_handler):
    """Original installer bytes, not incoming policy or a synthesized receipt."""
    value = decode(raw, "RunPodSandboxRequest")
    require(value.HasField("config") and value.config.HasField("metadata"))
    metadata = value.config.metadata
    require(
        (metadata.name, metadata.uid, metadata.namespace, metadata.attempt)
        == (pod_name, pod_uid, namespace, 0)
    )
    require(bool(runtime_handler) and value.runtime_handler == runtime_handler)
    require(not value.config.HasField("windows"))
    context = value.config.linux.security_context
    options = context.namespace_options
    require(not context.privileged)
    require(options.network == options.ipc == 0 and options.pid in {0, 1})
    require(not options.target_id)
    return value


def sandbox_response(raw):
    value = decode(raw, "RunPodSandboxResponse")
    sha(value.pod_sandbox_id)
    return value.pod_sandbox_id  # Metadata ONLY, never native/Ready/fence proof.


def start_request(raw, *, container_id):
    """Installation-approved original CID, not arbitrary incoming CRI routing."""
    sha(container_id)
    value = decode(raw, "StartContainerRequest")
    require(value.container_id == container_id)
    return value


def start_response(raw):
    """Empty canonical CRI response; deliberately returns no authority verdict."""
    decode(raw, "StartContainerResponse")


def _create_config(value, *, sandbox_raw, pod_uid, namespace, runtime_handler, uid, gid):
    """Full installer-approved request AND the original approved sandbox config.

    This is routing/privilege validation, not approval of an image, program,
    mounts, GPU allocation or final OCI. Those existing checks remain required.
    Host observer approval does not grant privileges to the user container.
    """
    original = decode(sandbox_raw, "RunPodSandboxRequest")
    sandbox_request(
        sandbox_raw,
        pod_name=original.config.metadata.name,
        pod_uid=pod_uid,
        namespace=namespace,
        runtime_handler=runtime_handler,
    )
    require(value.HasField("sandbox_config") and value.sandbox_config == original.config)
    require(value.HasField("config") and value.config.HasField("metadata"))
    config = value.config
    require(config.metadata.name == "engine" and config.metadata.attempt == 0)
    require(config.HasField("image") and bool(config.image.image))
    require(not config.HasField("windows") and config.HasField("linux"))
    require(config.linux.HasField("security_context"))
    context = config.linux.security_context
    require(not context.privileged and context.readonly_rootfs and context.no_new_privs)
    require(not context.capabilities.add_capabilities)
    require(context.HasField("run_as_user") and context.HasField("run_as_group"))
    require(context.run_as_user.value == uid and context.run_as_group.value == gid)
    require(not context.run_as_username)
    options = context.namespace_options
    require(options.network == options.ipc == 0 and options.pid in {0, 1})
    require(not options.target_id)
    require(not config.stdin and not config.stdin_once and not config.tty)
    return value


def create_request(raw, *, sandbox_raw, sandbox_id, pod_uid, namespace, runtime_handler, uid, gid):
    sha(sandbox_id)
    value = decode(raw, "CreateContainerRequest")
    require(value.pod_sandbox_id == sandbox_id)
    return _create_config(
        value,
        sandbox_raw=sandbox_raw,
        pod_uid=pod_uid,
        namespace=namespace,
        runtime_handler=runtime_handler,
        uid=uid,
        gid=gid,
    )


def create_template(raw, *, sandbox_raw, pod_uid, namespace, runtime_handler, uid, gid):
    """Approved complete request except the not-yet-produced original sandbox CID.

    Empty routing field is not a placeholder execution target or a grant.
    This pure validator is not a request compiler or image/program approval.
    """
    value = decode(raw, "CreateContainerRequest")
    require(not value.pod_sandbox_id)
    return _create_config(
        value,
        sandbox_raw=sandbox_raw,
        pod_uid=pod_uid,
        namespace=namespace,
        runtime_handler=runtime_handler,
        uid=uid,
        gid=gid,
    )


def bind_create_template(raw, *, sandbox_id, **policy):
    """Change ONLY the routing field from the same original sandbox RPC result."""
    sha(sandbox_id)
    value = create_template(raw, **policy)
    value.pod_sandbox_id = sandbox_id
    bound = value.SerializeToString(deterministic=True)
    create_request(bound, sandbox_id=sandbox_id, **policy)
    value.ClearField("pod_sandbox_id")
    require(value.SerializeToString(deterministic=True) == raw)
    return bound


def create_response(raw):
    value = decode(raw, "CreateContainerResponse")
    sha(value.container_id)
    return value.container_id  # Routing metadata only, not original store/native authority.


def create_opaque(raw):
    """Exact remaining runtime fields, NOT a future Create or a native grant.

    Remove ONLY fields independently checked by current-member program checks
    and the original Run/CID routing check. Keep every other encoded field,
    message presence, security setting, host mount/device and runtime annotation.
    The installer approves this residue independently of future caller bytes.
    """
    require(type(raw) is bytes and len(raw) <= MAX_WIRE)
    require(incoming_request(raw, "CreateContainerRequest") == raw)
    value = message("CreateContainerRequest").FromString(raw)
    value.ClearField("pod_sandbox_id")
    value.ClearField("sandbox_config")
    config = value.config
    for field in ("metadata", "command", "args", "working_dir", "envs", "labels"):
        config.ClearField(field)
    for field in ("image", "user_specified_image"):
        config.image.ClearField(field)
    if not config.image.ListFields():
        config.ClearField("image")
    resources = config.linux.resources
    for field in ("cpu_period", "cpu_quota", "memory_limit_in_bytes"):
        resources.ClearField(field)
    if not resources.ListFields():
        config.linux.ClearField("resources")
    if not config.linux.ListFields():
        config.ClearField("linux")
    if not config.ListFields():
        value.ClearField("config")
    return value.SerializeToString(deterministic=True)


def create_opaque_policy(raw):
    """Closed canonical residue only; no CID/sandbox/program placeholders."""
    require(create_opaque(raw) == raw)
    return raw


def sandbox_opaque(raw):
    """Independently approved runtime residue, never an invented future Run.

    Drop ONLY exact member metadata/runtime handler checked before the original
    RPC. Preserve labels/annotations/hostname/log/DNS/resources/security etc.
    Incoming residue cannot approve itself; no host privilege is inferred.
    """
    require(type(raw) is bytes and len(raw) <= MAX_WIRE)
    require(incoming_request(raw, "RunPodSandboxRequest") == raw)
    value = message("RunPodSandboxRequest").FromString(raw)
    value.ClearField("runtime_handler")
    value.config.ClearField("metadata")
    if not value.config.ListFields():
        value.ClearField("config")
    return value.SerializeToString(deterministic=True)


def sandbox_opaque_policy(raw):
    """Closed original residue; no Run identity/current-Pod placeholders."""
    require(sandbox_opaque(raw) == raw)
    return raw
