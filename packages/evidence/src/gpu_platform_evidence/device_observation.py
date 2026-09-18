"""Point-in-time device associations; never convert sampled presence into billed intervals."""

import re

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import node_observation as runtime
from gpu_platform_evidence.node_observation import ZERO, require, shape, uuid
from gpu_platform_evidence.podresources import assignments, inventory

KIND = "node-device-observation"
DOMAIN = b"gpu-platform:node-device-observation:v1\x00"
MAX_BYTES = 6 * 1024 * 1024
GPU_UUID = r"GPU-[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}"


def scope(binding):
    shape(binding, "runtime resource_name device_ids")
    runtime.scope(binding["runtime"])
    require(binding["resource_name"] == "nvidia.com/gpu")
    require(type(binding["device_ids"]) is list and len(binding["device_ids"]) == 1)
    require(
        isinstance(binding["device_ids"][0], str)
        and re.fullmatch(GPU_UUID, binding["device_ids"][0]) is not None
    )


def gpu_snapshot(value, binding):
    shape(value, "gpu_uuids processes")
    ids = value["gpu_uuids"]
    require(type(ids) is list and 0 < len(ids) <= 64 and len(ids) == len(set(ids)))
    require(all(isinstance(v, str) and re.fullmatch(GPU_UUID, v) is not None for v in ids))
    require(type(value["processes"]) is list and len(value["processes"]) <= 1024)
    issues = []
    if not set(binding["device_ids"]) <= set(ids):
        issues.append("PhysicalDeviceMissing")
    seen = set()
    for process in value["processes"]:
        shape(process, "gpu_uuid pid start_ticks cgroup")
        require(
            process["gpu_uuid"] in ids
            and type(process["pid"]) is int
            and 0 < process["pid"] < 2**31
        )
        require(type(process["start_ticks"]) is int and 0 < process["start_ticks"] < 2**63)
        key = (process["gpu_uuid"], process["pid"])
        require(key not in seen)
        seen.add(key)
        group = process["cgroup"]
        require(isinstance(group, str) and 0 < len(group) <= 4096)
        if process["gpu_uuid"] not in binding["device_ids"]:
            continue
        # Support the inspected containerd systemd/cgroupfs forms; ambiguous paths stay Unknown.
        pod = binding["runtime"]["pod_uid"].replace("-", "_")
        cid = binding["runtime"]["container_id"].removeprefix("containerd://")
        paths = [
            line.split(":", 2)[-1] for line in group.splitlines() if re.match(r"\d+:[^:]*:/", line)
        ]
        # Check original forms without accepting a container-ID substring or arbitrary suffix.
        pod_tokens = ("pod" + binding["runtime"]["pod_uid"], "pod" + pod)
        matched = (
            bool(paths)
            and len(paths) == len(group.splitlines())
            and all(
                any(
                    re.search(r"(?:^|[/-])" + re.escape(token) + r"(?:[/.]|$)", p)
                    for token in pod_tokens
                )
                and re.search(r"/(?:cri-containerd-)?" + re.escape(cid) + r"(?:\.scope)?$", p)
                for p in paths
            )
        )
        if not matched:
            issues.append("GpuProcessUnattributed")
    return issues


def owners(snapshot, binding):
    shape(snapshot, "list allocatable")
    listed, capacity = assignments(snapshot["list"]), inventory(snapshot["allocatable"])
    issues = []
    available_ids = [
        device
        for item in capacity
        if item["resource_name"] == binding["resource_name"]
        for device in item["device_ids"]
    ]
    if not set(binding["device_ids"]) <= set(available_ids):
        issues.append("DeviceNotAdvertised")
    target = binding["runtime"]
    key = (target["namespace"], target["pod_name"], target["container_name"])
    target_ids = []
    mapping = []
    for item in listed:
        identity = tuple(item[k] for k in ("namespace", "pod_name", "container_name"))
        if item["dynamic_resources_present"]:
            issues.append("DynamicResourcesUnsupported")
        for resource in item["devices"]:
            if resource["resource_name"] != binding["resource_name"]:
                continue
            if identity == key:
                target_ids.extend(resource["device_ids"])
            for device in resource["device_ids"]:
                if device in binding["device_ids"]:
                    mapping.append({"device_id": device, "owner": list(identity)})
    if sorted(target_ids) != binding["device_ids"]:
        issues.append("TargetDeviceAssignmentMissingOrChanged")
    if any(sum(m["device_id"] == device for m in mapping) > 1 for device in binding["device_ids"]):
        issues.append("DeviceSharedOrConflicting")
    return {
        "target_device_ids": sorted(target_ids),
        "owners": sorted(mapping, key=lambda m: (m["device_id"], m["owner"])),
    }, issues


def derive(binding, raw):
    scope(binding)
    shape(raw, "error runtime podresources_before podresources_after gpu_before gpu_after")
    if raw["error"] is not None:
        require(raw["error"] in {"SourceUnavailable", "SourceInvalid", "ObservationTooSlow"})
        require(all(raw[k] is None for k in raw if k != "error"))
        return {
            "state": "Unknown",
            "issues": [raw["error"]],
            "device_ids": [],
            "pod_uid_link": "Unverified",
        }
    node = runtime.derive(binding["runtime"], raw["runtime"])
    issues = list(node["issues"])
    before, problems = owners(raw["podresources_before"], binding)
    issues.extend(problems)
    after, problems = owners(raw["podresources_after"], binding)
    issues.extend(problems)
    if before != after:
        issues.append("AssignmentChangedDuringRead")
    for name in ("gpu_before", "gpu_after"):
        issues.extend(gpu_snapshot(raw[name], binding))
    if raw["gpu_before"] != raw["gpu_after"]:
        issues.append("GpuProcessesOrInventoryChanged")
    # PodResources v1 carries names, NOT Pod UID/container ID. Even agreeing samples
    # are only a temporal association; stale kubelet ownership cannot be excluded.
    return {
        "state": "AssociationObserved" if not issues else "Unknown",
        "issues": sorted(set(issues)),
        "device_ids": after["target_device_ids"],
        "pod_uid_link": "TemporalCorrelationOnly",
    }


def sign(key, body):
    return (
        Ed25519PrivateKey.from_private_bytes(bytes.fromhex(key))
        .sign(DOMAIN + canonical(body))
        .hex()
    )


def validate(record, binding, key, epoch, sequence, previous_hash, previous_end=0):
    shape(record, "body signature raw")
    require(len(canonical(record)) <= MAX_BYTES)
    body = record["body"]
    shape(
        body,
        "schema_version kind scope epoch sequence previous_hash observed_start_ns observed_end_ns raw_sha256 result accounting_eligible release_verified",
    )
    require(
        type(body["schema_version"]) is int and body["schema_version"] == 1 and body["kind"] == KIND
    )
    require(body["scope"] == binding and body["epoch"] == epoch)
    uuid(epoch)
    require(
        type(body["sequence"]) is int
        and body["sequence"] == sequence
        and body["previous_hash"] == previous_hash
    )
    require(
        all(
            type(body[k]) is int and 0 < body[k] < 2**63
            for k in ("observed_start_ns", "observed_end_ns")
        )
    )
    require(previous_end <= body["observed_start_ns"] <= body["observed_end_ns"])
    require(
        body["raw_sha256"] == digest(record["raw"])
        and body["result"] == derive(binding, record["raw"])
    )
    if record["raw"]["error"] is None:
        require(body["observed_end_ns"] - body["observed_start_ns"] <= 30 * 10**9)
        node = runtime.derive(binding["runtime"], record["raw"]["runtime"])
        for container in node["containers"]:
            require(
                all(
                    container[k] is None or container[k] <= body["observed_end_ns"]
                    for k in ("created_ns", "started_ns", "finished_ns")
                )
            )
    require(body["accounting_eligible"] is False and body["release_verified"] is False)
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(
            bytes.fromhex(record["signature"]), DOMAIN + canonical(body)
        )
    except (InvalidSignature, ValueError, TypeError):
        raise ValueError("Invalid device observation signature") from None
    return digest({"body": body, "signature": record["signature"]})


def verify_bundle(bundle, binding, trusted_key, *, expected_head=None):
    shape(bundle, "schema_version binding public_key epoch records")
    require(type(bundle["schema_version"]) is int and bundle["schema_version"] == 1)
    scope(binding)
    require(bundle["binding"] == binding and bundle["public_key"] == trusted_key)
    require(type(bundle["records"]) is list and 0 < len(bundle["records"]) <= 10000)
    head, end = ZERO, 0
    seen: set[str] = set()
    history = []
    for sequence, record in enumerate(bundle["records"], 1):
        head = validate(record, binding, trusted_key, bundle["epoch"], sequence, head, end)
        body = record["body"]
        end = body["observed_end_ns"]
        current = set(body["result"]["device_ids"])
        # History describes samples only. It never produces an occupied duration or release time.
        event = (
            "ObservationGap"
            if body["result"]["state"] == "Unknown"
            else "DevicesSeen"
            if current != seen
            else "DevicesSeenAgain"
        )
        history.append(
            {
                "sequence": sequence,
                "event": event,
                "device_ids": sorted(current),
                "observed_end_ns": end,
            }
        )
        seen = current if body["result"]["state"] != "Unknown" else set()
    if expected_head is not None:
        require(head == expected_head)
    return {
        "records": len(bundle["records"]),
        "head": head,
        "last_state": bundle["records"][-1]["body"]["result"]["state"],
        "history": history,
        "accounting_eligible": False,
        "release_verified": False,
    }
