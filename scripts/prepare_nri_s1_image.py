"""Create an S1 OCI build context from the frozen lock and local package wheels.

Build artifacts live only in a fresh /tmp directory. This does not call Docker,
read a host socket, or imply the candidate manifest is authorized to apply.
"""

import hashlib
import json
import os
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


def prepare(*, uv=None, parent="/tmp"):
    """Produce a fresh, source-free context and lock dependency inventory."""
    uv = Path(uv) if uv is not None else ROOT / ".venv/bin/uv"
    context = Path(tempfile.mkdtemp(prefix="gpu-nri-s1-context-", dir=parent))
    wheels = context / "wheels"
    wheels.mkdir(mode=0o700)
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
    }
    (context / "provenance.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    return context, manifest


def main():
    context, manifest = prepare()
    print(json.dumps({"context": str(context), "provenance": manifest}, sort_keys=True))


if __name__ == "__main__":
    main()
