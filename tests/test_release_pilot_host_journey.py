"""Installed isolated-host journey validation and integration."""

import platform
import sys

import pytest

from scripts.release_pilot_database_journey import verify_release_pilot_database_journey
from scripts.release_pilot_host_journey import CONTRACT, _validate_host


def result_fixture():
    return {
        "contract": CONTRACT,
        "host_plan_accounts": 4,
        "host_plan_ready": True,
        "host_root_initialized": True,
        "accounts_resolved": True,
        "units_materialized": True,
        "credentials_materialized": True,
        "host_apply_replay": True,
        "service_plan_read_only": True,
        "service_manager_adapter_contacted": True,
        "service_reconcile_replay": True,
        "service_replay_no_manager_contact": True,
        "stale_service_cas_rejected": True,
        "successful_service_cycles": 3,
        "actual_process_starts": 14,
        "actual_process_preflights": 14,
        "health_plan_read_only": True,
        "health_acceptances": 3,
        "health_replay": True,
        "initial_api_readiness": True,
        "restart_api_readiness": True,
        "restart_service_process_health": True,
        "candidate_bundle_distinct": True,
        "partial_upgrade_failure_recorded": True,
        "reviewed_bundle_rollback_applied": True,
        "rollback_apply_replay": True,
        "rollback_service_process_health": True,
        "rollback_api_readiness": True,
        "final_host_bundle_current": True,
        "final_service_bundle_current": True,
        "final_health_current": True,
        "actual_tls_health_probes": 6,
        "systemd_contacted": False,
        "host_accounts_created": False,
        "process_user_identity_enforced": False,
        "managed_database_contacted": False,
        "cluster_contacted": False,
        "gpu_execution_attempted": False,
        "pilot_host_accepted": False,
    }


def test_host_result_binds_materialization_process_health_failure_and_rollback():
    _validate_host(result_fixture(), 0)


@pytest.mark.parametrize(
    "fault",
    [
        "account",
        "materialization",
        "replay",
        "cas",
        "restart",
        "partial-failure",
        "rollback",
        "health",
        "systemd",
        "identity",
        "contact",
    ],
)
def test_host_result_fails_closed(fault):
    result = result_fixture()
    contacts = 0
    if fault == "account":
        result["host_plan_accounts"] = 3
    elif fault == "materialization":
        result["credentials_materialized"] = False
    elif fault == "replay":
        result["service_replay_no_manager_contact"] = False
    elif fault == "cas":
        result["stale_service_cas_rejected"] = False
    elif fault == "restart":
        result["successful_service_cycles"] = 2
    elif fault == "partial-failure":
        result["partial_upgrade_failure_recorded"] = False
    elif fault == "rollback":
        result["rollback_apply_replay"] = False
    elif fault == "health":
        result["final_health_current"] = False
    elif fault == "systemd":
        result["systemd_contacted"] = True
    elif fault == "identity":
        result["process_user_identity_enforced"] = True
    else:
        contacts = 1
    with pytest.raises(ValueError, match="pilot host journey contract changed"):
        _validate_host(result, contacts)


def _environment(tmp_path):
    environment = tmp_path / "environment"
    bin_directory = environment / "bin"
    bin_directory.mkdir(parents=True)
    python = bin_directory / "python"
    python.write_text(f'#!/bin/sh\nexec {sys.executable} "$@"\n', encoding="utf-8")
    python.chmod(0o755)
    modules = {
        "gpu-platform-server": "gpu_platform.entrypoints.main",
        "gpu-platform-bootstrap": "gpu_platform.entrypoints.operating_bootstrap",
        "gpu-platform-deploy": "gpu_platform.entrypoints.deployment",
    }
    for command, module in modules.items():
        executable = bin_directory / command
        executable.write_text(
            f"#!{sys.executable}\nfrom {module} import main\nmain()\n",
            encoding="utf-8",
        )
        executable.chmod(0o755)
    return environment


def test_current_environment_runs_installed_pilot_host_journey(tmp_path):
    manifest = {
        "contract": "gpu-platform-wheel-set/v1",
        "python_version": platform.python_version(),
        "architecture": platform.machine(),
        "packages": {
            name: "a" * 64
            for name in (
                "gpu-platform-agent",
                "gpu-platform-cli",
                "gpu-platform-client",
                "gpu-platform-contracts",
                "gpu-platform-evidence",
                "gpu-platform-server",
                "gpu-platform-training-sdk",
            )
        },
    }
    result = verify_release_pilot_database_journey(
        _environment(tmp_path),
        tmp_path / "pilot-host-journey",
        manifest,
        include_host=True,
    )
    host = result["process_journey"]["host_journey"]
    assert result["contract"] == "gpu-platform-release-pilot-host-journey/v1"
    assert result["process_journey"]["host_materialized"] is True
    assert result["process_journey"]["service_manager_contacted"] is True
    assert result["process_journey"]["systemd_reconciled"] is False
    assert host["successful_service_cycles"] == 3
    assert host["partial_upgrade_failure_recorded"] is True
    assert host["reviewed_bundle_rollback_applied"] is True
    assert host["rollback_api_readiness"] is True
    assert host["external_adapter_contacts"] == 0
    assert host["systemd_contacted"] is False
    assert host["pilot_host_accepted"] is False
