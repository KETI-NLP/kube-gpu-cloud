"""Capture dump and existing reconciliation from one exported PostgreSQL snapshot.

Explicit destination/credential only. Failed/partial exports are retained, never
overwritten or resumed automatically. Capture is not restore/custody authority.
"""

import hashlib
import ipaddress
import os
import re
import ssl
import stat
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row

from gpu_platform.entrypoints.deployment import _executable, _safe_path, _write_new
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION, _public_bytes
from gpu_platform.entrypoints.restore_database_audit import _dsn, _read
from gpu_platform.entrypoints.restore_database_audit import _validate_snapshot as current_snapshot
from gpu_platform.entrypoints.restore_database_upgrade import _read as historical_read
from gpu_platform.entrypoints.restore_database_upgrade import (
    _validate_snapshot as historical_snapshot,
)
from gpu_platform.entrypoints.restore_database_upgrade import _verify_source_schema
from gpu_platform.entrypoints.restore_quarantine import _canonical, _json, _sha

CONTRACT = "gpu-platform-database-backup-capture/v1"
MAX_DUMP_BYTES = 1024**3
ENV_KEYS = {
    "host": "PGHOST",
    "hostaddr": "PGHOSTADDR",
    "port": "PGPORT",
    "dbname": "PGDATABASE",
    "user": "PGUSER",
    "password": "PGPASSWORD",
    "sslmode": "PGSSLMODE",
    "sslrootcert": "PGSSLROOTCERT",
    "gssencmode": "PGGSSENCMODE",
}
DENIED = dict(
    database_dump_restored=False,
    database_dump_matches_snapshot=False,
    source_sequences_frozen=False,
    off_host_custody_validated=False,
    actual_rpo_validated=False,
    actual_rto_validated=False,
    normal_process_start_allowed=False,
    credential_issuance_allowed=False,
    execution_dispatch_allowed=False,
    unknown_state_release_authorized=False,
    gpu_physical_return_validated=False,
    support_accepted=False,
)


def check(condition, code):
    if not condition:
        raise ValueError("DatabaseBackup" + code)


def _parameters(credential, profile):
    check(profile in {"pilot", "local"}, "ProfileInvalid")
    parsed = {k: str(v) for k, v in conninfo_to_dict(_dsn(credential)).items() if v is not None}
    check(not set(parsed) - set(ENV_KEYS), "CredentialInvalid")
    for field in ("user", "dbname"):
        check(
            re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,62}", parsed.get(field, "")),
            "CredentialInvalid",
        )
    host = parsed.get("host", "")
    parsed.setdefault("port", "5432")
    check(parsed["port"].isdecimal() and 1 <= int(parsed["port"]) <= 65535, "CredentialInvalid")
    check(parsed.get("gssencmode", "disable") == "disable", "CredentialInvalid")
    parsed["gssencmode"] = "disable"
    if profile == "local":
        path = _safe_path(host)
        check(
            path.is_relative_to("/tmp") and path != Path("/tmp") and path.resolve() == path,
            "LocalSocketRequired",
        )
        check(
            not set(parsed) & {"hostaddr", "sslrootcert"}
            and parsed.get("sslmode", "disable") == "disable",
            "LocalSocketRequired",
        )
        parsed["sslmode"] = "disable"
    else:
        check(
            host and not host.startswith("/") and re.fullmatch(r"[A-Za-z0-9.:-]+", host),
            "TLSRequired",
        )
        check(parsed.get("sslmode") == "verify-full" and parsed.get("password"), "TLSRequired")
        check(
            parsed.get("sslrootcert") and Path(parsed["sslrootcert"]).is_absolute(), "TLSRequired"
        )
        if "hostaddr" in parsed:
            ipaddress.ip_address(parsed["hostaddr"])
    parsed.setdefault("password", "")
    return parsed


def _trust(params, profile):
    if profile == "local":
        return None
    raw = _public_bytes(_safe_path(params["sslrootcert"]), 1024 * 1024)
    ssl.create_default_context(cadata=raw.decode("ascii"))
    return _sha(raw)


def _environment(params, passfile):
    # No ambient PG*, .pgpass, service, client certificate, options, proxy or DSN argv.
    env = dict(
        PATH="/usr/bin:/bin",
        LANG="C",
        LC_ALL="C",
        PGPASSFILE=str(passfile),
        PGSSLCERT="",
        PGSSLKEY="",
        PGCONNECT_TIMEOUT="3",
        PGOPTIONS="-c default_transaction_read_only=on -c timezone=UTC",
    )
    env.update({ENV_KEYS[k]: v for k, v in params.items()})
    return env


def _sync(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _hash(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600,
            "PrivateFileRequired",
        )
        with os.fdopen(fd, "rb", closefd=False) as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        fields = (
            "st_dev",
            "st_ino",
            "st_uid",
            "st_mode",
            "st_nlink",
            "st_size",
            "st_mtime_ns",
            "st_ctime_ns",
        )
        check(
            all(
                getattr(info, key)
                == getattr(os.fstat(fd), key)
                == getattr(os.stat(path, follow_symlinks=False), key)
                for key in fields
            ),
            "FileChanged",
        )
        return dict(sha256=digest, bytes=info.st_size)
    finally:
        os.close(fd)


def _dump(binary, snapshot, descriptor, env, maximum, seconds):
    process = subprocess.Popen(
        [
            binary,
            "--format=custom",
            "--no-password",
            "--lock-wait-timeout=2s",
            "--snapshot=" + snapshot,
        ],
        stdin=subprocess.DEVNULL,
        stdout=descriptor,
        stderr=subprocess.DEVNULL,
        env=env,
    )
    deadline = time.monotonic() + seconds
    try:
        while process.poll() is None:
            check(os.fstat(descriptor).st_size <= maximum, "DumpBudgetExceeded")
            check(time.monotonic() < deadline, "DumpTimedOut")
            try:
                process.wait(timeout=0.05)
            except subprocess.TimeoutExpired:
                pass
        check(process.returncode == 0, "DumpRejected")
        check(
            os.fstat(descriptor).st_size <= maximum and os.pread(descriptor, 5, 0) == b"PGDMP",
            "DumpNotAccepted",
        )
        os.fsync(descriptor)
    finally:
        if process.poll() is None:
            process.kill()  # Only this directly owned read-only pg_dump child.
        process.wait()


def capture_database_backup(
    credential,
    pg_bin,
    output,
    *,
    source_schema_version,
    profile="pilot",
    max_dump_bytes=MAX_DUMP_BYTES,
    timeout_seconds=300,
    require_populated_graph=False,
):
    check(
        type(source_schema_version) is int
        and source_schema_version in {62, 66, 67, SCHEMA_VERSION},
        "SourceSchemaInvalid",
    )
    check(
        type(max_dump_bytes) is int and 1 <= max_dump_bytes <= MAX_DUMP_BYTES, "DumpBudgetInvalid"
    )
    check(type(timeout_seconds) is int and 1 <= timeout_seconds <= 3600, "TimeoutInvalid")
    check(
        type(require_populated_graph) is bool
        and not (source_schema_version in {62, 66, 67} and require_populated_graph),
        "GraphProfileInvalid",
    )
    params = _parameters(credential, profile)
    trust_hash = _trust(params, profile)
    dump_tool = _executable(Path(pg_bin) / "pg_dump")
    restore_tool = _executable(Path(pg_bin) / "pg_restore")
    output = _safe_path(output)
    parent = output.parent.lstat()
    check(
        output.resolve() == output
        and stat.S_ISDIR(parent.st_mode)
        and parent.st_uid == os.geteuid()
        and stat.S_IMODE(parent.st_mode) == 0o700,
        "PrivateDestinationRequired",
    )
    output.mkdir(mode=0o700)  # One winner; no overwrite, cleanup or automatic retry.
    passfile = output / "empty.pgpass"
    _write_new(passfile, b"", 0o600)
    intent = dict(
        contract=CONTRACT,
        backup_id=str(uuid4()),
        source_schema_version=source_schema_version,
        profile=profile,
        max_dump_bytes=max_dump_bytes,
        timeout_seconds=timeout_seconds,
        started_at=datetime.now(UTC).isoformat(),
        pg_dump_sha256=dump_tool[1],
        pg_restore_sha256=restore_tool[1],
    )
    _write_new(output / "intent.json", _canonical(intent), 0o600)
    _sync(output)
    with psycopg.connect(
        **params,
        passfile=str(passfile),
        sslcert="",
        sslkey="",
        row_factory=dict_row,
        connect_timeout=3,
        options="-c default_transaction_read_only=on -c timezone=UTC",
    ) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        connection.execute("SET LOCAL TimeZone='UTC'")
        connection.execute("SET LOCAL lock_timeout='2s'")
        connection.execute("SET LOCAL statement_timeout='20s'")
        readonly = connection.execute("SHOW transaction_read_only").fetchone()
        if readonly is None or readonly["transaction_read_only"] != "on":
            raise ValueError("DatabaseBackupReadOnlyRequired")

        def read_snapshot():
            if source_schema_version in {62, 66, 67}:
                return historical_read(
                    connection,
                    _verify_source_schema(connection, source_schema_version),
                    source_schema_version,
                )
            return _read(connection, require_populated_graph=require_populated_graph)

        before = read_snapshot()
        check(not before["integrity_blockers"], "AccountingMismatch")
        exported = connection.execute("SELECT pg_export_snapshot() AS id").fetchone()
        if exported is None:
            raise ValueError("DatabaseBackupSnapshotInvalid")
        snapshot = exported["id"]
        check(re.fullmatch(r"[0-9A-Fa-f-]{1,128}", snapshot), "SnapshotInvalid")
        check(_parameters(credential, profile) == params, "CredentialChanged")
        check(_trust(params, profile) == trust_hash, "TrustChanged")
        descriptor = os.open(
            output / "database.dump", os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_NOFOLLOW, 0o600
        )
        try:
            _dump(
                dump_tool[0],
                snapshot,
                descriptor,
                _environment(params, passfile),
                max_dump_bytes,
                timeout_seconds,
            )
        finally:
            os.close(descriptor)
        # Sequence values are NOT MVCC. Refuse observed drift, but do not claim
        # writer exclusion or equality to restored sequence values without restore.
        check(read_snapshot() == before, "SnapshotOrSequenceChanged")
        check(_parameters(credential, profile) == params, "CredentialChanged")
        check(_trust(params, profile) == trust_hash, "TrustChanged")
        check(
            _executable(Path(pg_bin) / "pg_dump") == dump_tool
            and _executable(Path(pg_bin) / "pg_restore") == restore_tool,
            "ToolChanged",
        )
        catalog = subprocess.run(
            [restore_tool[0], "--list", str(output / "database.dump")],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=_environment(params, passfile),
            timeout=timeout_seconds,
        )
        check(catalog.returncode == 0, "CatalogRejected")
        _write_new(output / "database-snapshot.json", _canonical(before), 0o600)
    files = {
        name: _hash(output / name)
        for name in ("intent.json", "database.dump", "database-snapshot.json", "empty.pgpass")
    }
    manifest = dict(
        contract=CONTRACT,
        backup_id=intent["backup_id"],
        source_schema_version=source_schema_version,
        profile=profile,
        completed_at=datetime.now(UTC).isoformat(),
        files=files,
        database_state_sha256=before["database_state_sha256"],
        exported_MVCC_snapshot_used=True,
        sequence_observations_equal=True,
        restore_quarantined=True,
        **DENIED,
    )
    _write_new(output / "bundle.json", _canonical(manifest), 0o600)
    _sync(output)
    return verify_database_backup(output, _sha(_canonical(manifest)))


def verify_database_backup(directory, expected_sha256):
    check(
        isinstance(expected_sha256, str) and re.fullmatch(r"[a-f0-9]{64}", expected_sha256),
        "ManifestInvalid",
    )
    directory = _safe_path(directory)
    info = directory.lstat()
    check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700
        and directory.resolve() == directory,
        "PrivateDestinationRequired",
    )
    check(
        {p.name for p in directory.iterdir()}
        == {
            "intent.json",
            "database.dump",
            "database-snapshot.json",
            "empty.pgpass",
            "bundle.json",
        },
        "IncompleteBundle",
    )
    check(_hash(directory / "bundle.json")["bytes"] <= 65536, "ManifestInvalid")
    raw = (directory / "bundle.json").read_bytes()
    check(_sha(raw) == expected_sha256, "ManifestChanged")
    manifest = _json(raw)
    check(
        isinstance(manifest, dict)
        and set(manifest)
        == set(DENIED)
        | {
            "contract",
            "backup_id",
            "source_schema_version",
            "profile",
            "completed_at",
            "files",
            "database_state_sha256",
            "exported_MVCC_snapshot_used",
            "sequence_observations_equal",
            "restore_quarantined",
        }
        and manifest.get("contract") == CONTRACT
        and manifest.get("restore_quarantined") is True
        and all(manifest.get(k) is v for k, v in DENIED.items()),
        "ManifestInvalid",
    )
    check(
        manifest.get("exported_MVCC_snapshot_used") is True
        and manifest.get("sequence_observations_equal") is True
        and set(manifest.get("files", {}))
        == {"intent.json", "database.dump", "database-snapshot.json", "empty.pgpass"},
        "ManifestInvalid",
    )
    for name, pin in manifest["files"].items():
        check(_hash(directory / name) == pin, "FileChanged")
    check(manifest["files"]["empty.pgpass"] == {"bytes": 0, "sha256": _sha(b"")}, "FileChanged")
    intent_raw = (directory / "intent.json").read_bytes()
    check(_sha(intent_raw) == manifest["files"]["intent.json"]["sha256"], "FileChanged")
    intent = _json(intent_raw)
    check(
        intent.get("contract") == CONTRACT
        and all(
            intent.get(k) == manifest.get(k)
            for k in ("backup_id", "profile", "source_schema_version")
        ),
        "IntentChanged",
    )
    check(
        intent.get("profile") in {"pilot", "local"}
        and str(UUID(intent["backup_id"])) == intent["backup_id"],
        "IntentChanged",
    )
    snapshot_raw = (directory / "database-snapshot.json").read_bytes()
    check(
        _sha(snapshot_raw) == manifest["files"]["database-snapshot.json"]["sha256"], "FileChanged"
    )
    value = _json(snapshot_raw)
    if manifest["source_schema_version"] in {62, 66, 67}:
        historical_snapshot(value)
        check(
            value["source_schema_version"] == manifest["source_schema_version"],
            "SourceSchemaInvalid",
        )
    else:
        check(manifest["source_schema_version"] == SCHEMA_VERSION, "SourceSchemaInvalid")
        current_snapshot(value)
    check(
        value["database_state_sha256"] == manifest["database_state_sha256"]
        and not value["integrity_blockers"],
        "SnapshotChanged",
    )
    return dict(
        contract=CONTRACT,
        backup_id=manifest["backup_id"],
        bundle_sha256=expected_sha256,
        source_schema_version=manifest["source_schema_version"],
        snapshot_sha256=manifest["files"]["database-snapshot.json"]["sha256"],
        dump_sha256=manifest["files"]["database.dump"]["sha256"],
        dump_bytes=manifest["files"]["database.dump"]["bytes"],
        database_state_sha256=value["database_state_sha256"],
        table_count=len(value["tables"]),
        ledger_recomputed=value["ledger"]["ledger_recomputed"],
        credit_recomputed=value["credit"]["credit_recomputed"],
        balance_recomputed=value["credit"]["balance_recomputed"],
        exported_MVCC_snapshot_used=True,
        sequence_observations_equal=True,
        restore_quarantined=True,
        **DENIED,
    )
