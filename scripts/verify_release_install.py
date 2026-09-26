"""Install the seven release wheels into a fresh venv and smoke every CLI.

The optional dependency site is a local development bridge only.  Product
modules must still resolve from the fresh environment; the result explicitly
does not claim an independently installable third-party wheelhouse or a pilot
host acceptance.
"""

import argparse
import hashlib
import json
import os
import platform
import stat
import subprocess
import tempfile
from pathlib import Path

from gpu_platform.entrypoints.deployment import wheel_manifest
from gpu_platform.entrypoints.deployment_config import RELEASE_PACKAGES

CONTRACT = "gpu-platform-release-install-smoke/v1"
MODULES = {
    "gpu-platform-agent": "gpu_platform_agent",
    "gpu-platform-cli": "gpu_platform_cli",
    "gpu-platform-client": "gpu_platform_client",
    "gpu-platform-contracts": "gpu_platform_contracts",
    "gpu-platform-evidence": "gpu_platform_evidence",
    "gpu-platform-server": "gpu_platform",
    "gpu-platform-training-sdk": "gpu_platform_sdk",
}
ENTRY_POINTS = {
    "gpu-platform-agent": {
        "gpu-platform-authority-acceptance",
        "gpu-platform-authority-relay",
        "gpu-platform-boundary",
        "gpu-platform-checkpoints",
        "gpu-platform-node-observer",
        "gpu-platform-nri-canary",
        "gpu-platform-nri-s1-host-preflight",
        "gpu-platform-nri-s1-pilot-admission",
        "gpu-platform-nri-s1-pilot-install-step",
        "gpu-platform-nri-s1-pilot-lifecycle",
        "gpu-platform-nri-s1-pilot-rollback-step",
        "gpu-platform-nri-s1-render",
        "gpu-platform-observer",
        "gpu-platform-pod-reports",
        "gpu-platform-report-relay",
        "gpu-platform-workload-compile",
    },
    "gpu-platform-cli": {"gpuctl"},
    "gpu-platform-client": set(),
    "gpu-platform-contracts": set(),
    "gpu-platform-evidence": set(),
    "gpu-platform-server": {
        "gpu-platform-bootstrap",
        "gpu-platform-catalog",
        "gpu-platform-deploy",
        "gpu-platform-identity",
        "gpu-platform-server",
        "gpu-platform-serving-settlement-bridge",
    },
    "gpu-platform-training-sdk": set(),
}
MAX_OUTPUT = 1024 * 1024

PROBE = r"""
import importlib
import importlib.metadata
import json
import site
import sys
from pathlib import Path

expected = json.loads(sys.argv[1])
dependency_site = sys.argv[2]
if dependency_site:
    sys.path.append(dependency_site)
roots = [Path(item).resolve() for item in site.getsitepackages()]
packages = {}
entry_points = {}
for package, module_name in sorted(expected.items()):
    distribution = importlib.metadata.distribution(package)
    distribution_root = Path(distribution._path).resolve()
    if not any(distribution_root.is_relative_to(root) for root in roots):
        raise SystemExit("ReleaseDistributionOutsideFreshEnvironment:" + package)
    module = importlib.import_module(module_name)
    module_path = Path(module.__file__).resolve()
    if not any(module_path.is_relative_to(root) for root in roots):
        raise SystemExit("ReleaseModuleOutsideFreshEnvironment:" + package)
    packages[package] = {
        "version": distribution.version,
        "module": module_name,
        "module_file": module_path.relative_to(next(root for root in roots if module_path.is_relative_to(root))).as_posix(),
    }
    entry_points[package] = sorted(
        item.name for item in distribution.entry_points if item.group == "console_scripts"
    )
print(json.dumps({"packages": packages, "entry_points": entry_points}, sort_keys=True))
"""


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def _run(command, *, env=None):
    try:
        result = subprocess.run(
            [str(item) for item in command],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            env=env,
            check=False,
            timeout=120,
            umask=0o022,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("release install subprocess failed") from None
    if len(result.stdout) > MAX_OUTPUT or len(result.stderr) > MAX_OUTPUT:
        raise ValueError("release install subprocess output exceeded limit")
    if result.returncode != 0:
        raise ValueError("release install subprocess failed")
    return result.stdout


def _regular_executable(path):
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("release console entry point is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or info.st_mode & 0o022
            or not info.st_mode & 0o111
            or info.st_nlink != 1
            or info.st_size > MAX_OUTPUT
        ):
            raise ValueError("owner non-writable release console entry point required")
    finally:
        os.close(descriptor)


def _validate_probe(probe, manifest):
    if not isinstance(probe, dict) or set(probe) != {"packages", "entry_points"}:
        raise ValueError("invalid release install probe")
    packages = probe["packages"]
    entry_points = probe["entry_points"]
    if not isinstance(packages, dict) or set(packages) != set(RELEASE_PACKAGES):
        raise ValueError("installed release package set changed")
    if not isinstance(entry_points, dict) or set(entry_points) != set(RELEASE_PACKAGES):
        raise ValueError("installed release entry point set changed")
    if set(manifest.get("packages", {})) != set(RELEASE_PACKAGES):
        raise ValueError("release wheel manifest package set changed")
    all_entries = []
    for package, module_name in MODULES.items():
        item = packages.get(package)
        entries = entry_points.get(package)
        if (
            not isinstance(item, dict)
            or set(item) != {"version", "module", "module_file"}
            or item["version"] != "0.1.0"
            or item["module"] != module_name
            or not isinstance(item["module_file"], str)
            or not item["module_file"].startswith(module_name.replace(".", "/"))
            or not isinstance(entries, list)
            or set(entries) != ENTRY_POINTS[package]
            or len(entries) != len(ENTRY_POINTS[package])
        ):
            raise ValueError("installed release distribution changed")
        all_entries.extend(entries)
    if len(all_entries) != len(set(all_entries)) or len(all_entries) != 23:
        raise ValueError("release console entry point set is invalid")
    return sorted(all_entries)


def _write_new(path, value):
    path = Path(path)
    if not path.is_absolute():
        raise ValueError("absolute release install output required")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)


def verify_release_install(wheel_dir, uv, python, dependency_site=None):
    wheel_dir = Path(wheel_dir).resolve()
    uv = Path(uv).resolve()
    python = Path(python).resolve()
    dependency_site = Path(dependency_site).resolve() if dependency_site else None
    manifest = wheel_manifest(wheel_dir)
    if manifest["python_version"] != platform.python_version():
        raise ValueError("release wheel Python version changed")
    if dependency_site is not None and not dependency_site.is_dir():
        raise ValueError("release dependency site is unavailable")
    wheels = sorted(wheel_dir.glob("*.whl"))
    with tempfile.TemporaryDirectory(prefix="gpu-platform-release-install-", dir="/tmp") as raw:
        root = Path(raw)
        environment = root / "venv"
        cache = root / "uv-cache"
        command_env = {
            key: value
            for key, value in os.environ.items()
            if key not in {"PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"}
        }
        command_env.update({"UV_CACHE_DIR": str(cache), "UV_LINK_MODE": "copy"})
        _run([uv, "venv", "--python", python, environment], env=command_env)
        installed_python = environment / "bin/python"
        _run(
            [uv, "pip", "install", "--offline", "--no-deps", "--python", installed_python, *wheels],
            env=command_env,
        )
        raw_probe = _run(
            [
                installed_python,
                "-c",
                PROBE,
                json.dumps(MODULES, sort_keys=True),
                str(dependency_site) if dependency_site is not None else "",
            ],
            env=command_env,
        )
        try:
            probe = json.loads(raw_probe)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("invalid release install probe output") from None
        entries = _validate_probe(probe, manifest)
        bootstrap = root / "bootstrap"
        bootstrap.mkdir(mode=0o700)
        if dependency_site is not None:
            (bootstrap / "sitecustomize.py").write_text(
                "import sys\nsys.path.append(" + repr(str(dependency_site)) + ")\n"
            )
        smoke_env = {**command_env, "PYTHONPATH": str(bootstrap)}
        for entry in entries:
            executable = environment / "bin" / entry
            _regular_executable(executable)
            _run([executable, "--help"], env=smoke_env)
    return {
        "contract": CONTRACT,
        "wheel_manifest_sha256": hashlib.sha256(_canonical(manifest)).hexdigest(),
        "python_version": manifest["python_version"],
        "architecture": manifest["architecture"],
        "product_wheels_installed": len(manifest["packages"]),
        "product_modules_imported_from_fresh_environment": len(probe["packages"]),
        "console_entry_points_executed": len(entries),
        "offline_product_install": True,
        "third_party_dependencies_installed_from_wheelhouse": False,
        "development_dependency_bridge_used": dependency_site is not None,
        "fresh_virtual_environment": True,
        "live_cluster_contacted": False,
        "managed_database_contacted": False,
        "pilot_host_accepted": False,
        "release_candidate_accepted": False,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wheel-dir", type=Path, required=True)
    parser.add_argument("--uv", type=Path, required=True)
    parser.add_argument("--python", type=Path, required=True)
    parser.add_argument("--dependency-site", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify_release_install(
        args.wheel_dir, args.uv, args.python, dependency_site=args.dependency_site
    )
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    if args.output:
        _write_new(args.output, encoded)
    print(encoded.decode(), end="")


if __name__ == "__main__":
    main()
