"""Restore and reconcile the installed user/accounting journey database.

The source is the same disposable PostgreSQL fixture populated through the
installed API, CLI, worker and central settlement path.  This harness does not
manufacture pending/Unknown rows and never opens the restored deployment for
normal processes.
"""

import argparse
import json
from pathlib import Path
from uuid import uuid4

from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION

if __package__:
    from scripts.release_pilot_database_journey import _json_command
    from scripts.release_pilot_recovery_journey import _backup, _restore_chain
else:
    from release_pilot_database_journey import _json_command
    from release_pilot_recovery_journey import _backup, _restore_chain


CONTRACT = "gpu-platform-release-populated-recovery-journey/v1"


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


def _journey(root, source_credential, postgres_bin, source_socket, deployment_id):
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
    chain = _restore_chain(
        root,
        *backup,
        Path(postgres_bin),
        expect_reconciliation=True,
    )
    result = {
        "contract": CONTRACT,
        "source_installed_user_accounting_journey": True,
        "source_fixture_accounting_mutated": True,
        "source_database_snapshot_sha256": backup[2]["snapshot_sha256"],
        "populated_operational_graph_verified": True,
        "manufactured_restore_risks": False,
        **chain,
    }
    _validate(result)
    return result


def verify_release_populated_recovery_journey(
    *, environment, root, env, source_credential, postgres_bin, source_socket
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
    result = _json_command(
        [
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
        ],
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
