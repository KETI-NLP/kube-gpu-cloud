"""Inspect a pinned local S1 image without network, mounts or writable rootfs.

The result covers installed dpkg and Python distributions, not every OCI file.
It does not verify a registry pull, admission, or target-architecture runtime.
"""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

from scripts import prepare_nri_s1_image as build
from scripts.inspect_nri_s1_final_files import write_inventory

IMAGE_ID = re.compile(r"sha256:[a-f0-9]{64}\Z")
PACKAGE_NAME = re.compile(r"[-_.]+")
PYTHON_INVENTORY = (
    "import importlib.metadata as m,json;"
    "print(json.dumps([{'name':d.metadata['Name'],'version':d.version} "
    "for d in m.distributions()],sort_keys=True))"
)
DOCKER_RUN = (
    "docker",
    "run",
    "--rm",
    "--network",
    "none",
    "--read-only",
    "--cap-drop",
    "ALL",
    "--security-opt",
    "no-new-privileges",
    "--user",
    "10001:10001",
)


def _digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _name(value):
    return PACKAGE_NAME.sub("-", value.lower())


def _command(args, runner):
    result = runner(args, capture_output=True, text=True, timeout=30, check=False)
    if result.returncode or len(result.stdout) > 1_048_576:
        raise ValueError("S1ImageInventoryCommandFailed")
    return result.stdout


def _context(context):
    context = Path(context)
    provenance = json.loads((context / "provenance.json").read_text())
    if (
        set(provenance)
        != {
            "review_only",
            "base",
            "lock_sha256",
            "files",
            "sbom_scope",
            "image_digest_verified",
            "offline_wheelhouse_verified",
            "offline_os_patch_verified",
        }
        or provenance["review_only"] is not True
        or provenance["base"] != build.BASE
        or provenance["lock_sha256"] != build.sha256(build.ROOT / "uv.lock")
        or provenance["image_digest_verified"] is not False
    ):
        raise ValueError("S1ImageBuildContextMismatch")
    files = provenance["files"]
    wheels = sorted((context / "wheels").glob("*.whl"))
    dependencies = sorted((context / "deps").glob("*.whl"))
    os_patches = sorted((context / "os-debs").glob("*.deb"))
    expected = {
        "Containerfile",
        "requirements.txt",
        "lock-dependencies.cdx.json",
        *("wheels/" + path.name for path in wheels),
        *("deps/" + path.name for path in dependencies),
        *("os-debs/" + path.name for path in os_patches),
    }
    if (
        set(files) != expected
        or len(wheels) != len(build.PACKAGES)
        or {path.name.split("-", 1)[0] for path in wheels}
        != {package.replace("-", "_") for package in build.PACKAGES}
        or files["Containerfile"] != build.sha256(build.ROOT / "deploy/nri-s1/Containerfile")
    ):
        raise ValueError("S1ImageBuildContextMismatch")
    for relative, expected_hash in files.items():
        if (
            not re.fullmatch(r"[a-f0-9]{64}", expected_hash)
            or build.sha256(context / relative) != expected_hash
        ):
            raise ValueError("S1ImageBuildContextMismatch")
    if dependencies:
        try:
            build._verified_dependency_wheels(context / "requirements.txt", context / "deps")
        except ValueError as exc:
            raise ValueError("S1ImageDependencyPinMismatch") from exc
    if provenance["offline_wheelhouse_verified"] is not bool(dependencies):
        raise ValueError("S1ImageBuildContextMismatch")
    if provenance["offline_os_patch_verified"] is not bool(os_patches):
        raise ValueError("S1ImageBuildContextMismatch")
    if os_patches:
        if len(os_patches) != 1:
            raise ValueError("S1ImageOSPatchMismatch")
        try:
            build._verified_os_patch(os_patches[0])
        except ValueError as exc:
            raise ValueError("S1ImageOSPatchMismatch") from exc
    pins = {}
    for line in (context / "requirements.txt").read_text().splitlines():
        match = re.match(r"^([A-Za-z0-9_.-]+)==([^\s;]+)", line)
        if match:
            name = _name(match[1])
            if name in pins:
                raise ValueError("S1ImageDependencyPinMismatch")
            pins[name] = match[2]
    for wheel in wheels:
        name, version = wheel.name.split("-", 2)[:2]
        if _name(name) in pins:
            raise ValueError("S1ImageDependencyPinMismatch")
        pins[_name(name)] = version
    if not pins:
        raise ValueError("S1ImageDependencyPinMismatch")
    return provenance, pins, bool(dependencies), bool(os_patches)


def _os_inventory(raw):
    packages = {}
    for line in raw.splitlines():
        fields = line.split("\t")
        if len(fields) != 4 or fields[0] != "ii " or not all(fields[1:]):
            raise ValueError("S1ImageOSInventoryInvalid")
        _, name, version, architecture = fields
        if name in packages:
            raise ValueError("S1ImageOSInventoryInvalid")
        packages[name] = {"name": name, "version": version, "architecture": architecture}
    if not packages or "dpkg" not in packages:
        raise ValueError("S1ImageOSInventoryInvalid")
    return sorted(packages.values(), key=lambda row: row["name"])


def _python_inventory(raw, pins):
    values = json.loads(raw)
    if type(values) is not list:
        raise ValueError("S1ImagePythonInventoryInvalid")
    packages = {}
    for row in values:
        if (
            type(row) is not dict
            or set(row) != {"name", "version"}
            or not all(type(row[key]) is str and row[key] for key in ("name", "version"))
        ):
            raise ValueError("S1ImagePythonInventoryInvalid")
        name = _name(row["name"])
        if name in packages:
            raise ValueError("S1ImagePythonInventoryInvalid")
        packages[name] = {"name": name, "version": row["version"]}
    if any(
        packages.get(name, {}).get("version") != version for name, version in pins.items()
    ) or set(packages) - set(pins) != {"pip"}:
        raise ValueError("S1ImageDependencyPinMismatch")
    return sorted(packages.values(), key=lambda row: row["name"])


def inspect(context, image_ref, expected_image_id, *, runner=subprocess.run):
    """Verify local package metadata against a hash-pinned context and image ID."""
    if IMAGE_ID.fullmatch(expected_image_id) is None or not image_ref or image_ref.startswith("-"):
        raise ValueError("S1ImageIDRequired")
    provenance, pins, offline_wheelhouse_verified, offline_os_patch_verified = _context(context)
    info = json.loads(
        _command(["docker", "image", "inspect", image_ref, "--format", "{{json .}}"], runner)
    )
    if (
        info.get("Id") != expected_image_id
        or info.get("Os") != "linux"
        or info.get("Architecture") not in {"amd64", "arm64"}
        or info.get("Config", {}).get("User") != "10001:10001"
        or info.get("Config", {}).get("Entrypoint") != ["/usr/local/bin/gpu-platform-nri-canary"]
        or not info.get("RootFS", {}).get("Layers")
        or not all(IMAGE_ID.fullmatch(layer) for layer in info["RootFS"]["Layers"])
    ):
        raise ValueError("S1ImageIdentityMismatch")
    repo_digests = info.get("RepoDigests", [])
    if type(repo_digests) is not list or any(
        type(value) is not str
        or re.fullmatch(r"[a-zA-Z0-9./:_-]+@sha256:[a-f0-9]{64}", value) is None
        for value in repo_digests
    ):
        raise ValueError("S1ImageIdentityMismatch")
    os_packages = _os_inventory(
        _command(
            [
                *DOCKER_RUN,
                "--entrypoint",
                "/usr/bin/dpkg-query",
                expected_image_id,
                "-W",
                "-f=${db:Status-Abbrev}\\t${Package}\\t${Version}\\t${Architecture}\\n",
            ],
            runner,
        )
    )
    if offline_os_patch_verified and not any(
        row["name"] == build.OS_PATCH_FIELDS[0] and row["version"] == build.OS_PATCH_FIELDS[1]
        for row in os_packages
    ):
        raise ValueError("S1ImageOSPatchMismatch")
    python_packages = _python_inventory(
        _command(
            [
                *DOCKER_RUN,
                "--entrypoint",
                "/usr/local/bin/python",
                expected_image_id,
                "-I",
                "-B",
                "-c",
                PYTHON_INVENTORY,
            ],
            runner,
        ),
        pins,
    )
    return {
        "image_id": expected_image_id,
        "architecture": info["Architecture"],
        "user": info["Config"]["User"],
        "base": provenance["base"],
        "lock_sha256": provenance["lock_sha256"],
        "build_context_files_digest": _digest(provenance["files"]),
        "offline_wheelhouse_verified": offline_wheelhouse_verified,
        "offline_os_patch_verified": offline_os_patch_verified,
        "rootfs_layers_digest": _digest(info["RootFS"]["Layers"]),
        "repo_digests_recorded": repo_digests,
        "os_package_count": len(os_packages),
        "os_packages_sha256": _digest(os_packages),
        "python_package_count": len(python_packages),
        "python_packages_sha256": _digest(python_packages),
        "os_packages": os_packages,
        "python_packages": python_packages,
        "inventory_scope": "installed dpkg and Python distributions only; not complete OCI layer/file SBOM",
        "image_built_from_context_proven": False,
        "registry_pull_verified": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Inspect only a pinned local S1 OCI image")
    parser.add_argument("--context", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--expected-image-id", required=True)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--packages-output", help="new owner-only package report under /tmp")
    args = parser.parse_args(argv)
    report = inspect(args.context, args.image, args.expected_image_id)
    if args.packages_output:
        report["packages_output_sha256"] = write_inventory(args.packages_output, report)
    if not args.full:
        report.pop("os_packages")
        report.pop("python_packages")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
