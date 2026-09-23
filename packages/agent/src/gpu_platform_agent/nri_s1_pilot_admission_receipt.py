"""Durable S1 pilot admission receipt and install-journal handoff.

The receipt preserves one completed admission-only report.  It is continuity
evidence for the later local install journal, not installation approval,
allocation/fence authority, or evidence of host/GPU/accounting state.
"""

import hashlib
import os
import stat
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_s1_dryrun import PILOT_ORDER
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal, _private_directory
from gpu_platform_agent.nri_s1_review import pilot_scope, review_candidate
from gpu_platform_agent.nri_s1_rollback import _uuid
from gpu_platform_agent.strict_json import decode_json

CONTRACT = "gpu-platform-nri-s1-pilot-admission-receipt/v1"
REPORT_CONTRACT = "gpu-platform-nri-s1-pilot-admission/v1"
MAX_RECEIPT_BYTES = 131072


def _subject(value):
    check(
        type(value) is str and 0 < len(value) <= 256 and value.strip() == value,
        "S1PilotAdmissionReceiptSubjectInvalid",
    )
    return value


def _objects(items):
    return [
        {
            "kind": row["kind"],
            "namespace": row["metadata"].get("namespace"),
            "name": row["metadata"]["name"],
            "request_digest": digest(row),
        }
        for row in sorted(items, key=lambda item: PILOT_ORDER[item["kind"]])
    ]


def _open_private_parent(path):
    path = Path(path)
    _private_directory(path.parent)
    fd = os.open(
        path.parent,
        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
    )
    try:
        info = os.fstat(fd)
        check(
            stat.S_ISDIR(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_mode & 0o077 == 0,
            "S1PilotAdmissionReceiptPrivateDirectoryRequired",
        )
    except BaseException:
        os.close(fd)
        raise
    return path, fd


def preflight_admission_receipt_path(path):
    """Require a private existing parent and a new final name before API contact."""
    path, parent = _open_private_parent(path)
    try:
        try:
            os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            return path
        raise ValueError("S1PilotAdmissionReceiptExists")
    finally:
        os.close(parent)


def _validate_report(report, registered, target, items, expected_subject):
    """Bind a completed report to all current local install inputs."""
    registration(registered)
    _, _, node_name = pilot_scope(target, registered)
    review = review_candidate(items, registered, node_name=node_name, pilot_target=target)
    _subject(expected_subject)
    expected_keys = {
        "contract",
        "registration_digest",
        "target_digest",
        "manifest_digest",
        "expected_subject",
        "transport",
        "admission",
        "dry_run_request_count",
        "actual_create_issued",
        "generated_uids_recorded",
        "host_or_gpu_state_verified",
        "central_accounting_touched",
        "install_authorized",
    }
    check(type(report) is dict and set(report) == expected_keys, "S1PilotAdmissionReportShape")
    admission = report.get("admission")
    transport = report.get("transport")
    scope = registered["registration"]["scope"]
    check(
        report["contract"] == REPORT_CONTRACT
        and report["registration_digest"] == digest(registered)
        and report["target_digest"] == digest(target)
        and report["manifest_digest"] == review["manifest_digest"]
        and report["expected_subject"] == expected_subject
        and report["dry_run_request_count"] == 8
        and report["actual_create_issued"] is False
        and report["generated_uids_recorded"] is False
        and report["host_or_gpu_state_verified"] is False
        and report["central_accounting_touched"] is False
        and report["install_authorized"] is False,
        "S1PilotAdmissionReportMismatch",
    )
    check(
        type(transport) is dict
        and transport.get("transport_scope_verified") is True
        and transport.get("install_authorized") is False,
        "S1PilotAdmissionTransportMismatch",
    )
    check(
        type(admission) is dict
        and admission.get("manifest_digest") == review["manifest_digest"]
        and admission.get("cluster_uid") == scope["cluster_uid"]
        and admission.get("node_uid") == scope["node_uid"]
        and admission.get("boot_id") == scope["boot_id"]
        and admission.get("node_name") == target["node"]
        and admission.get("preexisting_namespace_uids") == review["preexisting_namespace_uids"]
        and admission.get("individual_dry_runs_passed") == _objects(items)
        and admission.get("all_eight_individual_dry_runs_passed") is True
        and admission.get("credential_subject_verified") is True
        and admission.get("current_create_access_verified") is True
        and admission.get("server_dry_run_only") is True
        and admission.get("actual_create_issued") is False
        and admission.get("central_accounting_touched") is False
        and admission.get("install_authorized") is False,
        "S1PilotAdmissionEvidenceMismatch",
    )
    return review


def build_admission_receipt(report, registered, target, items, attempt_id, expected_subject):
    """Build a strict receipt only from a complete, exactly bound report."""
    _uuid(attempt_id)
    _validate_report(report, registered, target, items, expected_subject)
    return {
        "contract": CONTRACT,
        "attempt_id": attempt_id,
        "admission_report_digest": digest(report),
        "report": report,
        "actual_create_issued": False,
        "install_authorized": False,
        "allocation_or_fence_authority": False,
        "gpu_or_accounting_state_verified": False,
    }


def write_admission_receipt(path, report, registered, target, items, attempt_id, expected_subject):
    """Create one owner-private receipt without overwrite and fsync it."""
    receipt = build_admission_receipt(
        report, registered, target, items, attempt_id, expected_subject
    )
    raw = canonical(receipt) + b"\n"
    check(len(raw) <= MAX_RECEIPT_BYTES, "S1PilotAdmissionReceiptTooLarge")
    path, parent = _open_private_parent(path)
    try:
        try:
            fd = os.open(
                path.name,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                0o600,
                dir_fd=parent,
            )
        except FileExistsError as error:
            raise ValueError("S1PilotAdmissionReceiptExists") from error
        try:
            offset = 0
            while offset < len(raw):
                written = os.write(fd, raw[offset:])
                check(written > 0, "S1PilotAdmissionReceiptWriteFailed")
                offset += written
            os.fsync(fd)
            info = os.fstat(fd)
            check(
                stat.S_ISREG(info.st_mode)
                and info.st_uid == os.geteuid()
                and info.st_nlink == 1
                and stat.S_IMODE(info.st_mode) == 0o600
                and info.st_size == len(raw),
                "S1PilotAdmissionReceiptPrivateFileRequired",
            )
        finally:
            os.close(fd)
        os.fsync(parent)
    finally:
        os.close(parent)
    return receipt, hashlib.sha256(raw).hexdigest()


def read_admission_receipt(path, registered, target, items, expected_subject):
    """Strictly reopen and rebind a durable receipt after restart."""
    path, parent = _open_private_parent(path)
    try:
        fd = os.open(
            path.name,
            os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC,
            dir_fd=parent,
        )
        try:
            info = os.fstat(fd)
            check(
                stat.S_ISREG(info.st_mode)
                and info.st_uid == os.geteuid()
                and info.st_nlink == 1
                and stat.S_IMODE(info.st_mode) == 0o600
                and 0 < info.st_size <= MAX_RECEIPT_BYTES,
                "S1PilotAdmissionReceiptPrivateFileRequired",
            )
            raw = os.read(fd, MAX_RECEIPT_BYTES + 1)
            check(
                0 < len(raw) <= MAX_RECEIPT_BYTES and not os.read(fd, 1),
                "S1PilotAdmissionReceiptTooLarge",
            )
        finally:
            os.close(fd)
    finally:
        os.close(parent)
    receipt = decode_json(raw, "S1 pilot admission receipt")
    check(
        type(receipt) is dict
        and set(receipt)
        == {
            "contract",
            "attempt_id",
            "admission_report_digest",
            "report",
            "actual_create_issued",
            "install_authorized",
            "allocation_or_fence_authority",
            "gpu_or_accounting_state_verified",
        }
        and receipt.get("contract") == CONTRACT,
        "S1PilotAdmissionReceiptShape",
    )
    _uuid(receipt["attempt_id"])
    check(
        raw == canonical(receipt) + b"\n"
        and receipt["admission_report_digest"] == digest(receipt["report"])
        and receipt["actual_create_issued"] is False
        and receipt["install_authorized"] is False
        and receipt["allocation_or_fence_authority"] is False
        and receipt["gpu_or_accounting_state_verified"] is False,
        "S1PilotAdmissionReceiptInvalid",
    )
    _validate_report(receipt["report"], registered, target, items, expected_subject)
    return receipt, hashlib.sha256(raw).hexdigest()


def prepare_install_journal(
    directory,
    receipt_file,
    registered,
    target,
    items,
    *,
    expected_subject,
    read_only=False,
):
    """Open a fresh/restarted journal bound to the exact durable receipt."""
    receipt, receipt_sha256 = read_admission_receipt(
        receipt_file, registered, target, items, expected_subject
    )
    journal = S1InstallJournal(
        directory,
        registered,
        items,
        receipt["attempt_id"],
        pilot_target=target,
        admission_receipt_sha256=receipt_sha256,
        admission_expected_subject=expected_subject,
        read_only=read_only,
    )
    journal.admission_receipt_verified = True
    return journal
