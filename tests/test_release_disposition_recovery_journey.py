"""Installed populated recovery reaches disposition but never activation."""

import sys
from pathlib import Path

import pytest
from test_release_populated_recovery_journey import result_fixture as populated_result_fixture

from scripts.release_populated_recovery_journey import (
    DISPOSITION_JOURNEY_CONTRACT,
    _validate_disposition,
)
from scripts.release_user_journey import verify_release_user_journey


def result_fixture():
    return {
        **populated_result_fixture(),
        "contract": DISPOSITION_JOURNEY_CONTRACT,
        "synthetic_restore_authorities_validated": True,
        "actual_current_authority_validated": False,
        "disposition_inventory_read_only": True,
        "disposition_inventory_sha256": "f" * 64,
        "disposition_risk_item_count": 0,
        "invalid_binding_signature_rejected": True,
        "disposition_bundle_created": True,
        "disposition_bundle_verified": True,
        "disposition_bundle_sha256": "1" * 64,
        "database_restore_execution_independently_observed": False,
        "disposition_credential_and_command_handling_validated": True,
        "disposition_unknown_retention_validated": True,
        "disposition_unresolved_blocker_count": 0,
        "disposition_process_gate_closed": True,
        "disposition_restart_reverified": True,
        "disposition_restart_process_gate_closed": True,
        "disposition_database_changed_by_verifier": False,
    }


def test_disposition_result_binds_synthetic_authority_and_closed_restart_gate():
    _validate_disposition(result_fixture())


@pytest.mark.parametrize(
    "fault",
    [
        "authority",
        "actual-authority",
        "inventory",
        "signature",
        "bundle",
        "restart",
        "gate",
        "restart-gate",
        "independent-observation",
        "risk-count",
        "blocker-count",
        "database-change",
        "digest",
    ],
)
def test_disposition_result_faults_fail_closed(fault):
    result = result_fixture()
    if fault == "authority":
        result["synthetic_restore_authorities_validated"] = False
    elif fault == "actual-authority":
        result["actual_current_authority_validated"] = True
    elif fault == "inventory":
        result["disposition_inventory_read_only"] = False
    elif fault == "signature":
        result["invalid_binding_signature_rejected"] = False
    elif fault == "bundle":
        result["disposition_bundle_verified"] = False
    elif fault == "restart":
        result["disposition_restart_reverified"] = False
    elif fault == "gate":
        result["disposition_process_gate_closed"] = False
    elif fault == "restart-gate":
        result["disposition_restart_process_gate_closed"] = False
    elif fault == "independent-observation":
        result["database_restore_execution_independently_observed"] = True
    elif fault == "risk-count":
        result["disposition_risk_item_count"] = 1
    elif fault == "blocker-count":
        result["disposition_unresolved_blocker_count"] = 1
    elif fault == "database-change":
        result["disposition_database_changed_by_verifier"] = True
    else:
        result["disposition_bundle_sha256"] = "short"
    with pytest.raises(ValueError, match="disposition recovery journey contract changed"):
        _validate_disposition(result)


def test_disposition_requires_populated_recovery_source(tmp_path):
    with pytest.raises(ValueError, match="requires populated recovery journey"):
        verify_release_user_journey(
            Path(sys.executable).parent.parent,
            tmp_path / "journey",
            include_execution=True,
            include_disposition=True,
        )


def test_current_environment_restarts_disposition_with_gate_closed(tmp_path):
    result = verify_release_user_journey(
        Path(sys.executable).parent.parent,
        tmp_path / "journey",
        include_execution=True,
        include_recovery=True,
        include_disposition=True,
    )
    recovery = result["populated_recovery_journey"]
    assert result["contract"] == DISPOSITION_JOURNEY_CONTRACT
    assert recovery["synthetic_restore_authorities_validated"] is True
    assert recovery["actual_current_authority_validated"] is False
    assert recovery["disposition_risk_item_count"] == 0
    assert recovery["invalid_binding_signature_rejected"] is True
    assert recovery["disposition_bundle_verified"] is True
    assert recovery["disposition_restart_reverified"] is True
    assert recovery["disposition_process_gate_closed"] is True
    assert recovery["disposition_restart_process_gate_closed"] is True
    assert recovery["normal_process_start_allowed"] is False
    assert recovery["unknown_state_release_authorized"] is False
    assert recovery["cluster_contacted"] is False
