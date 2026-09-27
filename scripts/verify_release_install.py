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
from packaging.utils import canonicalize_name, parse_wheel_filename

CONTRACT = "gpu-platform-release-install-smoke/v2"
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
        "gpu-platform-nri-s1-live-stage",
        "gpu-platform-nri-s1-pilot-admission",
        "gpu-platform-nri-s1-pilot-install-step",
        "gpu-platform-nri-s1-pilot-lifecycle",
        "gpu-platform-nri-s1-pilot-rollback-step",
        "gpu-platform-nri-s1-render",
        "gpu-platform-nri-s1-socket-lease",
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
MAX_REQUIREMENTS = 4 * 1024 * 1024
MAX_WHEEL = 256 * 1024 * 1024
DEPENDENCY_EXPORT_ARGS = (
    "export",
    "--all-packages",
    "--no-dev",
    "--no-emit-workspace",
    "--frozen",
    "--format",
    "requirements.txt",
    "--no-header",
    "--no-annotate",
)

PROBE = r"""
import importlib
import importlib.metadata
import json
import re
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
product_names = {re.sub(r"[-_.]+", "-", name).lower() for name in expected}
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
dependencies = {}
for root in roots:
    for distribution in importlib.metadata.distributions(path=[str(root)]):
        name = re.sub(r"[-_.]+", "-", distribution.metadata["Name"]).lower()
        if name in product_names:
            continue
        if name in dependencies:
            raise SystemExit("DuplicateReleaseDependency:" + name)
        dependencies[name] = distribution.version
print(
    json.dumps(
        {"packages": packages, "entry_points": entry_points, "dependencies": dependencies},
        sort_keys=True,
    )
)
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


def _bounded_regular(path, maximum, *, allow_group_write=False):
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("release dependency input is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or info.st_mode & (0o002 if allow_group_write else 0o022)
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise ValueError("owner non-writable release dependency input required")
        value = os.read(descriptor, maximum + 1)
        if len(value) > maximum:
            raise ValueError("release dependency input exceeded limit")
        return value
    finally:
        os.close(descriptor)


def _dependency_wheel_manifest(directory, requirements):
    directory = Path(directory)
    try:
        entries = list(directory.iterdir())
    except OSError:
        raise ValueError("release dependency wheelhouse is unavailable") from None
    if not entries or any(path.suffix != ".whl" for path in entries):
        raise ValueError("wheel-only release dependency directory required")
    allowed_hashes = {
        value.removeprefix("--hash=sha256:")
        for value in requirements.decode().replace("\\\n", " ").split()
        if value.startswith("--hash=sha256:")
    }
    if not allowed_hashes:
        raise ValueError("hash-pinned release dependency requirements required")
    packages = {}
    for path in sorted(entries):
        raw = _bounded_regular(path, MAX_WHEEL)
        digest = hashlib.sha256(raw).hexdigest()
        if digest not in allowed_hashes:
            raise ValueError("release dependency wheel hash is not pinned")
        try:
            name, version, _build, _tags = parse_wheel_filename(path.name)
        except ValueError:
            raise ValueError("invalid release dependency wheel filename") from None
        name = canonicalize_name(name)
        if name in packages:
            raise ValueError("exactly one release dependency wheel per package required")
        packages[name] = {
            "version": str(version),
            "filename": path.name,
            "sha256": digest,
        }
    return {
        "contract": "gpu-platform-dependency-wheel-set/v1",
        "packages": dict(sorted(packages.items())),
    }


def _stage_wheels(paths, output, expected_hashes):
    output.mkdir(mode=0o700)
    expected_hashes = set(expected_hashes)
    seen = set()
    staged = []
    for path in sorted(paths):
        raw = _bounded_regular(path, MAX_WHEEL)
        digest = hashlib.sha256(raw).hexdigest()
        if digest not in expected_hashes or digest in seen:
            raise ValueError("release wheel staging input changed")
        target = output / path.name
        _write_new(target, raw)
        staged.append(target)
        seen.add(digest)
    if seen != expected_hashes:
        raise ValueError("release wheel staging set changed")
    return staged


def _validate_probe(probe, manifest, dependency_manifest=None):
    if not isinstance(probe, dict) or set(probe) != {
        "packages",
        "entry_points",
        "dependencies",
    }:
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
    expected_entry_count = sum(len(entries) for entries in ENTRY_POINTS.values())
    if len(all_entries) != len(set(all_entries)) or len(all_entries) != expected_entry_count:
        raise ValueError("release console entry point set is invalid")
    dependencies = probe["dependencies"]
    if not isinstance(dependencies, dict) or any(
        not isinstance(name, str) or not isinstance(version, str)
        for name, version in dependencies.items()
    ):
        raise ValueError("invalid installed release dependency set")
    expected_dependencies = {
        name: item["version"]
        for name, item in (dependency_manifest or {"packages": {}})["packages"].items()
    }
    if dependencies != expected_dependencies:
        raise ValueError("installed release dependency set changed")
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


def verify_release_install(
    wheel_dir,
    uv,
    python,
    dependency_site=None,
    project_root=None,
    dependency_requirements=None,
    dependency_wheelhouse=None,
    run_user_journey=False,
    run_execution_journey=False,
    run_pilot_database_journey=False,
    run_pilot_process_journey=False,
    run_pilot_host_journey=False,
    run_pilot_recovery_journey=False,
    run_populated_recovery_journey=False,
    run_disposition_recovery_journey=False,
):
    wheel_dir = Path(wheel_dir).resolve()
    uv = Path(uv).resolve()
    python = Path(python).resolve()
    dependency_site = Path(dependency_site).resolve() if dependency_site else None
    dependency_values = (project_root, dependency_requirements, dependency_wheelhouse)
    complete_wheelhouse = all(value is not None for value in dependency_values)
    if any(value is not None for value in dependency_values) and not complete_wheelhouse:
        raise ValueError("complete release dependency wheelhouse inputs required")
    if dependency_site is not None and complete_wheelhouse:
        raise ValueError("release dependency bridge and wheelhouse are mutually exclusive")
    journey_depths = (
        run_user_journey,
        run_execution_journey,
        run_pilot_database_journey,
        run_pilot_process_journey,
        run_pilot_host_journey,
        run_pilot_recovery_journey,
        run_populated_recovery_journey,
        run_disposition_recovery_journey,
    )
    if any(journey_depths) and not complete_wheelhouse:
        raise ValueError("release journey requires the complete dependency wheelhouse")
    if sum(journey_depths) > 1:
        raise ValueError("choose one release journey depth")
    project_root = Path(project_root).resolve() if project_root else None
    dependency_requirements = (
        Path(dependency_requirements).resolve() if dependency_requirements else None
    )
    dependency_wheelhouse = Path(dependency_wheelhouse).resolve() if dependency_wheelhouse else None
    manifest = wheel_manifest(wheel_dir)
    if manifest["python_version"] != platform.python_version():
        raise ValueError("release wheel Python version changed")
    if dependency_site is not None and not dependency_site.is_dir():
        raise ValueError("release dependency site is unavailable")
    source_wheels = sorted(wheel_dir.glob("*.whl"))
    journey = None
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
        dependency_manifest = None
        requirements = None
        lock_sha256 = None
        lock_bytes = None
        if complete_wheelhouse:
            requirements = _bounded_regular(dependency_requirements, MAX_REQUIREMENTS)
            current_export = _run(
                [uv, *DEPENDENCY_EXPORT_ARGS, "--directory", project_root], env=command_env
            )
            if requirements != current_export:
                raise ValueError("release dependency requirements differ from current lock export")
            lock_bytes = _bounded_regular(
                project_root / "uv.lock", MAX_REQUIREMENTS, allow_group_write=True
            )
            lock_sha256 = hashlib.sha256(lock_bytes).hexdigest()
            dependency_manifest = _dependency_wheel_manifest(dependency_wheelhouse, requirements)
        wheels = _stage_wheels(
            source_wheels,
            root / "product-wheels",
            manifest["packages"].values(),
        )
        staged_requirements = None
        staged_dependency_wheelhouse = None
        if complete_wheelhouse:
            assert requirements is not None and dependency_manifest is not None
            staged_requirements = root / "requirements.txt"
            _write_new(staged_requirements, requirements)
            staged_dependency_wheelhouse = root / "dependency-wheels"
            _stage_wheels(
                sorted(dependency_wheelhouse.glob("*.whl")),
                staged_dependency_wheelhouse,
                (item["sha256"] for item in dependency_manifest["packages"].values()),
            )
        _run([uv, "venv", "--python", python, environment], env=command_env)
        installed_python = environment / "bin/python"
        if complete_wheelhouse:
            _run(
                [
                    uv,
                    "pip",
                    "install",
                    "--offline",
                    "--no-index",
                    "--find-links",
                    staged_dependency_wheelhouse,
                    "--require-hashes",
                    "--no-deps",
                    "--python",
                    installed_python,
                    "--requirements",
                    staged_requirements,
                ],
                env=command_env,
            )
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
        entries = _validate_probe(probe, manifest, dependency_manifest)
        if complete_wheelhouse:
            _run([uv, "pip", "check", "--python", installed_python], env=command_env)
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
        if (
            run_user_journey
            or run_execution_journey
            or run_populated_recovery_journey
            or run_disposition_recovery_journey
        ):
            if __package__:
                from scripts.release_user_journey import verify_release_user_journey
            else:
                from release_user_journey import verify_release_user_journey

            journey = verify_release_user_journey(
                environment,
                root / "user-journey",
                base_env=command_env,
                include_execution=(
                    run_execution_journey
                    or run_populated_recovery_journey
                    or run_disposition_recovery_journey
                ),
                include_recovery=(
                    run_populated_recovery_journey or run_disposition_recovery_journey
                ),
                include_disposition=run_disposition_recovery_journey,
            )
        elif (
            run_pilot_database_journey
            or run_pilot_process_journey
            or run_pilot_host_journey
            or run_pilot_recovery_journey
        ):
            if __package__:
                from scripts.release_pilot_database_journey import (
                    verify_release_pilot_database_journey,
                )
            else:
                from release_pilot_database_journey import (
                    verify_release_pilot_database_journey,
                )

            journey = verify_release_pilot_database_journey(
                environment,
                root / "pilot-database-journey",
                manifest,
                base_env=command_env,
                include_process=(
                    run_pilot_process_journey
                    or run_pilot_host_journey
                    or run_pilot_recovery_journey
                ),
                include_host=run_pilot_host_journey or run_pilot_recovery_journey,
                include_recovery=run_pilot_recovery_journey,
            )
        if (
            complete_wheelhouse
            and _bounded_regular(project_root / "uv.lock", MAX_REQUIREMENTS, allow_group_write=True)
            != lock_bytes
        ):
            raise ValueError("release lock changed during install verification")
    result = {
        "contract": CONTRACT,
        "wheel_manifest_sha256": hashlib.sha256(_canonical(manifest)).hexdigest(),
        "python_version": manifest["python_version"],
        "architecture": manifest["architecture"],
        "product_wheels_installed": len(manifest["packages"]),
        "product_modules_imported_from_fresh_environment": len(probe["packages"]),
        "console_entry_points_executed": len(entries),
        "offline_product_install": True,
        "dependency_wheels_installed": len(probe["dependencies"]),
        "dependency_wheel_manifest_sha256": (
            hashlib.sha256(_canonical(dependency_manifest)).hexdigest()
            if dependency_manifest
            else None
        ),
        "dependency_requirements_sha256": (
            hashlib.sha256(requirements).hexdigest() if requirements else None
        ),
        "uv_lock_sha256": lock_sha256,
        "third_party_dependencies_installed_from_wheelhouse": complete_wheelhouse,
        "development_dependency_bridge_used": dependency_site is not None,
        "fresh_virtual_environment": True,
        "live_cluster_contacted": False,
        "managed_database_contacted": False,
        "pilot_host_accepted": False,
        "release_candidate_accepted": False,
    }
    if journey is not None:
        if run_disposition_recovery_journey:
            journey_contract = "gpu-platform-installed-release-disposition-recovery-journey/v1"
            journey_key = "disposition_recovery_journey"
        elif run_populated_recovery_journey:
            journey_contract = "gpu-platform-installed-release-populated-recovery-journey/v1"
            journey_key = "populated_recovery_journey"
        elif run_pilot_recovery_journey:
            journey_contract = "gpu-platform-installed-release-pilot-recovery-journey/v1"
            journey_key = "pilot_recovery_journey"
        elif run_pilot_host_journey:
            journey_contract = "gpu-platform-installed-release-pilot-host-journey/v1"
            journey_key = "pilot_host_journey"
        elif run_pilot_process_journey:
            journey_contract = "gpu-platform-installed-release-pilot-process-journey/v1"
            journey_key = "pilot_process_journey"
        elif run_pilot_database_journey:
            journey_contract = "gpu-platform-installed-release-pilot-database-journey/v1"
            journey_key = "pilot_database_journey"
        elif run_execution_journey:
            journey_contract = "gpu-platform-installed-release-execution-journey/v1"
            journey_key = "user_journey"
        else:
            journey_contract = "gpu-platform-installed-release-user-journey/v1"
            journey_key = "user_journey"
        result = {
            "contract": journey_contract,
            "release_install_contract": CONTRACT,
            **{key: value for key, value in result.items() if key != "contract"},
            journey_key: journey,
        }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wheel-dir", type=Path, required=True)
    parser.add_argument("--uv", type=Path, required=True)
    parser.add_argument("--python", type=Path, required=True)
    parser.add_argument("--dependency-site", type=Path)
    parser.add_argument("--project-root", type=Path)
    parser.add_argument("--dependency-requirements", type=Path)
    parser.add_argument("--dependency-wheelhouse", type=Path)
    parser.add_argument("--run-user-journey", action="store_true")
    parser.add_argument("--run-execution-journey", action="store_true")
    parser.add_argument("--run-pilot-database-journey", action="store_true")
    parser.add_argument("--run-pilot-process-journey", action="store_true")
    parser.add_argument("--run-pilot-host-journey", action="store_true")
    parser.add_argument("--run-pilot-recovery-journey", action="store_true")
    parser.add_argument("--run-populated-recovery-journey", action="store_true")
    parser.add_argument("--run-disposition-recovery-journey", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify_release_install(
        args.wheel_dir,
        args.uv,
        args.python,
        dependency_site=args.dependency_site,
        project_root=args.project_root,
        dependency_requirements=args.dependency_requirements,
        dependency_wheelhouse=args.dependency_wheelhouse,
        run_user_journey=args.run_user_journey,
        run_execution_journey=args.run_execution_journey,
        run_pilot_database_journey=args.run_pilot_database_journey,
        run_pilot_process_journey=args.run_pilot_process_journey,
        run_pilot_host_journey=args.run_pilot_host_journey,
        run_pilot_recovery_journey=args.run_pilot_recovery_journey,
        run_populated_recovery_journey=args.run_populated_recovery_journey,
        run_disposition_recovery_journey=args.run_disposition_recovery_journey,
    )
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    if args.output:
        _write_new(args.output, encoded)
    print(encoded.decode(), end="")


if __name__ == "__main__":
    main()
