"""Reproduce the unchanged CRI schema descriptor with the locked compiler."""

import argparse
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "packages/evidence/src/gpu_platform_evidence/proto/cri"
SOURCE_SHA = "a1ac3e1b238569cee4f5e65cbd826c6fe316fe4721d1d45a8b6c1fbe435de7aa"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source = DIRECTORY / "api.proto"
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError("Pinned upstream CRI schema changed")
    with tempfile.TemporaryDirectory(prefix="gp-cri-proto-") as temporary:
        output = Path(temporary) / "api.pb"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "grpc_tools.protoc",
                "-I",
                str(DIRECTORY),
                "--descriptor_set_out=" + str(output),
                "--include_imports",
                str(source),
            ],
            check=True,
            capture_output=True,
            timeout=15,
        )
        target = DIRECTORY / "api.pb"
        if args.check:
            if target.read_bytes() != output.read_bytes():
                raise ValueError("Generated CRI descriptor is stale")
        else:
            target.write_bytes(output.read_bytes())
    print("CRI upstream schema and generated descriptor: current")


if __name__ == "__main__":
    main()
