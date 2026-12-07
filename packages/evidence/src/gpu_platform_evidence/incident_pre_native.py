"""Signed current file denial and own-context probe, NEVER GPU return authority."""

import re

from gpu_platform_contracts.incident_custody import OriginalNodeCustody
from gpu_platform_contracts.incident_pre_native import LOSS_PROFILE, MAX_JOURNAL_BYTES, PROFILE
from gpu_platform_contracts.serving_incidents import pending_authority

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_driver as driver
from gpu_platform_evidence import incident_maintenance as host
from gpu_platform_evidence import incident_pre_native_closure as closure
from gpu_platform_evidence.boundary_events import envelope as envelope
from gpu_platform_evidence.boundary_events import signed as signed
from gpu_platform_evidence.boundary_events import verify_signed
from gpu_platform_evidence.node_observation import ZERO, require, sha, shape, uuid

JOURNAL = b"gpu-platform:incident-pre-native-probe:v1\0"
MAX_BYTES = MAX_JOURNAL_BYTES
MAX_RECORDS = 4
BASE = (
    "profile incident_id request_sha256 plan_sha256 custody_id custody_sha256 "
    "retirement_sha256 quarantine_sha256 cluster_uid node_uid boot_id original "
    "source_id source_epoch source_revision source_registration_sha256 public_key device_uuids"
)


def inputs(value):
    shape(value, BASE)
    require(value["profile"] in {PROFILE, LOSS_PROFILE})
    for k in (
        "incident_id",
        "custody_id",
        "cluster_uid",
        "node_uid",
        "boot_id",
        "source_id",
        "source_epoch",
    ):
        uuid(value[k])
    for k in (
        "request_sha256",
        "plan_sha256",
        "custody_sha256",
        "retirement_sha256",
        "quarantine_sha256",
        "source_registration_sha256",
        "public_key",
    ):
        sha(value[k])
    require(type(value["source_revision"]) is int and value["source_revision"] > 0)
    if value["profile"] == LOSS_PROFILE:
        original = closure.unconfirmed_original(value["original"]).model_dump(mode="json")
    else:
        original = OriginalNodeCustody.model_validate(value["original"]).model_dump(mode="json")
    require(original == value["original"])
    require(
        original["node"]["uid"] == value["node_uid"] and original["boot_id"] == value["boot_id"]
    )
    host.devices(value["device_uuids"])


def scope(value):
    shape(value, BASE + " host library library_sha256")
    inputs({k: value[k] for k in BASE.split()})
    host.snapshot(value["host"], dict(devices=value["device_uuids"]))
    require(value["host"]["boot_id"] == value["boot_id"])
    for device in value["host"]["devices"]:
        require(
            re.fullmatch(r"[0-9a-f]{4,8}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]", device["pci"]) is not None
        )
    driver.library_path(value["library"])
    architecture = value["original"]["node"]["architecture"]
    triplet = {"amd64": "x86_64", "arm64": "aarch64"}[architecture]
    require(value["library"].startswith("/usr/lib/" + triplet + "-linux-gnu/"))
    sha(value["library_sha256"])


def driver_binding(binding):
    """Only the shared CUDA result format, not a forged maintenance scope."""
    return dict(devices=binding["host"]["devices"], after_sha256=digest(binding["host"]))


def witness(value, binding):
    shape(value, "marker receipt")
    marker, receipt = value["marker"], value["receipt"]
    fields = " ".join(pending_authority())
    shape(
        marker,
        "profile incident_id request_sha256 plan_sha256 custody_id custody_sha256 central_retirement_sha256 cluster_uid node_uid boot_id native_attempt_id S1_header_sha256 S1_head S1_metadata_sha256 S1_metadata_bytes bootstrap_ready_sha256 original_directory original_directory_pin new_host_intents_denied "
        + fields,
    )
    require(marker["profile"] == "incident-pre-native-admission-retirement/v1")
    require(marker["new_host_intents_denied"] is True)
    require(all(marker[k] is False for k in pending_authority()))
    for k in (
        "incident_id",
        "request_sha256",
        "plan_sha256",
        "custody_id",
        "custody_sha256",
        "cluster_uid",
        "node_uid",
        "boot_id",
    ):
        require(marker[k] == binding[k])
    require(marker["central_retirement_sha256"] == binding["retirement_sha256"])
    original = binding["original"]
    for k in (
        "native_attempt_id",
        "S1_header_sha256",
        "S1_head",
        "S1_metadata_sha256",
        "S1_metadata_bytes",
        "bootstrap_ready_sha256",
    ):
        require(marker[k] == original[k])
    path = marker["original_directory"]
    require(type(path) is str and path.startswith("/") and len(path) <= 4096)
    require(all(p not in {"", ".", ".."} for p in path.split("/")[1:]))
    pin = marker["original_directory_pin"]
    shape(pin, "device inode owner mode")
    require(all(type(n) is int and n >= 0 for n in pin.values()))
    require(pin["inode"] > 0 and pin["mode"] == 0o40700)
    shape(
        receipt,
        "profile marker_sha256 original_file filesystem previous_flags desired_flags write_open_errno read_lease_verified kernel_S1_writes_denied original_S1_bytes_and_history_preserved "
        + fields,
    )
    require(receipt["profile"] == "incident-original-S1-write-fence/v1")
    require(receipt["marker_sha256"] == digest(marker))
    require(type(receipt["filesystem"]) is int and receipt["filesystem"] == 0xEF53)
    require(type(receipt["previous_flags"]) is int and 0 <= receipt["previous_flags"] < 2**32)
    require(not receipt["previous_flags"] & 0x10)
    require(
        type(receipt["desired_flags"]) is int
        and receipt["desired_flags"] == receipt["previous_flags"] | 0x10
    )
    require(type(receipt["write_open_errno"]) is int and receipt["write_open_errno"] == 1)
    require(
        all(
            receipt[k] is True
            for k in (
                "read_lease_verified",
                "kernel_S1_writes_denied",
                "original_S1_bytes_and_history_preserved",
            )
        )
    )
    require(all(receipt[k] is False for k in pending_authority()))
    inode = receipt["original_file"]
    shape(inode, "dev ino uid gid mode nlink")
    require(all(type(n) is int and n >= 0 for n in inode.values()))
    require(inode["dev"] == pin["device"] and inode["uid"] == pin["owner"])
    require(inode["ino"] > 0 and inode["mode"] == 0o100600 and inode["nlink"] == 1)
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
    head, observed, nonce, probe, qualified, last_ns = ZERO, None, None, None, None, 0
    for number, record in enumerate(records, 1):
        body = verify_signed(record, journal_key, JOURNAL)
        shape(
            body,
            "sequence previous_hash scope_hash observed_ns kind operation_id payload payload_sha256 accounting_eligible release_verified execution_enabled",
        )
        require(type(body["sequence"]) is int and body["sequence"] == number)
        require(body["previous_hash"] == head and body["scope_hash"] == digest(binding))
        require(
            type(body["observed_ns"]) is int
            and last_ns <= body["observed_ns"] < 2**63
            and body["observed_ns"] > 0
        )
        require(body["operation_id"] is None and body["payload_sha256"] == digest(body["payload"]))
        require(
            all(
                body[k] is False
                for k in ("accounting_eligible", "release_verified", "execution_enabled")
            )
        )
        if number == 1:
            require(body["kind"] == "PreNativeFenceObserved")
            observed = witness(body["payload"], binding)
        elif number == 2:
            require(body["kind"] == "PreNativeProbeDispatch")
            shape(body["payload"], "nonce")
            nonce = body["payload"]["nonce"]
            uuid(nonce)
        elif number == 3:
            require(body["kind"] == "PreNativeProbeCompleted")
            probe = driver.result(body["payload"], driver_binding(binding))
        else:
            require(body["kind"] == qualification_kind(binding))
            qualified = closure.qualification(body["payload"], binding, observed)
        head, last_ns = digest(record), body["observed_ns"]
    if expected_head is not None:
        require(head == expected_head)
    return dict(
        sequence=len(records),
        head=head,
        fence=observed,
        nonce=nonce,
        probe=probe,
        qualification=qualified,
        accounting_eligible=False,
        release_verified=False,
        execution_enabled=False,
    )


def qualification_kind(binding):
    return (
        closure.LOSS_KIND
        if binding["profile"] == LOSS_PROFILE
        else "PreNativeNonAcquisitionQualified"
    )
