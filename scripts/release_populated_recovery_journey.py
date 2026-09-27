"""Restore and reconcile the installed user/accounting journey database.

The source is the same disposable PostgreSQL fixture populated through the
installed API, CLI, worker and central settlement path.  This harness does not
manufacture pending/Unknown rows and never opens the restored deployment for
normal processes.
"""

import argparse
import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION
from gpu_platform.entrypoints.restore_disposition import (
    AUTHORITY_CONTRACT,
    BINDING_CONTRACT,
    BINDING_DOMAIN,
    DISPOSITION_CONTRACT,
    DISPOSITION_DOMAIN,
    RETAINED,
    RISK_NAMES,
    restore_disposition_bundle,
    restore_disposition_inventory,
    restore_disposition_process_gate,
    verify_restore_disposition_bundle,
)
from gpu_platform.entrypoints.restore_quarantine import _canonical, _sha

if __package__:
    from scripts.release_pilot_database_journey import _json_command
    from scripts.release_pilot_recovery_journey import _backup, _private, _restore_chain
else:
    from release_pilot_database_journey import _json_command
    from release_pilot_recovery_journey import _backup, _private, _restore_chain


CONTRACT = "gpu-platform-release-populated-recovery-journey/v1"
DISPOSITION_JOURNEY_CONTRACT = "gpu-platform-release-disposition-recovery-journey/v1"


def _validate(result):
    true_fields = {
        "source_installed_user_accounting_journey",
        "source_fixture_accounting_mutated",
        "populated_operational_graph_verified",
        "database_snapshot_read_only",
        "actual_custom_pg_dump_created",
        "synthetic_external_artifacts_and_anchors",
        "actual_local_pg_restore_executed",
        "candidate_database_equals_snapshot",
        "candidate_restart_handoff_reverified",
        "interrupted_bundle_rejected_and_preserved",
        "reconciliation_bundle_created",
        "reconciliation_restart_reverified",
        "reconciliation_process_gate_closed",
        "restore_quarantined",
    }
    false_fields = {
        "manufactured_restore_risks",
        "reconciliation_precondition_rejected",
        "reconciliation_bundle_rejected",
        "off_host_custody_validated",
        "actual_rpo_validated",
        "actual_rto_validated",
        "external_artifact_semantics_validated",
        "current_authority_validated",
        "normal_process_start_allowed",
        "credential_issuance_allowed",
        "execution_dispatch_allowed",
        "unknown_state_release_authorized",
        "gpu_physical_return_validated",
        "support_accepted",
        "cluster_contacted",
        "managed_database_contacted",
        "preserved_database_contacted",
    }
    digests = (
        "source_database_snapshot_sha256",
        "backup_custody_bundle_sha256",
        "restore_quarantine_bundle_sha256",
        "restore_handoff_bundle_sha256",
        "reconciliation_bundle_sha256",
    )
    risk_count = result.get("reconciliation_pending_risk_count")
    if (
        result.get("contract") != CONTRACT
        or result.get("database_dump_transport") != "local-fixture-unix-socket"
        or any(result.get(name) is not True for name in true_fields)
        or any(result.get(name) is not False for name in false_fields)
        or isinstance(risk_count, bool)
        or not isinstance(risk_count, int)
        or risk_count < 0
        or result.get("accounting_mutations") != 0
        or any(not isinstance(result.get(name), str) or len(result[name]) != 64 for name in digests)
    ):
        raise ValueError("installed populated recovery journey contract changed")


def _validate_disposition(result):
    _validate({**result, "contract": CONTRACT})
    true_fields = {
        "synthetic_restore_authorities_validated",
        "disposition_inventory_read_only",
        "invalid_binding_signature_rejected",
        "disposition_bundle_created",
        "disposition_bundle_verified",
        "disposition_restart_reverified",
        "disposition_process_gate_closed",
        "disposition_restart_process_gate_closed",
        "disposition_credential_and_command_handling_validated",
        "disposition_unknown_retention_validated",
    }
    false_fields = {
        "actual_current_authority_validated",
        "database_restore_execution_independently_observed",
        "disposition_database_changed_by_verifier",
    }
    if (
        result.get("contract") != DISPOSITION_JOURNEY_CONTRACT
        or any(result.get(name) is not True for name in true_fields)
        or any(result.get(name) is not False for name in false_fields)
        or result.get("disposition_risk_item_count") != 0
        or result.get("disposition_unresolved_blocker_count") != 0
        or any(
            not isinstance(result.get(name), str) or len(result[name]) != 64
            for name in ("disposition_inventory_sha256", "disposition_bundle_sha256")
        )
    ):
        raise ValueError("installed disposition recovery journey contract changed")


def _synthetic_authorities(root, current, deployment_id):
    current_value = json.loads(Path(current).read_text())
    keys = {}
    for purpose, anchor_name in (
        ("database-restore-binding", "cluster_credential_epoch"),
        ("risk-disposition", "access_credential_epoch"),
    ):
        key = Ed25519PrivateKey.generate()
        anchor = current_value["anchors"][anchor_name]
        authority = {
            "contract": AUTHORITY_CONTRACT,
            "deployment_id": deployment_id,
            "purpose": purpose,
            "generation": anchor["generation"],
            "state_digest": anchor["digest"],
            "authority_id": str(uuid4()),
            "epoch": str(uuid4()),
            "public_key": key.public_key().public_bytes_raw().hex(),
            "valid_from": (datetime.now(UTC) - timedelta(minutes=5)).isoformat(),
            "valid_until": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        }
        evidence = _private(
            Path(root) / "synthetic-restore-authorities" / f"{purpose}.json",
            json.dumps(authority, sort_keys=True),
        )
        anchor["evidence_file"] = str(evidence)
        anchor["evidence_sha256"] = hashlib.sha256(evidence.read_bytes()).hexdigest()
        keys[purpose] = key
    authority_current = _private(
        Path(root) / "restore-current-synthetic-authority.json",
        json.dumps(current_value, sort_keys=True),
    )
    return authority_current, keys


def _sign(key, domain, body):
    return key.sign(domain + _canonical(body).rstrip(b"\n")).hex()


class _DispositionLifecycle:
    def __init__(self, root, binding_key, disposition_key):
        self.root = Path(root)
        self.binding_key = binding_key
        self.disposition_key = disposition_key
        self.arguments = None
        self.directory = None
        self.bundle_sha256 = None
        self.values = None

    def before_restart(
        self,
        *,
        quarantine_directory,
        quarantine_sha256,
        database_credential,
        reconciliation_directory,
        reconciliation_sha256,
    ):
        inventory = self.root / "disposition-inventory.json"
        inventory_result = restore_disposition_inventory(
            reconciliation_directory,
            reconciliation_sha256,
            database_credential,
            inventory,
        )
        inventory_value = json.loads(inventory.read_text())
        backup = json.loads((Path(quarantine_directory) / "backup-manifest.json").read_text())
        command = _private(
            self.root / "restore-command.txt",
            "local fixture pg_restore invoked by installed recovery harness",
        )
        log = _private(
            self.root / "restore-log.txt",
            "local fixture pg_restore exit=0; independently_observed=false",
        )
        completed = datetime.now(UTC)
        binding_body = {
            "contract": BINDING_CONTRACT,
            "authority_id": self._authority("database-restore-binding", quarantine_directory)[
                "authority_id"
            ],
            "epoch": self._authority("database-restore-binding", quarantine_directory)["epoch"],
            "operation_id": str(uuid4()),
            "deployment_id": inventory_value["deployment_id"],
            "backup_id": inventory_value["backup_id"],
            "reconciliation_bundle_sha256": reconciliation_sha256,
            "inventory_sha256": inventory_result["inventory_sha256"],
            "database_dump_sha256": backup["database"]["dump_sha256"],
            "database_snapshot_sha256": inventory_value["database_snapshot_sha256"],
            "database_state_sha256": inventory_value["database_state_sha256"],
            "target": inventory_value["target"],
            "started_at": (completed - timedelta(seconds=1)).isoformat(),
            "completed_at": completed.isoformat(),
            "command_sha256": hashlib.sha256(command.read_bytes()).hexdigest(),
            "log_sha256": hashlib.sha256(log.read_bytes()).hexdigest(),
        }
        binding_signature = _sign(self.binding_key, BINDING_DOMAIN, binding_body)
        binding = _private(
            self.root / "restore-binding.json",
            json.dumps(
                {
                    "body": binding_body,
                    "signature": binding_signature,
                    "command_file": str(command),
                    "log_file": str(log),
                },
                sort_keys=True,
            ),
        )
        binding_sha256 = _sha(_canonical({"body": binding_body, "signature": binding_signature}))
        disposition_authority = self._authority("risk-disposition", quarantine_directory)
        disposition_body = {
            "contract": DISPOSITION_CONTRACT,
            "authority_id": disposition_authority["authority_id"],
            "epoch": disposition_authority["epoch"],
            "disposition_id": str(uuid4()),
            "deployment_id": inventory_value["deployment_id"],
            "backup_id": inventory_value["backup_id"],
            "reconciliation_bundle_sha256": reconciliation_sha256,
            "inventory_sha256": inventory_result["inventory_sha256"],
            "restore_binding_sha256": binding_sha256,
            "items": {
                name: [
                    {
                        "ordinal": ordinal,
                        "outcome": "RetainedUnknown" if name in RETAINED else "Pending",
                    }
                    for ordinal, _ in enumerate(inventory_value["items"][name])
                ]
                for name in RISK_NAMES
            },
            "completed_at": datetime.now(UTC).isoformat(),
        }
        disposition = _private(
            self.root / "risk-disposition.json",
            json.dumps(
                {
                    "body": disposition_body,
                    "signature": _sign(self.disposition_key, DISPOSITION_DOMAIN, disposition_body),
                },
                sort_keys=True,
            ),
        )
        invalid_binding = _private(
            self.root / "invalid-restore-binding.json",
            json.dumps(
                {
                    "body": binding_body,
                    "signature": "0" * 128,
                    "command_file": str(command),
                    "log_file": str(log),
                },
                sort_keys=True,
            ),
        )
        common = (
            quarantine_directory,
            quarantine_sha256,
            reconciliation_directory,
            reconciliation_sha256,
            database_credential,
            inventory,
            inventory_result["inventory_sha256"],
        )
        invalid_signature_rejected = False
        invalid_output = self.root / "invalid-disposition"
        try:
            restore_disposition_bundle(
                *common,
                invalid_binding,
                disposition,
                output=invalid_output,
            )
        except ValueError as error:
            invalid_signature_rejected = (
                str(error) == "invalid current restore authority signature"
                and not invalid_output.exists()
            )
        if not invalid_signature_rejected:
            raise ValueError("invalid restore binding signature was accepted")
        self.arguments = (*common, binding, disposition)
        self.directory = self.root / "restore-disposition"
        created = restore_disposition_bundle(*self.arguments, output=self.directory)
        verified = verify_restore_disposition_bundle(
            *self.arguments,
            directory=self.directory,
            expected_sha256=created["bundle_sha256"],
        )
        self.bundle_sha256 = created["bundle_sha256"]
        gate_closed = self._gate_closed()
        if not gate_closed:
            raise ValueError("restore disposition process gate unexpectedly opened")
        self.values = {
            "synthetic_restore_authorities_validated": True,
            "actual_current_authority_validated": False,
            "disposition_inventory_read_only": inventory_result["database_read_only"],
            "disposition_inventory_sha256": inventory_result["inventory_sha256"],
            "disposition_risk_item_count": inventory_result["risk_item_count"],
            "invalid_binding_signature_rejected": invalid_signature_rejected,
            "disposition_bundle_created": True,
            "disposition_bundle_verified": verified["files_verified"] == 5,
            "disposition_bundle_sha256": created["bundle_sha256"],
            "database_restore_execution_independently_observed": created[
                "database_restore_execution_independently_observed"
            ],
            "disposition_credential_and_command_handling_validated": created[
                "credential_and_command_handling_validated"
            ],
            "disposition_unknown_retention_validated": created["unknown_retention_validated"],
            "disposition_unresolved_blocker_count": created["unresolved_blocker_count"],
            "disposition_process_gate_closed": gate_closed,
            "disposition_restart_reverified": False,
            "disposition_restart_process_gate_closed": False,
            "disposition_database_changed_by_verifier": created["database_changed_by_verifier"],
        }

    @staticmethod
    def _authority(purpose, quarantine_directory):
        current = json.loads((Path(quarantine_directory) / "current-state.json").read_text())
        anchor_name = (
            "cluster_credential_epoch"
            if purpose == "database-restore-binding"
            else "access_credential_epoch"
        )
        return json.loads(Path(current["anchors"][anchor_name]["evidence_file"]).read_text())

    def _gate_closed(self):
        if self.arguments is None or self.directory is None or self.bundle_sha256 is None:
            raise ValueError("restore disposition lifecycle is incomplete")
        try:
            restore_disposition_process_gate(
                *self.arguments,
                process="api",
                directory=self.directory,
                expected_sha256=self.bundle_sha256,
            )
        except ValueError as error:
            return str(error) == "restore disposition remains quarantined"
        return False

    def after_restart(self):
        if self.arguments is None or self.directory is None or self.bundle_sha256 is None:
            raise ValueError("restore disposition lifecycle is incomplete")
        verify_restore_disposition_bundle(
            *self.arguments,
            directory=self.directory,
            expected_sha256=self.bundle_sha256,
        )
        if self.values is None:
            raise ValueError("restore disposition lifecycle is incomplete")
        self.values["disposition_restart_reverified"] = True
        self.values["disposition_restart_process_gate_closed"] = self._gate_closed()
        if not self.values["disposition_restart_process_gate_closed"]:
            raise ValueError("restore disposition restart process gate unexpectedly opened")

    def result(self):
        if self.values is None:
            raise ValueError("restore disposition lifecycle is incomplete")
        return dict(self.values)


def _journey(
    root,
    source_credential,
    postgres_bin,
    source_socket,
    deployment_id,
    *,
    include_disposition=False,
):
    root = Path(root)
    source_credential = Path(source_credential)
    backup = _backup(
        root,
        source_credential,
        deployment_id,
        SCHEMA_VERSION,
        Path(postgres_bin),
        Path(source_socket),
        require_populated_graph=True,
    )
    lifecycle = None
    if include_disposition:
        authority_current, keys = _synthetic_authorities(root, backup[-1], deployment_id)
        backup = (*backup[:-1], authority_current)
        lifecycle = _DispositionLifecycle(
            root,
            keys["database-restore-binding"],
            keys["risk-disposition"],
        )
    chain = _restore_chain(
        root,
        *backup,
        Path(postgres_bin),
        expect_reconciliation=True,
        reconciliation_lifecycle=lifecycle,
    )
    extension = chain.pop("reconciliation_extension", None)
    result = {
        "contract": DISPOSITION_JOURNEY_CONTRACT if include_disposition else CONTRACT,
        "source_installed_user_accounting_journey": True,
        "source_fixture_accounting_mutated": True,
        "source_database_snapshot_sha256": backup[2]["snapshot_sha256"],
        "populated_operational_graph_verified": True,
        "manufactured_restore_risks": False,
        **chain,
    }
    if include_disposition:
        if not isinstance(extension, dict):
            raise ValueError("restore disposition lifecycle result required")
        result.update(extension)
        _validate_disposition(result)
    else:
        if extension is not None:
            raise ValueError("unexpected restore disposition lifecycle result")
        _validate(result)
    return result


def verify_release_populated_recovery_journey(
    *,
    environment,
    root,
    env,
    source_credential,
    postgres_bin,
    source_socket,
    include_disposition=False,
):
    root = Path(root).resolve()
    source_credential = Path(source_credential).resolve()
    if not root.is_relative_to(Path("/tmp")):
        raise ValueError("populated recovery journey root must be under /tmp")
    root.mkdir(mode=0o700)
    root.chmod(0o700)
    try:
        private = source_credential.read_text().strip()
    except (OSError, UnicodeDecodeError):
        raise ValueError("populated recovery source credential is unavailable") from None
    if not private or source_credential.stat().st_mode & 0o077:
        raise ValueError("populated recovery source credential is not private")
    command = [
        Path(environment) / "bin/python",
        Path(__file__).resolve(),
        "--installed-helper",
        "--root",
        root,
        "--source-credential",
        source_credential,
        "--postgres-bin",
        postgres_bin,
        "--source-socket",
        source_socket,
        "--deployment-id",
        str(uuid4()),
    ]
    if include_disposition:
        command.append("--include-disposition")
    result = _json_command(
        command,
        env=env,
        private=(private,),
    )
    if "helper_error_type" in result:
        raise ValueError(
            "installed populated recovery helper failed: "
            + result["helper_error_type"]
            + ":"
            + result.get("helper_error_detail", "unclassified")
        )
    if include_disposition:
        _validate_disposition(result)
    else:
        _validate(result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--installed-helper", action="store_true")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--source-credential", type=Path)
    parser.add_argument("--postgres-bin", type=Path)
    parser.add_argument("--source-socket", type=Path)
    parser.add_argument("--deployment-id")
    parser.add_argument("--include-disposition", action="store_true")
    args = parser.parse_args()
    if not args.installed_helper:
        parser.error("installed helper invocation required")
    try:
        result = _journey(
            args.root,
            args.source_credential,
            args.postgres_bin,
            args.source_socket,
            args.deployment_id,
            include_disposition=args.include_disposition,
        )
    except Exception as error:
        result = {
            "helper_error_type": type(error).__name__,
            "helper_error_detail": "permission-denied"
            if isinstance(error, PermissionError)
            else "journey-failed",
        }
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
