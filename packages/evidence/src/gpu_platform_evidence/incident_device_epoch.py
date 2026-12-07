"""Node-signed NVML observations after permanent retirement of one LWS attempt."""

import re

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import require, shape, uuid

PROFILE = "incident-node-device-epoch/v1"
EVENT = "IncidentNodeDeviceEpochObserved"
DOMAIN = PROFILE.encode() + b"\0"


def sign(scope, reading, private):
    body = dict(profile=PROFILE, scope=scope, reading=reading)
    key = Ed25519PrivateKey.from_private_bytes(private)
    return dict(body=body, signature=key.sign(DOMAIN + canonical(body)).hex())


def verify(envelope, scope):
    shape(envelope, "body signature")
    body = envelope["body"]
    shape(body, "profile scope reading")
    require(body["profile"] == PROFILE and body["scope"] == scope)
    public = Ed25519PublicKey.from_public_bytes(bytes.fromhex(scope["public_key"]))
    public.verify(bytes.fromhex(envelope["signature"]), DOMAIN + canonical(body))
    raw = body["reading"]
    fields = "boot_id witness_pod_uid pod_cgroups devices monotonic_ns boottime_ns"
    shape(
        raw,
        fields
        + (" started_ns" if "started_ns" in raw else "")
        + (" module_init" if "module_init" in raw else ""),
    )
    if "module_init" in raw:
        event = raw["module_init"]
        shape(event, "status banner source_us identified_devices")
        ids = event["identified_devices"]
        require(type(ids) is list and all(type(uid) is str for uid in ids))
        require(ids == sorted(set(ids)) and set(ids) <= set(scope["device_uuids"]))
        require(event["status"] in ("matched", "unavailable", "no_match"))
        if event["status"] != "unavailable":
            require(
                isinstance(event["banner"], str)
                and re.fullmatch(
                    r"NVIDIA UNIX (?:Open )?Kernel Module[^\r\n]{1,240}", event["banner"]
                )
                is not None
            )
        else:
            require(event["banner"] is None)
        if event["status"] == "matched":
            require(type(event["source_us"]) is int and type(raw.get("started_ns")) is int)
            require(0 < event["source_us"] * 1000 < raw["started_ns"])
        else:
            require(event["source_us"] is None)
    if "started_ns" in raw:
        require(type(raw["started_ns"]) is int and type(raw["monotonic_ns"]) is int)
        require(0 < raw["started_ns"] <= raw["monotonic_ns"])
    uuid(raw["witness_pod_uid"])
    require(raw["boot_id"] == scope["boot_id"] and raw["witness_pod_uid"] not in scope["pod_uids"])
    require(set(raw["pod_cgroups"]) == set(scope["pod_uids"]))
    require(
        all(
            v in ("absent", "empty", "populated", "unavailable")
            for v in raw["pod_cgroups"].values()
        )
    )
    require(type(raw["monotonic_ns"]) is int and type(raw["boottime_ns"]) is int)
    require(0 < raw["monotonic_ns"] <= raw["boottime_ns"] < (2**32 - 1) * 10**9)
    require(set(raw["devices"]) == set(scope["device_uuids"]))
    for sample in raw["devices"].values():
        shape(sample, "status uptime_seconds")
        uptime = sample["uptime_seconds"]
        if sample["status"] == "measured":
            require(type(uptime) is int and 0 <= uptime <= raw["boottime_ns"] // 10**9 + 1)
        else:
            require(sample["status"] in ("unsupported", "unavailable") and uptime is None)
    return raw


def transitioned(before, after):
    """A strict decrease on every device proves a new driver initialization epoch."""
    if (
        before["monotonic_ns"] >= after.get("started_ns", 0)
        or before["boottime_ns"] >= after["boottime_ns"]
    ):
        return False
    if any(v != "absent" for r in (before, after) for v in r["pod_cgroups"].values()):
        return False
    event = after.get("module_init")
    if (
        event
        and event["status"] == "matched"
        and set(event["identified_devices"]) == set(before["devices"])
        and before["devices"]
        and before["monotonic_ns"] < event["source_us"] * 1000 < after["started_ns"]
    ):
        return True
    return bool(before["devices"]) and all(
        first["status"] == second["status"] == "measured"
        and second["uptime_seconds"] < first["uptime_seconds"]
        for dev, first in before["devices"].items()
        for second in (after["devices"][dev],)
    )
