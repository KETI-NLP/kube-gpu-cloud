"""Prospective kernel-epoch maintenance history, NOT a GPU return or fence grant.

The signer must be pinned by the central service BEFORE maintenance. Replay
checks the complete prefix and a positive kernel transition on the same host
and devices. It cannot authenticate a remote kernel or exclude new GPU users.
"""

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.boundary_events import envelope as envelope
from gpu_platform_evidence.boundary_events import signed as signed
from gpu_platform_evidence.boundary_events import verify_signed
from gpu_platform_evidence.node_observation import ZERO, require, sha, shape, uuid

PROFILE = "incident-kernel-epoch-maintenance/v1"
JOURNAL = b"gpu-platform:incident-kernel-epoch-maintenance:v1\0"
MAX_RECORDS = 3
MAX_BYTES = 65536
PREPARED = "LostEvidenceMaintenancePrepared"
OBSERVED = "LostEvidenceMaintenanceObserved"
REVIEWED = "LostEvidenceMaintenanceReviewed"
EVENTS = (PREPARED, OBSERVED, REVIEWED)


def devices(value):
    require(type(value) is list and 0 < len(value) <= 64)
    require(value == sorted(set(value)))
    for device in value:
        require(type(device) is str and device.startswith("GPU-"))
        uuid(device[4:])


def scope(value):
    shape(value, "profile incident_id request_sha256 cluster_uid node_uid before_boot_id devices")
    require(value["profile"] == PROFILE)
    for key in ("incident_id", "cluster_uid", "node_uid", "before_boot_id"):
        uuid(value[key])
    sha(value["request_sha256"])
    devices(value["devices"])


def snapshot(value, binding):
    shape(value, "boot_id machine_id_sha256 pid1_sha256 pid1_start_ticks namespaces devices")
    uuid(value["boot_id"])
    sha(value["machine_id_sha256"])
    sha(value["pid1_sha256"])
    # PID1 may start in tick zero (observed on the ARM64 Spark). Zero is a
    # kernel value, not absence; boot/namespace/executable pins remain required.
    require(type(value["pid1_start_ticks"]) is int and value["pid1_start_ticks"] >= 0)
    require(type(value["namespaces"]) is list and len(value["namespaces"]) == 3)
    for pair in value["namespaces"]:
        require(type(pair) is list and len(pair) == 2)
        require(all(type(n) is int and n > 0 for n in pair))
    rows = value["devices"]
    require(type(rows) is list and len(rows) == len(binding["devices"]))
    require([row["uuid"] for row in rows] == binding["devices"])
    for row in rows:
        shape(row, "uuid pci major minor")
        require(type(row["pci"]) is str and 1 <= len(row["pci"]) <= 32)
        require(type(row["major"]) is int and row["major"] == 195)
        require(type(row["minor"]) is int and 0 <= row["minor"] < 256)
    require(len({row["pci"] for row in rows}) == len(rows))
    require(len({row["minor"] for row in rows}) == len(rows))


def replay(bundle, binding, journal_key, expected_head=None):
    scope(binding)
    sha(journal_key)
    shape(bundle, "schema_version scope journal_key records")
    require(type(bundle["schema_version"]) is int and bundle["schema_version"] == 1)
    require(bundle["scope"] == binding and bundle["journal_key"] == journal_key)
    records = bundle["records"]
    require(type(records) is list and len(records) <= MAX_RECORDS)
    require(len(canonical(bundle)) <= MAX_BYTES)
    head, before, dispatch, after = ZERO, None, None, None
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
        require(body["operation_id"] is None)
        require(body["payload_sha256"] == digest(body["payload"]))
        require(
            all(
                body[k] is False
                for k in ("accounting_eligible", "release_verified", "execution_enabled")
            )
        )
        payload = body["payload"]
        if number == 1:
            require(body["kind"] == "MaintenanceBefore")
            snapshot(payload, binding)
            require(payload["boot_id"] == binding["before_boot_id"])
            before = payload
        elif number == 2:
            require(body["kind"] == "MaintenanceDispatch")
            shape(payload, "maintenance_id receipt_sha256 before_head")
            uuid(payload["maintenance_id"])
            sha(payload["receipt_sha256"])
            require(payload["before_head"] == head)
            dispatch = payload
        else:
            require(body["kind"] == "MaintenanceAfter")
            snapshot(payload, binding)
            require(before is not None)
            assert before is not None
            require(payload["boot_id"] != before["boot_id"])
            require(payload["machine_id_sha256"] == before["machine_id_sha256"])
            require(payload["devices"] == before["devices"])
            after = payload
        head = digest(record)
    if expected_head is not None:
        require(head == expected_head)
    return dict(
        profile=PROFILE,
        head=head,
        sequence=len(records),
        before=before,
        dispatch=dispatch,
        after=after,
        kernel_transition_observed=after is not None,
        accounting_eligible=False,
        release_verified=False,
        execution_enabled=False,
    )


def extends(before, after):
    require(all(before[k] == after[k] for k in ("schema_version", "scope", "journal_key")))
    require(len(before["records"]) == 1 and len(after["records"]) == 3)
    require(after["records"][:1] == before["records"])
