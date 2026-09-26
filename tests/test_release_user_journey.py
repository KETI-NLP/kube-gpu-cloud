"""Installed-artifact local journey remains distinct from live pilot acceptance."""

import sys
from pathlib import Path

import pytest

from scripts.release_user_journey import (
    _validate,
    _validate_execution,
    verify_release_user_journey,
)


def result_fixture():
    identity = "11111111-2222-4333-8444-555555555555"
    return [
        {"revision": 1},
        {"id": identity, "state": "AwaitingAdmission"},
        {"id": identity, "state": "AwaitingAdmission"},
        {"spec": {"argv": ["python", "journey-private-argument"]}},
        {
            "admission_ready": False,
            "execution_enabled": False,
            "credit": {"reason": "Unpriced"},
        },
        {"id": identity, "state": "Cancelled"},
        {"id": identity, "state": "Cancelled"},
        {"id": identity, "state": "AwaitingAdmission"},
        True,
    ]


def test_journey_result_binds_redaction_permission_cas_restart_and_replay():
    values = result_fixture()
    assert _validate(*values) == values[1]["id"]


@pytest.mark.parametrize(
    "fault",
    ["redaction", "permission", "preflight", "cancel", "restart", "replay"],
)
def test_journey_result_fails_closed(fault):
    values = result_fixture()
    if fault == "redaction":
        values[1]["detail"] = "journey-private-argument"
    elif fault == "permission":
        values[-1] = False
    elif fault == "preflight":
        values[4]["execution_enabled"] = True
    elif fault == "cancel":
        values[5]["state"] = "Running"
    elif fault == "restart":
        values[6]["state"] = "Missing"
    else:
        values[7]["id"] = "other"
    with pytest.raises(ValueError, match="contract changed"):
        _validate(*values)


def execution_result_fixture():
    workload = "11111111-2222-4333-8444-555555555555"
    usage = {"execution_mode": "fake", "settled_gpu_ms": "20", "reserved_gpu_units": 0}
    entries = {"items": [{"kind": "Charge"}]}
    settlement = {
        "holds": 1,
        "released_holds": 1,
        "finalized_microcredits": 20,
        "ledger_rows": 1,
        "charge_rows": 1,
        "charged_microcredits": 20,
        "active_reservations": 0,
    }
    cancelled = {"operation_id": "cancel"}
    return [
        {"state": "Published"},
        {"revision": 1},
        {"revision": 1},
        [{"revision": 1} for _ in range(4)],
        {"enabled": True},
        {"enforced": True, "estimated_hold_microcredits": "90000"},
        {"workload_id": workload},
        {"id": workload, "phase": "Running", "credit_enforced": True},
        {
            "eta": {"reason": "missing-report"},
            "affects_accounting": False,
            "affects_deadline": False,
        },
        {"reservation": {"state": "Bound"}, "credit_hold": {"state": "Consuming"}},
        {"phase": "Running"},
        cancelled,
        cancelled.copy(),
        {"phase": "Finished", "outcome": "Cancelled", "release_state": "ReleaseVerified"},
        usage,
        entries,
        {"held_microcredits": "0"},
        settlement,
        {
            "usage": usage.copy(),
            "entries": {"items": [{"kind": "Charge"}]},
            "settlement": settlement.copy(),
        },
    ]


def test_execution_result_binds_credit_progress_restart_settlement_and_replay():
    values = execution_result_fixture()
    assert _validate_execution(*values) == values[6]["workload_id"]


@pytest.mark.parametrize(
    "fault",
    ["rate", "budget", "enable", "runtime", "progress", "restart", "settlement", "replay"],
)
def test_execution_result_fails_closed(fault):
    values = execution_result_fixture()
    if fault == "rate":
        values[0]["state"] = "Draft"
    elif fault == "budget":
        values[3].pop()
    elif fault == "enable":
        values[4]["enabled"] = False
    elif fault == "runtime":
        values[14]["execution_mode"] = "kubernetes-cpu-experimental"
    elif fault == "progress":
        values[8]["affects_accounting"] = True
    elif fault == "restart":
        values[10]["phase"] = "Missing"
    elif fault == "settlement":
        values[17]["active_reservations"] = 1
    else:
        values[18]["settlement"]["ledger_rows"] = 2
    with pytest.raises(ValueError, match="accounting journey contract changed"):
        _validate_execution(*values)


def test_current_environment_completes_fresh_postgres_api_cli_worker_journey(tmp_path):
    result = verify_release_user_journey(
        Path(sys.executable).parent.parent, tmp_path / "journey", include_execution=True
    )
    assert result["contract"] == "gpu-platform-release-accounting-journey/v1"
    assert result["installed_worker_restart_cycles"] >= 5
    assert result["api_restart_state_verified"] is True
    assert result["accounting_journey"]["central_ledger_settled"] is True
    assert result["accounting_journey"]["live_user_program_executed"] is False
    assert result["fixture_accounting_mutated"] is True
    assert result["production_accounting_mutated"] is False
    assert result["live_cluster_contacted"] is False
