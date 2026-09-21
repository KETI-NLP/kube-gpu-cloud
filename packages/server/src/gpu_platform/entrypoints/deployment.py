"""Offline pilot release manifest and deployment plan commands."""

import argparse
import hashlib
import json
import os
import platform
import stat
import sys
from pathlib import Path

from gpu_platform.entrypoints.deployment_config import PROCESS_ROLES, RELEASE_PACKAGES, load


def wheel_manifest(directory: Path):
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
        "python_version": ".".join(str(part) for part in sys.version_info[:3]),
        "architecture": platform.machine(),
        "packages": dict(sorted(values.items())),
    }


def deployment_plan(path: Path):
    configurations = {role: load(path, role) for role in PROCESS_ROLES}
    first = configurations["migration"]
    if any(
        value["deployment_id"] != first["deployment_id"]
        or value["release"]["manifest_sha256"] != first["release"]["manifest_sha256"]
        for value in configurations.values()
    ):
        raise ValueError("process deployment bindings differ")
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    manifest = subparsers.add_parser("manifest")
    manifest.add_argument("--wheel-dir", type=Path, required=True)
    plan = subparsers.add_parser("plan")
    plan.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = (
            wheel_manifest(args.wheel_dir)
            if args.command == "manifest"
            else deployment_plan(args.config)
        )
    except Exception as error:
        parser.error(type(error).__name__ + ": deployment planning failed")
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
