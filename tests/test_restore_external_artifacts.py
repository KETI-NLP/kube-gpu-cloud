"""External restore artifacts are staged but never replayed or activated."""

# ruff: noqa: F811

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.restore_execution_observation import (
    restore_execution_observation_bundle,
)
from gpu_platform.entrypoints.restore_external_artifacts import (
    BUNDLE_CONTRACT,
    CATALOG_CONTRACT,
    restore_external_artifact_bundle,
    restore_external_artifact_process_gate,
    verify_restore_external_artifact_bundle,
)
from gpu_platform.entrypoints.restore_quarantine import ARTIFACTS, _canonical, _sha
from test_cpu_jobs import cpu  # noqa: F401
from test_inventory_control import managed  # noqa: F401
from test_observation_ingest import obs  # noqa: F401
from test_restore_disposition import arguments as disposition_arguments
from test_restore_execution_observation import observation_keywords
from test_restore_execution_observation import setup as observation_setup
from test_serving_backends import registered  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]


def private_canonical(path, value):
    path.write_bytes(_canonical(value))
    path.chmod(0o600)
    return path


def setup(h, tmp_path, registered, obs, managed):
    source = observation_setup(h, tmp_path, registered, obs, managed)
    observation_bundle = tmp_path / "observation-bundle"
    observation_result = restore_execution_observation_bundle(
        *disposition_arguments(source),
        **observation_keywords(source),
        output=observation_bundle,
    )
    backup = json.loads((source["quarantine_directory"] / "backup-manifest.json").read_text())
    restored = tmp_path / "restored-external-artifacts"
    restored.mkdir(mode=0o700)
    items = {}
    for name in ARTIFACTS:
        original = Path(backup["artifacts"][name]["file"])
        path = restored / f"{name}.data"
        path.write_bytes(original.read_bytes())
        path.chmod(0o600)
        items[name] = {
            "file": str(path),
            "sha256": _sha(path.read_bytes()),
            "bytes": path.stat().st_size,
        }
    catalog_value = {
        "contract": CATALOG_CONTRACT,
        "backup_id": backup["backup_id"],
        "deployment_id": backup["deployment_id"],
        "restoration_id": str(uuid4()),
        "staged_at": datetime.now(UTC).isoformat(),
        "items": items,
    }
    catalog = private_canonical(tmp_path / "restored-artifact-catalog.json", catalog_value)
    source.update(
        observation_bundle_directory=observation_bundle,
        observation_bundle_sha256=observation_result["bundle_sha256"],
        restored_catalog=catalog,
        restored_catalog_sha256=_sha(catalog.read_bytes()),
        restored_catalog_value=catalog_value,
        backup=backup,
    )
    return source


def artifact_keywords(source):
    return {
        **observation_keywords(source),
        "observation_bundle_directory": source["observation_bundle_directory"],
        "observation_bundle_sha256": source["observation_bundle_sha256"],
        "restored_catalog": source["restored_catalog"],
        "restored_catalog_sha256": source["restored_catalog_sha256"],
    }


def rewrite_catalog(source):
    private_canonical(source["restored_catalog"], source["restored_catalog_value"])
    source["restored_catalog_sha256"] = _sha(source["restored_catalog"].read_bytes())


def test_staged_artifacts_are_verified_but_all_replay_and_activation_gates_stay_closed(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    output = tmp_path / "external-artifact-bundle"
    created = restore_external_artifact_bundle(
        *disposition_arguments(source), **artifact_keywords(source), output=output
    )
    assert created["contract"] == BUNDLE_CONTRACT
    assert created["artifact_count"] == 6
    assert created["external_artifact_staging_bytes_verified"] is True
    assert created["external_artifact_restore_independently_observed"] is False
    for field in (
        "external_evidence_semantics_validated",
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "external_artifact_activation_allowed",
        "support_accepted",
    ):
        assert created[field] is False
    receipt = json.loads((output / "external-artifact-receipt.json").read_text())
    assert receipt["journal_replay_allowed"] is False
    assert receipt["signing_key_reference_only"] is True
    assert all(item["state"] == "StagedArchive" for item in receipt["items"].values())
    verified = verify_restore_external_artifact_bundle(
        *disposition_arguments(source),
        **artifact_keywords(source),
        directory=output,
        expected_sha256=created["bundle_sha256"],
    )
    assert verified["pinned_restored_artifacts_verified"] == 6
    with pytest.raises(ValueError, match="remains quarantined"):
        restore_external_artifact_process_gate(
            *disposition_arguments(source),
            **artifact_keywords(source),
            process="worker",
            directory=output,
            expected_sha256=created["bundle_sha256"],
        )


def test_restored_byte_drift_and_catalog_omission_fail_closed(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    output = tmp_path / "external-artifact-bundle"
    created = restore_external_artifact_bundle(
        *disposition_arguments(source), **artifact_keywords(source), output=output
    )
    path = Path(source["restored_catalog_value"]["items"]["observation_archive"]["file"])
    path.write_bytes(path.read_bytes() + b"changed")
    path.chmod(0o600)
    with pytest.raises(ValueError, match="binding mismatch"):
        verify_restore_external_artifact_bundle(
            *disposition_arguments(source),
            **artifact_keywords(source),
            directory=output,
            expected_sha256=created["bundle_sha256"],
        )

    source["restored_catalog_value"]["items"].pop("immutable_objects")
    rewrite_catalog(source)
    with pytest.raises(ValueError, match="exact restored artifact catalog"):
        restore_external_artifact_bundle(
            *disposition_arguments(source),
            **artifact_keywords(source),
            output=tmp_path / "omitted",
        )


def test_original_path_cannot_be_reused_as_a_staged_copy(h, tmp_path, registered, obs, managed):
    source = setup(h, tmp_path, registered, obs, managed)
    original = source["backup"]["artifacts"]["signing_key_references"]
    source["restored_catalog_value"]["items"]["signing_key_references"] = dict(original)
    rewrite_catalog(source)
    with pytest.raises(ValueError, match="independent staged copy"):
        restore_external_artifact_bundle(
            *disposition_arguments(source),
            **artifact_keywords(source),
            output=tmp_path / "aliased",
        )


def test_current_anchor_drift_invalidates_existing_artifact_receipt(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    output = tmp_path / "external-artifact-bundle"
    created = restore_external_artifact_bundle(
        *disposition_arguments(source), **artifact_keywords(source), output=output
    )
    current = json.loads((source["quarantine_directory"] / "current-state.json").read_text())
    evidence = Path(current["anchors"]["revocation_tombstone_head"]["evidence_file"])
    evidence.write_bytes(evidence.read_bytes() + b"changed")
    evidence.chmod(0o600)
    with pytest.raises(ValueError, match="pinned restore input changed"):
        verify_restore_external_artifact_bundle(
            *disposition_arguments(source),
            **artifact_keywords(source),
            directory=output,
            expected_sha256=created["bundle_sha256"],
        )


def test_retransmission_is_deterministic_and_concurrent_creation_has_one_winner(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    first = restore_external_artifact_bundle(
        *disposition_arguments(source),
        **artifact_keywords(source),
        output=tmp_path / "first",
    )
    second = restore_external_artifact_bundle(
        *disposition_arguments(source),
        **artifact_keywords(source),
        output=tmp_path / "second",
    )
    assert first == second
    output = tmp_path / "raced"

    def create(_):
        try:
            return restore_external_artifact_bundle(
                *disposition_arguments(source),
                **artifact_keywords(source),
                output=output,
            )
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(create, range(8)))
    assert len([result for result in results if result is not None]) == 1


def test_cli_redacts_paths_and_reports_staging_without_semantic_acceptance(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    output = tmp_path / "external-artifact-bundle"
    args = [
        "--quarantine-directory",
        str(source["quarantine_directory"]),
        "--quarantine-sha256",
        source["quarantine_sha256"],
        "--reconciliation-directory",
        str(source["reconciliation_directory"]),
        "--reconciliation-sha256",
        source["reconciliation_sha256"],
        "--database-credential",
        str(source["credential"]),
        "--inventory",
        str(source["inventory"]),
        "--inventory-sha256",
        source["inventory_sha256"],
        "--restore-binding",
        str(source["binding"]),
        "--risk-disposition",
        str(source["disposition"]),
        "--disposition-directory",
        str(source["disposition_directory"]),
        "--disposition-sha256",
        source["disposition_sha256"],
        "--observation-directory",
        str(source["observation_directory"]),
        "--observation-sha256",
        source["observation_sha256"],
        "--observation-bundle-directory",
        str(source["observation_bundle_directory"]),
        "--observation-bundle-sha256",
        source["observation_bundle_sha256"],
        "--restored-artifact-catalog",
        str(source["restored_catalog"]),
        "--restored-artifact-catalog-sha256",
        source["restored_catalog_sha256"],
    ]
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.deployment",
            "restore-external-artifact-bundle",
            *args,
            "--output",
            str(output),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    value = json.loads(result.stdout)
    assert value["external_artifact_staging_bytes_verified"] is True
    assert value["external_evidence_semantics_validated"] is False
    combined = result.stdout + result.stderr
    for secret in (
        h.dsn,
        str(source["credential"]),
        str(source["restored_catalog"]),
        str(source["observation_bundle_directory"]),
    ):
        assert secret not in combined
