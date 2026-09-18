"""Point-in-time device associations; never convert sampled presence into billed intervals."""

import re

from gpu_platform_evidence import node_observation as runtime
from gpu_platform_evidence.node_observation import require, shape
from gpu_platform_evidence.podresources import assignments, inventory
from gpu_platform_evidence.sampled_observation import SampleContract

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


_contract = SampleContract(
    KIND,
    DOMAIN,
    scope,
    derive,
    lambda binding, raw: (binding["runtime"], raw["runtime"]),
    MAX_BYTES,
)
sign = _contract.sign
validate = _contract.validate
verify_bundle = _contract.verify_bundle
