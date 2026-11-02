"""Upgrade harness contracts and shared migrator/role-provisioning serialization."""

# ruff: noqa: F811
import copy
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.database import provision_pilot_roles, verify_pilot_role
from gpu_platform.entrypoints.restore_database_upgrade import _source_migrations
from psycopg.conninfo import make_conninfo
from test_pilot_deployment import pilot_role_database  # noqa: F401

from scripts.release_pilot_database_journey import (
    _run,
    _validate_previous_profile,
    _validate_upgrade,
    verify_release_pilot_database_journey,
)
from scripts.verify_release_install import verify_release_install


def previous_profile():
    return {"schema_version": 62, "migrations": _source_migrations(62)}


def preservation():
    return {
        "source_schema_version": 62,
        "target_schema_version": 67,
        "migrations_appended": 5,
        "new_empty_table_count": 2,
        **dict.fromkeys(
            (
                "historical_state_preserved",
                "ledger_recomputed",
                "credit_recomputed",
                "balance_recomputed",
                "restore_quarantined",
                "database_read_only",
            ),
            True,
        ),
        **dict.fromkeys(
            (
                "normal_process_start_allowed",
                "credential_issuance_allowed",
                "execution_dispatch_allowed",
                "unknown_state_release_authorized",
                "cluster_contacted",
                "host_changed",
                "support_accepted",
            ),
            False,
        ),
    }


def test_exact_historical_profile_and_preservation():
    _validate_previous_profile(previous_profile())
    _validate_upgrade(preservation())


@pytest.mark.parametrize(
    "fault", ["current", "partial", "missing", "checksum", "extra", "string", "not-object"]
)
def test_previous_installation_is_not_inferred_from_a_version_label(fault):
    value = previous_profile()
    if fault == "current":
        value["schema_version"] = 64
    elif fault == "partial":
        value["migrations"]["063_extra.sql"] = "a" * 64
    elif fault == "missing":
        value["migrations"].pop(next(iter(value["migrations"])))
    elif fault == "checksum":
        value["migrations"][next(iter(value["migrations"]))] = "f" * 64
    elif fault == "extra":
        value["untrusted"] = True
    elif fault == "string":
        value["schema_version"] = "62"
    else:
        value = []
    with pytest.raises(ValueError, match="exact installed schema062"):
        _validate_previous_profile(value)


@pytest.mark.parametrize("field", list(preservation()))
def test_upgrade_cannot_claim_changed_state_or_authorize_activation(field):
    value = copy.deepcopy(preservation())
    original = value[field]
    value[field] = not original if type(original) is bool else original + 1
    with pytest.raises(ValueError, match="preservation or quarantine"):
        _validate_upgrade(value)


def test_upgrade_requires_complete_offline_dependencies_before_install(tmp_path):
    with pytest.raises(ValueError, match="complete dependency wheelhouse"):
        verify_release_install(
            tmp_path, tmp_path / "uv", tmp_path / "python", upgrade_from_wheel_dir=tmp_path / "old"
        )


@pytest.mark.parametrize(
    "depth",
    [
        "run_user_journey",
        "run_pilot_database_journey",
        "run_pilot_process_journey",
        "run_pilot_recovery_journey",
    ],
)
def test_upgrade_is_an_explicit_exclusive_journey(tmp_path, depth):
    with pytest.raises(ValueError, match="choose one"):
        verify_release_install(
            tmp_path,
            tmp_path / "uv",
            tmp_path / "python",
            project_root=tmp_path,
            dependency_requirements=tmp_path / "requirements.txt",
            dependency_wheelhouse=tmp_path / "dependencies",
            upgrade_from_wheel_dir=tmp_path / "old",
            **{depth: True},
        )


@pytest.mark.parametrize("missing", ["environment", "manifest"])
def test_previous_inputs_are_paired_before_any_subprocess_or_database(
    tmp_path, monkeypatch, missing
):
    def forbidden(*args, **kwargs):
        raise AssertionError("must reject before subprocess or DB")

    monkeypatch.setattr("scripts.release_pilot_database_journey._run", forbidden)
    with pytest.raises(ValueError, match="supplied together"):
        verify_release_pilot_database_journey(
            tmp_path / "new",
            tmp_path / "fixture",
            {},
            previous_environment=None if missing == "environment" else tmp_path / "old",
            previous_manifest=None if missing == "manifest" else {},
        )


def test_role_provisioning_waits_on_existing_migration_lock(pilot_role_database):
    admin, owner, principals = pilot_role_database
    name = "role-provision-lock-" + uuid4().hex
    owner = make_conninfo(owner, application_name=name)
    with (
        psycopg.connect(admin, autocommit=True) as holder,
        ThreadPoolExecutor(max_workers=1) as pool,
    ):
        holder.execute("SELECT pg_advisory_lock(73488321)")
        future = pool.submit(provision_pilot_roles, owner, principals)
        blocked = False
        try:
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and not future.done():
                rows = holder.execute(
                    "SELECT wait_event_type,wait_event FROM pg_stat_activity WHERE application_name=%s",
                    (name,),
                ).fetchall()
                if ("Lock", "advisory") in rows:
                    blocked = True
                    break
                time.sleep(0.01)
        finally:
            holder.execute("SELECT pg_advisory_unlock(73488321)")
            future.result(timeout=10)
        assert blocked, "role provisioning bypassed the existing migration advisory lock"
    for role in principals:
        verify_pilot_role(make_conninfo(admin, user=principals[role]), principals, role)


def test_failed_owner_check_releases_migrator_lock_without_grant_repair(pilot_role_database):
    admin, _, principals = pilot_role_database
    runtime = make_conninfo(admin, user=principals["worker"])
    with pytest.raises(ValueError, match="current database owner"):
        provision_pilot_roles(runtime, principals)
    with psycopg.connect(admin, autocommit=True) as connection:
        assert connection.execute("SELECT pg_try_advisory_lock(73488321)").fetchone()[0]
        connection.execute("SELECT pg_advisory_unlock(73488321)")
    for role in principals:
        verify_pilot_role(make_conninfo(admin, user=principals[role]), principals, role)


def test_safe_fixed_phase_diagnostic_never_exposes_subprocess_content(monkeypatch):
    def failed(*args, **kwargs):
        return subprocess.CompletedProcess([], 1, b"", b"private credential details")

    monkeypatch.setattr("scripts.release_pilot_database_journey.subprocess.run", failed)
    with pytest.raises(ValueError, match="result changed: upgrade.current.migrate") as error:
        _run(["unused"], env={}, phase="upgrade.current.migrate")
    assert "credential details" not in str(error.value)
    with pytest.raises(ValueError, match="output was unsafe"):
        _run(["unused"], env={}, private=("private credential",), phase="upgrade.snapshot")


def test_invalid_phase_rejected_before_subprocess(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("invalid diagnostic label must not execute")

    monkeypatch.setattr("scripts.release_pilot_database_journey.subprocess.run", forbidden)
    with pytest.raises(ValueError, match="invalid database journey phase"):
        _run(["unused"], env={}, phase="/private/path")
