"""Offline pilot release manifest and deployment plan commands."""

import argparse
import hashlib
import json
import os
import platform
import re
import stat
import sys
from pathlib import Path

from gpu_platform.entrypoints.deployment_config import (
    PROCESS_ROLES,
    RELEASE_PACKAGES,
    SCHEMA_VERSION,
    load,
)

BUNDLE_CONTRACT = "gpu-platform-systemd-bundle/v1"
SERVICE_COMMANDS = {
    "gpu-platform-api.service": "api",
    "gpu-platform-worker.service": "worker",
    "gpu-platform-user-serving-worker.service": "user-serving-worker",
    "gpu-platform-serving-scope-worker.service": "serving-scope-worker",
}
EXECUTABLES = {
    "server": "gpu-platform-server",
    "deploy": "gpu-platform-deploy",
    "bootstrap": "gpu-platform-bootstrap",
}
SAFE_PATH = re.compile(r"/[A-Za-z0-9_./:@+\-]+")
SAFE_USER = re.compile(r"[a-z_][a-z0-9_-]{0,31}")


def wheel_manifest(
    directory: Path,
    *,
    target_python_version: str | None = None,
    target_architecture: str | None = None,
):
    """Hash wheels with host defaults or an explicit declared target pair.

    Target metadata is not compatibility or installation evidence. The existing
    runtime/configuration verifiers still require the actual interpreter and
    architecture to match it.
    """
    if target_python_version is None and target_architecture is None:
        python_version = ".".join(str(part) for part in sys.version_info[:3])
        architecture = platform.machine()
    elif (
        isinstance(target_python_version, str)
        and re.fullmatch(r"3\.12\.(?:0|[1-9][0-9]*)", target_python_version)
        and isinstance(target_architecture, str)
        and target_architecture in {"x86_64", "aarch64"}
    ):
        python_version = target_python_version
        architecture = target_architecture
    else:
        raise ValueError("explicit Python 3.12 patch version and target architecture pair required")
    wheels = list(directory.glob("*.whl"))
    values = {}
    for package in RELEASE_PACKAGES:
        prefix = package.replace("-", "_") + "-"
        matches = [path for path in wheels if path.name.startswith(prefix)]
        if len(matches) != 1:
            raise ValueError("exactly one wheel per product package required")
        path = matches[0]
        try:
            descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except OSError:
            raise ValueError("release wheel is unavailable") from None
        with os.fdopen(descriptor, "rb") as stream:
            info = os.fstat(stream.fileno())
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid not in {0, os.geteuid()}
                or info.st_mode & 0o022
                or info.st_nlink != 1
                or info.st_size > 256 * 1024 * 1024
            ):
                raise ValueError("non-writable regular release wheel required")
            values[package] = hashlib.file_digest(stream, "sha256").hexdigest()
    if len(wheels) != len(RELEASE_PACKAGES):
        raise ValueError("unexpected release wheel")
    return {
        "contract": "gpu-platform-wheel-set/v1",
        "python_version": python_version,
        "architecture": architecture,
        "packages": dict(sorted(values.items())),
    }


def deployment_plan(path: Path):
    first = load(path, "check")
    return {
        "contract": first["contract"],
        "deployment_id": first["deployment_id"],
        "profile": first["profile"],
        "schema_version": first["schema_version"],
        "release_manifest_sha256": first["release"]["manifest_sha256"],
        "python_version": first["release"]["python_version"],
        "architecture": first["release"]["architecture"],
        "controllers": {
            key: first["release"][key]
            for key in ("kubernetes_version", "volcano_version", "lws_version")
        },
        "processes": list(PROCESS_ROLES),
        "database_credentials": "distinct-verify-full-files",
        "runtime_mode": first["runtime_mode"],
        "automatic_migration": False,
        "local_fixture_seed": False,
    }


def _safe_path(path):
    path = Path(path)
    if not path.is_absolute() or SAFE_PATH.fullmatch(str(path)) is None:
        raise ValueError("absolute systemd-safe path required")
    return path


def _executable(path):
    path = _safe_path(path)
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("deployment executable is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid not in {0, os.geteuid()}
            or info.st_mode & 0o022
            or not info.st_mode & 0o111
            or info.st_nlink != 1
            or info.st_size > 16 * 1024 * 1024
        ):
            raise ValueError("pinned non-writable executable required")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        return str(path), digest
    finally:
        os.close(descriptor)


def process_preflight(path: Path, process: str):
    if process not in set(PROCESS_ROLES) - {"migration"}:
        raise ValueError("runtime process preflight required")
    value = load(path, process)
    adapters = sorted(
        key
        for key in (
            "access_issuer",
            "reader_provider",
            "log_provider",
            "cluster_issuer",
            "user_serving_catalog",
            "serving_scope_provisioner",
        )
        if key in value
    )
    return {
        "contract": "gpu-platform-process-preflight/v1",
        "deployment_id": value["deployment_id"],
        "profile": value["profile"],
        "process": process,
        "database_role": value["database_role"],
        "database_credentials_read": 1,
        "private_adapters": adapters,
        "release_manifest_sha256": value["release"]["manifest_sha256"],
        "schema_version": value["schema_version"],
        "database_contacted": False,
        "cluster_contacted": False,
    }


def _unit(name, command, config, executables, service_user):
    description = name.removesuffix(".service").replace("-", " ").title()
    return (
        "[Unit]\n"
        f"Description={description}\n"
        "After=network-online.target\n"
        "Wants=network-online.target\n\n"
        "StartLimitIntervalSec=60\n"
        "StartLimitBurst=5\n\n"
        "[Service]\n"
        "Type=simple\n"
        f"User={service_user}\n"
        f"ExecStartPre={executables['deploy'][0]} preflight --config {config} --process {command}\n"
        f"ExecStart={executables['server'][0]} {command} --config {config}\n"
        "Restart=on-failure\n"
        "RestartSec=2s\n"
        "TimeoutStartSec=30s\n"
        "TimeoutStopSec=30s\n"
        "KillSignal=SIGTERM\n"
        "UMask=0077\n"
        "NoNewPrivileges=true\n"
        "PrivateTmp=true\n"
        "PrivateDevices=true\n"
        "ProtectSystem=full\n"
        "ProtectHome=read-only\n"
        "ProtectControlGroups=true\n"
        "ProtectKernelModules=true\n"
        "ProtectKernelTunables=true\n"
        "ProtectKernelLogs=true\n"
        "LockPersonality=true\n"
        "RestrictSUIDSGID=true\n"
        "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6\n"
        "CapabilityBoundingSet=\n"
        "AmbientCapabilities=\n"
        "StandardOutput=journal\n"
        "StandardError=journal\n\n"
        "[Install]\n"
        "WantedBy=multi-user.target\n"
    ).encode()


def _write_new(path, value, mode):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)


def _bundle_bytes(path, maximum=1024 * 1024):
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("service bundle file is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid not in {0, os.geteuid()}
            or info.st_mode & 0o022
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise ValueError("non-writable regular service bundle file required")
        value = os.read(descriptor, maximum + 1)
        if len(value) > maximum:
            raise ValueError("service bundle file is too large")
        return value
    finally:
        os.close(descriptor)


def service_bundle(config: Path, bin_dir: Path, output: Path, service_user: str):
    config = _safe_path(config)
    bin_dir = _safe_path(bin_dir)
    output = _safe_path(output)
    if SAFE_USER.fullmatch(service_user) is None:
        raise ValueError("canonical service user required")
    checked = load(config, "check")
    executables = {key: _executable(bin_dir / filename) for key, filename in EXECUTABLES.items()}
    units = {
        name: _unit(name, command, config, executables, service_user)
        for name, command in SERVICE_COMMANDS.items()
    }
    document = {
        "contract": BUNDLE_CONTRACT,
        "deployment_id": checked["deployment_id"],
        "schema_version": checked["schema_version"],
        "release_manifest_sha256": checked["release"]["manifest_sha256"],
        "config_file": str(config),
        "service_user": service_user,
        "executables": {
            key: {"path": value[0], "sha256": value[1]}
            for key, value in sorted(executables.items())
        },
        "units": {name: hashlib.sha256(value).hexdigest() for name, value in sorted(units.items())},
        "processes": list(SERVICE_COMMANDS.values()),
        "external_processes": [
            "registered cluster agent routes",
            "node/device/NRI observers only after separate host approval",
        ],
        "lifecycle": {
            "stop_order": list(reversed(list(SERVICE_COMMANDS))),
            "migrate": [executables["server"][0], "migrate", "--config", str(config)],
            "bootstrap": [
                executables["bootstrap"][0],
                "apply",
                "--config",
                str(config),
                "--spec",
                "OPERATOR_PRIVATE_BOOTSTRAP_SPEC",
            ],
            "check": [executables["server"][0], "check", "--config", str(config)],
            "start_order": list(SERVICE_COMMANDS),
            "rollback": "stop processes; use a reviewed schema061-compatible bundle; never downgrade schema",
            "uninstall": "remove only verified unit bundle; preserve DB, archive, ledger, holds and user storage",
        },
        "logging": {
            "sink": "systemd-journal",
            "application_access_log": False,
            "retention_owner": "external-operator-policy-not-accepted",
        },
        "backup": {
            "database_owner": "external-operator-policy-not-accepted",
            "observation_archive_owner": "external-operator-policy-not-accepted",
            "restore_gate": "P3-V2-not-accepted",
        },
    }
    manifest = json.dumps(document, indent=2, sort_keys=True).encode() + b"\n"
    created = []
    directory_created = False
    try:
        output.mkdir(mode=0o700)
        directory_created = True
        for name, value in units.items():
            _write_new(output / name, value, 0o644)
            created.append(output / name)
        _write_new(output / "bundle.json", manifest, 0o644)
        created.append(output / "bundle.json")
        descriptor = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except Exception:
        if directory_created:
            for path in reversed(created):
                path.unlink(missing_ok=True)
            try:
                output.rmdir()
            except OSError:
                pass
        raise
    return {**document, "bundle_sha256": hashlib.sha256(manifest).hexdigest()}


def verify_service_bundle(directory: Path, expected_sha256: str):
    directory = _safe_path(directory)
    if re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is None:
        raise ValueError("expected bundle SHA-256 required")
    try:
        contract = json.loads(_bundle_bytes(directory / "bundle.json")).get("contract")
    except (json.JSONDecodeError, AttributeError):
        raise ValueError("invalid service bundle manifest") from None
    if contract == "gpu-platform-systemd-bundle/v2":
        from gpu_platform.entrypoints.deployment_accounts import (
            verify_isolated_service_bundle,
        )

        return verify_isolated_service_bundle(directory, expected_sha256)
    info = directory.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid not in {0, os.geteuid()}
        or info.st_mode & 0o022
    ):
        raise ValueError("non-writable service bundle directory required")
    names = {path.name for path in directory.iterdir()}
    if names != set(SERVICE_COMMANDS) | {"bundle.json"}:
        raise ValueError("exact service bundle files required")
    raw = _bundle_bytes(directory / "bundle.json")
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("service bundle manifest changed")
    value = json.loads(raw)
    if value.get("contract") != BUNDLE_CONTRACT or set(value.get("units", {})) != set(
        SERVICE_COMMANDS
    ):
        raise ValueError("invalid service bundle contract")
    for name, digest in value["units"].items():
        if hashlib.sha256(_bundle_bytes(directory / name)).hexdigest() != digest:
            raise ValueError("service unit changed")
    for executable in value.get("executables", {}).values():
        path, digest = _executable(executable["path"])
        if path != executable["path"] or digest != executable["sha256"]:
            raise ValueError("deployment executable changed")
    checked = load(Path(value["config_file"]), "check")
    if (
        checked["deployment_id"] != value["deployment_id"]
        or checked["release"]["manifest_sha256"] != value["release_manifest_sha256"]
    ):
        raise ValueError("deployment configuration changed")
    return {
        "contract": BUNDLE_CONTRACT,
        "bundle_sha256": expected_sha256,
        "deployment_id": value["deployment_id"],
        "units_verified": len(value["units"]),
        "database_contacted": False,
        "cluster_contacted": False,
    }


def service_bundle_files(directory: Path, expected_sha256: str):
    verify_service_bundle(directory, expected_sha256)
    value = json.loads(_bundle_bytes(Path(directory) / "bundle.json"))
    if value["contract"] == BUNDLE_CONTRACT:
        return set(SERVICE_COMMANDS) | {"bundle.json"}
    from gpu_platform.entrypoints.deployment_accounts import isolated_bundle_files

    return isolated_bundle_files(directory, expected_sha256)


def remove_service_bundle(directory: Path, expected_sha256: str):
    result = verify_service_bundle(directory, expected_sha256)
    files = service_bundle_files(directory, expected_sha256)
    for name in sorted(files):
        (directory / name).unlink()
    directory.rmdir()
    return {**result, "removed_files": len(files), "data_removed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    manifest = subparsers.add_parser("manifest")
    manifest.add_argument("--wheel-dir", type=Path, required=True)
    manifest.add_argument(
        "--target-python-version",
        help="Declared Python 3.12 patch version; requires target-architecture, not runtime proof",
    )
    manifest.add_argument(
        "--target-architecture",
        help="Declared x86_64 or aarch64 target; requires target-python-version, not runtime proof",
    )
    plan = subparsers.add_parser("plan")
    plan.add_argument("--config", type=Path, required=True)
    preflight = subparsers.add_parser("preflight")
    preflight.add_argument("--config", type=Path, required=True)
    preflight.add_argument(
        "--process", choices=sorted(set(PROCESS_ROLES) - {"migration"}), required=True
    )
    bundle = subparsers.add_parser("service-bundle")
    bundle.add_argument("--config", type=Path, required=True)
    bundle.add_argument("--bin-dir", type=Path, required=True)
    bundle.add_argument("--output", type=Path, required=True)
    bundle.add_argument("--service-user", required=True)
    account_plan = subparsers.add_parser("service-account-plan")
    account_plan.add_argument("--config", type=Path, required=True)
    account_plan.add_argument("--bin-dir", type=Path, required=True)
    account_plan.add_argument("--accounts", type=Path, required=True)
    isolated_bundle = subparsers.add_parser("isolated-service-bundle")
    isolated_bundle.add_argument("--config", type=Path, required=True)
    isolated_bundle.add_argument("--bin-dir", type=Path, required=True)
    isolated_bundle.add_argument("--output", type=Path, required=True)
    isolated_bundle.add_argument("--accounts", type=Path, required=True)
    acceptance_plan_parser = subparsers.add_parser("acceptance-plan")
    acceptance_plan_parser.add_argument("--spec", type=Path, required=True)
    acceptance_plan_parser.add_argument("--gates", type=Path, required=True)
    acceptance_bundle_parser = subparsers.add_parser("acceptance-bundle")
    acceptance_bundle_parser.add_argument("--spec", type=Path, required=True)
    acceptance_bundle_parser.add_argument("--gates", type=Path, required=True)
    acceptance_bundle_parser.add_argument("--output", type=Path, required=True)
    verify_acceptance_parser = subparsers.add_parser("verify-acceptance-bundle")
    verify_acceptance_parser.add_argument("--directory", type=Path, required=True)
    verify_acceptance_parser.add_argument("--bundle-sha256", required=True)
    restore_plan_parser = subparsers.add_parser("restore-quarantine-plan")
    restore_plan_parser.add_argument("--backup", type=Path, required=True)
    restore_plan_parser.add_argument("--current", type=Path, required=True)
    restore_bundle_parser = subparsers.add_parser("restore-quarantine-bundle")
    restore_bundle_parser.add_argument("--backup", type=Path, required=True)
    restore_bundle_parser.add_argument("--current", type=Path, required=True)
    restore_bundle_parser.add_argument("--output", type=Path, required=True)
    verify_restore_parser = subparsers.add_parser("verify-restore-quarantine-bundle")
    verify_restore_parser.add_argument("--directory", type=Path, required=True)
    verify_restore_parser.add_argument("--bundle-sha256", required=True)
    restore_gate_parser = subparsers.add_parser("restore-process-gate")
    restore_gate_parser.add_argument("--directory", type=Path, required=True)
    restore_gate_parser.add_argument("--bundle-sha256", required=True)
    restore_gate_parser.add_argument(
        "--process", choices=sorted(set(PROCESS_ROLES) - {"migration"}), required=True
    )
    database_snapshot_parser = subparsers.add_parser("restore-database-snapshot")
    database_snapshot_parser.add_argument("--database-credential", type=Path, required=True)
    database_snapshot_parser.add_argument("--output", type=Path, required=True)
    database_snapshot_parser.add_argument("--require-populated-graph", action="store_true")
    verify_database_parser = subparsers.add_parser("verify-restored-database")
    verify_database_parser.add_argument("--database-credential", type=Path, required=True)
    verify_database_parser.add_argument("--snapshot", type=Path, required=True)
    verify_database_parser.add_argument("--snapshot-sha256", required=True)
    archive_audit_parser = subparsers.add_parser("verify-restored-observation-archive")
    archive_audit_parser.add_argument("--database-credential", type=Path, required=True)
    archive_audit_parser.add_argument("--snapshot", type=Path, required=True)
    archive_audit_parser.add_argument("--snapshot-sha256", required=True)
    archive_audit_parser.add_argument("--archive-root", type=Path, required=True)
    archive_audit_parser.add_argument("--store-id", required=True)
    archive_audit_parser.add_argument("--max-objects", type=int, default=10000)
    upgrade_snapshot_parser = subparsers.add_parser("restore-database-upgrade-snapshot")
    upgrade_snapshot_parser.add_argument("--database-credential", type=Path, required=True)
    upgrade_snapshot_parser.add_argument("--output", type=Path, required=True)
    upgrade_snapshot_parser.add_argument(
        "--source-schema-version", type=int, choices=(53, 62, 66), default=53
    )
    verify_upgrade_parser = subparsers.add_parser("verify-restored-database-upgrade")
    verify_upgrade_parser.add_argument("--database-credential", type=Path, required=True)
    verify_upgrade_parser.add_argument("--snapshot", type=Path, required=True)
    verify_upgrade_parser.add_argument("--snapshot-sha256", required=True)
    for name in (
        "restore-reconciliation-bundle",
        "verify-restore-reconciliation-bundle",
        "restore-reconciliation-process-gate",
    ):
        reconciliation_parser = subparsers.add_parser(name)
        reconciliation_parser.add_argument("--quarantine-directory", type=Path, required=True)
        reconciliation_parser.add_argument("--quarantine-sha256", required=True)
        reconciliation_parser.add_argument("--database-credential", type=Path, required=True)
        reconciliation_parser.add_argument("--database-snapshot", type=Path, required=True)
        reconciliation_parser.add_argument("--database-snapshot-sha256", required=True)
        if name == "restore-reconciliation-bundle":
            reconciliation_parser.add_argument("--output", type=Path, required=True)
        else:
            reconciliation_parser.add_argument("--directory", type=Path, required=True)
            reconciliation_parser.add_argument("--bundle-sha256", required=True)
        if name == "restore-reconciliation-process-gate":
            reconciliation_parser.add_argument(
                "--process",
                choices=sorted(set(PROCESS_ROLES) - {"migration"}),
                required=True,
            )
    disposition_inventory_parser = subparsers.add_parser("restore-disposition-inventory")
    disposition_inventory_parser.add_argument(
        "--reconciliation-directory", type=Path, required=True
    )
    disposition_inventory_parser.add_argument("--reconciliation-sha256", required=True)
    disposition_inventory_parser.add_argument("--database-credential", type=Path, required=True)
    disposition_inventory_parser.add_argument("--output", type=Path, required=True)
    for name in (
        "restore-disposition-bundle",
        "verify-restore-disposition-bundle",
        "restore-disposition-process-gate",
    ):
        disposition_parser = subparsers.add_parser(name)
        disposition_parser.add_argument("--quarantine-directory", type=Path, required=True)
        disposition_parser.add_argument("--quarantine-sha256", required=True)
        disposition_parser.add_argument("--reconciliation-directory", type=Path, required=True)
        disposition_parser.add_argument("--reconciliation-sha256", required=True)
        disposition_parser.add_argument("--database-credential", type=Path, required=True)
        disposition_parser.add_argument("--inventory", type=Path, required=True)
        disposition_parser.add_argument("--inventory-sha256", required=True)
        disposition_parser.add_argument("--restore-binding", type=Path, required=True)
        disposition_parser.add_argument("--risk-disposition", type=Path, required=True)
        if name == "restore-disposition-bundle":
            disposition_parser.add_argument("--output", type=Path, required=True)
        else:
            disposition_parser.add_argument("--directory", type=Path, required=True)
            disposition_parser.add_argument("--bundle-sha256", required=True)
        if name == "restore-disposition-process-gate":
            disposition_parser.add_argument(
                "--process",
                choices=sorted(set(PROCESS_ROLES) - {"migration"}),
                required=True,
            )
    for name in (
        "restore-execution-observation-bundle",
        "verify-restore-execution-observation-bundle",
        "restore-execution-observation-process-gate",
    ):
        observation_parser = subparsers.add_parser(name)
        observation_parser.add_argument("--quarantine-directory", type=Path, required=True)
        observation_parser.add_argument("--quarantine-sha256", required=True)
        observation_parser.add_argument("--reconciliation-directory", type=Path, required=True)
        observation_parser.add_argument("--reconciliation-sha256", required=True)
        observation_parser.add_argument("--database-credential", type=Path, required=True)
        observation_parser.add_argument("--inventory", type=Path, required=True)
        observation_parser.add_argument("--inventory-sha256", required=True)
        observation_parser.add_argument("--restore-binding", type=Path, required=True)
        observation_parser.add_argument("--risk-disposition", type=Path, required=True)
        observation_parser.add_argument("--disposition-directory", type=Path, required=True)
        observation_parser.add_argument("--disposition-sha256", required=True)
        observation_parser.add_argument("--observation-directory", type=Path, required=True)
        observation_parser.add_argument("--observation-sha256", required=True)
        if name == "restore-execution-observation-bundle":
            observation_parser.add_argument("--output", type=Path, required=True)
        else:
            observation_parser.add_argument("--directory", type=Path, required=True)
            observation_parser.add_argument("--bundle-sha256", required=True)
        if name == "restore-execution-observation-process-gate":
            observation_parser.add_argument(
                "--process",
                choices=sorted(set(PROCESS_ROLES) - {"migration"}),
                required=True,
            )
    for name in (
        "restore-external-artifact-bundle",
        "verify-restore-external-artifact-bundle",
        "restore-external-artifact-process-gate",
    ):
        artifact_parser = subparsers.add_parser(name)
        artifact_parser.add_argument("--quarantine-directory", type=Path, required=True)
        artifact_parser.add_argument("--quarantine-sha256", required=True)
        artifact_parser.add_argument("--reconciliation-directory", type=Path, required=True)
        artifact_parser.add_argument("--reconciliation-sha256", required=True)
        artifact_parser.add_argument("--database-credential", type=Path, required=True)
        artifact_parser.add_argument("--inventory", type=Path, required=True)
        artifact_parser.add_argument("--inventory-sha256", required=True)
        artifact_parser.add_argument("--restore-binding", type=Path, required=True)
        artifact_parser.add_argument("--risk-disposition", type=Path, required=True)
        artifact_parser.add_argument("--disposition-directory", type=Path, required=True)
        artifact_parser.add_argument("--disposition-sha256", required=True)
        artifact_parser.add_argument("--observation-directory", type=Path, required=True)
        artifact_parser.add_argument("--observation-sha256", required=True)
        artifact_parser.add_argument("--observation-bundle-directory", type=Path, required=True)
        artifact_parser.add_argument("--observation-bundle-sha256", required=True)
        artifact_parser.add_argument("--restored-artifact-catalog", type=Path, required=True)
        artifact_parser.add_argument("--restored-artifact-catalog-sha256", required=True)
        if name == "restore-external-artifact-bundle":
            artifact_parser.add_argument("--output", type=Path, required=True)
        else:
            artifact_parser.add_argument("--directory", type=Path, required=True)
            artifact_parser.add_argument("--bundle-sha256", required=True)
        if name == "restore-external-artifact-process-gate":
            artifact_parser.add_argument(
                "--process",
                choices=sorted(set(PROCESS_ROLES) - {"migration"}),
                required=True,
            )
    verify = subparsers.add_parser("verify-service-bundle")
    verify.add_argument("--directory", type=Path, required=True)
    verify.add_argument("--bundle-sha256", required=True)
    remove = subparsers.add_parser("remove-service-bundle")
    remove.add_argument("--directory", type=Path, required=True)
    remove.add_argument("--bundle-sha256", required=True)
    initialize = subparsers.add_parser("init-install-root")
    initialize.add_argument("--root", type=Path, required=True)
    initialize.add_argument("--directory", type=Path, required=True)
    initialize.add_argument("--bundle-sha256", required=True)
    install = subparsers.add_parser("install-release")
    install.add_argument("--root", type=Path, required=True)
    install.add_argument("--directory", type=Path, required=True)
    install.add_argument("--bundle-sha256", required=True)
    install.add_argument("--operation-id", required=True)
    activate = subparsers.add_parser("activate-release")
    activate.add_argument("--root", type=Path, required=True)
    activate.add_argument("--bundle-sha256", required=True)
    activate.add_argument("--expected-current", required=True)
    activate.add_argument("--operation-id", required=True)
    rollback = subparsers.add_parser("rollback-release")
    rollback.add_argument("--root", type=Path, required=True)
    rollback.add_argument("--bundle-sha256", required=True)
    rollback.add_argument("--expected-current", required=True)
    rollback.add_argument("--operation-id", required=True)
    status = subparsers.add_parser("install-status")
    status.add_argument("--root", type=Path, required=True)
    recover = subparsers.add_parser("recover-install-root")
    recover.add_argument("--root", type=Path, required=True)
    remove_release_parser = subparsers.add_parser("remove-release")
    remove_release_parser.add_argument("--root", type=Path, required=True)
    remove_release_parser.add_argument("--bundle-sha256", required=True)
    remove_release_parser.add_argument("--operation-id", required=True)
    host_plan = subparsers.add_parser("host-install-plan")
    host_plan.add_argument("--directory", type=Path, required=True)
    host_plan.add_argument("--bundle-sha256", required=True)
    host_plan.add_argument("--target-root", type=Path, required=True)
    host_init = subparsers.add_parser("init-host-install-root")
    host_init.add_argument("--target-root", type=Path, required=True)
    host_init.add_argument("--deployment-id", required=True)
    host_init.add_argument("--execute", action="store_true")
    host_apply = subparsers.add_parser("apply-host-release")
    host_apply.add_argument("--target-root", type=Path, required=True)
    host_apply.add_argument("--directory", type=Path, required=True)
    host_apply.add_argument("--bundle-sha256", required=True)
    host_apply.add_argument("--expected-current", required=True)
    host_apply.add_argument("--operation-id", required=True)
    host_apply.add_argument("--execute", action="store_true")
    host_recover = subparsers.add_parser("recover-host-install")
    host_recover.add_argument("--target-root", type=Path, required=True)
    host_recover.add_argument("--execute", action="store_true")
    host_status = subparsers.add_parser("host-install-status")
    host_status.add_argument("--target-root", type=Path, required=True)
    service_plan = subparsers.add_parser("service-reconcile-plan")
    service_plan.add_argument("--target-root", type=Path, required=True)
    service_apply = subparsers.add_parser("reconcile-host-services")
    service_apply.add_argument("--target-root", type=Path, required=True)
    service_apply.add_argument("--expected-current", required=True)
    service_apply.add_argument("--operation-id", required=True)
    service_apply.add_argument("--execute", action="store_true")
    service_recover = subparsers.add_parser("recover-host-services")
    service_recover.add_argument("--target-root", type=Path, required=True)
    service_recover.add_argument("--execute", action="store_true")
    service_status = subparsers.add_parser("host-service-status")
    service_status.add_argument("--target-root", type=Path, required=True)
    health_plan = subparsers.add_parser("api-health-acceptance-plan")
    health_plan.add_argument("--target-root", type=Path, required=True)
    health_plan.add_argument("--config", type=Path, required=True)
    health_accept = subparsers.add_parser("accept-api-health")
    health_accept.add_argument("--target-root", type=Path, required=True)
    health_accept.add_argument("--config", type=Path, required=True)
    health_accept.add_argument("--expected-current", required=True)
    health_accept.add_argument("--operation-id", required=True)
    health_accept.add_argument("--execute", action="store_true")
    health_recover = subparsers.add_parser("recover-api-health")
    health_recover.add_argument("--target-root", type=Path, required=True)
    health_recover.add_argument("--config", type=Path, required=True)
    health_recover.add_argument("--execute", action="store_true")
    health_status = subparsers.add_parser("api-health-status")
    health_status.add_argument("--target-root", type=Path, required=True)
    health_status.add_argument("--config", type=Path, required=True)
    for name in ("journal-acceptance-plan", "journal-acceptance-bundle"):
        journal_parser = subparsers.add_parser(name)
        journal_parser.add_argument("--target-root", type=Path, required=True)
        journal_parser.add_argument("--config", type=Path, required=True)
        journal_parser.add_argument("--directory", type=Path, required=True)
        journal_parser.add_argument("--service-bundle-sha256", required=True)
        journal_parser.add_argument("--policy", type=Path, required=True)
        journal_parser.add_argument("--journal-export", type=Path, required=True)
        journal_parser.add_argument("--disk-full-observation", type=Path, required=True)
        if name == "journal-acceptance-bundle":
            journal_parser.add_argument("--output", type=Path, required=True)
    verify_journal_parser = subparsers.add_parser("verify-journal-acceptance-bundle")
    verify_journal_parser.add_argument("--directory", type=Path, required=True)
    verify_journal_parser.add_argument("--bundle-sha256", required=True)
    for name in ("backup-custody-plan", "backup-custody-bundle"):
        backup_parser = subparsers.add_parser(name)
        backup_parser.add_argument("--spec", type=Path, required=True)
        if name == "backup-custody-bundle":
            backup_parser.add_argument("--output", type=Path, required=True)
    verify_backup_parser = subparsers.add_parser("verify-backup-custody-bundle")
    verify_backup_parser.add_argument("--directory", type=Path, required=True)
    verify_backup_parser.add_argument("--bundle-sha256", required=True)
    capture_parser = subparsers.add_parser("capture-database-backup")
    capture_parser.add_argument("--database-credential", type=Path, required=True)
    capture_parser.add_argument("--pg-bin", type=Path, required=True)
    capture_parser.add_argument("--output", type=Path, required=True)
    capture_parser.add_argument(
        "--source-schema-version", type=int, choices=(62, 66, 67, SCHEMA_VERSION), required=True
    )
    capture_parser.add_argument("--profile", choices=("pilot", "local"), default="pilot")
    capture_parser.add_argument("--max-dump-bytes", type=int, default=1024**3)
    capture_parser.add_argument("--timeout-seconds", type=int, default=300)
    verify_capture_parser = subparsers.add_parser("verify-database-backup")
    verify_capture_parser.add_argument("--directory", type=Path, required=True)
    verify_capture_parser.add_argument("--bundle-sha256", required=True)
    for name in ("restore-drill-handoff-plan", "restore-drill-handoff-bundle"):
        drill_parser = subparsers.add_parser(name)
        drill_parser.add_argument("--custody-directory", type=Path, required=True)
        drill_parser.add_argument("--custody-sha256", required=True)
        drill_parser.add_argument("--quarantine-directory", type=Path, required=True)
        drill_parser.add_argument("--quarantine-sha256", required=True)
        drill_parser.add_argument("--candidate-credential", type=Path, required=True)
        if name == "restore-drill-handoff-bundle":
            drill_parser.add_argument("--output", type=Path, required=True)
    verify_drill_parser = subparsers.add_parser("verify-restore-drill-handoff-bundle")
    verify_drill_parser.add_argument("--directory", type=Path, required=True)
    verify_drill_parser.add_argument("--bundle-sha256", required=True)
    args = parser.parse_args()
    try:
        if args.command == "manifest":
            result = wheel_manifest(
                args.wheel_dir,
                target_python_version=args.target_python_version,
                target_architecture=args.target_architecture,
            )
        elif args.command == "plan":
            result = deployment_plan(args.config)
        elif args.command == "preflight":
            result = process_preflight(args.config, args.process)
        elif args.command == "service-bundle":
            result = service_bundle(args.config, args.bin_dir, args.output, args.service_user)
        elif args.command in {"service-account-plan", "isolated-service-bundle"}:
            from gpu_platform.entrypoints.deployment_accounts import (
                isolated_service_bundle,
                service_account_plan,
            )

            if args.command == "service-account-plan":
                result = service_account_plan(args.config, args.bin_dir, args.accounts)
            else:
                result = isolated_service_bundle(
                    args.config,
                    args.bin_dir,
                    args.output,
                    args.accounts,
                )
        elif args.command in {
            "acceptance-plan",
            "acceptance-bundle",
            "verify-acceptance-bundle",
        }:
            from gpu_platform.entrypoints.release_acceptance import (
                acceptance_bundle,
                acceptance_plan,
                verify_acceptance_bundle,
            )

            if args.command == "acceptance-plan":
                result = acceptance_plan(args.spec, args.gates)
            elif args.command == "acceptance-bundle":
                result = acceptance_bundle(args.spec, args.gates, args.output)
            else:
                result = verify_acceptance_bundle(args.directory, args.bundle_sha256)
        elif args.command in {
            "restore-quarantine-plan",
            "restore-quarantine-bundle",
            "verify-restore-quarantine-bundle",
            "restore-process-gate",
        }:
            from gpu_platform.entrypoints.restore_quarantine import (
                restore_process_gate,
                restore_quarantine_bundle,
                restore_quarantine_plan,
                verify_restore_quarantine_bundle,
            )

            if args.command == "restore-quarantine-plan":
                result = restore_quarantine_plan(args.backup, args.current)
            elif args.command == "restore-quarantine-bundle":
                result = restore_quarantine_bundle(args.backup, args.current, args.output)
            elif args.command == "verify-restore-quarantine-bundle":
                result = verify_restore_quarantine_bundle(args.directory, args.bundle_sha256)
            else:
                result = restore_process_gate(args.directory, args.bundle_sha256, args.process)
        elif args.command == "verify-restored-observation-archive":
            from gpu_platform.entrypoints.restore_observation_archive import (
                verify_restored_observation_archive,
            )

            result = verify_restored_observation_archive(
                args.database_credential,
                args.snapshot,
                args.snapshot_sha256,
                args.archive_root,
                args.store_id,
                max_objects=args.max_objects,
            )
        elif args.command in {"restore-database-snapshot", "verify-restored-database"}:
            from gpu_platform.entrypoints.restore_database_audit import (
                database_snapshot,
                verify_restored_database,
            )

            if args.command == "restore-database-snapshot":
                result = database_snapshot(
                    args.database_credential,
                    args.output,
                    require_populated_graph=args.require_populated_graph,
                )
            else:
                result = verify_restored_database(
                    args.database_credential, args.snapshot, args.snapshot_sha256
                )
        elif args.command in {
            "restore-database-upgrade-snapshot",
            "verify-restored-database-upgrade",
        }:
            from gpu_platform.entrypoints.restore_database_upgrade import (
                historical_database_snapshot,
                verify_upgraded_database,
            )

            if args.command == "restore-database-upgrade-snapshot":
                result = historical_database_snapshot(
                    args.database_credential,
                    args.output,
                    source_schema_version=args.source_schema_version,
                )
            else:
                result = verify_upgraded_database(
                    args.database_credential, args.snapshot, args.snapshot_sha256
                )
        elif args.command in {
            "restore-reconciliation-bundle",
            "verify-restore-reconciliation-bundle",
            "restore-reconciliation-process-gate",
        }:
            from gpu_platform.entrypoints.restore_reconciliation import (
                restore_reconciliation_bundle,
                restore_reconciliation_process_gate,
                verify_restore_reconciliation_bundle,
            )

            common = (
                args.quarantine_directory,
                args.quarantine_sha256,
                args.database_credential,
                args.database_snapshot,
                args.database_snapshot_sha256,
            )
            if args.command == "restore-reconciliation-bundle":
                result = restore_reconciliation_bundle(*common, args.output)
            elif args.command == "verify-restore-reconciliation-bundle":
                result = verify_restore_reconciliation_bundle(
                    *common, args.directory, args.bundle_sha256
                )
            else:
                result = restore_reconciliation_process_gate(
                    *common,
                    args.directory,
                    args.bundle_sha256,
                    process=args.process,
                )
        elif args.command in {
            "restore-disposition-inventory",
            "restore-disposition-bundle",
            "verify-restore-disposition-bundle",
            "restore-disposition-process-gate",
        }:
            from gpu_platform.entrypoints.restore_disposition import (
                restore_disposition_bundle,
                restore_disposition_inventory,
                restore_disposition_process_gate,
                verify_restore_disposition_bundle,
            )

            if args.command == "restore-disposition-inventory":
                result = restore_disposition_inventory(
                    args.reconciliation_directory,
                    args.reconciliation_sha256,
                    args.database_credential,
                    args.output,
                )
            else:
                disposition_common = (
                    args.quarantine_directory,
                    args.quarantine_sha256,
                    args.reconciliation_directory,
                    args.reconciliation_sha256,
                    args.database_credential,
                    args.inventory,
                    args.inventory_sha256,
                    args.restore_binding,
                    args.risk_disposition,
                )
                if args.command == "restore-disposition-bundle":
                    result = restore_disposition_bundle(*disposition_common, output=args.output)
                elif args.command == "verify-restore-disposition-bundle":
                    result = verify_restore_disposition_bundle(
                        *disposition_common,
                        directory=args.directory,
                        expected_sha256=args.bundle_sha256,
                    )
                else:
                    result = restore_disposition_process_gate(
                        *disposition_common,
                        process=args.process,
                        directory=args.directory,
                        expected_sha256=args.bundle_sha256,
                    )
        elif args.command in {
            "restore-execution-observation-bundle",
            "verify-restore-execution-observation-bundle",
            "restore-execution-observation-process-gate",
        }:
            from gpu_platform.entrypoints.restore_execution_observation import (
                restore_execution_observation_bundle,
                restore_execution_observation_process_gate,
                verify_restore_execution_observation_bundle,
            )

            observation_common = (
                args.quarantine_directory,
                args.quarantine_sha256,
                args.reconciliation_directory,
                args.reconciliation_sha256,
                args.database_credential,
                args.inventory,
                args.inventory_sha256,
                args.restore_binding,
                args.risk_disposition,
            )
            observation_keywords = {
                "disposition_directory": args.disposition_directory,
                "disposition_sha256": args.disposition_sha256,
                "observation_directory": args.observation_directory,
                "observation_sha256": args.observation_sha256,
            }
            if args.command == "restore-execution-observation-bundle":
                result = restore_execution_observation_bundle(
                    *observation_common, **observation_keywords, output=args.output
                )
            elif args.command == "verify-restore-execution-observation-bundle":
                result = verify_restore_execution_observation_bundle(
                    *observation_common,
                    **observation_keywords,
                    directory=args.directory,
                    expected_sha256=args.bundle_sha256,
                )
            else:
                result = restore_execution_observation_process_gate(
                    *observation_common,
                    **observation_keywords,
                    process=args.process,
                    directory=args.directory,
                    expected_sha256=args.bundle_sha256,
                )
        elif args.command in {
            "restore-external-artifact-bundle",
            "verify-restore-external-artifact-bundle",
            "restore-external-artifact-process-gate",
        }:
            from gpu_platform.entrypoints.restore_external_artifacts import (
                restore_external_artifact_bundle,
                restore_external_artifact_process_gate,
                verify_restore_external_artifact_bundle,
            )

            artifact_common = (
                args.quarantine_directory,
                args.quarantine_sha256,
                args.reconciliation_directory,
                args.reconciliation_sha256,
                args.database_credential,
                args.inventory,
                args.inventory_sha256,
                args.restore_binding,
                args.risk_disposition,
            )
            artifact_keywords = {
                "disposition_directory": args.disposition_directory,
                "disposition_sha256": args.disposition_sha256,
                "observation_directory": args.observation_directory,
                "observation_sha256": args.observation_sha256,
                "observation_bundle_directory": args.observation_bundle_directory,
                "observation_bundle_sha256": args.observation_bundle_sha256,
                "restored_catalog": args.restored_artifact_catalog,
                "restored_catalog_sha256": args.restored_artifact_catalog_sha256,
            }
            if args.command == "restore-external-artifact-bundle":
                result = restore_external_artifact_bundle(
                    *artifact_common, **artifact_keywords, output=args.output
                )
            elif args.command == "verify-restore-external-artifact-bundle":
                result = verify_restore_external_artifact_bundle(
                    *artifact_common,
                    **artifact_keywords,
                    directory=args.directory,
                    expected_sha256=args.bundle_sha256,
                )
            else:
                result = restore_external_artifact_process_gate(
                    *artifact_common,
                    **artifact_keywords,
                    process=args.process,
                    directory=args.directory,
                    expected_sha256=args.bundle_sha256,
                )
        elif args.command in {
            "host-install-plan",
            "init-host-install-root",
            "apply-host-release",
            "recover-host-install",
            "host-install-status",
        }:
            from gpu_platform.entrypoints.deployment_host import (
                apply_host_release,
                host_install_plan,
                host_install_status,
                initialize_host_install_root,
                recover_host_install,
            )

            if args.command == "host-install-plan":
                result = host_install_plan(args.directory, args.bundle_sha256, args.target_root)
            elif args.command == "init-host-install-root":
                result = initialize_host_install_root(
                    args.target_root, args.deployment_id, execute=args.execute
                )
            elif args.command == "apply-host-release":
                expected = None if args.expected_current == "none" else args.expected_current
                result = apply_host_release(
                    args.target_root,
                    args.directory,
                    args.bundle_sha256,
                    expected,
                    args.operation_id,
                    execute=args.execute,
                )
            elif args.command == "recover-host-install":
                result = recover_host_install(args.target_root, execute=args.execute)
            else:
                result = host_install_status(args.target_root)
        elif args.command in {
            "service-reconcile-plan",
            "reconcile-host-services",
            "recover-host-services",
            "host-service-status",
        }:
            from gpu_platform.entrypoints.deployment_services import (
                SystemctlManager,
                host_service_status,
                reconcile_host_services,
                recover_host_services,
                service_reconcile_plan,
            )

            if args.command == "service-reconcile-plan":
                result = service_reconcile_plan(args.target_root)
            elif args.command == "host-service-status":
                result = host_service_status(args.target_root)
            else:
                if args.target_root != Path("/"):
                    raise ValueError("CLI service reconciliation requires real host root")
                manager = SystemctlManager()
                if args.command == "reconcile-host-services":
                    expected = None if args.expected_current == "none" else args.expected_current
                    result = reconcile_host_services(
                        args.target_root,
                        expected,
                        args.operation_id,
                        manager,
                        execute=args.execute,
                    )
                else:
                    result = recover_host_services(args.target_root, manager, execute=args.execute)
        elif args.command in {
            "api-health-acceptance-plan",
            "accept-api-health",
            "recover-api-health",
            "api-health-status",
        }:
            from gpu_platform.entrypoints.deployment_health import (
                PinnedTLSAPIHealthProbe,
                accept_api_health,
                api_health_acceptance_plan,
                api_health_status,
                recover_api_health,
            )

            if args.command == "api-health-acceptance-plan":
                result = api_health_acceptance_plan(args.target_root, args.config)
            elif args.command == "api-health-status":
                result = api_health_status(args.target_root, args.config)
            else:
                if args.target_root != Path("/"):
                    raise ValueError("CLI API health acceptance requires real host root")
                checked = load(args.config, "api")
                probe = PinnedTLSAPIHealthProbe(checked)
                if args.command == "accept-api-health":
                    expected = None if args.expected_current == "none" else args.expected_current
                    result = accept_api_health(
                        args.target_root,
                        args.config,
                        expected,
                        args.operation_id,
                        probe,
                        execute=args.execute,
                    )
                else:
                    result = recover_api_health(
                        args.target_root, args.config, probe, execute=args.execute
                    )
        elif args.command in {
            "journal-acceptance-plan",
            "journal-acceptance-bundle",
            "verify-journal-acceptance-bundle",
        }:
            from gpu_platform.entrypoints.deployment_journal import (
                journal_acceptance_bundle,
                journal_acceptance_plan,
                verify_journal_acceptance_bundle,
            )

            if args.command == "verify-journal-acceptance-bundle":
                result = verify_journal_acceptance_bundle(args.directory, args.bundle_sha256)
            else:
                values = (
                    args.target_root,
                    args.config,
                    args.directory,
                    args.service_bundle_sha256,
                    args.policy,
                    args.journal_export,
                    args.disk_full_observation,
                )
                if args.command == "journal-acceptance-plan":
                    result = journal_acceptance_plan(*values)
                else:
                    result = journal_acceptance_bundle(*values, args.output)
        elif args.command in {"capture-database-backup", "verify-database-backup"}:
            from gpu_platform.entrypoints.database_backup_capture import (
                capture_database_backup,
                verify_database_backup,
            )

            if args.command == "capture-database-backup":
                result = capture_database_backup(
                    args.database_credential,
                    args.pg_bin,
                    args.output,
                    source_schema_version=args.source_schema_version,
                    profile=args.profile,
                    max_dump_bytes=args.max_dump_bytes,
                    timeout_seconds=args.timeout_seconds,
                )
            else:
                result = verify_database_backup(args.directory, args.bundle_sha256)
        elif args.command in {
            "backup-custody-plan",
            "backup-custody-bundle",
            "verify-backup-custody-bundle",
        }:
            from gpu_platform.entrypoints.deployment_backup import (
                backup_custody_bundle,
                backup_custody_plan,
                verify_backup_custody_bundle,
            )

            if args.command == "backup-custody-plan":
                result = backup_custody_plan(args.spec)
            elif args.command == "backup-custody-bundle":
                result = backup_custody_bundle(args.spec, args.output)
            else:
                result = verify_backup_custody_bundle(args.directory, args.bundle_sha256)
        elif args.command in {
            "restore-drill-handoff-plan",
            "restore-drill-handoff-bundle",
            "verify-restore-drill-handoff-bundle",
        }:
            from gpu_platform.entrypoints.deployment_restore_drill import (
                restore_drill_handoff_bundle,
                restore_drill_handoff_plan,
                verify_restore_drill_handoff_bundle,
            )

            if args.command == "verify-restore-drill-handoff-bundle":
                result = verify_restore_drill_handoff_bundle(args.directory, args.bundle_sha256)
            else:
                drill_values = (
                    args.custody_directory,
                    args.custody_sha256,
                    args.quarantine_directory,
                    args.quarantine_sha256,
                    args.candidate_credential,
                )
                if args.command == "restore-drill-handoff-plan":
                    result = restore_drill_handoff_plan(*drill_values)
                else:
                    result = restore_drill_handoff_bundle(*drill_values, args.output)
        elif args.command == "verify-service-bundle":
            result = verify_service_bundle(args.directory, args.bundle_sha256)
        elif args.command == "remove-service-bundle":
            result = remove_service_bundle(args.directory, args.bundle_sha256)
        else:
            from gpu_platform.entrypoints.deployment_store import (
                activate_release,
                initialize_install_root,
                install_release,
                install_status,
                recover_install_root,
                remove_release,
            )

            if args.command == "init-install-root":
                result = initialize_install_root(args.root, args.directory, args.bundle_sha256)
            elif args.command == "install-release":
                result = install_release(
                    args.root,
                    args.directory,
                    args.bundle_sha256,
                    args.operation_id,
                )
            elif args.command in {"activate-release", "rollback-release"}:
                expected = None if args.expected_current == "none" else args.expected_current
                result = activate_release(
                    args.root,
                    args.bundle_sha256,
                    expected,
                    args.operation_id,
                    rollback=args.command == "rollback-release",
                )
            elif args.command == "install-status":
                result = install_status(args.root)
            elif args.command == "recover-install-root":
                result = recover_install_root(args.root)
            else:
                result = remove_release(args.root, args.bundle_sha256, args.operation_id)
    except Exception as error:
        parser.error(type(error).__name__ + ": deployment planning failed")
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
