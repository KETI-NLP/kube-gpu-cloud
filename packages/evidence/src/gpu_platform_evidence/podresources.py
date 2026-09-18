"""Pinned PodResources v1 wire decoder; no gRPC, Kubernetes client, or server dependency."""

import base64
from importlib.resources import files

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
from google.protobuf.message import DecodeError

from gpu_platform_evidence.node_observation import require

MAX_WIRE = 1024 * 1024
_pool = descriptor_pool.DescriptorPool()
_set = descriptor_pb2.FileDescriptorSet.FromString(
    files("gpu_platform_evidence.proto").joinpath("podresources.pb").read_bytes()
)
for _file in _set.file:
    _pool.Add(_file)


def message(name):
    return message_factory.GetMessageClass(_pool.FindMessageTypeByName("v1." + name))


def encode(raw):
    require(isinstance(raw, bytes) and len(raw) <= MAX_WIRE)
    return base64.b64encode(raw).decode("ascii")


def decode(encoded, name):
    require(isinstance(encoded, str) and len(encoded) <= 4 * ((MAX_WIRE + 2) // 3))
    wire = base64.b64decode(encoded, validate=True)
    require(len(wire) <= MAX_WIRE and encode(wire) == encoded)
    try:
        value = message(name).FromString(wire)
    except DecodeError:
        raise ValueError("Invalid PodResources wire response") from None
    full = value.SerializeToString(deterministic=True)
    value.DiscardUnknownFields()
    require(value.SerializeToString(deterministic=True) == full)
    return value


def devices(values):
    require(len(values) <= 64)
    result = []
    seen = set()
    for item in values:
        require(0 < len(item.resource_name) <= 253 and len(item.device_ids) <= 256)
        ids = list(item.device_ids)
        require(all(0 < len(v) <= 256 for v in ids) and len(ids) == len(set(ids)))
        require(item.resource_name not in seen)
        seen.add(item.resource_name)
        result.append({"resource_name": item.resource_name, "device_ids": sorted(ids)})
    return sorted(result, key=lambda item: item["resource_name"])


def inventory(encoded):
    return devices(decode(encoded, "AllocatableResourcesResponse").devices)


def assignments(encoded):
    value = decode(encoded, "ListPodResourcesResponse")
    require(len(value.pod_resources) <= 4096)
    result = []
    seen = set()
    for pod in value.pod_resources:
        key = (pod.namespace, pod.name)
        require(key not in seen and all(0 < len(v) <= 253 for v in key))
        seen.add(key)
        require(len(pod.containers) <= 64)
        names = set()
        for container in pod.containers:
            require(0 < len(container.name) <= 253 and container.name not in names)
            names.add(container.name)
            result.append(
                {
                    "namespace": pod.namespace,
                    "pod_name": pod.name,
                    "container_name": container.name,
                    "devices": devices(container.devices),
                    "dynamic_resources_present": bool(container.dynamic_resources),
                }
            )
    return sorted(
        result, key=lambda item: (item["namespace"], item["pod_name"], item["container_name"])
    )
