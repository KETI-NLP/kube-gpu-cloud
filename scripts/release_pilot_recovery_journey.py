"""Installed pilot journal, backup custody and disposable restore journey.

This release harness uses the current isolated host receipt and an actual custom
PostgreSQL dump, but synthetic journal fault and external-artifact evidence.  It
therefore leaves restore activation and all Unknown/GPU authority closed.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import psycopg
from gpu_platform.entrypoints.database_backup_capture import capture_database_backup
from gpu_platform.entrypoints.deployment import SERVICE_COMMANDS
from gpu_platform.entrypoints.deployment_backup import (
    SPEC_CONTRACT,
    backup_custody_bundle,
    backup_custody_plan,
    verify_backup_custody_bundle,
)
from gpu_platform.entrypoints.deployment_journal import (
    FAULT_CONTRACT,
    _current,
    journal_acceptance_bundle,
    journal_acceptance_plan,
    verify_journal_acceptance_bundle,
)
from gpu_platform.entrypoints.deployment_journal import (
    SPEC_CONTRACT as JOURNAL_SPEC_CONTRACT,
)
from gpu_platform.entrypoints.deployment_restore_drill import (
    restore_drill_handoff_bundle,
    restore_drill_handoff_plan,
    verify_restore_drill_handoff_bundle,
)
from gpu_platform.entrypoints.restore_database_audit import database_snapshot
from gpu_platform.entrypoints.restore_quarantine import (
    ANCHORS,
    ARTIFACTS,
    BACKUP_CONTRACT,
    CURRENT_CONTRACT,
    ISOLATION,
    restore_quarantine_bundle,
    restore_quarantine_plan,
    verify_restore_quarantine_bundle,
)
from gpu_platform.entrypoints.restore_reconciliation import (
    restore_reconciliation_bundle,
    restore_reconciliation_process_gate,
    verify_restore_reconciliation_bundle,
)
from psycopg.conninfo import conninfo_to_dict

if __package__:
    from scripts.release_pilot_database_journey import _json_command
else:
    from release_pilot_database_journey import _json_command


CONTRACT = "gpu-platform-release-pilot-recovery-journey/v1"
MAX_DUMP = 1024**3
_HELPER_STAGE = "initialization"
_HELPER_DETAIL = "unclassified"


def _stage(name):
    global _HELPER_STAGE
    _HELPER_STAGE = name


def _private(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    raw = value if isinstance(value, bytes) else value.encode()
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)
    return path


def _sha(path: Path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _reference(path: Path):
    size = path.stat().st_size
    if not 0 < size <= MAX_DUMP:
        raise ValueError("bounded recovery artifact required")
    return {"file": str(path), "sha256": _sha(path), "bytes": size}


def _run(command, *, env=None):
    global _HELPER_DETAIL
    result = subprocess.run(
        [str(item) for item in command],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        env=env,
        check=False,
        timeout=120,
    )
    if result.returncode != 0:
        error = result.stderr.decode("utf-8", "replace").lower()
        if "permission denied" in error:
            _HELPER_DETAIL = "permission-denied"
        elif "certificate" in error or "ssl" in error:
            _HELPER_DETAIL = "tls-failed"
        elif "connection" in error or "connect" in error:
            _HELPER_DETAIL = "connection-failed"
        elif "does not exist" in error:
            _HELPER_DETAIL = "object-missing"
        else:
            _HELPER_DETAIL = "subprocess-failed"
        raise ValueError("installed pilot recovery subprocess failed")


class _CandidatePostgres:
    """Fresh disposable cluster using the explicitly supplied PostgreSQL binaries."""

    def __init__(self, root: Path, binaries: Path):
        self.root = root
        self.data = root / "data"
        self.socket = root / "socket"
        self.bin = binaries

    @property
    def admin_dsn(self):
        return f"host={self.socket} user=postgres dbname=postgres"

    @property
    def candidate_dsn(self):
        return f"host={self.socket} user=postgres dbname=drill"

    def start(self):
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.root.chmod(0o700)
        self.socket.mkdir(exist_ok=True, mode=0o700)
        self.socket.chmod(0o700)
        if not (self.data / "PG_VERSION").exists():
            _run(
                [
                    self.bin / "initdb",
                    "-D",
                    self.data,
                    "-A",
                    "trust",
                    "-U",
                    "postgres",
                    "--no-locale",
                    "--encoding=UTF8",
                ]
            )
        status = subprocess.run(
            [str(self.bin / "pg_ctl"), "-D", str(self.data), "status"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if status.returncode != 0:
            _run(
                [
                    self.bin / "pg_ctl",
                    "-D",
                    self.data,
                    "-l",
                    self.root / "postgres.log",
                    "-o",
                    f"-h '' -k {self.socket} -c max_connections=32",
                    "-w",
                    "start",
                ]
            )

    def stop(self):
        if not (self.data / "PG_VERSION").exists():
            return
        status = subprocess.run(
            [str(self.bin / "pg_ctl"), "-D", str(self.data), "status"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if status.returncode == 0:
            _run([self.bin / "pg_ctl", "-D", self.data, "-m", "fast", "-w", "stop"])
        elif status.returncode != 3:
            raise ValueError("disposable restore database state is unknown")


def _journal(root, target, config, bundle, bundle_sha256):
    current = _current(target, config)
    policy_value = {
        "contract": JOURNAL_SPEC_CONTRACT,
        "policy_id": str(uuid4()),
        "revision": 1,
        "namespace": "gpu-platform",
        "storage": "persistent",
        "system_max_use_bytes": 64 * 1024 * 1024,
        "system_keep_free_bytes": 32 * 1024 * 1024,
        "system_max_file_size_bytes": 8 * 1024 * 1024,
        "max_retention_seconds": 86400,
        "max_file_seconds": 3600,
        "rate_limit_interval_seconds": 30,
        "rate_limit_burst": 1000,
        "max_record_bytes": 65536,
    }
    policy = _private(root / "journal-policy.json", json.dumps(policy_value, sort_keys=True))
    boot_id = uuid4().hex
    records = [
        {
            "_SYSTEMD_UNIT": unit,
            "SYSLOG_IDENTIFIER": unit.removesuffix(".service"),
            "MESSAGE": f"synthetic installed recovery event sequence={index}",
            "__CURSOR": f"s=installed-recovery;i={index}",
            "__REALTIME_TIMESTAMP": str(1_800_000_000_000_000 + index),
            "_BOOT_ID": boot_id,
        }
        for index, unit in enumerate(SERVICE_COMMANDS, 1)
    ]
    export = _private(
        root / "journal-export.jsonl",
        "".join(json.dumps(item, sort_keys=True) + "\n" for item in records),
    )
    units = sorted(SERVICE_COMMANDS)
    fault_value = {
        "contract": FAULT_CONTRACT,
        "evidence_kind": "synthetic",
        "deployment_id": current["deployment_id"],
        "policy_id": policy_value["policy_id"],
        "namespace": "gpu-platform",
        "boot_id": boot_id,
        "observed_at": datetime.now(UTC).isoformat(),
        "service_receipt_sha256": current["service_receipt_sha256"],
        "health_receipt_sha256": current["health_receipt_sha256"],
        "write_failure_errno": "ENOSPC",
        "journal_write_failed": True,
        "units_active_before": units,
        "units_active_after": units,
        "restart_count_delta": {unit: 0 for unit in units},
        "accounting_mutations": 0,
        "unknown_resources_released": False,
        "gpu_physical_return_claimed": False,
    }
    fault = _private(root / "journal-enospc.json", json.dumps(fault_value, sort_keys=True))
    inputs = (target, config, bundle, bundle_sha256, policy, export, fault)
    plan = journal_acceptance_plan(*inputs)
    output = root / "journal-acceptance"
    created = journal_acceptance_bundle(*inputs, output)
    verified = verify_journal_acceptance_bundle(output, created["bundle_sha256"])
    if (
        plan != {key: value for key, value in created.items() if key != "bundle_sha256"}
        or verified["real_host_journal_validated"] is not False
        or verified["records_by_unit"] != {unit: 1 for unit in SERVICE_COMMANDS}
    ):
        raise ValueError("installed journal acceptance contract changed")
    return created


def _pg_environment(credential: Path, source_socket: Path):
    values = conninfo_to_dict(credential.read_text())
    names = {
        "dbname": "PGDATABASE",
        "user": "PGUSER",
        "password": "PGPASSWORD",
    }
    env = {
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin",
        "PGHOST": str(source_socket),
        "PGSSLMODE": "disable",
        "PGGSSENCMODE": "disable",
    }
    env.update(
        {
            names[key]: str(value)
            for key, value in values.items()
            if key in names and value is not None
        }
    )
    return env


def _fixture_backup_tools(root, binaries):
    """Private copies of bundled TEST tools; never chmod/hardlink the uv cache."""
    directory = root / "backup-tools" / "pgserver" / "pginstall" / "bin"
    directory.mkdir(mode=0o700, parents=True)
    for name in ("pg_dump", "pg_restore"):
        source, target = binaries / name, directory / name
        before = hashlib.sha256(source.read_bytes()).hexdigest()
        shutil.copyfile(source, target)
        target.chmod(0o700)
        if hashlib.sha256(target.read_bytes()).hexdigest() != before:
            raise ValueError("fixture backup tool changed")
    libraries = binaries.parent.parent.parent / "pgserver.libs"
    if libraries.is_dir():
        destination = directory.parent.parent.parent / "pgserver.libs"
        shutil.copytree(libraries, destination)
        for path in destination.rglob("*"):
            if path.is_file():
                path.chmod(0o700)
    return directory


def _backup(
    root,
    source_credential,
    deployment_id,
    schema_version,
    binaries,
    source_socket,
    *,
    require_populated_graph,
):
    _stage("database-snapshot")
    source_credential = Path(source_credential)
    # Preserve the existing explicit local-fixture socket transport, but export
    # the reconciliation and pg_dump from ONE read-only MVCC snapshot.
    parsed = conninfo_to_dict(source_credential.read_text())
    local_credential = _private(
        root / "backup-source.dsn",
        psycopg.conninfo.make_conninfo(
            host=str(source_socket),
            port=5432,
            dbname=parsed["dbname"],
            user=parsed["user"],
            password=parsed.get("password"),
            sslmode="disable",
        ),
    )
    capture_directory = root / "database-backup"
    snapshot_result = capture_database_backup(
        local_credential,
        _fixture_backup_tools(root, binaries),
        capture_directory,
        source_schema_version=schema_version,
        profile="local",
        require_populated_graph=require_populated_graph,
    )
    snapshot = capture_directory / "database-snapshot.json"
    dump = capture_directory / "database.dump"
    # Bind the custody manifest to the exact read-only state snapshot.  The
    # migration role intentionally lacks WAL-monitoring privileges, so this is
    # not presented as a provider WAL/LSN recovery point.
    recovery_point = "snapshot-" + snapshot_result["database_state_sha256"]
    _stage("synthetic-external-artifacts")
    artifacts = {}
    for name in ARTIFACTS:
        artifact = _private(
            root / "external-artifacts" / f"{name}.json",
            json.dumps({"evidence_kind": "synthetic", "name": name}, sort_keys=True),
        )
        artifacts[name] = _reference(artifact)
    anchors = {}
    current_anchors = {}
    for generation, name in enumerate(ANCHORS, 1):
        digest = hashlib.sha256(f"synthetic:{name}".encode()).hexdigest()
        anchors[name] = {"generation": generation, "digest": digest}
        evidence = _private(
            root / "current-anchors" / f"{name}.json",
            json.dumps(
                {"evidence_kind": "synthetic", "generation": generation, "name": name},
                sort_keys=True,
            ),
        )
        current_anchors[name] = {
            **anchors[name],
            "evidence_file": str(evidence),
            "evidence_sha256": _sha(evidence),
        }
    backup_id = str(uuid4())
    manifest = {
        "contract": BACKUP_CONTRACT,
        "backup_id": backup_id,
        "deployment_id": deployment_id,
        "schema_version": schema_version,
        "database": {
            "dump_file": str(dump),
            "dump_sha256": _sha(dump),
            "dump_bytes": dump.stat().st_size,
            "recovery_point": recovery_point,
        },
        "artifacts": artifacts,
        "anchors": anchors,
    }
    completed = datetime.now(UTC)
    custody_spec = {
        "contract": SPEC_CONTRACT,
        "responsibilities": {
            "managed_database_provider": "fixture-db-provider",
            "database_backup_operator": "fixture-backup-operator",
            "external_artifact_custodian": "fixture-artifact-owner",
            "signing_key_custodian": "fixture-key-owner",
            "restore_operator": "fixture-restore-operator",
        },
        "objectives": {
            "rpo_seconds": 60,
            "rto_seconds": 600,
            "backup_interval_seconds": 30,
            "retention_seconds": 86400,
            "restore_drill_interval_seconds": 3600,
        },
        "recovery_point_at": (completed - timedelta(seconds=8)).isoformat(),
        "backup_completed_at": completed.isoformat(),
        "database_snapshot": {
            "file": str(snapshot),
            "sha256": snapshot_result["snapshot_sha256"],
        },
        "backup_manifest": manifest,
    }
    spec = _private(root / "backup-custody.json", json.dumps(custody_spec, sort_keys=True))
    _stage("synthetic-current-anchors")
    current = _private(
        root / "restore-current-state.json",
        json.dumps(
            {
                "contract": CURRENT_CONTRACT,
                "deployment_id": deployment_id,
                "recovery_mode": True,
                "isolation": dict(ISOLATION),
                "anchors": current_anchors,
            },
            sort_keys=True,
        ),
    )
    return source_credential, snapshot, snapshot_result, dump, spec, current


def _restore_chain(
    root,
    source_credential,
    snapshot,
    snapshot_result,
    dump,
    spec,
    current,
    binaries,
    *,
    expect_reconciliation,
    reconciliation_lifecycle=None,
):
    if reconciliation_lifecycle is not None and not expect_reconciliation:
        raise ValueError("reconciliation lifecycle requires populated reconciliation")
    _stage("backup-custody")
    custody_plan = backup_custody_plan(spec)
    interrupted = root / "interrupted-custody"
    interrupted.mkdir(mode=0o700)
    _private(interrupted / "backup-manifest.json", "{}")
    interrupted_rejected = False
    preserved = False
    try:
        verify_backup_custody_bundle(interrupted, "0" * 64)
    except ValueError:
        interrupted_rejected = True
    try:
        backup_custody_bundle(spec, interrupted)
    except FileExistsError:
        preserved = (interrupted / "backup-manifest.json").read_text() == "{}"
    if not interrupted_rejected or not preserved:
        raise ValueError("interrupted custody bundle was not fail closed")
    custody_directory = root / "backup-custody-bundle"
    custody = backup_custody_bundle(spec, custody_directory)
    custody_verified = verify_backup_custody_bundle(custody_directory, custody["bundle_sha256"])
    quarantine_plan = restore_quarantine_plan(custody_directory / "backup-manifest.json", current)
    quarantine_directory = root / "restore-quarantine-bundle"
    _stage("restore-quarantine")
    quarantine = restore_quarantine_bundle(
        custody_directory / "backup-manifest.json", current, quarantine_directory
    )
    quarantine_verified = verify_restore_quarantine_bundle(
        quarantine_directory, quarantine["bundle_sha256"]
    )
    candidate_fixture = tempfile.TemporaryDirectory(prefix="gp-installed-restore-", dir="/tmp")
    candidate_directory = Path(candidate_fixture.name)
    candidate = _CandidatePostgres(candidate_directory, binaries)
    handoff_restart_verified = False
    try:
        _stage("candidate-init")
        candidate.start()
        with psycopg.connect(candidate.admin_dsn, autocommit=True) as connection:
            connection.execute("CREATE DATABASE drill")
        _stage("candidate-pg-restore")
        _run(
            [
                binaries / "pg_restore",
                "--no-owner",
                "--no-privileges",
                "--dbname",
                candidate.candidate_dsn,
                dump,
            ]
        )
        _stage("restore-handoff")
        credential = _private(candidate_directory / "candidate.dsn", candidate.candidate_dsn)
        handoff_plan = restore_drill_handoff_plan(
            custody_directory,
            custody["bundle_sha256"],
            quarantine_directory,
            quarantine["bundle_sha256"],
            credential,
        )
        handoff_directory = root / "restore-drill-handoff"
        handoff = restore_drill_handoff_bundle(
            custody_directory,
            custody["bundle_sha256"],
            quarantine_directory,
            quarantine["bundle_sha256"],
            credential,
            handoff_directory,
        )
        verify_restore_drill_handoff_bundle(handoff_directory, handoff["bundle_sha256"])
        _stage("reconciliation-precondition")
        reconciliation_precondition_rejected = False
        reconciliation_output = root / "restore-reconciliation"
        reconciliation_bundle_rejected = False
        reconciliation = None
        reconciliation_restart_verified = False
        reconciliation_process_gate_closed = False
        if expect_reconciliation:
            reconciliation = restore_reconciliation_bundle(
                quarantine_directory,
                quarantine["bundle_sha256"],
                credential,
                snapshot,
                snapshot_result["snapshot_sha256"],
                reconciliation_output,
            )
            verify_restore_reconciliation_bundle(
                quarantine_directory,
                quarantine["bundle_sha256"],
                credential,
                snapshot,
                snapshot_result["snapshot_sha256"],
                reconciliation_output,
                reconciliation["bundle_sha256"],
            )
            try:
                restore_reconciliation_process_gate(
                    quarantine_directory,
                    quarantine["bundle_sha256"],
                    credential,
                    snapshot,
                    snapshot_result["snapshot_sha256"],
                    reconciliation_output,
                    reconciliation["bundle_sha256"],
                    process="api",
                )
            except ValueError as error:
                reconciliation_process_gate_closed = (
                    str(error) == "restore reconciliation remains pending"
                )
            if not reconciliation_process_gate_closed:
                raise ValueError("reconciliation process gate unexpectedly opened")
            if reconciliation_lifecycle is not None:
                reconciliation_lifecycle.before_restart(
                    quarantine_directory=quarantine_directory,
                    quarantine_sha256=quarantine["bundle_sha256"],
                    database_credential=credential,
                    reconciliation_directory=reconciliation_output,
                    reconciliation_sha256=reconciliation["bundle_sha256"],
                )
        else:
            populated = root / "populated-database-snapshot.json"
            try:
                database_snapshot(source_credential, populated, require_populated_graph=True)
            except ValueError as error:
                reconciliation_precondition_rejected = (
                    str(error) == "restore drill graph is incomplete" and not populated.exists()
                )
            if not reconciliation_precondition_rejected:
                raise ValueError("incomplete restore graph was not rejected")
            try:
                restore_reconciliation_bundle(
                    quarantine_directory,
                    quarantine["bundle_sha256"],
                    credential,
                    snapshot,
                    snapshot_result["snapshot_sha256"],
                    reconciliation_output,
                )
            except ValueError as error:
                reconciliation_bundle_rejected = (
                    str(error) == "populated restore database snapshot required"
                    and not reconciliation_output.exists()
                )
            if not reconciliation_bundle_rejected:
                raise ValueError("reconciliation accepted an unpopulated snapshot")
        _stage("candidate-restart")
        candidate.stop()
        candidate.start()
        verify_restore_drill_handoff_bundle(handoff_directory, handoff["bundle_sha256"])
        handoff_restart_verified = True
        if reconciliation is not None:
            verify_restore_reconciliation_bundle(
                quarantine_directory,
                quarantine["bundle_sha256"],
                credential,
                snapshot,
                snapshot_result["snapshot_sha256"],
                reconciliation_output,
                reconciliation["bundle_sha256"],
            )
            reconciliation_restart_verified = True
            if reconciliation_lifecycle is not None:
                reconciliation_lifecycle.after_restart()
    finally:
        try:
            candidate.stop()
        finally:
            candidate_fixture.cleanup()
    common_checks = (
        custody_plan["database_dump_restored"] is False,
        custody_verified["actual_rpo_validated"] is False,
        quarantine_plan["restore_quarantined"] is True,
        quarantine_verified["normal_process_start_allowed"] is False,
        handoff_plan["candidate_database_equals_snapshot"] is True,
        handoff["normal_process_start_allowed"] is False,
        handoff_restart_verified,
    )
    reconciliation_checks = (
        (
            reconciliation is not None,
            reconciliation_restart_verified,
            reconciliation_process_gate_closed,
            not reconciliation_precondition_rejected,
            not reconciliation_bundle_rejected,
        )
        if expect_reconciliation
        else (
            reconciliation is None,
            not reconciliation_restart_verified,
            not reconciliation_process_gate_closed,
            reconciliation_precondition_rejected,
            reconciliation_bundle_rejected,
        )
    )
    if not all((*common_checks, *reconciliation_checks)):
        raise ValueError("installed pilot recovery contract changed")
    result = {
        "database_snapshot_read_only": True,
        "actual_custom_pg_dump_created": True,
        "database_dump_transport": "local-fixture-unix-socket",
        "backup_custody_bundle_sha256": custody["bundle_sha256"],
        "synthetic_external_artifacts_and_anchors": True,
        "off_host_custody_validated": False,
        "restore_quarantine_bundle_sha256": quarantine["bundle_sha256"],
        "actual_local_pg_restore_executed": True,
        "candidate_database_equals_snapshot": True,
        "candidate_restart_handoff_reverified": True,
        "restore_handoff_bundle_sha256": handoff["bundle_sha256"],
        "interrupted_bundle_rejected_and_preserved": True,
        "reconciliation_precondition_rejected": reconciliation_precondition_rejected,
        "reconciliation_bundle_rejected": reconciliation_bundle_rejected,
        "reconciliation_bundle_created": reconciliation is not None,
        "reconciliation_bundle_sha256": (
            reconciliation["bundle_sha256"] if reconciliation is not None else None
        ),
        "reconciliation_restart_reverified": reconciliation_restart_verified,
        "reconciliation_process_gate_closed": reconciliation_process_gate_closed,
        "reconciliation_pending_risk_count": (
            reconciliation["pending_risk_count"] if reconciliation is not None else None
        ),
        "actual_rpo_validated": False,
        "actual_rto_validated": False,
        "external_artifact_semantics_validated": False,
        "current_authority_validated": False,
        "restore_quarantined": True,
        "normal_process_start_allowed": False,
        "credential_issuance_allowed": False,
        "execution_dispatch_allowed": False,
        "unknown_state_release_authorized": False,
        "gpu_physical_return_validated": False,
        "support_accepted": False,
        "cluster_contacted": False,
        "managed_database_contacted": False,
        "preserved_database_contacted": False,
        "accounting_mutations": 0,
    }
    if reconciliation_lifecycle is not None:
        result["reconciliation_extension"] = reconciliation_lifecycle.result()
    return result


def _recovery(root, target, config, bundle, bundle_sha256, binaries, source_socket):
    _stage("journal-acceptance")
    journal = _journal(root, target, config, bundle, bundle_sha256)
    configuration = json.loads(config.read_text())
    source_credential = Path(configuration["database"]["dsn_files"]["migration"])
    backup = _backup(
        root,
        source_credential,
        configuration["deployment_id"],
        configuration["schema_version"],
        binaries,
        source_socket,
        require_populated_graph=False,
    )
    credential, snapshot, snapshot_result, dump, spec, current = backup
    chain = _restore_chain(
        root,
        credential,
        snapshot,
        snapshot_result,
        dump,
        spec,
        current,
        binaries,
        expect_reconciliation=False,
    )
    return {
        "contract": CONTRACT,
        "current_host_service_health_bound": True,
        "journal_bundle_sha256": journal["bundle_sha256"],
        "synthetic_journal_export": True,
        "synthetic_enospc_observation": True,
        "real_host_journal_validated": False,
        **chain,
    }


def _validate(result, external_contacts):
    true_fields = {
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
    }
    false_fields = {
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
    }
    if (
        result.get("contract") != CONTRACT
        or result.get("database_dump_transport") != "local-fixture-unix-socket"
        or any(result.get(name) is not True for name in true_fields)
        or any(result.get(name) is not False for name in false_fields)
        or result.get("reconciliation_bundle_sha256") is not None
        or result.get("reconciliation_pending_risk_count") is not None
        or result.get("accounting_mutations") != 0
        or external_contacts != 0
        or any(
            not isinstance(result.get(name), str) or len(result[name]) != 64
            for name in (
                "journal_bundle_sha256",
                "backup_custody_bundle_sha256",
                "restore_quarantine_bundle_sha256",
                "restore_handoff_bundle_sha256",
            )
        )
    ):
        raise ValueError("installed pilot recovery journey contract changed")


def verify_release_pilot_recovery_journey(
    *,
    environment,
    root,
    env,
    config,
    bundle_directory,
    bundle_sha256,
    postgres_bin,
    source_socket,
    private_values,
    sentinel,
):
    result = _json_command(
        [
            Path(environment) / "bin/python",
            Path(__file__).resolve(),
            "--installed-helper",
            "--root",
            root,
            "--target-root",
            Path(root) / "isolated-host-root",
            "--config",
            config,
            "--bundle-directory",
            bundle_directory,
            "--bundle-sha256",
            bundle_sha256,
            "--postgres-bin",
            postgres_bin,
            "--source-socket",
            source_socket,
        ],
        env=env,
        private=private_values,
    )
    if "helper_error_type" in result:
        raise ValueError(
            "installed pilot recovery helper failed: "
            + result["helper_error_type"]
            + ":"
            + result.get("helper_error_stage", "unclassified")
            + ":"
            + result.get("helper_error_detail", "unclassified")
        )
    _validate(result, sentinel.contacts)
    return {**result, "external_adapter_contacts": sentinel.contacts}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--installed-helper", action="store_true")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--target-root", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--bundle-directory", type=Path)
    parser.add_argument("--bundle-sha256")
    parser.add_argument("--postgres-bin", type=Path)
    parser.add_argument("--source-socket", type=Path)
    args = parser.parse_args()
    if not args.installed_helper:
        parser.error("installed helper invocation required")
    try:
        result = _recovery(
            args.root,
            args.target_root,
            args.config,
            args.bundle_directory,
            args.bundle_sha256,
            args.postgres_bin,
            args.source_socket,
        )
    except Exception as error:
        result = {
            "helper_error_type": type(error).__name__,
            "helper_error_stage": _HELPER_STAGE,
            "helper_error_detail": _HELPER_DETAIL,
        }
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
