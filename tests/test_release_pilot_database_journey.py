import copy
import platform
import sys

import pytest

from scripts.release_pilot_database_journey import (
    PROCESS_ROLES,
    _validate,
    verify_release_pilot_database_journey,
)


def result_fixture():
    plan = {
        "automatic_migration": False,
        "local_fixture_seed": False,
        "processes": list(PROCESS_ROLES),
    }
    migrated = {"schema_version": 63, "runtime_roles_verified": 4}
    bootstrap = {"created": True, "plan_sha256": "a" * 64, "completed_at": "now"}
    replay = {"created": False, "plan_sha256": "a" * 64, "completed_at": "now"}
    checked = {"profile": "pilot", "schema_version": 63, "database_roles_ready": 5}
    roles = {
        role: {
            "principal_matches": True,
            "owner_matches": True,
            "safe_login_flags": True,
            "schema_rows": 63,
            "control_usage": True,
            "control_create": role == "migration",
            "fake_runtime_usage": False,
            "database_create": role == "migration",
        }
        for role in PROCESS_ROLES
    }
    probe = {
        "roles": roles,
        "counts": {
            "bootstraps": 1,
            "bootstrap_audits": 1,
            "tenants": 1,
            "grants": 1,
            "grant_postings": 1,
            "enforcement": 1,
        },
    }
    stable = {"probe": copy.deepcopy(probe), "check": checked.copy()}
    return [plan, migrated, bootstrap, replay, checked, probe, stable]


def test_result_binds_migration_owner_bootstrap_roles_and_replay():
    _validate(*result_fixture())


@pytest.mark.parametrize(
    "fault", ["plan", "schema", "bootstrap", "role", "privilege", "accounting", "replay"]
)
def test_result_fails_closed(fault):
    values = result_fixture()
    if fault == "plan":
        values[0]["automatic_migration"] = True
    elif fault == "schema":
        values[1]["schema_version"] = 60
    elif fault == "bootstrap":
        values[3]["created"] = True
    elif fault == "role":
        values[5]["roles"].pop("api")
    elif fault == "privilege":
        values[5]["roles"]["worker"]["control_create"] = True
    elif fault == "accounting":
        values[5]["counts"]["grant_postings"] = 2
    else:
        values[6]["probe"]["counts"]["tenants"] = 2
    with pytest.raises(ValueError, match="pilot database journey contract changed"):
        _validate(*values)


def test_current_environment_completes_fresh_tls_database_journey(tmp_path):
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
    result = verify_release_pilot_database_journey(
        environment,
        tmp_path / "pilot-database-journey",
        manifest,
    )
    assert result["contract"] == "gpu-platform-release-pilot-database-journey/v1"
    assert result["distinct_database_roles"] == 5
    assert result["operating_bootstrap_replay_stable"] is True
    assert result["tls_downgrade_rejected_before_database_contact"] is True
    assert result["managed_database_contacted"] is False
