"""A prospective own-context CUDA probe, not historical or physical release."""

import hashlib
import re

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.boundary_events import envelope as envelope
from gpu_platform_evidence.boundary_events import signed as signed
from gpu_platform_evidence.boundary_events import verify_signed
from gpu_platform_evidence.node_observation import ZERO, require, sha, shape, uuid

PROFILE = "incident-driver-probe/v1"
JOURNAL = b"gpu-platform:incident-driver-probe:v1\0"
MAX_BYTES = 131072
MAX_RECORDS = 2
RETAINED = "LostEvidenceDriverProbeRetained"
REVIEWED = "LostEvidenceDriverProbeReviewed"
EVENTS = (RETAINED, REVIEWED)
SIZE = 4096
CYCLE = (
    "cuCtxCreate_v2",
    "cuMemAlloc_v2",
    "cuMemsetD8_v2",
    "cuCtxSynchronize",
    "cuMemcpyDtoH_v2",
    "cuMemFree_v2",
    "cuCtxDestroy_v2",
)


def library_path(value):
    require(
        type(value) is str
        and re.fullmatch(
            r"/usr/lib/(x86_64|aarch64)-linux-gnu/libcuda\.so\.[0-9]+(?:\.[0-9]+)*", value
        )
        is not None
    )


def scope(value):
    shape(
        value,
        "profile maintenance_id maintenance_sha256 plan_sha256 quarantine_sha256 "
        "cluster_uid node_uid boot_id after_sha256 maintenance_head source_id source_epoch "
        "source_revision source_registration_sha256 public_key library library_sha256 devices",
    )
    require(value["profile"] == PROFILE)
    for name in (
        "maintenance_id",
        "cluster_uid",
        "node_uid",
        "boot_id",
        "source_id",
        "source_epoch",
    ):
        uuid(value[name])
    for name in (
        "maintenance_sha256",
        "plan_sha256",
        "quarantine_sha256",
        "after_sha256",
        "maintenance_head",
        "source_registration_sha256",
        "public_key",
        "library_sha256",
    ):
        sha(value[name])
    require(type(value["source_revision"]) is int and value["source_revision"] > 0)
    library_path(value["library"])
    require(type(value["devices"]) is list and 0 < len(value["devices"]) <= 64)
    seen = set()
    for row in value["devices"]:
        shape(row, "uuid pci major minor")
        require(type(row["uuid"]) is str and row["uuid"].startswith("GPU-"))
        uuid(row["uuid"][4:])
        require(row["uuid"] not in seen)
        seen.add(row["uuid"])
        require(
            type(row["pci"]) is str
            and re.fullmatch(r"[0-9a-f]{4,8}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]", row["pci"])
            is not None
        )
        require(type(row["major"]) is int and row["major"] == 195)
        require(type(row["minor"]) is int and 0 <= row["minor"] < 256)
    require([r["uuid"] for r in value["devices"]] == sorted(seen))


def result(value, binding):
    shape(value, "cuda_driver_api_version devices host_before_sha256 host_after_sha256")
    require(
        type(value["cuda_driver_api_version"]) is int and value["cuda_driver_api_version"] >= 11040
    )
    require(value["host_before_sha256"] == value["host_after_sha256"] == binding["after_sha256"])
    rows = value["devices"]
    require(type(rows) is list and len(rows) == len(binding["devices"]))
    for row, expected in zip(rows, binding["devices"], strict=True):
        shape(row, "device bytes pattern_sha256 calls")
        require(row["device"] == expected and type(row["bytes"]) is int and row["bytes"] == SIZE)
        require(all(type(row["device"][name]) is int for name in ("major", "minor")))
        require(row["pattern_sha256"] == hashlib.sha256(b"\xa5" * SIZE).hexdigest())
        require(
            type(row["calls"]) is list
            and row["calls"] == [dict(operation=n, status=0) for n in CYCLE]
        )
        for call in row["calls"]:
            shape(call, "operation status")
            require(type(call["status"]) is int and call["status"] == 0)
    return value


def replay(bundle, binding, journal_key, expected_head=None):
    scope(binding)
    require(journal_key == binding["public_key"])
    shape(bundle, "schema_version scope journal_key records")
    require(type(bundle["schema_version"]) is int and bundle["schema_version"] == 1)
    require(bundle["scope"] == binding and bundle["journal_key"] == journal_key)
    records = bundle["records"]
    require(
        type(records) is list
        and len(records) <= MAX_RECORDS
        and len(canonical(bundle)) <= MAX_BYTES
    )
    head, nonce, completed = ZERO, None, None
    for number, record in enumerate(records, 1):
        body = verify_signed(record, journal_key, JOURNAL)
        shape(
            body,
            "sequence previous_hash scope_hash observed_ns kind operation_id payload "
            "payload_sha256 accounting_eligible release_verified execution_enabled",
        )
        require(type(body["sequence"]) is int and body["sequence"] == number)
        require(body["previous_hash"] == head and body["scope_hash"] == digest(binding))
        require(type(body["observed_ns"]) is int and 0 < body["observed_ns"] < 2**63)
        require(body["operation_id"] is None and body["payload_sha256"] == digest(body["payload"]))
        require(
            all(
                body[k] is False
                for k in ("accounting_eligible", "release_verified", "execution_enabled")
            )
        )
        if number == 1:
            require(body["kind"] == "DriverProbeDispatch")
            shape(body["payload"], "nonce")
            nonce = body["payload"]["nonce"]
            uuid(nonce)
        else:
            require(body["kind"] == "DriverProbeCompleted")
            completed = result(body["payload"], binding)
        head = digest(record)
    if expected_head is not None:
        require(head == expected_head)
    return dict(
        sequence=len(records),
        head=head,
        nonce=nonce,
        probe=completed,
        accounting_eligible=False,
        release_verified=False,
        execution_enabled=False,
    )
