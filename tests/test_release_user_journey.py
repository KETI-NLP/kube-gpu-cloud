"""Installed-artifact local journey remains distinct from live pilot acceptance."""

import sys
from pathlib import Path

import pytest

from scripts.release_user_journey import _validate, verify_release_user_journey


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


def test_current_environment_completes_fresh_postgres_api_cli_worker_journey(tmp_path):
    result = verify_release_user_journey(Path(sys.executable).parent.parent, tmp_path / "journey")
    assert result["contract"] == "gpu-platform-release-user-journey/v1"
    assert result["installed_worker_restart_cycles"] == 2
    assert result["api_restart_state_verified"] is True
    assert result["accounting_or_credit_mutated"] is False
    assert result["live_cluster_contacted"] is False
