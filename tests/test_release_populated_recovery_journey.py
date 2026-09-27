"""Populated installed recovery uses real local accounting without activation."""

import sys
from pathlib import Path

import pytest

from scripts.release_populated_recovery_journey import CONTRACT, _validate
from scripts.release_user_journey import verify_release_user_journey


def result_fixture():
    result = {
        "contract": CONTRACT,
        "database_dump_transport": "local-fixture-unix-socket",
        "source_database_snapshot_sha256": "a" * 64,
        "backup_custody_bundle_sha256": "b" * 64,
        "restore_quarantine_bundle_sha256": "c" * 64,
        "restore_handoff_bundle_sha256": "d" * 64,
        "reconciliation_bundle_sha256": "e" * 64,
        "reconciliation_pending_risk_count": 2,
        "accounting_mutations": 0,
    }
    for name in (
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
    ):
        result[name] = True
    for name in (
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
    ):
        result[name] = False
    return result


def test_populated_recovery_result_binds_accounting_restore_and_closed_gate():
    _validate(result_fixture())


@pytest.mark.parametrize(
    "fault",
    [
        "source",
        "graph",
        "manufactured-risk",
        "dump",
        "restore",
        "restart",
        "reconciliation",
        "gate",
        "activation",
        "unknown-release",
        "accounting",
        "risk-count",
        "digest",
    ],
)
def test_populated_recovery_result_faults_fail_closed(fault):
    result = result_fixture()
    if fault == "source":
        result["source_installed_user_accounting_journey"] = False
    elif fault == "graph":
        result["populated_operational_graph_verified"] = False
    elif fault == "manufactured-risk":
        result["manufactured_restore_risks"] = True
    elif fault == "dump":
        result["actual_custom_pg_dump_created"] = False
    elif fault == "restore":
        result["candidate_database_equals_snapshot"] = False
    elif fault == "restart":
        result["candidate_restart_handoff_reverified"] = False
    elif fault == "reconciliation":
        result["reconciliation_bundle_created"] = False
    elif fault == "gate":
        result["reconciliation_process_gate_closed"] = False
    elif fault == "activation":
        result["normal_process_start_allowed"] = True
    elif fault == "unknown-release":
        result["unknown_state_release_authorized"] = True
    elif fault == "accounting":
        result["accounting_mutations"] = 1
    elif fault == "risk-count":
        result["reconciliation_pending_risk_count"] = -1
    else:
        result["reconciliation_bundle_sha256"] = "short"
    with pytest.raises(ValueError, match="populated recovery journey contract changed"):
        _validate(result)


def test_populated_recovery_requires_execution_source(tmp_path):
    with pytest.raises(ValueError, match="requires execution journey"):
        verify_release_user_journey(
            Path(sys.executable).parent.parent,
            tmp_path / "journey",
            include_recovery=True,
        )


def test_current_environment_restores_and_reconciles_installed_accounting(tmp_path):
    result = verify_release_user_journey(
        Path(sys.executable).parent.parent,
        tmp_path / "journey",
        include_execution=True,
        include_recovery=True,
    )
    recovery = result["populated_recovery_journey"]
    assert result["contract"] == CONTRACT
    assert recovery["populated_operational_graph_verified"] is True
    assert recovery["actual_local_pg_restore_executed"] is True
    assert recovery["candidate_restart_handoff_reverified"] is True
    assert recovery["reconciliation_bundle_created"] is True
    assert recovery["reconciliation_restart_reverified"] is True
    assert recovery["reconciliation_process_gate_closed"] is True
    assert recovery["normal_process_start_allowed"] is False
    assert recovery["current_authority_validated"] is False
    assert recovery["cluster_contacted"] is False
