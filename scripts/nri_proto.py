"""Verify pinned NRI 0.11 / ttrpc 1.2.7 schemas and reproduce the descriptor offline."""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "packages/evidence/src/gpu_platform_evidence/proto/nri"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, entry in json.loads((DIRECTORY / "sources.json").read_text()).items():
        if hashlib.sha256((DIRECTORY / name).read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError("Pinned NRI schema changed: " + name)
    with tempfile.TemporaryDirectory() as temporary:
        generated = Path(temporary) / "nri.pb"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "grpc_tools.protoc",
                "-I",
                str(DIRECTORY),
                "--descriptor_set_out=" + str(generated),
                "--include_imports",
                str(DIRECTORY / "api.proto"),
                str(DIRECTORY / "request.proto"),
            ],
            check=True,
            capture_output=True,
            timeout=15,
        )
        target = DIRECTORY / "nri.pb"
        if args.check:
            if target.read_bytes() != generated.read_bytes():
                raise ValueError("NRI descriptor is stale")
        else:
            target.write_bytes(generated.read_bytes())
    print("NRI 0.11 / ttrpc 1.2.7 schemas and descriptor: current")


if __name__ == "__main__":
    main()
