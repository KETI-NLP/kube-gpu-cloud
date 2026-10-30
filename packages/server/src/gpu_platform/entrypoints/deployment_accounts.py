"""Offline process-account and systemd credential bundle; no host mutation."""

import copy
import hashlib
import json
import os
import re
import stat
from pathlib import Path
from uuid import UUID

from gpu_platform.entrypoints.deployment import (
    EXECUTABLES,
    SAFE_USER,
    SERVICE_COMMANDS,
    _bundle_bytes,
    _executable,
    _safe_path,
    _write_new,
)
from gpu_platform.entrypoints.deployment_config import (
    MAX_CONFIG,
    PROCESS_ROLES,
    _json,
    _private_bytes,
    load,
)

ACCOUNT_CONTRACT = "gpu-platform-service-accounts/v1"
ISOLATED_BUNDLE_CONTRACT = "gpu-platform-systemd-bundle/v2"
CREDENTIAL_SOURCES_CONTRACT = "gpu-platform-credential-sources/v1"
RUNTIME_PROCESSES = tuple(SERVICE_COMMANDS.values())
UNIT_BY_PROCESS = {process: unit for unit, process in SERVICE_COMMANDS.items()}
SAFE_FILE = re.compile(r"[A-Za-z0-9_.-]{1,200}")
SAFE_CREDENTIAL = re.compile(r"[A-Za-z0-9_.-]{1,120}")


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n"


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _account_spec(path):
    value = _json(_private_bytes(_safe_path(path), MAX_CONFIG))
    if (
        not isinstance(value, dict)
        or set(value) != {"contract", "accounts"}
        or value["contract"] != ACCOUNT_CONTRACT
        or not isinstance(value["accounts"], dict)
        or set(value["accounts"]) != set(RUNTIME_PROCESSES)
    ):
        raise ValueError("exact service-account contract required")
    accounts = value["accounts"]
    if (
        any(
            not isinstance(user, str) or SAFE_USER.fullmatch(user) is None
            for user in accounts.values()
        )
        or len(set(accounts.values())) != len(accounts)
        or set(accounts.values()) & {"root", "nobody"}
    ):
        raise ValueError("four distinct unprivileged service accounts required")
    return {process: accounts[process] for process in RUNTIME_PROCESSES}


def _raw_config(path):
    path = _safe_path(path)
    checked = load(path, "check")
    for process in RUNTIME_PROCESSES:
        load(path, process)
    value = _json(_private_bytes(path, MAX_CONFIG))
    return path, checked, value


class _Projection:
    def __init__(self, deployment_id, process, unit, raw):
        self.deployment_id = deployment_id
        self.process = process
        self.unit = unit
        self.value = copy.deepcopy(raw)
        self.files: dict[str, bytes] = {}
        self.sources: dict[str, dict] = {}
        self.credentials: dict[str, str] = {}

    def runtime_path(self, target):
        return f"/run/credentials/{self.unit}/{target}"

    def source_id(self, target):
        deployment = UUID(self.deployment_id).hex[:12]
        process = self.process.replace("user-serving-worker", "serving").replace(
            "serving-scope-worker", "scope"
        )
        value = f"gpu-platform-{deployment}-{process}-{target}"
        if SAFE_CREDENTIAL.fullmatch(value) is None:
            raise ValueError("invalid systemd credential identifier")
        return value

    def external(self, target, path, maximum=1024 * 1024):
        path = Path(path)
        raw = _private_bytes(path, maximum)
        source_id = self.source_id(target)
        self.sources[source_id] = {
            "kind": "external-private-file",
            "path": str(path),
            "sha256": _sha(raw),
        }
        self.credentials[target] = source_id
        return self.runtime_path(target)

    def generated(self, target, value):
        raw = _canonical(value)
        if len(raw) > 1024 * 1024:
            raise ValueError("generated credential projection is too large")
        source_id = self.source_id(target)
        filename = f"credential-{self.process}-{target}.json"
        if SAFE_FILE.fullmatch(filename) is None:
            raise ValueError("invalid generated credential filename")
        self.files[filename] = raw
        self.sources[source_id] = {
            "bundle_file": filename,
            "kind": "generated-projection",
            "sha256": _sha(raw),
        }
        self.credentials[target] = source_id
        return self.runtime_path(target)

    def adapter(self, kind, key):
        source = Path(self.value[kind])
        document = _json(_private_bytes(source, MAX_CONFIG))
        target = kind.replace("_", "-") + "-secret"
        document[key] = self.external(target, document[key])
        self.value[kind] = self.generated(kind.replace("_", "-"), document)

    def serving_catalog(self):
        source = Path(self.value["user_serving_catalog"])
        document = _json(_private_bytes(source, MAX_CONFIG))
        for index, cluster in enumerate(document["clusters"]):
            target = f"serving-token-{index}"
            cluster["token_file"] = self.external(target, cluster["token_file"], 16384)
        self.value["user_serving_catalog"] = self.generated("serving-catalog", document)

    def scope_provisioner(self):
        source = Path(self.value["serving_scope_provisioner"])
        document = _json(_private_bytes(source, MAX_CONFIG))
        document["token_file"] = self.external("scope-token", document["token_file"], 16384)
        self.value["serving_scope_provisioner"] = self.generated("scope-provisioner", document)

    def build(self):
        role = self.process
        paths = {name: self.runtime_path("unavailable-" + name) for name in PROCESS_ROLES}
        paths[role] = self.external("database-dsn", self.value["database"]["dsn_files"][role], 8192)
        self.value["database"]["dsn_files"] = paths
        allowed = set()
        if role == "api":
            allowed = {
                "access_issuer",
                "reader_provider",
                "log_provider",
                "cluster_issuer",
                "gateway_tls",
                "user_serving_catalog",
                "serving_control_gateway",
            }
            self.value["cursor_secret_file"] = self.external(
                "cursor-secret", self.value["cursor_secret_file"], 4096
            )
            self.value["api_tls"]["private_key_file"] = self.external(
                "api-private-key", self.value["api_tls"]["private_key_file"]
            )
            if self.value.get("gateway_tls"):
                self.value["gateway_tls"]["key_file"] = self.value["api_tls"]["private_key_file"]
            for kind in ("access_issuer", "cluster_issuer"):
                if kind in self.value:
                    self.adapter(kind, "key_file")
            for kind in ("reader_provider", "log_provider"):
                if kind in self.value:
                    self.adapter(kind, "token_file")
            self.serving_catalog()
        else:
            self.value["cursor_secret_file"] = self.runtime_path("unavailable-cursor-secret")
            self.value["api_tls"]["private_key_file"] = self.runtime_path(
                "unavailable-api-private-key"
            )
            if role == "user-serving-worker":
                allowed = {"user_serving_catalog", "serving_control_gateway"}
                self.serving_catalog()
            elif role == "serving-scope-worker":
                allowed = {"serving_scope_provisioner"}
                self.scope_provisioner()
        for kind in (
            "access_issuer",
            "reader_provider",
            "log_provider",
            "cluster_issuer",
            "gateway_tls",
            "user_serving_catalog",
            "serving_scope_provisioner",
            "serving_control_gateway",
        ):
            if kind not in allowed:
                self.value.pop(kind, None)
        self.generated("pilot-config", self.value)
        return self.files, self.sources, self.credentials


def _isolated_unit(name, command, executables, service_user, credentials):
    config = f"/run/credentials/{name}/pilot-config"
    loads = "".join(
        f"LoadCredential={target}:{source}\n" for target, source in sorted(credentials.items())
    )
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
        f"{loads}"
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
        "ProtectHome=true\n"
        "ProtectControlGroups=true\n"
        "ProtectKernelModules=true\n"
        "ProtectKernelTunables=true\n"
        "ProtectKernelLogs=true\n"
        "LockPersonality=true\n"
        "RestrictSUIDSGID=true\n"
        "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6\n"
        "CapabilityBoundingSet=\n"
        "AmbientCapabilities=\n"
        "LogNamespace=gpu-platform\n"
        f"SyslogIdentifier={name.removesuffix('.service')}\n"
        "StandardOutput=journal\n"
        "StandardError=journal\n\n"
        "[Install]\n"
        "WantedBy=multi-user.target\n"
    ).encode()


def _build(config, bin_dir, accounts_file):
    config, checked, raw = _raw_config(config)
    if raw.get("observation_archive") is not None:
        raise ValueError("observation archive account and storage ownership is not accepted")
    accounts = _account_spec(accounts_file)
    bin_dir = _safe_path(bin_dir)
    executables = {key: _executable(bin_dir / name) for key, name in EXECUTABLES.items()}
    files: dict[str, bytes] = {}
    sources: dict[str, dict] = {}
    mappings: dict[str, dict[str, str]] = {}
    units: dict[str, bytes] = {}
    for unit, process in SERVICE_COMMANDS.items():
        projection = _Projection(checked["deployment_id"], process, unit, raw)
        generated, private_sources, credentials = projection.build()
        if set(files) & set(generated) or set(sources) & set(private_sources):
            raise ValueError("credential projection identity collision")
        files.update(generated)
        sources.update(private_sources)
        mappings[unit] = credentials
        units[unit] = _isolated_unit(unit, process, executables, accounts[process], credentials)
    source_document = {
        "contract": CREDENTIAL_SOURCES_CONTRACT,
        "deployment_id": checked["deployment_id"],
        "units": mappings,
        "sources": sources,
    }
    files["credential-sources.json"] = _canonical(source_document)
    files.update(units)
    config_raw = _private_bytes(config, MAX_CONFIG)
    document = {
        "contract": ISOLATED_BUNDLE_CONTRACT,
        "deployment_id": checked["deployment_id"],
        "schema_version": checked["schema_version"],
        "release_manifest_sha256": checked["release"]["manifest_sha256"],
        "source_config_file": str(config),
        "source_config_sha256": _sha(config_raw),
        "accounts": accounts,
        "accounts_resolved": False,
        "credential_store": "/etc/credstore",
        "credential_sources": len(sources),
        "executables": {
            key: {"path": value[0], "sha256": value[1]}
            for key, value in sorted(executables.items())
        },
        "files": {name: _sha(value) for name, value in sorted(files.items())},
        "units": {name: _sha(value) for name, value in sorted(units.items())},
        "processes": list(RUNTIME_PROCESSES),
        "lifecycle": {
            "apply": "copy verified generated and external credentials into root-owned /etc/credstore only after account resolution and host approval",
            "start_order": list(SERVICE_COMMANDS),
            "stop_order": list(reversed(list(SERVICE_COMMANDS))),
            "rollback": "stop processes; restore reviewed schema061-compatible unit and credential generation; never downgrade schema",
            "uninstall": "remove only verified units and credential copies; preserve DB, archive, ledger, holds and user storage",
        },
        "service_manager_contacted": False,
        "host_accounts_contacted": False,
    }
    return document, files


def service_account_plan(config: Path, bin_dir: Path, accounts_file: Path):
    document, files = _build(config, bin_dir, accounts_file)
    return {
        "contract": ACCOUNT_CONTRACT,
        "deployment_id": document["deployment_id"],
        "schema_version": document["schema_version"],
        "accounts": document["accounts"],
        "accounts_resolved": False,
        "units": len(document["units"]),
        "credential_sources": document["credential_sources"],
        "generated_files": len(files),
        "service_manager_contacted": False,
        "host_accounts_contacted": False,
    }


def isolated_service_bundle(config: Path, bin_dir: Path, output: Path, accounts_file: Path):
    output = _safe_path(output)
    document, files = _build(config, bin_dir, accounts_file)
    manifest = json.dumps(document, indent=2, sort_keys=True).encode() + b"\n"
    created = []
    directory_created = False
    try:
        output.mkdir(mode=0o700)
        directory_created = True
        for name, value in sorted(files.items()):
            mode = 0o644 if name in SERVICE_COMMANDS else 0o600
            _write_new(output / name, value, mode)
            created.append(output / name)
        _write_new(output / "bundle.json", manifest, 0o600)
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
    return {
        "contract": ISOLATED_BUNDLE_CONTRACT,
        "bundle_sha256": _sha(manifest),
        "deployment_id": document["deployment_id"],
        "accounts": document["accounts"],
        "accounts_resolved": False,
        "units": len(document["units"]),
        "credential_sources": document["credential_sources"],
        "generated_files": len(files),
        "service_manager_contacted": False,
        "host_accounts_contacted": False,
    }


def _read_manifest(directory, expected_sha256):
    raw = _bundle_bytes(directory / "bundle.json")
    if _sha(raw) != expected_sha256:
        raise ValueError("service bundle manifest changed")
    value = _json(raw)
    if not isinstance(value, dict) or value.get("contract") != ISOLATED_BUNDLE_CONTRACT:
        raise ValueError("invalid isolated service bundle contract")
    return value


def isolated_bundle_files(directory: Path, expected_sha256: str):
    directory = _safe_path(directory)
    value = _read_manifest(directory, expected_sha256)
    files = value.get("files")
    if (
        not isinstance(files, dict)
        or not files
        or any(
            not isinstance(name, str)
            or SAFE_FILE.fullmatch(name) is None
            or not isinstance(digest, str)
            or re.fullmatch(r"[0-9a-f]{64}", digest) is None
            for name, digest in files.items()
        )
    ):
        raise ValueError("invalid isolated service bundle file set")
    return set(files) | {"bundle.json"}


def verify_isolated_service_bundle(directory: Path, expected_sha256: str):
    directory = _safe_path(directory)
    info = directory.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid not in {0, os.geteuid()}
        or info.st_mode & 0o022
    ):
        raise ValueError("non-writable service bundle directory required")
    value = _read_manifest(directory, expected_sha256)
    expected_files = isolated_bundle_files(directory, expected_sha256)
    if {path.name for path in directory.iterdir()} != expected_files:
        raise ValueError("exact isolated service bundle files required")
    if (
        set(value.get("units", {})) != set(SERVICE_COMMANDS)
        or set(value.get("accounts", {})) != set(RUNTIME_PROCESSES)
        or len(set(value["accounts"].values())) != len(RUNTIME_PROCESSES)
        or value.get("accounts_resolved") is not False
    ):
        raise ValueError("invalid isolated service account binding")
    for name, digest in value["files"].items():
        raw = _bundle_bytes(directory / name)
        if _sha(raw) != digest:
            raise ValueError("isolated service bundle file changed")
    for name, digest in value["units"].items():
        if value["files"].get(name) != digest:
            raise ValueError("isolated service unit binding changed")
    for executable in value.get("executables", {}).values():
        path, digest = _executable(executable["path"])
        if path != executable["path"] or digest != executable["sha256"]:
            raise ValueError("deployment executable changed")
    config = Path(value["source_config_file"])
    if _sha(_private_bytes(config, MAX_CONFIG)) != value["source_config_sha256"]:
        raise ValueError("source deployment configuration changed")
    checked = load(config, "check")
    if (
        checked["deployment_id"] != value["deployment_id"]
        or checked["release"]["manifest_sha256"] != value["release_manifest_sha256"]
    ):
        raise ValueError("deployment configuration binding changed")
    sources = _json(_bundle_bytes(directory / "credential-sources.json"))
    if (
        not isinstance(sources, dict)
        or set(sources) != {"contract", "deployment_id", "units", "sources"}
        or sources["contract"] != CREDENTIAL_SOURCES_CONTRACT
        or sources["deployment_id"] != value["deployment_id"]
        or not isinstance(sources["units"], dict)
        or set(sources["units"]) != set(SERVICE_COMMANDS)
        or not isinstance(sources["sources"], dict)
        or len(sources["sources"]) != value["credential_sources"]
    ):
        raise ValueError("invalid credential source manifest")
    referenced = set()
    for credentials in sources["units"].values():
        if not isinstance(credentials, dict):
            raise ValueError("invalid unit credential binding")
        for target, source_id in credentials.items():
            if (
                not isinstance(target, str)
                or SAFE_CREDENTIAL.fullmatch(target) is None
                or not isinstance(source_id, str)
                or SAFE_CREDENTIAL.fullmatch(source_id) is None
            ):
                raise ValueError("invalid systemd credential binding")
            referenced.add(source_id)
    if referenced != set(sources["sources"]):
        raise ValueError("credential source is missing or unreferenced")
    for source in sources["sources"].values():
        if not isinstance(source, dict) or source.get("kind") not in {
            "external-private-file",
            "generated-projection",
        }:
            raise ValueError("invalid credential source")
        if source["kind"] == "external-private-file":
            raw = _private_bytes(Path(source["path"]), 1024 * 1024)
        else:
            raw = _bundle_bytes(directory / source["bundle_file"])
        if _sha(raw) != source.get("sha256"):
            raise ValueError("credential source changed")
    return {
        "contract": ISOLATED_BUNDLE_CONTRACT,
        "bundle_sha256": expected_sha256,
        "deployment_id": value["deployment_id"],
        "accounts": value["accounts"],
        "accounts_resolved": False,
        "units_verified": len(value["units"]),
        "files_verified": len(value["files"]) + 1,
        "credential_sources_verified": len(sources["sources"]),
        "service_manager_contacted": False,
        "host_accounts_contacted": False,
        "database_contacted": False,
        "cluster_contacted": False,
    }
