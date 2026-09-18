"""UID-bearing checkpoint association with current device/runtime observations, never billing."""

from gpu_platform_evidence import device_observation as device
from gpu_platform_evidence.device_checkpoint import FORMAT, project
from gpu_platform_evidence.node_observation import require, shape
from gpu_platform_evidence.sampled_observation import SampleContract

KIND = "node-checkpoint-observation"
DOMAIN = b"gpu-platform:node-checkpoint-observation:v1\x00"
MAX_BYTES = 10 * 1024 * 1024
KUBELET_VERSIONS = {"v1.35.5+rke2r2"}


def scope(binding):
    shape(binding, "device checkpoint_format kubelet_version")
    device.scope(binding["device"])
    require(
        binding["checkpoint_format"] == FORMAT and binding["kubelet_version"] in KUBELET_VERSIONS
    )


def association(snapshot, binding):
    data = project(snapshot)
    expected = binding["device"]
    target = expected["runtime"]
    issues, owners, target_ids = [], [], []
    for entry in data["entries"]:
        overlap = set(entry["device_ids"]) & set(expected["device_ids"])
        same = (
            entry["pod_uid"] == target["pod_uid"]
            and entry["container_name"] == target["container_name"]
        )
        if same and entry["resource_name"] == expected["resource_name"]:
            target_ids = entry["device_ids"]
        if overlap:
            owners.append(entry)
            if not same or entry["resource_name"] != expected["resource_name"]:
                issues.append("CheckpointDeviceOwnerConflict")
    if target_ids != expected["device_ids"]:
        issues.append("CheckpointTargetMappingMissingOrChanged")
    if not set(expected["device_ids"]) <= set(
        data["registered"].get(expected["resource_name"], [])
    ):
        issues.append("CheckpointDeviceNotRegistered")
    return {"target_device_ids": target_ids, "owners": owners}, issues


def derive(binding, raw):
    scope(binding)
    shape(raw, "error device checkpoint_before checkpoint_after kubelet_before kubelet_after")
    if raw["error"] is not None:
        require(raw["error"] in {"SourceUnavailable", "SourceInvalid", "ObservationTooSlow"})
        require(all(raw[k] is None for k in raw if k != "error"))
        return {
            "state": "Unknown",
            "issues": [raw["error"]],
            "device_ids": [],
            "pod_uid_link": "Unverified",
        }
    require(raw["device"]["error"] is None)
    result = device.derive(binding["device"], raw["device"])
    issues = list(result["issues"])
    for side in ("before", "after"):
        require(type(raw["kubelet_" + side]) is str and len(raw["kubelet_" + side]) <= 128)
        if raw["kubelet_" + side] != binding["kubelet_version"]:
            issues.append("KubeletVersionChangedOrUnsupported")
    before, errors = association(raw["checkpoint_before"], binding)
    issues.extend(errors)
    after, errors = association(raw["checkpoint_after"], binding)
    issues.extend(errors)
    # Any checkpoint rewrite during the read window is conservative Unknown,
    # including AllocResp/topology changes not shown in the public projection.
    if raw["checkpoint_before"] != raw["checkpoint_after"] or before != after:
        issues.append("CheckpointChangedDuringRead")
    if result["state"] != "AssociationObserved":
        issues.append("DeviceAssociationUnconfirmed")
    return {
        "state": "UIDAssociationObserved" if not issues else "Unknown",
        "issues": sorted(set(issues)),
        "device_ids": after["target_device_ids"],
        "pod_uid_link": "CheckpointUIDCorrelated" if not issues else "Unverified",
    }


_contract = SampleContract(
    KIND,
    DOMAIN,
    scope,
    derive,
    lambda binding, raw: (binding["device"]["runtime"], raw["device"]["runtime"]),
    MAX_BYTES,
)
sign = _contract.sign
validate = _contract.validate
verify_bundle = _contract.verify_bundle
