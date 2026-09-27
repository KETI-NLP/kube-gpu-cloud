"""Current-authority restore lineage and item disposition on disposable PostgreSQL."""

# ruff: noqa: F811

import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from gpu_platform.adapters.invocation_termination import SignedTerminationVerifier
from gpu_platform.application.invocation_recovery import InvocationRecoveryService
from gpu_platform.domain.invocation_recovery import ZERO, recovery_context
from gpu_platform.entrypoints.restore_database_audit import database_snapshot
from gpu_platform.entrypoints.restore_disposition import (
    AUTHORITY_CONTRACT,
    BINDING_CONTRACT,
    BINDING_DOMAIN,
    BUNDLE_CONTRACT,
    DISPOSITION_CONTRACT,
    DISPOSITION_DOMAIN,
    HANDLED,
    RETAINED,
    RISK_NAMES,
    restore_disposition_bundle,
    restore_disposition_inventory,
    restore_disposition_process_gate,
    verify_restore_disposition_bundle,
)
from gpu_platform.entrypoints.restore_disposition import (
    _authority as validate_restore_authority,
)
from gpu_platform.entrypoints.restore_quarantine import _canonical, _sha, restore_quarantine_bundle
from gpu_platform.entrypoints.restore_reconciliation import restore_reconciliation_bundle
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.invocation_termination import DOMAIN
from test_access_leases import change as lease_change
from test_access_leases import get as lease_get
from test_cpu_jobs import cpu  # noqa: F401
from test_inventory_control import managed  # noqa: F401
from test_observation_ingest import obs  # noqa: F401
from test_quota_accounting import query
from test_restore_database_audit import populate, private
from test_restore_quarantine import inputs
from test_serving_backends import registered  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "fault",
    ("generation", "digest", "purpose", "deployment", "expired", "future", "epoch", "key"),
)
def test_current_restore_authority_is_anchor_time_and_identity_bound(fault):
    now = datetime.now(UTC)
    anchor = {"generation": 3, "digest": "a" * 64}
    value = {
        "contract": AUTHORITY_CONTRACT,
        "deployment_id": "deployment",
        "purpose": "database-restore-binding",
        "generation": 3,
        "state_digest": "a" * 64,
        "authority_id": str(uuid4()),
        "epoch": str(uuid4()),
        "public_key": Ed25519PrivateKey.generate().public_key().public_bytes_raw().hex(),
        "valid_from": (now - timedelta(minutes=5)).isoformat(),
        "valid_until": (now + timedelta(minutes=5)).isoformat(),
    }
    if fault == "generation":
        value["generation"] = 2
    elif fault == "digest":
        value["state_digest"] = "b" * 64
    elif fault == "purpose":
        value["purpose"] = "risk-disposition"
    elif fault == "deployment":
        value["deployment_id"] = "other"
    elif fault == "expired":
        value["valid_from"] = (now - timedelta(hours=2)).isoformat()
        value["valid_until"] = (now - timedelta(hours=1)).isoformat()
    elif fault == "future":
        value["valid_from"] = (now + timedelta(hours=1)).isoformat()
        value["valid_until"] = (now + timedelta(hours=2)).isoformat()
    elif fault == "epoch":
        value["epoch"] = "not-a-uuid"
    else:
        value["public_key"] = "short"
    with pytest.raises(ValueError):
        validate_restore_authority(value, "database-restore-binding", anchor, "deployment")


def _write_json(path, value):
    return private(path, json.dumps(value, sort_keys=True, separators=(",", ":")))


def _authority(tmp_path, current, current_value, anchor_name, purpose):
    key = Ed25519PrivateKey.generate()
    anchor = current_value["anchors"][anchor_name]
    value = {
        "contract": AUTHORITY_CONTRACT,
        "deployment_id": current_value["deployment_id"],
        "purpose": purpose,
        "generation": anchor["generation"],
        "state_digest": anchor["digest"],
        "authority_id": str(uuid4()),
        "epoch": str(uuid4()),
        "public_key": key.public_key().public_bytes_raw().hex(),
        "valid_from": (datetime.now(UTC) - timedelta(minutes=5)).isoformat(),
        "valid_until": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
    }
    evidence = _write_json(tmp_path / f"{purpose}-authority.json", value)
    anchor["evidence_file"] = str(evidence)
    anchor["evidence_sha256"] = hashlib.sha256(evidence.read_bytes()).hexdigest()
    _write_json(current, current_value)
    return key, value


def setup(h, tmp_path, registered, obs, managed, *, shared_observer=False):
    populate(h, registered, obs, managed)
    credential = private(tmp_path / "database.dsn", h.dsn)
    snapshot = tmp_path / "database-snapshot.json"
    snapshot_result = database_snapshot(credential, snapshot, require_populated_graph=True)
    backup, current, _, current_value = inputs(tmp_path / "external")
    binding_key, binding_authority = _authority(
        tmp_path / "external",
        current,
        current_value,
        "cluster_credential_epoch",
        "database-restore-binding",
    )
    disposition_key, disposition_authority = _authority(
        tmp_path / "external",
        current,
        current_value,
        "access_credential_epoch",
        "risk-disposition",
    )
    observation_key, observation_authority = _authority(
        tmp_path / "external",
        current,
        current_value,
        "runtime_inventory_head",
        "database-restore-observation",
    )
    if shared_observer:
        observation_key = binding_key
        observation_authority["public_key"] = binding_authority["public_key"]
        anchor = current_value["anchors"]["runtime_inventory_head"]
        evidence = _write_json(Path(anchor["evidence_file"]), observation_authority)
        anchor["evidence_sha256"] = hashlib.sha256(evidence.read_bytes()).hexdigest()
        _write_json(current, current_value)
    quarantine_directory = tmp_path / "quarantine"
    quarantine = restore_quarantine_bundle(backup, current, quarantine_directory)
    reconciliation_directory = tmp_path / "reconciliation"
    reconciliation = restore_reconciliation_bundle(
        quarantine_directory,
        quarantine["bundle_sha256"],
        credential,
        snapshot,
        snapshot_result["snapshot_sha256"],
        reconciliation_directory,
    )
    inventory = tmp_path / "disposition-inventory.json"
    inventory_result = restore_disposition_inventory(
        reconciliation_directory,
        reconciliation["bundle_sha256"],
        credential,
        inventory,
    )
    return {
        "credential": credential,
        "quarantine_directory": quarantine_directory,
        "quarantine_sha256": quarantine["bundle_sha256"],
        "reconciliation_directory": reconciliation_directory,
        "reconciliation_sha256": reconciliation["bundle_sha256"],
        "inventory": inventory,
        "inventory_sha256": inventory_result["inventory_sha256"],
        "binding_key": binding_key,
        "binding_authority": binding_authority,
        "disposition_key": disposition_key,
        "disposition_authority": disposition_authority,
        "observation_key": observation_key,
        "observation_authority": observation_authority,
    }


def _sign(key, domain, body):
    return key.sign(domain + canonical(body)).hex()


def evidence(source, tmp_path, *, outcomes=None):
    inventory = json.loads(source["inventory"].read_text())
    backup = json.loads((source["quarantine_directory"] / "backup-manifest.json").read_text())
    command = private(tmp_path / "restore-command.txt", "pg_restore --documented-private-input")
    log = private(tmp_path / "restore-log.txt", "synthetic local fixture: exit=0")
    completed = datetime.now(UTC) - timedelta(seconds=1)
    authority = source["binding_authority"]
    binding_body = {
        "contract": BINDING_CONTRACT,
        "authority_id": authority["authority_id"],
        "epoch": authority["epoch"],
        "operation_id": str(uuid4()),
        "deployment_id": inventory["deployment_id"],
        "backup_id": inventory["backup_id"],
        "reconciliation_bundle_sha256": source["reconciliation_sha256"],
        "inventory_sha256": source["inventory_sha256"],
        "database_dump_sha256": backup["database"]["dump_sha256"],
        "database_snapshot_sha256": inventory["database_snapshot_sha256"],
        "database_state_sha256": inventory["database_state_sha256"],
        "target": inventory["target"],
        "started_at": (completed - timedelta(seconds=1)).isoformat(),
        "completed_at": completed.isoformat(),
        "command_sha256": hashlib.sha256(command.read_bytes()).hexdigest(),
        "log_sha256": hashlib.sha256(log.read_bytes()).hexdigest(),
    }
    binding_signature = _sign(source["binding_key"], BINDING_DOMAIN, binding_body)
    binding = _write_json(
        tmp_path / "restore-binding.json",
        {
            "body": binding_body,
            "signature": binding_signature,
            "command_file": str(command),
            "log_file": str(log),
        },
    )
    binding_sha256 = _sha(_canonical({"body": binding_body, "signature": binding_signature}))
    outcomes = outcomes or {
        name: ["RetainedUnknown" if name in RETAINED else "Pending"] * len(inventory["items"][name])
        for name in RISK_NAMES
    }
    authority = source["disposition_authority"]
    disposition_body = {
        "contract": DISPOSITION_CONTRACT,
        "authority_id": authority["authority_id"],
        "epoch": authority["epoch"],
        "disposition_id": str(uuid4()),
        "deployment_id": inventory["deployment_id"],
        "backup_id": inventory["backup_id"],
        "reconciliation_bundle_sha256": source["reconciliation_sha256"],
        "inventory_sha256": source["inventory_sha256"],
        "restore_binding_sha256": binding_sha256,
        "items": {
            name: [
                {"ordinal": ordinal, "outcome": outcome}
                for ordinal, outcome in enumerate(outcomes[name])
            ]
            for name in RISK_NAMES
        },
        "completed_at": datetime.now(UTC).isoformat(),
    }
    disposition = _write_json(
        tmp_path / "risk-disposition.json",
        {
            "body": disposition_body,
            "signature": _sign(source["disposition_key"], DISPOSITION_DOMAIN, disposition_body),
        },
    )
    source.update(binding=binding, disposition=disposition)
    return source


def arguments(source):
    return (
        source["quarantine_directory"],
        source["quarantine_sha256"],
        source["reconciliation_directory"],
        source["reconciliation_sha256"],
        source["credential"],
        source["inventory"],
        source["inventory_sha256"],
        source["binding"],
        source["disposition"],
    )


def handle_non_unknown_risks(h, registered, inventory):
    credential = inventory["items"]["restored_invocation_credentials"][0]
    registered.service.revoke_credential(h.token, registered.row["id"], credential["id"])

    lease_id = inventory["items"]["restored_approved_access_leases"][0]["id"]
    lease = lease_get(h, {"id": lease_id}).json()
    revoked = lease_change(h, lease, "revoke")
    assert revoked.status_code == 200 and revoked.json()["state"] == "Revoked"

    command = inventory["items"]["restored_pending_or_issued_commands"][0]
    assert command["kind"] == "serving"
    command_row = query(
        h, "SELECT group_id FROM control.serving_commands WHERE id=%s", (command["id"],)
    )[0]
    with h.db.uow() as unit:
        unit.serving_groups.cancel_ready(command_row["group_id"])
        unit.commit()

    slot = inventory["items"]["restored_unresolved_invocation_slots"][0]
    invocation = query(
        h, "SELECT * FROM control.serving_invocations WHERE id=%s", (slot["invocation_id"],)
    )[0]
    backend = query(h, "SELECT * FROM control.serving_backends")[0]
    key = Ed25519PrivateKey.generate()
    authority = {
        "source_id": str(uuid4()),
        "epoch": str(uuid4()),
        "tenant_id": str(backend["tenant_id"]),
        "backend_id": str(backend["id"]),
        "backend_descriptor_sha256": digest(backend["descriptor"]),
        "public_key": key.public_key().public_bytes_raw().hex(),
        "capability": "durable-request-fence-v1",
        "capability_acceptance_sha256": "d" * 64,
        "valid_until": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
    }
    now = datetime.now(UTC)
    body = {
        "contract": "invocation-termination-v1",
        "source_id": authority["source_id"],
        "epoch": authority["epoch"],
        "backend_id": str(backend["id"]),
        "invocation_id": str(invocation["id"]),
        "group_id": str(invocation["group_id"]),
        "context_sha256": recovery_context(invocation, backend),
        "credential_epoch": backend["descriptor"]["credential_epoch"],
        "pod_uids": invocation["engine_witness"]["pod_uids"],
        "sequence": 1,
        "previous_sha256": ZERO,
        "terminal_at": now.isoformat(),
        "observed_at": now.isoformat(),
        "outcome": "Cancelled",
        "fence_id": str(uuid4()),
        "future_execution_fenced": True,
        "no_active_generation": True,
    }
    proof = {"body": body, "signature": key.sign(DOMAIN + canonical(body)).hex()}
    verifier = SignedTerminationVerifier(lambda: authority)
    result = InvocationRecoveryService(h.db.uow, verifier).accept(
        h.operator,
        registered.row["id"],
        invocation["id"],
        proof,
        "restore-disposition-termination",
    )
    assert result["termination_verified"] and not result["allocation_release_verified"]


def test_signed_item_disposition_is_immutable_but_never_activation_authority(
    h, tmp_path, registered, obs, managed
):
    source = evidence(setup(h, tmp_path, registered, obs, managed), tmp_path)
    output = tmp_path / "disposition"
    created = restore_disposition_bundle(*arguments(source), output=output)
    assert created["contract"] == BUNDLE_CONTRACT
    assert created["database_backup_binding_authority_validated"] is True
    assert created["database_restore_execution_independently_observed"] is False
    assert created["credential_and_command_handling_validated"] is False
    assert created["unknown_retention_validated"] is True
    assert created["unresolved_blocker_count"] >= 3
    for field in (
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "support_accepted",
        "cluster_contacted",
        "database_changed_by_verifier",
        "host_changed",
    ):
        assert created[field] is False
    verified = verify_restore_disposition_bundle(
        *arguments(source), directory=output, expected_sha256=created["bundle_sha256"]
    )
    assert verified["files_verified"] == 5
    with pytest.raises(ValueError, match="remains quarantined"):
        restore_disposition_process_gate(
            *arguments(source),
            process="api",
            directory=output,
            expected_sha256=created["bundle_sha256"],
        )
    manifest_path = output / "bundle.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["support_accepted"] = True
    _write_json(manifest_path, manifest)
    with pytest.raises(ValueError, match="invalid restore disposition bundle"):
        verify_restore_disposition_bundle(
            *arguments(source), directory=output, expected_sha256=_sha(manifest_path.read_bytes())
        )


def test_product_paths_validate_handling_while_unknown_accounting_stays_blocked(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    inventory = json.loads(source["inventory"].read_text())
    handle_non_unknown_risks(h, registered, inventory)
    outcomes = {
        name: [HANDLED[name] if name in HANDLED else "RetainedUnknown"]
        * len(inventory["items"][name])
        for name in RISK_NAMES
    }
    source = evidence(source, tmp_path, outcomes=outcomes)
    created = restore_disposition_bundle(
        *arguments(source), output=tmp_path / "handled-disposition"
    )
    assert created["credential_and_command_handling_validated"] is True
    assert created["unknown_retention_validated"] is True
    assert created["normal_process_start_allowed"] is False
    assert created["unknown_state_release_authorized"] is False
    receipt = json.loads(
        (tmp_path / "handled-disposition" / "disposition-receipt.json").read_text()
    )
    assert all(blocker.endswith(":retained-unknown") for blocker in receipt["unresolved_blockers"])
    assert len(query(h, "SELECT * FROM control.serving_invocation_slots")) == 0
    assert query(h, "SELECT * FROM control.reservations WHERE state='Unknown'")
    assert query(h, "SELECT * FROM control.credit_holds WHERE state='Unknown'")


def test_signature_artifact_and_live_outcome_changes_fail_closed(
    h, tmp_path, registered, obs, managed
):
    source = evidence(setup(h, tmp_path, registered, obs, managed), tmp_path)
    original_binding = source["binding"].read_bytes()
    value = json.loads(source["binding"].read_text())
    value["signature"] = "0" * 128
    _write_json(source["binding"], value)
    with pytest.raises(ValueError, match="invalid current restore authority signature"):
        restore_disposition_bundle(*arguments(source), output=tmp_path / "bad-signature")

    source["binding"].write_bytes(original_binding)
    source["binding"].chmod(0o600)
    source["binding"].with_name("restore-log.txt").write_text("changed")
    source["binding"].with_name("restore-log.txt").chmod(0o600)
    with pytest.raises(ValueError, match="artifact changed"):
        restore_disposition_bundle(*arguments(source), output=tmp_path / "bad-artifact")


def test_concurrent_creation_has_exactly_one_winner(h, tmp_path, registered, obs, managed):
    source = evidence(setup(h, tmp_path, registered, obs, managed), tmp_path)
    output = tmp_path / "disposition"

    def create(_):
        try:
            return restore_disposition_bundle(*arguments(source), output=output)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(create, range(8)))
    assert len([result for result in results if result is not None]) == 1


def test_cli_redacts_private_paths_and_gate_stays_closed(h, tmp_path, registered, obs, managed):
    source = evidence(setup(h, tmp_path, registered, obs, managed), tmp_path)
    output = tmp_path / "disposition"

    def command(name, *extra):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform.entrypoints.deployment",
                name,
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
                *extra,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )

    created = command("restore-disposition-bundle", "--output", str(output))
    assert created.returncode == 0, created.stderr
    result = json.loads(created.stdout)
    gate = command(
        "restore-disposition-process-gate",
        "--directory",
        str(output),
        "--bundle-sha256",
        result["bundle_sha256"],
        "--process",
        "worker",
    )
    assert gate.returncode == 2 and "deployment planning failed" in gate.stderr
    combined = created.stdout + created.stderr + gate.stdout + gate.stderr
    for secret in (
        h.dsn,
        *(str(source[name]) for name in ("credential", "binding", "disposition")),
    ):
        assert secret not in combined


def test_signed_claim_cannot_override_current_database_outcomes(
    h, tmp_path, registered, obs, managed
):
    source = setup(h, tmp_path, registered, obs, managed)
    inventory = json.loads(source["inventory"].read_text())
    false_claim = {
        name: [HANDLED[name] if name in HANDLED else "RetainedUnknown"]
        * len(inventory["items"][name])
        for name in RISK_NAMES
    }
    source = evidence(source, tmp_path, outcomes=false_claim)
    with pytest.raises(ValueError, match="disposition source mismatch"):
        restore_disposition_bundle(*arguments(source), output=tmp_path / "false-claim")
