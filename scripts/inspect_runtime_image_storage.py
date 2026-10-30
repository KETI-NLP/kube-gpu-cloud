"""Inspect fully verified OCI storage inputs; never unpack/admit a workload.

The native snapshotter copies parent trees. Report per-layer regular-file
copy estimates using explicit filesystem block geometry, not TAR size alone.
Metadata, cache sharing and live free-space races require separate review.
"""

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.runtime_image import archive_storage  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--reference", required=True)
    parser.add_argument("--architecture", choices=("amd64", "arm64"), required=True)
    parser.add_argument("--block-size", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        report = archive_storage(
            args.archive, args.reference, args.architecture, block_size=args.block_size
        )
    except Exception:
        parser.exit(1, "RuntimeImageStorageInspectionRejected\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
