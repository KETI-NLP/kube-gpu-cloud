"""Read-only runtime observations. These are NEVER allocation or release evidence."""

import re
from datetime import UTC, datetime
from uuid import UUID

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from gpu_platform_evidence import canonical, digest

DOMAIN = b"gpu-platform:node-runtime-observation:v1\x00"
KIND = "node-runtime-observation"
ZERO = "0" * 64
MAX_BYTES = 262144
SCOPE = "source_id group_id context_hash cluster_uid namespace namespace_uid node_name node_uid boot_id pod_name pod_uid container_name container_id"


def require(condition):
    if not condition:
        raise ValueError("Invalid node observation contract")


def shape(value, fields):
    require(type(value) is dict and set(value) == set(fields.split()))


def uuid(value):
    require(isinstance(value, str) and str(UUID(value)) == value)


def sha(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None)


def scope(value):
    shape(value, SCOPE)
    for key in SCOPE.split():
        if key.endswith("_uid") or key.endswith("_id") and key != "container_id":
            uuid(value[key])
        elif key == "context_hash":
            sha(value[key])
        elif key == "container_id":
            require(re.fullmatch(r"containerd://[a-f0-9]{64}", value[key]) is not None)
        else:
            require(re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", value[key]) is not None)


def utc_ns(value):
    """Preserve nanoseconds; datetime's microsecond truncation must not alter evidence."""
    require(isinstance(value, str))
    match = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,9}))?(?:Z|\+00:00)", value)
    require(match is not None)
    assert match is not None
    whole = datetime.fromisoformat(match[1]).replace(tzinfo=UTC)
    delta = whole - datetime(1970, 1, 1, tzinfo=UTC)
    return (delta.days * 86400 + delta.seconds) * 10**9 + int((match[2] or "").ljust(9, "0"))


def derive(binding, raw):
    """Recompute conclusions from retained, allowlisted source fields, including failures."""
    scope(binding)
    shape(raw, "error boot_before boot_after before after runtime containers statuses")
    if raw["error"] is not None:
        require(raw["error"] in {"SourceUnavailable", "SourceInvalid", "ObservationTooSlow"})
        require(all(raw[k] is None for k in raw if k != "error"))
        return {"state": "Unknown", "issues": [raw["error"]], "containers": []}
    for name in ("boot_before", "boot_after"):
        uuid(raw[name])
    issues = []
    if raw["boot_before"] != binding["boot_id"] or raw["boot_after"] != binding["boot_id"]:
        issues.append("BootChanged")
    for side in ("before", "after"):
        snap = raw[side]
        shape(snap, "cluster_uid namespace_uid node_uid boot_id node_ready runtime pod")
        for key in ("cluster_uid", "namespace_uid", "node_uid", "boot_id"):
            uuid(snap[key])
            if snap[key] != binding[key]:
                issues.append("ScopeChanged")
        require(type(snap["node_ready"]) is bool)
        if not snap["node_ready"]:
            issues.append("NodeNotReady")
        require(isinstance(snap["runtime"], str) and len(snap["runtime"]) <= 128)
        if not snap["runtime"].startswith("containerd://"):
            issues.append("RuntimeUnsupported")
        pod = snap["pod"]
        if pod is None:
            issues.append("PodAbsent")
        else:
            shape(pod, "uid node_name container_id restart_count")
            uuid(pod["uid"])
            require(type(pod["restart_count"]) is int and pod["restart_count"] >= 0)
            if any(
                pod[k] != binding[v]
                for k, v in [
                    ("uid", "pod_uid"),
                    ("node_name", "node_name"),
                    ("container_id", "container_id"),
                ]
            ):
                issues.append("PodChanged")
            if pod["restart_count"]:
                issues.append("ContainerRestarted")
    if raw["before"] != raw["after"]:
        issues.append("ScopeChangedDuringRead")
    shape(raw["runtime"], "runtimeName runtimeVersion runtimeApiVersion")
    require(all(isinstance(v, str) and 0 < len(v) <= 128 for v in raw["runtime"].values()))
    if raw["runtime"]["runtimeName"] != "containerd" or raw["runtime"]["runtimeApiVersion"] != "v1":
        issues.append("RuntimeUnsupported")
    if (
        "containerd://" + raw["runtime"]["runtimeVersion"].removeprefix("v")
        != raw["before"]["runtime"]
    ):
        issues.append("RuntimeVersionChanged")
    containers, statuses = raw["containers"], raw["statuses"]
    require(type(containers) is list and type(statuses) is list and len(containers) <= 16)
    require(len(containers) == len(statuses))
    ids = []
    results = []
    for item, status in zip(containers, statuses, strict=True):
        shape(item, "id podSandboxId metadata labels")
        sha(item["id"])
        sha(item["podSandboxId"])
        require(item["id"] not in ids)
        ids.append(item["id"])
        for obj in (item, status):
            shape(obj["metadata"], "name attempt")
            require(type(obj["metadata"]["attempt"]) is int and obj["metadata"]["attempt"] >= 0)
            shape(
                obj["labels"],
                "io.kubernetes.pod.uid io.kubernetes.pod.name io.kubernetes.pod.namespace io.kubernetes.container.name",
            )
            expected = {
                "io.kubernetes.pod.uid": binding["pod_uid"],
                "io.kubernetes.pod.name": binding["pod_name"],
                "io.kubernetes.pod.namespace": binding["namespace"],
                "io.kubernetes.container.name": obj["metadata"]["name"],
            }
            require(obj["labels"] == expected)
        shape(status, "id metadata labels state createdAt startedAt finishedAt")
        require(status["id"] == item["id"] and status["metadata"] == item["metadata"])
        require(
            status["state"]
            in {"CONTAINER_CREATED", "CONTAINER_RUNNING", "CONTAINER_EXITED", "CONTAINER_UNKNOWN"}
        )
        created = utc_ns(status["createdAt"])
        require(created > 0)
        start = utc_ns(status["startedAt"])
        end = utc_ns(status["finishedAt"])
        # crictl uses Go's year-0001 zero value for unspecified fields.
        start = start if start > 0 else None
        end = end if end > 0 else None
        state = status["state"]
        if state == "CONTAINER_CREATED":
            require(start is None and end is None)
        elif state == "CONTAINER_RUNNING":
            require(start is not None and start >= created and end is None)
        elif state == "CONTAINER_EXITED":
            require(start is not None and end is not None and created <= start <= end)
        else:
            issues.append("ContainerStateUnknown")
        if item["metadata"]["name"] != binding["container_name"] or item["metadata"]["attempt"]:
            issues.append("UnexpectedContainerGeneration")
        if "containerd://" + item["id"] != binding["container_id"]:
            issues.append("UnexpectedContainerGeneration")
        results.append(
            {
                "container_id": "containerd://" + item["id"],
                "state": state,
                "created_ns": created,
                "started_ns": start,
                "finished_ns": end,
            }
        )
    if len(ids) != 1:
        issues.append("ContainerSetIncompleteOrChanged")
    return {
        "state": "Observed" if not issues else "Unknown",
        "issues": sorted(set(issues)),
        "containers": results,
    }


def sign(private_key, body):
    return (
        Ed25519PrivateKey.from_private_bytes(bytes.fromhex(private_key))
        .sign(DOMAIN + canonical(body))
        .hex()
    )


def public_key(private_key):
    return (
        Ed25519PrivateKey.from_private_bytes(bytes.fromhex(private_key))
        .public_key()
        .public_bytes_raw()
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
    require(type(body["schema_version"]) is int and body["schema_version"] == 1)
    require(body["kind"] == "node-runtime-observation" and body["scope"] == binding)
    uuid(epoch)
    require(
        body["epoch"] == epoch and type(body["sequence"]) is int and body["sequence"] == sequence
    )
    require(body["previous_hash"] == previous_hash)
    for k in ("observed_start_ns", "observed_end_ns"):
        require(type(body[k]) is int and 0 < body[k] < 2**63)
    require(previous_end <= body["observed_start_ns"] <= body["observed_end_ns"])
    require(body["raw_sha256"] == digest(record["raw"]))
    result = derive(binding, record["raw"])
    if record["raw"]["error"] is None:
        require(body["observed_end_ns"] - body["observed_start_ns"] <= 30 * 10**9)
    require(body["result"] == result)
    for item in result["containers"]:
        require(
            all(
                item[k] is None or item[k] <= body["observed_end_ns"]
                for k in ("created_ns", "started_ns", "finished_ns")
            )
        )
    require(body["accounting_eligible"] is False and body["release_verified"] is False)
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(
            bytes.fromhex(record["signature"]), DOMAIN + canonical(body)
        )
    except (InvalidSignature, ValueError, TypeError):
        raise ValueError("Invalid node observation signature") from None
    return digest({"body": body, "signature": record["signature"]})


def verify_bundle(bundle, binding, trusted_key, *, expected_head=None):
    shape(bundle, "schema_version binding public_key epoch records")
    require(type(bundle["schema_version"]) is int and bundle["schema_version"] == 1)
    require(bundle["binding"] == binding and bundle["public_key"] == trusted_key)
    scope(binding)
    uuid(bundle["epoch"])
    require(type(bundle["records"]) is list and 0 < len(bundle["records"]) <= 10000)
    previous, end = ZERO, 0
    for sequence, record in enumerate(bundle["records"], 1):
        previous = validate(record, binding, trusted_key, bundle["epoch"], sequence, previous, end)
        end = record["body"]["observed_end_ns"]
    if expected_head is not None:
        require(previous == expected_head)
    return {
        "records": len(bundle["records"]),
        "head": previous,
        "last_state": bundle["records"][-1]["body"]["result"]["state"],
        "accounting_eligible": False,
        "release_verified": False,
    }
