"""Independent restore execution observation remains synthetic and non-activating."""

# ruff: noqa: F811

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from gpu_platform.entrypoints.restore_disposition import restore_disposition_bundle
from gpu_platform.entrypoints.restore_execution_observation import (
    BUNDLE_CONTRACT,
    EVENT_CONTRACT,
    EVENT_DOMAIN,
    JOURNAL_CONTRACT,
    KINDS,
    ZERO,
    restore_execution_observation_bundle,
    restore_execution_observation_process_gate,
    verify_restore_execution_observation_bundle,
)
from gpu_platform.entrypoints.restore_quarantine import _canonical, _sha
from gpu_platform_evidence import canonical
from test_cpu_jobs import cpu  # noqa: F401
from test_inventory_control import managed  # noqa: F401
from test_observation_ingest import obs  # noqa: F401
from test_restore_disposition import arguments as disposition_arguments
from test_restore_disposition import evidence as disposition_evidence
from test_restore_disposition import setup as disposition_setup
from test_serving_backends import registered  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]


def private_canonical(path, value):
    path.write_bytes(_canonical(value))
    path.chmod(0o600)
    return path


def setup(h, tmp_path, registered, obs, managed, *, shared_observer=False):
    source = disposition_evidence(
        disposition_setup(h, tmp_path, registered, obs, managed, shared_observer=shared_observer),
        tmp_path,
    )
    disposition_directory = tmp_path / "disposition"
    disposition = restore_disposition_bundle(
        *disposition_arguments(source), output=disposition_directory
    )
    source.update(
        disposition_directory=disposition_directory,
        disposition_sha256=disposition["bundle_sha256"],
    )
    return journal(source, tmp_path)


def journal(source, tmp_path):
    inventory = json.loads(source["inventory"].read_text())
    binding = json.loads(source["binding"].read_text())["body"]
    backup = json.loads((source["quarantine_directory"] / "backup-manifest.json").read_text())
    authority = source["observation_authority"]
    directory = tmp_path / "observation-journal"
    directory.mkdir(mode=0o700)
    common = {
        "contract": EVENT_CONTRACT,
        "source_id": authority["authority_id"],
        "epoch": authority["epoch"],
        "operation_id": binding["operation_id"],
        "deployment_id": inventory["deployment_id"],
        "backup_id": inventory["backup_id"],
        "reconciliation_bundle_sha256": source["reconciliation_sha256"],
        "inventory_sha256": source["inventory_sha256"],
        "restore_binding_sha256": _sha(
            _canonical(
                {
                    "body": binding,
                    "signature": json.loads(source["binding"].read_text())["signature"],
                }
            )
        ),
    }
    facts = (
        {"command_sha256": binding["command_sha256"]},
        {
            "database_dump_sha256": binding["database_dump_sha256"],
            "database_dump_bytes": backup["database"]["dump_bytes"],
        },
        {
            "exit_code": 0,
            "log_sha256": binding["log_sha256"],
            "started_at": binding["started_at"],
            "completed_at": binding["completed_at"],
        },
        {"target": inventory["target"]},
    )
    observed = (
        binding["started_at"],
        binding["started_at"],
        binding["completed_at"],
        binding["completed_at"],
    )
    descriptors = []
    previous = ZERO
    for sequence, (kind, fact, observed_at) in enumerate(
        zip(KINDS, facts, observed, strict=True), start=1
    ):
        body = {
            **common,
            "sequence": sequence,
            "previous_sha256": previous,
            "kind": kind,
            "observed_at": observed_at,
            "fact": fact,
        }
        envelope = {
            "body": body,
            "signature": source["observation_key"].sign(EVENT_DOMAIN + canonical(body)).hex(),
        }
        name = f"event-{sequence:04d}.json"
        path = private_canonical(directory / name, envelope)
        raw = path.read_bytes()
        descriptors.append({"name": name, "sha256": _sha(raw), "bytes": len(raw)})
        previous = _sha(_canonical(body))
    manifest = {
        "contract": JOURNAL_CONTRACT,
        "deployment_id": inventory["deployment_id"],
        "source_id": authority["authority_id"],
        "epoch": authority["epoch"],
        "authority_generation": authority["generation"],
        "authority_state_digest": authority["state_digest"],
        "first_sequence": 1,
        "last_sequence": len(KINDS),
        "head_sha256": previous,
        "events": descriptors,
        "raw_durable": True,
        "ack_required": True,
    }
    manifest_path = private_canonical(directory / "journal.json", manifest)
    source.update(
        observation_directory=directory,
        observation_sha256=_sha(manifest_path.read_bytes()),
    )
    return source


def observation_keywords(source):
    return {
        "disposition_directory": source["disposition_directory"],
        "disposition_sha256": source["disposition_sha256"],
        "observation_directory": source["observation_directory"],
        "observation_sha256": source["observation_sha256"],
    }


def test_independent_chain_is_acked_but_all_activation_gates_stay_closed(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    output = tmp_path / "observation-bundle"
    created = restore_execution_observation_bundle(
        *disposition_arguments(source), **observation_keywords(source), output=output
    )
    assert created["contract"] == BUNDLE_CONTRACT
    assert created["ack_sequence"] == 4
    assert created["database_restore_execution_independently_observed"] is True
    assert created["evidence_semantics_validated"] is False
    for field in (
        "normal_process_start_allowed",
        "unknown_state_release_authorized",
        "support_accepted",
        "cluster_contacted",
        "database_changed",
        "host_changed",
    ):
        assert created[field] is False
    verified = verify_restore_execution_observation_bundle(
        *disposition_arguments(source),
        **observation_keywords(source),
        directory=output,
        expected_sha256=created["bundle_sha256"],
    )
    assert verified["files_verified"] == 7
    with pytest.raises(ValueError, match="remains quarantined"):
        restore_execution_observation_process_gate(
            *disposition_arguments(source),
            **observation_keywords(source),
            process="worker",
            directory=output,
            expected_sha256=created["bundle_sha256"],
        )


def test_raw_tamper_signature_and_gap_fail_closed(h, tmp_path, registered, obs, managed):
    source = setup(h, tmp_path, registered, obs, managed)
    event = source["observation_directory"] / "event-0002.json"
    original = event.read_bytes()
    event.write_bytes(original + b"changed")
    event.chmod(0o600)
    with pytest.raises(ValueError, match="restore JSON|event"):
        restore_execution_observation_bundle(
            *disposition_arguments(source),
            **observation_keywords(source),
            output=tmp_path / "tampered",
        )
    event.write_bytes(original)
    event.chmod(0o600)
    value = json.loads(event.read_text())
    value["signature"] = "0" * 128
    private_canonical(event, value)
    raw = event.read_bytes()
    manifest_path = source["observation_directory"] / "journal.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["events"][1].update(sha256=_sha(raw), bytes=len(raw))
    private_canonical(manifest_path, manifest)
    source["observation_sha256"] = _sha(manifest_path.read_bytes())
    with pytest.raises(ValueError, match="invalid restore observation signature"):
        restore_execution_observation_bundle(
            *disposition_arguments(source),
            **observation_keywords(source),
            output=tmp_path / "bad-signature",
        )
    value = json.loads(original)
    value["body"]["sequence"] = 3
    value["signature"] = (
        source["observation_key"].sign(EVENT_DOMAIN + canonical(value["body"])).hex()
    )
    private_canonical(event, value)
    raw = event.read_bytes()
    manifest["events"][1].update(sha256=_sha(raw), bytes=len(raw))
    private_canonical(manifest_path, manifest)
    source["observation_sha256"] = _sha(manifest_path.read_bytes())
    with pytest.raises(ValueError, match="chain"):
        restore_execution_observation_bundle(
            *disposition_arguments(source),
            **observation_keywords(source),
            output=tmp_path / "gap",
        )


def test_ack_retransmission_is_deterministic_and_concurrent_creation_has_one_winner(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    first = restore_execution_observation_bundle(
        *disposition_arguments(source),
        **observation_keywords(source),
        output=tmp_path / "first",
    )
    second = restore_execution_observation_bundle(
        *disposition_arguments(source),
        **observation_keywords(source),
        output=tmp_path / "second",
    )
    assert first == second
    output = tmp_path / "raced"

    def create(_):
        try:
            return restore_execution_observation_bundle(
                *disposition_arguments(source),
                **observation_keywords(source),
                output=output,
            )
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(create, range(8)))
    assert len([result for result in results if result is not None]) == 1


def test_current_observer_authority_drift_invalidates_existing_ack(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    output = tmp_path / "observation-bundle"
    created = restore_execution_observation_bundle(
        *disposition_arguments(source), **observation_keywords(source), output=output
    )
    current = json.loads((source["quarantine_directory"] / "current-state.json").read_text())
    evidence = Path(current["anchors"]["runtime_inventory_head"]["evidence_file"])
    evidence.write_bytes(evidence.read_bytes() + b"changed")
    evidence.chmod(0o600)
    with pytest.raises(ValueError, match="pinned restore input changed"):
        verify_restore_execution_observation_bundle(
            *disposition_arguments(source),
            **observation_keywords(source),
            directory=output,
            expected_sha256=created["bundle_sha256"],
        )


def test_restore_operator_key_cannot_be_reused_as_observer_authority(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed, shared_observer=True)
    with pytest.raises(ValueError, match="independent restore observation authority"):
        restore_execution_observation_bundle(
            *disposition_arguments(source),
            **observation_keywords(source),
            output=tmp_path / "shared-authority",
        )


def test_cli_redacts_paths_and_reports_no_operational_acceptance(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    output = tmp_path / "observation-bundle"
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
    ]
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.deployment",
            "restore-execution-observation-bundle",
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
    assert value["database_restore_execution_independently_observed"] is True
    assert value["evidence_semantics_validated"] is False
    combined = result.stdout + result.stderr
    for secret in (
        h.dsn,
        str(source["credential"]),
        str(source["observation_directory"]),
        source["observation_authority"]["public_key"],
    ):
        assert secret not in combined
