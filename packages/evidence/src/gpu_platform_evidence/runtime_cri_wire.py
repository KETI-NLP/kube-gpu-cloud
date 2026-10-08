"""Pinned CRI v1 installation wire only; no RPC, ownership or native authority."""

import hashlib
from importlib.resources import files

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
from google.protobuf.message import DecodeError

from gpu_platform_evidence.node_observation import require, sha

MAX_WIRE = 32768
DESCRIPTOR_SHA256 = "a058171a0347d9b4050bf9ade3e5eaf4778a067d4d33b7fcb44236a4923c6ae6"
_raw = files("gpu_platform_evidence.proto").joinpath("cri/api.pb").read_bytes()
require(hashlib.sha256(_raw).hexdigest() == DESCRIPTOR_SHA256)
_pool = descriptor_pool.DescriptorPool()
for _file in descriptor_pb2.FileDescriptorSet.FromString(_raw).file:
    _pool.Add(_file)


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
