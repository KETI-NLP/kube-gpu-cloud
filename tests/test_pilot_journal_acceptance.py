"""Journal policy, redaction and disk-full evidence remain distinct from live acceptance."""

import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment import SERVICE_COMMANDS
from gpu_platform.entrypoints.deployment_journal import (
    BUNDLE_CONTRACT,
    FAULT_CONTRACT,
    SPEC_CONTRACT,
    _current,
    journal_acceptance_bundle,
    journal_acceptance_plan,
    verify_journal_acceptance_bundle,
)
from test_pilot_api_health_acceptance import FakeProbe, accept, running


def private(path, value):
    path.write_text(value)
    path.chmod(0o600)
    return path


def inputs(tmp_path):
    root, config, _, result, peer = running(tmp_path / "deployment")
    accept(root, config, FakeProbe(peer))
    bundle = tmp_path / "deployment/bundle/isolated"
    policy_value = {
        "contract": SPEC_CONTRACT,
        "policy_id": str(uuid4()),
        "revision": 1,
        "namespace": "gpu-platform",
        "storage": "persistent",
        "system_max_use_bytes": 64 * 1024 * 1024,
        "system_keep_free_bytes": 32 * 1024 * 1024,
        "system_max_file_size_bytes": 8 * 1024 * 1024,
        "max_retention_seconds": 86400,
        "max_file_seconds": 3600,
        "rate_limit_interval_seconds": 30,
        "rate_limit_burst": 1000,
        "max_record_bytes": 65536,
    }
    policy = private(tmp_path / "journal-policy.json", json.dumps(policy_value))
    boot_id = "a" * 32
    records = []
    for index, unit in enumerate(SERVICE_COMMANDS, 1):
        records.append(
            {
                "_SYSTEMD_UNIT": unit,
                "SYSLOG_IDENTIFIER": unit.removesuffix(".service"),
                "MESSAGE": f"process event code=started sequence={index}",
                "__CURSOR": f"s=fixture;i={index}",
                "__REALTIME_TIMESTAMP": str(1_700_000_000_000_000 + index),
                "_BOOT_ID": boot_id,
            }
        )
    export = private(
        tmp_path / "journal.jsonl",
        "".join(json.dumps(record, sort_keys=True) + "\n" for record in records),
    )
    current = _current(root, config)
    units = sorted(SERVICE_COMMANDS)
    fault_value = {
        "contract": FAULT_CONTRACT,
        "evidence_kind": "synthetic",
        "deployment_id": current["deployment_id"],
        "policy_id": policy_value["policy_id"],
        "namespace": "gpu-platform",
        "boot_id": boot_id,
        "observed_at": datetime.now(UTC).isoformat(),
        "service_receipt_sha256": current["service_receipt_sha256"],
        "health_receipt_sha256": current["health_receipt_sha256"],
        "write_failure_errno": "ENOSPC",
        "journal_write_failed": True,
        "units_active_before": units,
        "units_active_after": units,
        "restart_count_delta": {unit: 0 for unit in units},
        "accounting_mutations": 0,
        "unknown_resources_released": False,
        "gpu_physical_return_claimed": False,
    }
    fault = private(tmp_path / "disk-full.json", json.dumps(fault_value))
    values = (root, config, bundle, result["bundle_sha256"], policy, export, fault)
    return values, policy_value, records, fault_value


def rewrite(path, value):
    path.write_text(json.dumps(value))
    path.chmod(0o600)


def test_plan_binds_current_health_units_policy_and_synthetic_semantics(tmp_path):
    values, policy, _, _ = inputs(tmp_path)
    result = journal_acceptance_plan(*values)
    assert result["contract"] == BUNDLE_CONTRACT
    assert result["policy_id"] == policy["policy_id"]
    assert result["records_by_unit"] == {unit: 1 for unit in SERVICE_COMMANDS}
    assert result["journal_policy_compiled"] is True
    assert result["redaction_scan_passed"] is True
    assert result["disk_full_evidence_semantics_validated"] is True
    assert result["real_host_journal_validated"] is False
    assert result["cluster_contacted"] is False
    assert result["gpu_physical_return_validated"] is False
    assert result["unknown_resources_released"] is False
    assert result["accounting_mutations"] == 0
    for unit in SERVICE_COMMANDS:
        text = (values[2] / unit).read_text()
        assert "LogNamespace=gpu-platform" in text
        assert f"SyslogIdentifier={unit.removesuffix('.service')}" in text


def test_bundle_is_immutable_and_reverified_from_current_sources(tmp_path):
    values, _, _, _ = inputs(tmp_path)
    output = tmp_path / "journal-acceptance"
    created = journal_acceptance_bundle(*values, output)
    verified = verify_journal_acceptance_bundle(output, created["bundle_sha256"])
    assert verified["files_verified"] == 3
    assert verified["real_host_journal_validated"] is False
    assert {path.name for path in output.iterdir()} == {
        "journald@gpu-platform.conf",
        "journal-acceptance.json",
        "bundle.json",
    }
    rendered = (output / "journald@gpu-platform.conf").read_text()
    assert "Storage=persistent" in rendered
    assert "SystemMaxUse=67108864" in rendered
    assert "ForwardToSyslog=no" in rendered
    (output / "journal-acceptance.json").write_bytes(
        (output / "journal-acceptance.json").read_bytes() + b"changed"
    )
    with pytest.raises(ValueError, match="file changed"):
        verify_journal_acceptance_bundle(output, created["bundle_sha256"])


def test_bundle_rejects_relaxed_mode_and_preserves_preexisting_output(tmp_path):
    values, _, _, _ = inputs(tmp_path)
    output = tmp_path / "journal-acceptance"
    created = journal_acceptance_bundle(*values, output)
    summary = output / "journal-acceptance.json"
    summary.chmod(0o640)
    with pytest.raises(ValueError, match="owner-private journal acceptance file"):
        verify_journal_acceptance_bundle(output, created["bundle_sha256"])

    existing = tmp_path / "preexisting"
    existing.mkdir(mode=0o700)
    with pytest.raises(FileExistsError):
        journal_acceptance_bundle(*values, existing)
    assert existing.is_dir()


@pytest.mark.parametrize(
    "change,match",
    [
        (lambda value: value.update({"namespace": "default"}), "persistent journal policy"),
        (lambda value: value.update({"system_max_use_bytes": 1}), "file size exceeds"),
        (lambda value: value.update({"max_file_seconds": 86401}), "duration exceeds"),
        (lambda value: value.update({"rate_limit_burst": True}), "positive bounded"),
        (lambda value: value.update({"unexpected": 1}), "persistent journal policy"),
    ],
)
def test_policy_faults_fail_closed(tmp_path, change, match):
    values, policy, _, _ = inputs(tmp_path)
    change(policy)
    rewrite(values[4], policy)
    with pytest.raises(ValueError, match=match):
        journal_acceptance_plan(*values)


@pytest.mark.parametrize(
    "mutation,match",
    [
        (lambda rows: rows.pop(), "cover every managed unit"),
        (
            lambda rows: rows[0].update({"SYSLOG_IDENTIFIER": "gpu-platform-worker"}),
            "invalid bounded",
        ),
        (lambda rows: rows[1].update({"_BOOT_ID": "b" * 32}), "single boot"),
        (lambda rows: rows[1].update({"__CURSOR": rows[0]["__CURSOR"]}), "duplicate"),
    ],
)
def test_export_identity_completeness_and_cursor_faults_fail_closed(tmp_path, mutation, match):
    values, _, records, _ = inputs(tmp_path)
    mutation(records)
    private(values[5], "".join(json.dumps(row) + "\n" for row in records))
    with pytest.raises(ValueError, match=match):
        journal_acceptance_plan(*values)


def test_export_rejects_current_secret_and_credential_syntax(tmp_path):
    values, _, records, _ = inputs(tmp_path)
    sources = json.loads((values[2] / "credential-sources.json").read_text())
    secret = next(
        raw.decode()
        for item in sources["sources"].values()
        if item["kind"] == "external-private-file"
        for raw in [Path(item["path"]).read_bytes().rstrip(b"\r\n")]
        if b"\n" not in raw
    )
    records[0]["MESSAGE"] = "failure=" + secret
    private(values[5], "".join(json.dumps(row) + "\n" for row in records))
    with pytest.raises(ValueError, match="private credential"):
        journal_acceptance_plan(*values)

    records[0]["MESSAGE"] = "Authorization: Bearer deliberately-exposed-token"
    private(values[5], "".join(json.dumps(row) + "\n" for row in records))
    with pytest.raises(ValueError, match="forbidden credential syntax"):
        journal_acceptance_plan(*values)


@pytest.mark.parametrize(
    "change",
    [
        lambda value: value.update({"evidence_kind": "real-systemd-namespace"}),
        lambda value: value.update({"write_failure_errno": "EIO"}),
        lambda value: value.update({"units_active_after": []}),
        lambda value: value.update({"accounting_mutations": 1}),
        lambda value: value.update({"unknown_resources_released": True}),
        lambda value: value.update({"gpu_physical_return_claimed": True}),
    ],
)
def test_disk_full_evidence_cannot_claim_side_effects_or_missing_services(tmp_path, change):
    values, _, _, fault = inputs(tmp_path)
    change(fault)
    rewrite(values[6], fault)
    with pytest.raises(ValueError, match="invalid journal disk-full"):
        journal_acceptance_plan(*values)


def test_current_health_and_source_drift_are_rechecked(tmp_path):
    values, _, _, fault = inputs(tmp_path)
    fault["health_receipt_sha256"] = "0" * 64
    rewrite(values[6], fault)
    with pytest.raises(ValueError, match="invalid journal disk-full"):
        journal_acceptance_plan(*values)

    values, _, _, _ = inputs(tmp_path / "other")
    health = values[0] / "var/lib/gpu-platform/host-install/health-receipt.json"
    body = json.loads(health.read_text())
    body["cluster_readiness_validated"] = True
    rewrite(health, body)
    with pytest.raises(ValueError, match="invalid API health receipt"):
        journal_acceptance_plan(*values)


def test_concurrent_output_has_one_winner_and_cli_hides_source_paths(tmp_path):
    values, _, _, _ = inputs(tmp_path)
    output = tmp_path / "race"

    def attempt(_):
        try:
            return journal_acceptance_bundle(*values, output)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(attempt, range(8)))
    assert len([item for item in results if item is not None]) == 1

    command = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.deployment",
            "journal-acceptance-plan",
            "--target-root",
            str(values[0]),
            "--config",
            str(values[1]),
            "--directory",
            str(values[2]),
            "--service-bundle-sha256",
            values[3],
            "--policy",
            str(values[4]),
            "--journal-export",
            str(values[5]),
            "--disk-full-observation",
            str(values[6]),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert command.returncode == 0, command.stderr
    payload = json.loads(command.stdout)
    assert payload["real_host_journal_validated"] is False
    encoded = command.stdout
    assert not any(str(path) in encoded for path in values[:3])
    assert str(values[4]) not in encoded
    assert hashlib.sha256(values[5].read_bytes()).hexdigest() in encoded
