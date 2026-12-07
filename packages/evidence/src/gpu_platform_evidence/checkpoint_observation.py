"""UID-bearing checkpoint association with current device/runtime observations, never billing."""

from gpu_platform_evidence import device_observation as device
from gpu_platform_evidence import node_observation as runtime
from gpu_platform_evidence.device_checkpoint import (
    FORMAT,
    allocation_response_digest,
    project,
    unassigned,
)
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


def _runtime_observations(raw, binding):
    """Separate exact CRI times from device ownership and physical return."""
    if raw["error"] is not None:
        return None, False
    devices = raw["device"]
    observation = runtime.derive(binding["device"]["runtime"], devices["runtime"])
    timing = observation["containers"][0] if observation["state"] == "Observed" else None

    # A successful empty CRI listing is expected once the original Pod was removed.
    # Preserve all other identity/boot/readiness failures as uncertainty.
    gone = (
        set(observation["issues"]) == {"PodAbsent", "ContainerSetIncompleteOrChanged"}
        and not observation["containers"]
    )
    exited = timing is not None and timing["state"] == "CONTAINER_EXITED"
    if (
        not (gone or exited)
        or raw["kubelet_before"] != raw["kubelet_after"]
        or raw["kubelet_after"] != binding["kubelet_version"]
    ):
        return timing, False
    for side in ("before", "after"):
        assignments, issues = device.owners(devices["podresources_" + side], binding["device"])
        inventory = devices["gpu_" + side]
        if (
            issues != ["TargetDeviceAssignmentMissingOrChanged"]
            or assignments["owners"]
            or device.gpu_snapshot(inventory, binding["device"])
            or any(p["gpu_uuid"] in binding["device"]["device_ids"] for p in inventory["processes"])
        ):
            return timing, False
    return timing, True


def _checkpoint_unassigned(raw, binding):
    # A disappeared workload can still have an entry in kubelet's durable device map.
    if raw["checkpoint_before"] != raw["checkpoint_after"]:
        return False
    snapshot = project(raw["checkpoint_after"])
    enrolled = binding["device"]
    target = enrolled["runtime"]
    return unassigned(
        snapshot, target["pod_uid"], target["container_name"], enrolled["device_ids"][0]
    )


def verified_allocation_responses(bundle, binding, trusted_key, *, expected_head):
    """Project exact plugin responses only after replaying the original signed sample chain."""
    require(isinstance(expected_head, str) and len(expected_head) == 64)
    result = verify_bundle(bundle, binding, trusted_key, expected_head=expected_head)
    device_binding = binding["device"]
    target = device_binding["runtime"]
    last_response = None
    for row, record in zip(result["history"], bundle["records"], strict=True):
        body = record["body"]
        response = None
        if body["result"]["state"] == "UIDAssociationObserved":
            response = allocation_response_digest(
                record["raw"]["checkpoint_after"],
                target["pod_uid"],
                target["container_name"],
                device_binding["device_ids"][0],
            )
        timing, detached = _runtime_observations(record["raw"], binding)
        row.update(
            cri_container=timing,
            checkpoint_and_runtime_detachment_observed=(
                detached and _checkpoint_unassigned(record["raw"], binding)
            ),
            no_podresources_owner_or_compute_process_observed=detached,
            response_changed_since_previous_observation=(
                response != last_response if response and last_response else None
            ),
            observed_start_ns=body["observed_start_ns"],
            raw_sha256=body["raw_sha256"],
            allocation_response_sha256=response,
        )
        last_response = response
    return result


def verify_reassignment(original, successor, pins):
    """Compare two independently enrolled checkpoint streams for the same device."""
    shape(pins, "original successor")
    witnesses = {}
    for role, bundle in (("original", original), ("successor", successor)):
        pin = pins[role]
        shape(pin, "binding public_key head")
        binding = pin["binding"]
        replay = verified_allocation_responses(
            bundle, binding, pin["public_key"], expected_head=pin["head"]
        )
        positive = [
            row
            for row in replay["history"]
            if row["allocation_response_sha256"]
            and row["cri_container"] is not None
            and row["cri_container"]["state"] == "CONTAINER_RUNNING"
        ]
        if not positive:
            raise ValueError("RunningGPUAssignmentMissing")
        # Comparing the last original and the first successor rejects interleaved positives.
        row = positive[-1] if role == "original" else positive[0]
        owner = binding["device"]["runtime"]
        witnesses[role] = {
            k: owner[k]
            for k in ("group_id", "context_hash", "pod_uid", "container_id", "container_name")
        } | {
            "source_id": owner["source_id"],
            "head": replay["head"],
            "sequence": row["sequence"],
            "raw_sha256": row["raw_sha256"],
            "allocation_response_sha256": row["allocation_response_sha256"],
            "observed_start_ns": row["observed_start_ns"],
            "observed_end_ns": row["observed_end_ns"],
        }

    before, after = (pins[k]["binding"]["device"] for k in ("original", "successor"))
    node = {k: before["runtime"][k] for k in ("cluster_uid", "node_uid", "boot_id", "node_name")}
    if before["device_ids"] != after["device_ids"] or any(
        after["runtime"][k] != v for k, v in node.items()
    ):
        raise ValueError("AllocationDeviceOrBootChanged")
    first, second = witnesses["original"], witnesses["successor"]
    if first["pod_uid"] == second["pod_uid"] or first["container_id"] == second["container_id"]:
        raise ValueError("DistinctWorkloadsRequired")
    if first["observed_end_ns"] >= second["observed_start_ns"]:
        raise ValueError("AllocationSamplesNotOrdered")
    return {
        **node,
        "device_uuid": before["device_ids"][0],
        **witnesses,
        "state": "SuccessiveGPUAssignmentsObserved",
        "release_verified": False,
        "accounting_eligible": False,
    }
