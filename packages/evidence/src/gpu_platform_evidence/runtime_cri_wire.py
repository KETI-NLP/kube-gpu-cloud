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
