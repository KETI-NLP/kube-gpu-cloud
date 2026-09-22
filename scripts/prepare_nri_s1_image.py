"""Create an S1 OCI build context from the frozen lock and local package wheels.

Build artifacts live only in a fresh /tmp directory. This does not call Docker,
read a host socket, or imply the candidate manifest is authorized to apply.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = (
    "gpu-platform-contracts",
    "gpu-platform-evidence",
    "gpu-platform-training-sdk",
    "gpu-platform-agent",
)
BASE = "docker.io/library/python:3.12-slim-bookworm@sha256:9c47360a2a0355e2da18516d0b1c2126ec22c195d2185e97347c9d98398c5bef"
OS_PATCH_FILE = "libpcre2-8-0_10.42-1+deb12u1_amd64.deb"
OS_PATCH_SHA256 = "81c5502941118a24d47af69a17b8b0b9548d75cc6d72b3eb3fe01047b46fa10e"
OS_PATCH_SIZE = 261352
OS_PATCH_FIELDS = ("libpcre2-8-0", "10.42-1+deb12u1", "amd64")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _name(value):
    return re.sub(r"[-_.]+", "-", value.lower())


def _requirements(path):
    pins: dict[str, tuple[str, set[str]]] = {}
    current = None
    for line in Path(path).read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            match = re.match(r"^([A-Za-z0-9_.-]+)==([^\s;]+)", line)
            if match is None:
                raise ValueError("S1DependencyRequirementInvalid")
            current = _name(match[1])
            if current in pins:
                raise ValueError("S1DependencyRequirementInvalid")
            pins[current] = (match[2], set())
        if current is None:
            raise ValueError("S1DependencyRequirementInvalid")
        pins[current][1].update(re.findall(r"--hash=sha256:([a-f0-9]{64})", line))
    if not pins or any(not row[1] for row in pins.values()):
        raise ValueError("S1DependencyRequirementInvalid")
    return pins


def _verified_dependency_wheels(requirements, wheelhouse):
    pins = _requirements(requirements)
    directory = Path(wheelhouse)
    if not directory.is_dir() or directory.is_symlink():
        raise ValueError("S1DependencyWheelhouseInvalid")
    files = sorted(directory.iterdir())
    seen = set()
    if len(files) != len(pins):
        raise ValueError("S1DependencyWheelhouseInvalid")
    for path in files:
        parts = path.name.split("-", 2)
        if (
            path.suffix != ".whl"
            or path.is_symlink()
            or not path.is_file()
            or len(parts) != 3
            or _name(parts[0]) not in pins
        ):
            raise ValueError("S1DependencyWheelhouseInvalid")
        name = _name(parts[0])
        if name in seen or parts[1] != pins[name][0] or sha256(path) not in pins[name][1]:
            raise ValueError("S1DependencyWheelhouseInvalid")
        seen.add(name)
    if seen != set(pins):
        raise ValueError("S1DependencyWheelhouseInvalid")
    return files


def stage_dependencies(context, wheelhouse):
    """Add only hash-matched wheels to a prepared context; never access a package index."""
    context = Path(context)
    source = Path(wheelhouse)
    files = _verified_dependency_wheels(context / "requirements.txt", source)
    destination = context / "deps"
    destination.mkdir(mode=0o700, exist_ok=True)
    if any(destination.iterdir()) and source.resolve() != destination.resolve():
        raise ValueError("S1DependencyWheelhouseInvalid")
    for path in files:
        target = destination / path.name
        if path.resolve() != target.resolve():
            shutil.copyfile(path, target)
    copied = _verified_dependency_wheels(context / "requirements.txt", destination)
    provenance_path = context / "provenance.json"
    provenance = json.loads(provenance_path.read_text())
    provenance["files"].update({"deps/" + path.name: sha256(path) for path in copied})
    provenance["offline_wheelhouse_verified"] = True
    provenance_path.write_text(json.dumps(provenance, sort_keys=True, indent=2) + "\n")
    return provenance


def _deb_fields(path):
    result = subprocess.run(
        ["dpkg-deb", "-f", str(path), "Package", "Version", "Architecture"],
        check=True,
        capture_output=True,
        text=True,
        timeout=10,
    )
    lines = result.stdout.splitlines()
    names = ("Package", "Version", "Architecture")
    if len(lines) != len(names) or any(
        not line.startswith(name + ": ") for line, name in zip(lines, names, strict=True)
    ):
        raise ValueError("S1OSPatchInvalid")
    return tuple(line.split(": ", 1)[1] for line in lines)


def _verified_os_patch(path):
    """Pin the single apt-authenticated Debian security package before staging."""
    path = Path(path)
    try:
        info = path.lstat()
    except OSError as exc:
        raise ValueError("S1OSPatchInvalid") from exc
    if (
        path.name != OS_PATCH_FILE
        or not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or info.st_size != OS_PATCH_SIZE
        or sha256(path) != OS_PATCH_SHA256
    ):
        raise ValueError("S1OSPatchInvalid")
    try:
        fields = _deb_fields(path)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("S1OSPatchInvalid") from exc
    if fields != OS_PATCH_FIELDS:
        raise ValueError("S1OSPatchInvalid")
    return path


def stage_os_patch(context, package):
    """Add only the exact Bookworm amd64 pcre2 fix to a fresh build context."""
    context = Path(context)
    source = _verified_os_patch(package)
    destination = context / "os-debs"
    destination.mkdir(mode=0o700, exist_ok=True)
    if any(destination.iterdir()) and source.resolve() != (destination / OS_PATCH_FILE).resolve():
        raise ValueError("S1OSPatchInvalid")
    target = destination / OS_PATCH_FILE
    if source.resolve() != target.resolve():
        shutil.copyfile(source, target)
    _verified_os_patch(target)
    provenance_path = context / "provenance.json"
    provenance = json.loads(provenance_path.read_text())
    provenance["files"]["os-debs/" + OS_PATCH_FILE] = sha256(target)
    provenance["offline_os_patch_verified"] = True
    provenance_path.write_text(json.dumps(provenance, sort_keys=True, indent=2) + "\n")
    return provenance


def prepare(*, uv=None, parent="/tmp"):
    """Produce a fresh, source-free context and lock dependency inventory."""
    uv = Path(uv) if uv is not None else ROOT / ".venv/bin/uv"
    context = Path(tempfile.mkdtemp(prefix="gpu-nri-s1-context-", dir=parent))
    wheels = context / "wheels"
    wheels.mkdir(mode=0o700)
    (context / "deps").mkdir(mode=0o700)
    (context / "os-debs").mkdir(mode=0o700)
    environment = {**os.environ, "UV_OFFLINE": "1", "UV_FROZEN": "1"}
    environment.setdefault("UV_CACHE_DIR", str(ROOT / ".local/uv-cache"))
    for package in PACKAGES:
        subprocess.run(
            [
                str(uv),
                "build",
                "--offline",
                "--package",
                package,
                "--wheel",
                "--out-dir",
                str(wheels),
            ],
            check=True,
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
        )
    export_options = [
        str(uv),
        "export",
        "--offline",
        "--frozen",
        "--no-dev",
        "--package",
        "gpu-platform-agent",
        "--no-emit-local",
        "--no-annotate",
        "--no-header",
    ]
    subprocess.run(
        [
            *export_options,
            "--format",
            "requirements.txt",
            "--output-file",
            str(context / "requirements.txt"),
        ],
        check=True,
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        [
            *export_options,
            "--format",
            "cyclonedx1.5",
            "--output-file",
            str(context / "lock-dependencies.cdx.json"),
        ],
        check=True,
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
    )
    files = sorted(wheels.glob("*.whl"))
    names = {path.name.split("-", 1)[0] for path in files}
    requirements = (context / "requirements.txt").read_text()
    sbom = json.loads((context / "lock-dependencies.cdx.json").read_text())
    if (
        len(files) != len(PACKAGES)
        or names != {package.replace("-", "_") for package in PACKAGES}
        or not requirements.strip()
        or "file://" in requirements
        or "-e " in requirements
        or sbom.get("bomFormat") != "CycloneDX"
        or sbom.get("specVersion") != "1.5"
    ):
        raise RuntimeError("IncompleteS1BuildContext")
    shutil.copyfile(ROOT / "deploy/nri-s1/Containerfile", context / "Containerfile")
    manifest = {
        "review_only": True,
        "base": BASE,
        "lock_sha256": sha256(ROOT / "uv.lock"),
        "files": {
            str(path.relative_to(context)): sha256(path)
            for path in [
                context / "Containerfile",
                context / "requirements.txt",
                context / "lock-dependencies.cdx.json",
                *files,
            ]
        },
        "sbom_scope": "lock dependency graph, not built OCI layers",
        "image_digest_verified": False,
        "offline_wheelhouse_verified": False,
        "offline_os_patch_verified": False,
    }
    (context / "provenance.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    return context, manifest


def main():
    parser = argparse.ArgumentParser(description="Prepare locked S1 image context")
    parser.add_argument("--wheelhouse")
    parser.add_argument("--os-patch")
    args = parser.parse_args()
    context, manifest = prepare()
    if args.wheelhouse:
        manifest = stage_dependencies(context, args.wheelhouse)
    if args.os_patch:
        manifest = stage_os_patch(context, args.os_patch)
    print(json.dumps({"context": str(context), "provenance": manifest}, sort_keys=True))


if __name__ == "__main__":
    main()
