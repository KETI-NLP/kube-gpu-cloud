"""Strict kubelet device-manager v2 snapshot decoder and upstream-compatible checksum.

FNV is a corruption check, not authentication or evidence of current physical ownership.
The Go hash representation is specific to the pinned upstream struct and spew config.
"""

import base64
import json
import re

from gpu_platform_evidence.node_observation import require, shape, uuid

FORMAT = "kubelet-device-manager-v2-k8s-v1.35.5"
MAX_WIRE = 1024 * 1024


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def encode(wire):
    require(type(wire) is bytes and 0 < len(wire) <= MAX_WIRE)
    return base64.b64encode(wire).decode("ascii")


def unbase64(value, limit):
    require(type(value) is str and len(value) <= 4 * ((limit + 2) // 3))
    result = base64.b64decode(value, validate=True)
    require(len(result) <= limit and base64.b64encode(result).decode("ascii") == value)
    return result


def text(value, *, limit=253):
    require(type(value) is str and 0 < len(value) <= limit)
    require(re.fullmatch(r"[A-Za-z0-9_./:-]+", value) is not None)


def ids(value):
    require(value is None or type(value) is list and len(value) <= 256)
    if value is not None:
        for item in value:
            text(item, limit=256)
        require(len(set(value)) == len(value))


def validate_data(data):
    shape(data, "PodDeviceEntries RegisteredDevices")
    entries, devices = data["PodDeviceEntries"], data["RegisteredDevices"]
    require(entries is None or type(entries) is list and len(entries) <= 2048)
    require(devices is None or type(devices) is dict and len(devices) <= 64)
    for name, values in (devices or {}).items():
        text(name)
        ids(values)
    seen = set()
    for entry in entries or []:
        shape(entry, "PodUID ContainerName ResourceName DeviceIDs AllocResp")
        uuid(entry["PodUID"])
        text(entry["ContainerName"])
        text(entry["ResourceName"])
        key = tuple(entry[k] for k in ("PodUID", "ContainerName", "ResourceName"))
        require(key not in seen)
        seen.add(key)
        topology = entry["DeviceIDs"]
        require(topology is None or type(topology) is dict and len(topology) <= 256)
        # A device may occur on multiple NUMA nodes. Keep that topology in the hash,
        # then use a set for the ownership projection, as upstream Devices() does.
        for numa, values in (topology or {}).items():
            require(type(numa) is str and re.fullmatch(r"-1|0|[1-9][0-9]{0,18}", numa) is not None)
            require(-1 <= int(numa) < 2**63)
            ids(values)
        if entry["AllocResp"] is not None:
            unbase64(entry["AllocResp"], 65536)


def hash_input(data):
    """Exact Go dump.ForHash representation for this validated struct, not generic JSON."""
    validate_data(data)

    def array(values):
        return "<nil>" if values is None else "[" + " ".join(map(str, values)) + "]"

    def mapping(value, numeric=False):
        if value is None:
            return "<nil>"
        keys = sorted(value, key=int) if numeric else sorted(value)
        return "map[" + " ".join(key + ":" + array(value[key]) for key in keys) + "]"

    entries = data["PodDeviceEntries"]
    rendered = []
    for entry in entries or []:
        fields = [k + ":(string)" + entry[k] for k in ("PodUID", "ContainerName", "ResourceName")]
        fields.append("DeviceIDs:(checkpoint.DevicesPerNUMA)" + mapping(entry["DeviceIDs"], True))
        response = None if entry["AllocResp"] is None else unbase64(entry["AllocResp"], 65536)
        fields.append("AllocResp:([]uint8)" + array(response))
        rendered.append("{" + " ".join(fields) + "}")
    return (
        "(checkpoint.checkpointData){PodDeviceEntries:([]checkpoint.PodDevicesEntry)"
        + ("<nil>" if entries is None else "[" + " ".join(rendered) + "]")
        + " RegisteredDevices:(map[string][]string)"
        + mapping(data["RegisteredDevices"])
        + "}"
    )


def checksum(data):
    result = 2166136261
    for value in hash_input(data).encode("ascii"):
        result = ((result ^ value) * 16777619) & 0xFFFFFFFF
    return result


def decode(encoded):
    wire = unbase64(encoded, MAX_WIRE)
    require(bool(wire))
    value = json.loads(wire.decode("utf-8"), object_pairs_hook=unique)
    shape(value, "Data Checksum")
    require(type(value["Checksum"]) is int and 0 <= value["Checksum"] < 2**32)
    require(checksum(value["Data"]) == value["Checksum"])
    return value


def project(encoded):
    data = decode(encoded)["Data"]
    entries = [
        {
            "pod_uid": entry["PodUID"],
            "container_name": entry["ContainerName"],
            "resource_name": entry["ResourceName"],
            "device_ids": sorted(
                {v for ids in (entry["DeviceIDs"] or {}).values() for v in ids or []}
            ),
        }
        for entry in data["PodDeviceEntries"] or []
    ]
    return {
        "entries": sorted(
            entries, key=lambda e: (e["pod_uid"], e["container_name"], e["resource_name"])
        ),
        "registered": {k: sorted(v or []) for k, v in (data["RegisteredDevices"] or {}).items()},
    }
