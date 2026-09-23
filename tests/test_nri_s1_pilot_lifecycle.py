"""Immutable local lifecycle receipt remains outside accounting authority."""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent.nri_s1_pilot_lifecycle import (
    RECEIPT_CONTRACT,
    STATUS_CONTRACT,
    read_pilot_lifecycle_receipt,
    read_pilot_lifecycle_status,
    verify_pilot_lifecycle_receipt,
    write_pilot_lifecycle_receipt,
)
from test_nri_s1_pilot_rollback import advance, setup


def complete(tmp_path):
    options, directory, _api, _factory, bound, _runtime, source_journal, kwargs = setup(tmp_path)
    for _ in range(16):
        advance(options, kwargs)
    inputs = {
        "registration_file": options["registration_file"],
        "target_file": options["target_file"],
        "observer_image": kwargs["observer_image"],
        "cpu_image": kwargs["cpu_image"],
        "expected_subject": kwargs["expected_subject"],
        "admission_receipt_file": kwargs["receipt_file"],
        "journal_directory": str(directory),
        "source_journal_root": str(source_journal.parent),
        "expected_host_uid": os.geteuid(),
    }
    return bound, directory, source_journal, inputs


def tree_bytes(root):
    return {
        str(path.relative_to(root)): path.read_bytes() for path in root.rglob("*") if path.is_file()
    }


def test_status_binds_all_chains_without_writes_or_authority(tmp_path):
    bound, directory, source_journal, inputs = complete(tmp_path)
    try:
        before_install = tree_bytes(directory)
        before_source = tree_bytes(source_journal)
        report = read_pilot_lifecycle_status(**inputs)
        assert tree_bytes(directory) == before_install
        assert tree_bytes(source_journal) == before_source
        assert report["contract"] == STATUS_CONTRACT
        assert report["install_created_responses"] == 8
        assert report["rollback_operation_count"] == 8
        assert len(report["rollback_event_heads"]) == 8
        assert report["rollback_chain_complete"] is True
        assert report["source"]["local_registration_current"] is True
        assert report["source"]["central_registration_current"] is False
        assert report["source"]["outbox"]["lookup_before_retry_state_retained"] is True
        assert report["source"]["outbox"]["retained"] == 0
        assert "SourceObservationMissing" in report["reason_codes"]
        assert "CentralSourceCurrentnessUnverified" in report["reason_codes"]
        assert report["usage_projection"] is None
        assert report["release_projection"] is None
        assert report["central_metering_handoff"] is None
        assert report["accounting_eligible"] is False
        assert report["release_verified"] is False
        assert report["cleanup_complete"] is False
        assert report["host_gpu_release_verified"] is False
        assert report["unknown_reservation_or_credit_released"] is False
    finally:
        bound.close()


def test_receipt_cas_no_overwrite_and_same_name_competition(tmp_path):
    bound, _directory, _source_journal, inputs = complete(tmp_path)
    receipt_directory = tmp_path / "lifecycle"
    receipt_directory.mkdir(mode=0o700)
    output = receipt_directory / "receipt.json"
    try:
        status = read_pilot_lifecycle_status(**inputs)
        with pytest.raises(ValueError, match="S1PilotLifecycleSnapshotChanged"):
            write_pilot_lifecycle_receipt(output, expected_snapshot_digest="f" * 64, **inputs)
        assert not output.exists()

        def writer(_index):
            try:
                receipt, receipt_sha256 = write_pilot_lifecycle_receipt(
                    output,
                    expected_snapshot_digest=status["snapshot_digest"],
                    **inputs,
                )
                return receipt["contract"], receipt_sha256
            except ValueError as error:
                return str(error)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(writer, range(2)))
        successes = [row for row in results if isinstance(row, tuple)]
        assert len(successes) == 1
        assert successes[0][0] == RECEIPT_CONTRACT
        assert results.count("S1PilotLifecycleReceiptExists") == 1
        retained = output.read_bytes()
        reopened, reopened_sha256 = read_pilot_lifecycle_receipt(output)
        verified, verified_sha256 = verify_pilot_lifecycle_receipt(output, **inputs)
        assert reopened == verified
        assert reopened_sha256 == verified_sha256 == successes[0][1]
        with pytest.raises(ValueError, match="S1PilotLifecycleReceiptExists"):
            write_pilot_lifecycle_receipt(
                output,
                expected_snapshot_digest=status["snapshot_digest"],
                **inputs,
            )
        assert output.read_bytes() == retained
        assert output.stat().st_mode & 0o777 == 0o600
        tampered = receipt_directory / "tampered.json"
        tampered.write_bytes(retained + b" ")
        tampered.chmod(0o600)
        with pytest.raises(ValueError, match="S1PilotLifecycleReceiptInvalid"):
            read_pilot_lifecycle_receipt(tampered)
    finally:
        bound.close()


def test_incomplete_rollback_and_outbox_tamper_are_rejected(tmp_path):
    options, _directory, _api, _factory, bound, _runtime, source_journal, kwargs = setup(tmp_path)
    inputs = {
        "registration_file": options["registration_file"],
        "target_file": options["target_file"],
        "observer_image": kwargs["observer_image"],
        "cpu_image": kwargs["cpu_image"],
        "expected_subject": kwargs["expected_subject"],
        "admission_receipt_file": kwargs["receipt_file"],
        "journal_directory": kwargs["journal_directory"],
        "source_journal_root": str(source_journal.parent),
        "expected_host_uid": os.geteuid(),
    }
    try:
        with pytest.raises(ValueError, match="S1PilotLifecycleRollbackIncomplete"):
            read_pilot_lifecycle_status(**inputs)
        for _ in range(16):
            advance(options, kwargs)
        before = read_pilot_lifecycle_status(**inputs)
        receipt_directory = tmp_path / "tamper-receipt"
        receipt_directory.mkdir(mode=0o700)
        receipt_path = receipt_directory / "receipt.json"
        write_pilot_lifecycle_receipt(
            receipt_path,
            expected_snapshot_digest=before["snapshot_digest"],
            **inputs,
        )
        outbox = source_journal / "outbox" / "observation.sqlite"
        raw = outbox.read_bytes()
        outbox.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        with pytest.raises(ValueError, match="S1PilotLifecycleReceiptNotCurrent"):
            verify_pilot_lifecycle_receipt(receipt_path, **inputs)
        with pytest.raises(ValueError, match="S1PilotLifecycleSnapshotChanged"):
            write_pilot_lifecycle_receipt(
                receipt_directory / "changed.json",
                expected_snapshot_digest=before["snapshot_digest"],
                **inputs,
            )
    finally:
        bound.close()
