"""Installed recovery journey preserves synthetic/live and activation boundaries."""

import platform
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest
from test_release_pilot_host_journey import _environment

from scripts import release_pilot_recovery_journey as recovery
from scripts.release_pilot_database_journey import verify_release_pilot_database_journey
from scripts.release_pilot_recovery_journey import CONTRACT, _validate


@pytest.mark.parametrize(
    "password", [None, "", "TEST-fixture-password"], ids=["absent", "empty", "explicit"]
)
def test_local_backup_preserves_explicit_credentials_and_one_attempt(
    tmp_path, monkeypatch, password
):
    monkeypatch.setenv("PGPASSWORD", "TEST-ambient-password-never-copied")
    socket = tmp_path / "socket"
    source = recovery._private(
        tmp_path / "source.dsn",
        psycopg.conninfo.make_conninfo(
            host=str(socket), dbname="TEST_fixture", user="postgres", password=password
        ),
    )
    before = source.read_bytes()
    binaries, staged = object(), []

    class CaptureReached(Exception):
        pass

    monkeypatch.setattr(recovery, "_fixture_backup_tools", lambda *_: binaries)

    def capture(path, tools, output, **kwargs):
        assert tools is binaries and output == tmp_path / "database-backup"
        assert kwargs == {
            "source_schema_version": 64,
            "profile": "local",
            "require_populated_graph": True,
        }
        params = psycopg.conninfo.conninfo_to_dict(path.read_text())
        assert params == {
            "host": str(socket),
            "port": "5432",
            "dbname": "TEST_fixture",
            "user": "postgres",
            "sslmode": "disable",
            **({} if password is None else {"password": password}),
        }
        assert path.stat().st_mode & 0o777 == 0o600
        staged.append(path.read_bytes())
        raise CaptureReached

    monkeypatch.setattr(recovery, "capture_database_backup", capture)

    def attempt(_):
        try:
            recovery._backup(
                tmp_path,
                source,
                "TEST-deployment",
                64,
                tmp_path / "tools",
                socket,
                require_populated_graph=True,
            )
        except CaptureReached:
            return "capture"
        except FileExistsError:
            return "existing"

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, range(2))) == ["capture", "existing"]
    assert len(staged) == 1 and source.read_bytes() == before
    # A failed capture never rewrites/adopts the staged credential or retries the dump.
    assert attempt(None) == "existing" and len(staged) == 1
    assert (tmp_path / "backup-source.dsn").read_bytes() == staged[0]


def result_fixture():
    result = {
        "contract": CONTRACT,
        "journal_bundle_sha256": "a" * 64,
        "backup_custody_bundle_sha256": "b" * 64,
        "restore_quarantine_bundle_sha256": "c" * 64,
        "restore_handoff_bundle_sha256": "d" * 64,
        "database_dump_transport": "local-fixture-unix-socket",
        "reconciliation_bundle_sha256": None,
        "reconciliation_pending_risk_count": None,
        "accounting_mutations": 0,
    }
    for name in (
        "current_host_service_health_bound",
        "synthetic_journal_export",
        "synthetic_enospc_observation",
        "database_snapshot_read_only",
        "actual_custom_pg_dump_created",
        "synthetic_external_artifacts_and_anchors",
        "actual_local_pg_restore_executed",
        "candidate_database_equals_snapshot",
        "candidate_restart_handoff_reverified",
        "interrupted_bundle_rejected_and_preserved",
        "reconciliation_precondition_rejected",
        "reconciliation_bundle_rejected",
        "restore_quarantined",
    ):
        result[name] = True
    for name in (
        "real_host_journal_validated",
        "off_host_custody_validated",
        "reconciliation_bundle_created",
        "reconciliation_restart_reverified",
        "reconciliation_process_gate_closed",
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


def test_recovery_result_separates_actual_restore_from_synthetic_authority():
    _validate(result_fixture(), 0)


@pytest.mark.parametrize(
    "fault",
    [
        "host-binding",
        "journal-semantics",
        "dump",
        "restore",
        "restart",
        "interruption",
        "reconciliation",
        "activation",
        "unknown-release",
        "gpu-return",
        "accounting",
        "contact",
        "digest",
    ],
)
def test_recovery_result_faults_fail_closed(fault):
    result = result_fixture()
    contacts = 0
    if fault == "host-binding":
        result["current_host_service_health_bound"] = False
    elif fault == "journal-semantics":
        result["real_host_journal_validated"] = True
    elif fault == "dump":
        result["actual_custom_pg_dump_created"] = False
    elif fault == "restore":
        result["candidate_database_equals_snapshot"] = False
    elif fault == "restart":
        result["candidate_restart_handoff_reverified"] = False
    elif fault == "interruption":
        result["interrupted_bundle_rejected_and_preserved"] = False
    elif fault == "reconciliation":
        result["reconciliation_bundle_created"] = True
    elif fault == "activation":
        result["normal_process_start_allowed"] = True
    elif fault == "unknown-release":
        result["unknown_state_release_authorized"] = True
    elif fault == "gpu-return":
        result["gpu_physical_return_validated"] = True
    elif fault == "accounting":
        result["accounting_mutations"] = 1
    elif fault == "contact":
        contacts = 1
    else:
        result["restore_handoff_bundle_sha256"] = "short"
    with pytest.raises(ValueError, match="pilot recovery journey contract changed"):
        _validate(result, contacts)


def test_current_environment_runs_installed_pilot_recovery_journey(tmp_path):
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
        tmp_path / "pilot-recovery-journey",
        manifest,
        include_recovery=True,
    )
    recovery = result["process_journey"]["recovery_journey"]
    assert result["contract"] == CONTRACT
    assert recovery["actual_custom_pg_dump_created"] is True
    assert recovery["actual_local_pg_restore_executed"] is True
    assert recovery["candidate_restart_handoff_reverified"] is True
    assert recovery["reconciliation_precondition_rejected"] is True
    assert recovery["reconciliation_bundle_created"] is False
    assert recovery["normal_process_start_allowed"] is False
    assert recovery["unknown_state_release_authorized"] is False
    assert recovery["external_adapter_contacts"] == 0
