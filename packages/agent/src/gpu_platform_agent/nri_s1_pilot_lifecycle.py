"""Bind pilot admission, install, retained source, ACK, and rollback evidence.

This local receipt is deployment provenance only.  It never authorizes central
usage/release projection, physical GPU release, allocation fencing, or Credit
settlement.
"""

import argparse
import hashlib
import json
import os
import stat
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_s1_pilot_admission_receipt import (
    _open_private_parent,
    read_admission_receipt,
)
from gpu_platform_agent.nri_s1_pilot_daemonset_cleanup import _read_private
from gpu_platform_agent.nri_s1_pilot_install import _inputs
from gpu_platform_agent.nri_s1_pilot_rollback import (
    _existing_count,
    _open_existing_chain,
    _open_install,
)
from gpu_platform_agent.nri_s1_preflight import _directory_chain, _private_file
from gpu_platform_agent.observation_outbox import inspect_retained_outbox
from gpu_platform_agent.strict_json import decode_json

STATUS_CONTRACT = "gpu-platform-nri-s1-pilot-lifecycle-status/v1"
RECEIPT_CONTRACT = "gpu-platform-nri-s1-pilot-lifecycle-receipt/v1"
MAX_RECEIPT_BYTES = 524288
REQUIRED_CENTRAL_CAPABILITIES = (
    "allocation_authority",
    "launch_fence",
    "independent_deadline",
    "physical_release",
    "accounting_publish",
)


def _source_snapshot(source_journal_root, registered, expected_uid):
    registration(registered)
    check(type(expected_uid) is int and expected_uid >= 0, "S1PilotLifecycleHostUIDInvalid")
    source_id = registered["registration"]["source_id"]
    root = Path(source_journal_root)
    journal = root / source_id
    root_info = root.lstat()
    journal_info = journal.lstat()
    check(
        stat.S_ISDIR(root_info.st_mode)
        and stat.S_ISDIR(journal_info.st_mode)
        and journal_info.st_uid == expected_uid
        and journal_info.st_mode & 0o077 == 0
        and _directory_chain(root, expected_uid)
        and _private_file(journal / "registration.json", expected_uid, 32768)
        and _private_file(journal / "private.key", expected_uid, 128),
        "S1PilotLifecycleSourceJournalChanged",
    )
    retained = decode_json(
        _read_private(
            journal / "registration.json",
            expected_uid,
            32768,
            "S1PilotLifecycleSourceJournalChanged",
        ),
        "retained source registration",
    )
    check(retained == registered, "S1PilotLifecycleSourceJournalChanged")
    attempt = _read_private(
        journal / "canary-attempt",
        expected_uid,
        64,
        "S1PilotLifecycleSourceAttemptChanged",
    )
    check(attempt == b"single-attempt\n", "S1PilotLifecycleSourceAttemptChanged")
    outbox = inspect_retained_outbox(journal / "outbox", registered, expected_uid=expected_uid)
    return {
        "source_id": source_id,
        "epoch": registered["registration"]["epoch"],
        "registration_revision": registered["registration"]["revision"],
        "registration_digest": digest(registered),
        "profile": registered["registration"]["profile"],
        "capabilities": registered["registration"]["capabilities"],
        "scope_digest": digest(registered["registration"]["scope"]),
        "attempt_sha256": hashlib.sha256(attempt).hexdigest(),
        "local_registration_current": True,
        "central_registration_current": False,
        "outbox": outbox,
    }


def read_pilot_lifecycle_status(
    registration_file,
    target_file,
    *,
    observer_image,
    cpu_image,
    expected_subject,
    admission_receipt_file,
    journal_directory,
    source_journal_root,
    expected_host_uid,
):
    """Verify all closed local chains without credentials or external contact."""
    registered, target, items = _inputs(
        registration_file,
        target_file,
        observer_image=observer_image,
        cpu_image=cpu_image,
    )
    receipt, receipt_sha256 = read_admission_receipt(
        admission_receipt_file, registered, target, items, expected_subject
    )
    source = _source_snapshot(source_journal_root, registered, expected_host_uid)
    install_registered, install_target, install = _open_install(
        registration_file,
        target_file,
        observer_image=observer_image,
        cpu_image=cpu_image,
        expected_subject=expected_subject,
        receipt_file=admission_receipt_file,
        journal_directory=journal_directory,
    )
    check(
        install_registered == registered and install_target == target,
        "S1PilotLifecycleScopeChanged",
    )
    journals = []
    try:
        install_state = install.durable_status()
        count = _existing_count(journal_directory)
        journals = _open_existing_chain(install, count)
        rollback = [journal.snapshot() for journal in journals]
        check(
            count == 8
            and all(row["cleanup_evidence_verified"] for row in rollback)
            and rollback[-1]["rollback_chain_complete"] is True,
            "S1PilotLifecycleRollbackIncomplete",
        )
        rollback_heads = [row["event_head"] for row in rollback]
        outbox = source["outbox"]
        reasons = [
            "CentralSourceCurrentnessUnverified",
            "PilotEvidenceNotAccountingAuthority",
        ]
        capabilities = set(source["capabilities"])
        reasons.extend(
            "Missing" + "".join(part.title() for part in capability.split("_"))
            for capability in REQUIRED_CENTRAL_CAPABILITIES
            if capability not in capabilities
        )
        if outbox["retained"] == 0:
            reasons.append("SourceObservationMissing")
        if any(not row["fully_acknowledged"] for row in outbox["sessions"]):
            reasons.append("SourceAckIncomplete")
        if any(row["gap_receipts"] > 0 for row in outbox["sessions"]):
            reasons.append("SourceGapAcknowledged")
        if outbox["quarantined"]:
            reasons.append("SourceOutboxQuarantined")
        evidence = {
            "attempt_id": receipt["attempt_id"],
            "admission_receipt_sha256": receipt_sha256,
            "manifest_digest": receipt["report"]["manifest_digest"],
            "install_event_head": install_state["event_head"],
            "install_created_responses": install_state["created_responses"],
            "rollback_operation_count": count,
            "rollback_event_heads": rollback_heads,
            "rollback_chain_digest": digest(rollback_heads),
            "rollback_chain_complete": True,
            "source": source,
            "reason_codes": sorted(set(reasons)),
            "usage_projection": None,
            "release_projection": None,
            "central_metering_handoff": None,
            "accounting_eligible": False,
            "release_verified": False,
            "cleanup_complete": False,
            "host_gpu_release_verified": False,
            "unknown_reservation_or_credit_released": False,
        }
        return {
            "contract": STATUS_CONTRACT,
            "snapshot_digest": digest(evidence),
            **evidence,
        }
    finally:
        for journal in reversed(journals):
            journal.close()
        install.close()


def write_pilot_lifecycle_receipt(path, *, expected_snapshot_digest, **status_inputs):
    """CAS-create one private receipt; a competitor or restart cannot overwrite it."""
    status = read_pilot_lifecycle_status(**status_inputs)
    check(
        type(expected_snapshot_digest) is str
        and len(expected_snapshot_digest) == 64
        and expected_snapshot_digest == status["snapshot_digest"],
        "S1PilotLifecycleSnapshotChanged",
    )
    receipt = {
        "contract": RECEIPT_CONTRACT,
        "status_contract": status["contract"],
        "snapshot_digest": status["snapshot_digest"],
        "evidence": {
            key: value
            for key, value in status.items()
            if key not in {"contract", "snapshot_digest"}
        },
    }
    raw = canonical(receipt) + b"\n"
    check(len(raw) <= MAX_RECEIPT_BYTES, "S1PilotLifecycleReceiptTooLarge")
    path, parent = _open_private_parent(path)
    try:
        try:
            descriptor = os.open(
                path.name,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                0o600,
                dir_fd=parent,
            )
        except FileExistsError as error:
            raise ValueError("S1PilotLifecycleReceiptExists") from error
        try:
            offset = 0
            while offset < len(raw):
                written = os.write(descriptor, raw[offset:])
                check(written > 0, "S1PilotLifecycleReceiptWriteFailed")
                offset += written
            os.fsync(descriptor)
            info = os.fstat(descriptor)
            check(
                stat.S_ISREG(info.st_mode)
                and info.st_uid == os.geteuid()
                and info.st_nlink == 1
                and stat.S_IMODE(info.st_mode) == 0o600
                and info.st_size == len(raw),
                "S1PilotLifecycleReceiptPrivateFileRequired",
            )
        finally:
            os.close(descriptor)
        os.fsync(parent)
    finally:
        os.close(parent)
    return receipt, hashlib.sha256(raw).hexdigest()


def read_pilot_lifecycle_receipt(path):
    """Strictly reopen one closed receipt without consulting mutable evidence."""
    path, parent = _open_private_parent(path)
    try:
        descriptor = os.open(
            path.name,
            os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC,
            dir_fd=parent,
        )
        try:
            info = os.fstat(descriptor)
            check(
                stat.S_ISREG(info.st_mode)
                and info.st_uid == os.geteuid()
                and info.st_nlink == 1
                and stat.S_IMODE(info.st_mode) == 0o600
                and 0 < info.st_size <= MAX_RECEIPT_BYTES,
                "S1PilotLifecycleReceiptPrivateFileRequired",
            )
            raw = os.read(descriptor, MAX_RECEIPT_BYTES + 1)
            check(
                len(raw) == info.st_size and not os.read(descriptor, 1),
                "S1PilotLifecycleReceiptTooLarge",
            )
        finally:
            os.close(descriptor)
    finally:
        os.close(parent)
    receipt = decode_json(raw, "S1 pilot lifecycle receipt")
    check(
        type(receipt) is dict
        and set(receipt) == {"contract", "status_contract", "snapshot_digest", "evidence"}
        and receipt["contract"] == RECEIPT_CONTRACT
        and receipt["status_contract"] == STATUS_CONTRACT
        and type(receipt["evidence"]) is dict
        and receipt["snapshot_digest"] == digest(receipt["evidence"])
        and raw == canonical(receipt) + b"\n"
        and receipt["evidence"].get("accounting_eligible") is False
        and receipt["evidence"].get("release_verified") is False
        and receipt["evidence"].get("cleanup_complete") is False
        and receipt["evidence"].get("host_gpu_release_verified") is False
        and receipt["evidence"].get("usage_projection") is None
        and receipt["evidence"].get("release_projection") is None
        and receipt["evidence"].get("central_metering_handoff") is None,
        "S1PilotLifecycleReceiptInvalid",
    )
    return receipt, hashlib.sha256(raw).hexdigest()


def verify_pilot_lifecycle_receipt(path, **status_inputs):
    """After restart, bind the immutable receipt to the still-current local snapshot."""
    receipt, receipt_sha256 = read_pilot_lifecycle_receipt(path)
    status = read_pilot_lifecycle_status(**status_inputs)
    current_evidence = {
        key: value for key, value in status.items() if key not in {"contract", "snapshot_digest"}
    }
    check(
        receipt["snapshot_digest"] == status["snapshot_digest"]
        and receipt["evidence"] == current_evidence,
        "S1PilotLifecycleReceiptNotCurrent",
    )
    return receipt, receipt_sha256


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "registration-file",
        "target-file",
        "observer-image",
        "cpu-image",
        "expected-subject",
        "admission-receipt-file",
        "journal-directory",
        "source-journal-root",
    ):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--expected-host-uid", required=True, type=int)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--status", action="store_true")
    action.add_argument("--write-receipt")
    action.add_argument("--verify-receipt")
    parser.add_argument("--expected-snapshot-digest")
    args = parser.parse_args(argv)
    inputs = {
        "registration_file": args.registration_file,
        "target_file": args.target_file,
        "observer_image": args.observer_image,
        "cpu_image": args.cpu_image,
        "expected_subject": args.expected_subject,
        "admission_receipt_file": args.admission_receipt_file,
        "journal_directory": args.journal_directory,
        "source_journal_root": args.source_journal_root,
        "expected_host_uid": args.expected_host_uid,
    }
    if args.status:
        check(args.expected_snapshot_digest is None, "S1PilotLifecycleStatusCASNotAllowed")
        result = read_pilot_lifecycle_status(**inputs)
    elif args.write_receipt is not None:
        check(args.expected_snapshot_digest is not None, "S1PilotLifecycleExpectedSnapshotRequired")
        result, receipt_sha256 = write_pilot_lifecycle_receipt(
            args.write_receipt,
            expected_snapshot_digest=args.expected_snapshot_digest,
            **inputs,
        )
        result = {**result, "receipt_sha256": receipt_sha256}
    else:
        check(args.expected_snapshot_digest is None, "S1PilotLifecycleVerifyCASNotAllowed")
        result, receipt_sha256 = verify_pilot_lifecycle_receipt(
            args.verify_receipt,
            **inputs,
        )
        result = {**result, "receipt_sha256": receipt_sha256}
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
