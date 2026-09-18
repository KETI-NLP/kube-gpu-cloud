"""Reproduce the wire descriptor from the unmodified, SHA-pinned upstream schema."""

import argparse
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "packages/evidence/src/gpu_platform_evidence/proto"
SOURCE_SHA = "f65bc77eb41334effc87fdd8c234bdcdbf01a64122010dca50a6fecfaed9390c"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source = DIRECTORY / "podresources.proto"
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError("Pinned upstream PodResources schema changed")
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "podresources.pb"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "grpc_tools.protoc",
                "-I",
                str(DIRECTORY),
                "--descriptor_set_out=" + str(path),
                "--include_imports",
                str(source),
            ],
            check=True,
            capture_output=True,
            timeout=15,
        )
        target = DIRECTORY / "podresources.pb"
        if args.check:
            if target.read_bytes() != path.read_bytes():
                raise ValueError("Generated PodResources descriptor is stale")
        else:
            target.write_bytes(path.read_bytes())
    print("PodResources upstream schema and generated descriptor: current")


if __name__ == "__main__":
    main()
