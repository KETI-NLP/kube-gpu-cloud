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


def prepare(*, uv=None, parent="/tmp"):
    """Produce a fresh, source-free context and lock dependency inventory."""
    uv = Path(uv) if uv is not None else ROOT / ".venv/bin/uv"
    context = Path(tempfile.mkdtemp(prefix="gpu-nri-s1-context-", dir=parent))
    wheels = context / "wheels"
    wheels.mkdir(mode=0o700)
    (context / "deps").mkdir(mode=0o700)
    environment = {**os.environ, "UV_OFFLINE": "1", "UV_FROZEN": "1"}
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
    }
    (context / "provenance.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    return context, manifest


def main():
    parser = argparse.ArgumentParser(description="Prepare locked S1 image context")
    parser.add_argument("--wheelhouse")
    args = parser.parse_args()
    context, manifest = prepare()
    if args.wheelhouse:
        manifest = stage_dependencies(context, args.wheelhouse)
    print(json.dumps({"context": str(context), "provenance": manifest}, sort_keys=True))


if __name__ == "__main__":
    main()
