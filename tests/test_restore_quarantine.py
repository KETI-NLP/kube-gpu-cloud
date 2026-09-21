import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION
from gpu_platform.entrypoints.restore_quarantine import (
    ANCHORS,
    ARTIFACTS,
    BACKUP_CONTRACT,
    CURRENT_CONTRACT,
    ISOLATION,
    restore_process_gate,
    restore_quarantine_bundle,
    restore_quarantine_plan,
    verify_restore_quarantine_bundle,
)

ROOT = Path(__file__).resolve().parents[1]


def private(path, value):
    path.write_bytes(value if isinstance(value, bytes) else value.encode())
    path.chmod(0o600)
    return path


def reference(path):
    raw = path.read_bytes()
    return {"file": str(path), "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def inputs(tmp_path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    deployment_id = str(uuid4())
    dump = private(tmp_path / "database.dump", b"synthetic-private-database-dump")
    artifacts = {
        name: reference(private(tmp_path / f"{name}.data", f"synthetic-private-{name}"))
        for name in ARTIFACTS
    }
    backup_anchors = {
        name: {"generation": index + 10, "digest": hashlib.sha256(name.encode()).hexdigest()}
        for index, name in enumerate(ANCHORS)
    }
    current_anchors = {}
    for name in ANCHORS:
        evidence = private(tmp_path / f"current-{name}.json", f'{{"private":"{name}"}}')
        current_anchors[name] = {
            **backup_anchors[name],
            "evidence_file": str(evidence),
            "evidence_sha256": hashlib.sha256(evidence.read_bytes()).hexdigest(),
        }
    backup_value = {
        "contract": BACKUP_CONTRACT,
        "backup_id": str(uuid4()),
        "deployment_id": deployment_id,
        "schema_version": SCHEMA_VERSION,
        "database": {
            "dump_file": str(dump),
            "dump_sha256": hashlib.sha256(dump.read_bytes()).hexdigest(),
            "dump_bytes": len(dump.read_bytes()),
            "recovery_point": "0/16B6A10",
        },
        "artifacts": artifacts,
        "anchors": backup_anchors,
    }
    current_value = {
        "contract": CURRENT_CONTRACT,
        "deployment_id": deployment_id,
        "recovery_mode": True,
        "isolation": dict(ISOLATION),
        "anchors": current_anchors,
    }
    backup = private(tmp_path / "backup.json", json.dumps(backup_value))
    current = private(tmp_path / "current.json", json.dumps(current_value))
    return backup, current, backup_value, current_value


def rewrite(path, value):
    private(path, json.dumps(value))


def test_exact_anchor_match_still_denies_processes_credentials_and_release(tmp_path):
    backup, current, _, _ = inputs(tmp_path)
    result = restore_quarantine_plan(backup, current)
    assert result["declared_anchor_match"] is True
    assert result["blockers"] == []
    assert result["restore_quarantined"] is True
    assert result["normal_process_start_allowed"] is False
    assert result["credential_issuance_allowed"] is False
    assert result["execution_dispatch_allowed"] is False
    assert result["unknown_state_release_authorized"] is False
    assert result["ledger_balance_recomputed"] is False
    assert result["support_accepted"] is False


@pytest.mark.parametrize(
    "generation_delta,digest,expected",
    [
        (-1, None, "rollback:access_credential_epoch"),
        (1, None, "newer-external-state:access_credential_epoch"),
        (0, "f" * 64, "same-generation-conflict:access_credential_epoch"),
    ],
)
def test_external_anchor_drift_is_classified_and_quarantined(
    tmp_path, generation_delta, digest, expected
):
    backup, current, _, current_value = inputs(tmp_path)
    anchor = current_value["anchors"]["access_credential_epoch"]
    anchor["generation"] += generation_delta
    if digest is not None:
        anchor["digest"] = digest
    rewrite(current, current_value)
    result = restore_quarantine_plan(backup, current)
    assert expected in result["blockers"]
    assert result["declared_anchor_match"] is False
    assert result["restore_quarantined"] is True


def test_deployment_mismatch_and_all_required_external_artifacts(tmp_path):
    backup, current, backup_value, current_value = inputs(tmp_path)
    current_value["deployment_id"] = str(uuid4())
    rewrite(current, current_value)
    assert "deployment-id-mismatch" in restore_quarantine_plan(backup, current)["blockers"]

    backup_value["artifacts"].pop("revocation_tombstone_journal")
    rewrite(backup, backup_value)
    with pytest.raises(ValueError, match="external backup artifacts"):
        restore_quarantine_plan(backup, current)


@pytest.mark.parametrize(
    "change,reason",
    [
        (lambda value: value.update({"schema_version": SCHEMA_VERSION - 1}), "current-schema"),
        (lambda value: value["database"].update({"dump_sha256": "0" * 64}), "binding"),
        (lambda value: value["database"].update({"recovery_point": ""}), "recovery point"),
        (lambda value: value.update({"unexpected": True}), "current-schema"),
    ],
)
def test_backup_contract_and_dump_binding_fail_closed(tmp_path, change, reason):
    backup, current, backup_value, _ = inputs(tmp_path)
    change(backup_value)
    rewrite(backup, backup_value)
    with pytest.raises(ValueError, match=reason):
        restore_quarantine_plan(backup, current)


@pytest.mark.parametrize(
    "change",
    [
        lambda value: value.update({"recovery_mode": False}),
        lambda value: value["isolation"].update({"worker": "dispatch-on"}),
        lambda value: value["isolation"].pop("issuer"),
    ],
)
def test_restore_requires_exact_api_worker_issuer_isolation(tmp_path, change):
    backup, current, _, current_value = inputs(tmp_path)
    change(current_value)
    rewrite(current, current_value)
    with pytest.raises(ValueError, match="isolated restore current state"):
        restore_quarantine_plan(backup, current)


def test_bundle_pins_dump_artifacts_current_evidence_and_verifies(tmp_path):
    backup, current, _, _ = inputs(tmp_path)
    output = tmp_path / "bundle"
    created = restore_quarantine_bundle(backup, current, output)
    assert created["declared_anchor_match"] is True
    assert created["restore_quarantined"] is True
    verified = verify_restore_quarantine_bundle(output, created["bundle_sha256"])
    assert verified["files_verified"] == 4
    assert verified["pinned_inputs_verified"] == 17
    assert verified["database_restored"] is False
    assert {item.name for item in output.iterdir()} == {
        "backup-manifest.json",
        "current-state.json",
        "restore-plan.json",
        "bundle.json",
    }


def test_source_and_bundle_tamper_fail_closed(tmp_path):
    backup, current, backup_value, _ = inputs(tmp_path)
    output = tmp_path / "bundle"
    created = restore_quarantine_bundle(backup, current, output)
    artifact = Path(backup_value["artifacts"]["observation_archive"]["file"])
    private(artifact, artifact.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="pinned restore input changed"):
        verify_restore_quarantine_bundle(output, created["bundle_sha256"])

    backup, current, _, _ = inputs(tmp_path / "second")
    second_output = tmp_path / "second-bundle"
    created = restore_quarantine_bundle(backup, current, second_output)
    plan = second_output / "restore-plan.json"
    private(plan, plan.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="file changed"):
        verify_restore_quarantine_bundle(second_output, created["bundle_sha256"])


def test_current_anchor_evidence_change_fails_after_bundle_creation(tmp_path):
    backup, current, _, current_value = inputs(tmp_path)
    output = tmp_path / "bundle"
    created = restore_quarantine_bundle(backup, current, output)
    evidence = Path(current_value["anchors"]["runtime_inventory_head"]["evidence_file"])
    private(evidence, evidence.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="pinned restore input changed"):
        verify_restore_quarantine_bundle(output, created["bundle_sha256"])


def test_process_gate_never_treats_anchor_match_as_activation_authority(tmp_path):
    backup, current, _, _ = inputs(tmp_path)
    output = tmp_path / "bundle"
    created = restore_quarantine_bundle(backup, current, output)
    with pytest.raises(ValueError, match="remains quarantined"):
        restore_process_gate(output, created["bundle_sha256"], "api")
    with pytest.raises(ValueError, match="runtime restore process"):
        restore_process_gate(output, created["bundle_sha256"], "migration")


def test_concurrent_bundle_creation_has_exactly_one_winner(tmp_path):
    backup, current, _, _ = inputs(tmp_path)
    output = tmp_path / "bundle"

    def create(_):
        try:
            return restore_quarantine_bundle(backup, current, output)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(create, range(8)))
    winners = [result for result in results if result is not None]
    assert len(winners) == 1
    verify_restore_quarantine_bundle(output, winners[0]["bundle_sha256"])


def test_cli_outputs_no_paths_content_or_false_restore_success(tmp_path):
    backup, current, _, _ = inputs(tmp_path)
    output = tmp_path / "bundle"

    def command(*arguments):
        return subprocess.run(
            [sys.executable, "-m", "gpu_platform.entrypoints.deployment", *arguments],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=20,
        )

    plan = command("restore-quarantine-plan", "--backup", str(backup), "--current", str(current))
    assert plan.returncode == 0, plan.stderr
    bundle = command(
        "restore-quarantine-bundle",
        "--backup",
        str(backup),
        "--current",
        str(current),
        "--output",
        str(output),
    )
    assert bundle.returncode == 0, bundle.stderr
    digest = json.loads(bundle.stdout)["bundle_sha256"]
    verify = command(
        "verify-restore-quarantine-bundle",
        "--directory",
        str(output),
        "--bundle-sha256",
        digest,
    )
    assert verify.returncode == 0, verify.stderr
    gate = command(
        "restore-process-gate",
        "--directory",
        str(output),
        "--bundle-sha256",
        digest,
        "--process",
        "worker",
    )
    assert gate.returncode != 0
    combined = "".join(
        [
            plan.stdout,
            plan.stderr,
            bundle.stdout,
            bundle.stderr,
            verify.stdout,
            verify.stderr,
            gate.stdout,
            gate.stderr,
        ]
    )
    assert str(tmp_path) not in combined
    assert "synthetic-private" not in combined
    assert '"database_restored": true' not in combined
    assert '"normal_process_start_allowed": true' not in combined
