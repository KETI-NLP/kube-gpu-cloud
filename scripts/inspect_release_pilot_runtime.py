"""Project a pinned private containerd v3 config; never execute or prove a fence."""

import argparse
import hashlib
import json
import os
import re
import sys
import tomllib
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.probe_nri_s1_pilot_target import _private_regular  # noqa: E402

MAX_BYTES = 1024 * 1024
NRI = "io.containerd.nri.v1.nri"
CRI = "io.containerd.cri.v1.runtime"
KNOWN_HANDLERS = frozenset(
    {
        "runc",
        "crun",
        "runhcs-wcow-process",
        "nvidia",
        "nvidia-cdi",
        "nvidia-legacy",
        "nvidia-experimental",
    }
)
KNOWN_TYPES = frozenset(
    {"io.containerd.runc.v2", "io.containerd.runhcs.v1", "io.containerd.runtime.v1.linux"}
)
KNOWN_PATHS = frozenset(
    {
        "/run/nri/nri.sock",
        "/var/run/nri/nri.sock",
        "/opt/nri/plugins",
        "/etc/nri/conf.d",
        "/usr/bin/runc",
        "/usr/bin/crun",
        "/usr/bin/containerd-shim-runc-v2",
        "/usr/local/nvidia/toolkit/nvidia-container-runtime",
        "/usr/local/nvidia/toolkit/nvidia-container-runtime.cdi",
        "/usr/local/nvidia/toolkit/nvidia-container-runtime.legacy",
    }
)
# Exact spellings only: this classifies an already approved root read, not an
# authorization to list directories, expand globs, or open any imported file.
KNOWN_IMPORT_PATTERNS = frozenset(
    {
        "config.d/*.toml",
        "./config.d/*.toml",
        "/etc/containerd/conf.d/*.toml",
        "/etc/containerd/conf.d/99-nvidia.toml",
        "/etc/containerd/config.d/*.toml",
        "/etc/containerd/config.d/99-nvidia.toml",
        "/var/lib/rancher/rke2/agent/etc/containerd/config.d/*.toml",
        "/var/lib/rancher/k3s/agent/etc/containerd/config.d/*.toml",
        "/var/lib/rancher/rke2/agent/etc/containerd/config-v3.toml.d/*.toml",
        "/var/lib/rancher/k3s/agent/etc/containerd/config-v3.toml.d/*.toml",
    }
)


def _check(value):
    if not value:
        raise ValueError("RuntimeProfileInputInvalid")


def _table(value, name):
    result = value.get(name, {})
    _check(type(result) is dict)
    return result


def _boolean(value, name):
    result = value.get(name)
    _check(name not in value or type(result) is bool)
    return result


def _strings(value, name):
    result = value.get(name, [])
    _check(
        type(result) is list
        and len(result) <= 256
        and all(type(item) is str and len(item) <= 4096 for item in result)
    )
    return result


def _selected(value, name, known):
    """Do not echo unknown names, paths, or credentials hidden in allowed fields."""
    item = value.get(name)
    _check(name not in value or type(item) is str and len(item) <= 4096)
    return {"declared": name in value, "recognized_value": item if item in known else None}


def _parse(raw, expected_sha256, *, allow_empty=False):
    _check(type(expected_sha256) is str and re.fullmatch(r"[a-f0-9]{64}", expected_sha256))
    _check(type(raw) is bytes and (allow_empty or len(raw) > 0) and len(raw) <= MAX_BYTES)
    checksum = hashlib.sha256(raw).hexdigest()
    if checksum != expected_sha256:
        raise ValueError("RuntimeProfileDigestMismatch")
    try:
        config = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        # TOML parser details can include secret input text. Never expose them.
        raise ValueError("RuntimeProfileTomlInvalid") from None
    return config, checksum


def project(raw, expected_sha256):
    config, checksum = _parse(raw, expected_sha256)
    _check(type(config.get("version")) is int and config["version"] == 3)
    return _project(config, checksum, len(raw))


def project_import(raw, expected_sha256):
    """Inspect declarations in a fragment; never emulate native migration/merge."""
    config, checksum = _parse(raw, expected_sha256, allow_empty=True)
    version = config.get("version")
    _check("version" not in config or type(version) is int and 0 <= version <= 3)
    result = _project(config, checksum, len(raw))
    result["contract"] = "gpu-platform-containerd-import-fragment-inspection/v1"
    result["native_version_migration_unresolved"] = version != 3
    return result


def _project(config, checksum, input_bytes):
    imports = _strings(config, "imports")
    plugins = _table(config, "plugins")
    nri = _table(plugins, NRI)
    validator = _table(nri, "default_validator")
    containerd = _table(_table(plugins, CRI), "containerd")
    runtimes = _table(containerd, "runtimes")
    _check(len(runtimes) <= 256)
    handlers = []
    for name in sorted(KNOWN_HANDLERS & runtimes.keys()):
        runtime = _table(runtimes, name)
        options = _table(runtime, "options")
        handlers.append(
            {
                "name": name,
                "runtime_type": _selected(runtime, "runtime_type", KNOWN_TYPES),
                "runtime_path": _selected(runtime, "runtime_path", KNOWN_PATHS),
                "binary_name": _selected(options, "BinaryName", KNOWN_PATHS),
                "systemd_cgroup": _boolean(options, "SystemdCgroup"),
            }
        )
    return {
        "contract": "gpu-platform-containerd-profile-inspection/v1",
        "input_sha256": checksum,
        "input_bytes": input_bytes,
        "config_version": config.get("version"),
        "imports_declared_count": len(imports),
        "imports_resolved": False,
        "import_scope": {
            "recognized_patterns": [
                {"index": index, "pattern": item}
                for index, item in enumerate(imports)
                if item in KNOWN_IMPORT_PATTERNS
            ],
            "unrecognized_count": sum(item not in KNOWN_IMPORT_PATTERNS for item in imports),
            "paths_normalized": False,
            "glob_expanded": False,
            "imported_files_read": 0,
            "additional_read_authorized": False,
        },
        "root_required_plugin_count": len(_strings(config, "required_plugins")),
        "root_disabled_contains_exact_nri_id": NRI in _strings(config, "disabled_plugins"),
        "nri": {
            "table_declared": NRI in plugins,
            "disable": _boolean(nri, "disable"),
            "disable_connections": _boolean(nri, "disable_connections"),
            "socket_path": _selected(nri, "socket_path", KNOWN_PATHS),
            "plugin_path": _selected(nri, "plugin_path", KNOWN_PATHS),
            "plugin_config_path": _selected(nri, "plugin_config_path", KNOWN_PATHS),
            "default_validator": {
                "table_declared": "default_validator" in nri,
                "enable": _boolean(validator, "enable"),
                "required_nri_plugin_count": len(_strings(validator, "required_plugins")),
                "missing_plugin_tolerance_annotation_declared": "tolerate_missing_plugins_annotation"
                in validator,
            },
        },
        "default_runtime": _selected(containerd, "default_runtime_name", KNOWN_HANDLERS),
        "recognized_runtime_handlers": handlers,
        "other_runtime_handler_count": len(runtimes.keys() - KNOWN_HANDLERS),
        "omitted_defaults_are_unknown": True,
        "runtime_binary_or_active_config_verified": False,
        "host_or_node_identity_verified": False,
        "allocation_authority_verified": False,
        "launch_fence_verified": False,
        "independent_deadline_verified": False,
        "physical_release_verified": False,
        "accounting_eligible": False,
        "settlement_authorized": False,
        "execution_enabled": False,
        "network_requests": 0,
        "file_writes": 0,
    }


def inspect(path, expected_sha256):
    _check(type(expected_sha256) is str and re.fullmatch(r"[a-f0-9]{64}", expected_sha256))
    path = Path(path)
    _check(path.is_absolute() and ".." not in path.parts)
    descriptor = _private_regular(path)
    try:
        before = os.fstat(descriptor)
        _check(0 < before.st_size <= MAX_BYTES)
        chunks = []
        total = 0
        while chunk := os.read(descriptor, min(4096, MAX_BYTES + 1 - total)):
            total += len(chunk)
            _check(total <= MAX_BYTES)
            chunks.append(chunk)
        after = os.fstat(descriptor)
        fields = (
            "st_dev",
            "st_ino",
            "st_size",
            "st_mode",
            "st_uid",
            "st_nlink",
            "st_mtime_ns",
            "st_ctime_ns",
        )
        if (
            any(getattr(before, key) != getattr(after, key) for key in fields)
            or total != before.st_size
        ):
            raise ValueError("RuntimeProfileInputChanged")
        return project(b"".join(chunks), expected_sha256)
    finally:
        os.close(descriptor)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-file", required=True, type=Path)
    parser.add_argument("--expected-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        result = inspect(args.config_file, args.expected_sha256)
    except (OSError, ValueError, RecursionError) as error:
        code = "RuntimeProfileInspectionFailed"
        if isinstance(error, ValueError):
            safe = {
                "RuntimeProfileInputInvalid",
                "RuntimeProfileDigestMismatch",
                "RuntimeProfileTomlInvalid",
                "RuntimeProfileInputChanged",
            }
            if str(error) in safe:
                code = str(error)
            elif str(error) in {"PilotInputUnavailable", "PilotInputNotPrivateRegular"}:
                code = "RuntimeProfilePrivateInputRequired"
        print(json.dumps({"error": code}), file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
