import platform
import sys

import pytest

from scripts.release_pilot_database_journey import verify_release_pilot_database_journey
from scripts.release_pilot_process_journey import RUNTIME_PROCESSES, _validate_process


def result_fixture():
    digest = "a" * 64
    account_plan = {
        "units": 4,
        "accounts_resolved": False,
        "service_manager_contacted": False,
    }
    bundle = {
        "contract": "gpu-platform-systemd-bundle/v2",
        "units": 4,
        "bundle_sha256": digest,
        "accounts": {process: "account-" + process for process in RUNTIME_PROCESSES},
    }
    verified = {"bundle_sha256": digest, "units_verified": 4}
    initialized = {"event_count": 1}
    installed = {"installed_bundle_sha256": [digest]}
    install_replay = {"replay": True}
    activated = {"active_bundle_sha256": digest}
    activation_replay = {"replay": True}
    stable = {
        "active_bundle_sha256": digest,
        "installed_bundle_sha256": [digest],
        "pending_install_bundle_sha256": [],
        "service_manager_contacted": False,
    }
    preflights = {
        process: {"database_credentials_read": 1, "database_contacted": False}
        for process in RUNTIME_PROCESSES
    }
    live = (200, {"status": "alive", "profile": "pilot"}, "TLSv1.3")
    ready = (200, {"status": "ready", "profile": "pilot"}, "TLSv1.3")
    unavailable = (503, {"status": "not-ready", "profile": "pilot"}, "TLSv1.3")
    return [
        account_plan,
        bundle,
        verified,
        initialized,
        installed,
        install_replay,
        activated,
        activation_replay,
        stable,
        preflights,
        list(RUNTIME_PROCESSES),
        live,
        ready,
        unavailable,
        ready,
        2,
        0,
    ]


def test_result_binds_bundle_process_restart_health_and_no_external_contact():
    _validate_process(*result_fixture())


@pytest.mark.parametrize(
    "fault",
    ["bundle", "store", "preflight", "ready", "outage", "cycles", "contact", "replay"],
)
def test_result_fails_closed(fault):
    values = result_fixture()
    if fault == "bundle":
        values[1]["units"] = 3
    elif fault == "store":
        values[8]["active_bundle_sha256"] = "b" * 64
    elif fault == "preflight":
        values[9]["api"]["database_contacted"] = True
    elif fault == "ready":
        values[12] = (503, {"status": "not-ready", "profile": "pilot"}, "TLSv1.3")
    elif fault == "outage":
        values[13] = values[12]
    elif fault == "cycles":
        values[15] = 1
    elif fault == "contact":
        values[16] = 1
    else:
        values[7]["replay"] = False
    with pytest.raises(ValueError, match="pilot process journey contract changed"):
        _validate_process(*values)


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
            f"#!{sys.executable}\nfrom {module} import main\nmain()\n", encoding="utf-8"
        )
        executable.chmod(0o755)
    return environment


def test_current_environment_runs_installed_pilot_process_journey(tmp_path):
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
        tmp_path / "pilot-process-journey",
        manifest,
        include_process=True,
    )
    process = result["process_journey"]
    assert result["contract"] == "gpu-platform-release-pilot-process-journey/v1"
    assert process["direct_installed_processes_started"] == 4
    assert process["direct_process_start_restart_cycles"] == 2
    assert process["api_readiness_failed_during_database_outage"] is True
    assert process["external_adapter_contacts"] == 0
    assert process["systemd_reconciled"] is False
