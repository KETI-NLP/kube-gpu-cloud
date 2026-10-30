"""Create a bounded final rootfs before admission; no native/GPU/DB effects."""

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.runtime_image_prepare import prepare_image  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "reference", "parent", "name"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--architecture", choices=("amd64", "arm64"), required=True)
    parser.add_argument("--max-regular-bytes", type=int, required=True)
    parser.add_argument("--max-entries", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        result = prepare_image(**vars(args))
    except Exception:
        parser.exit(1, "RuntimeImagePreparationRejected\n")
    print(
        json.dumps(
            dict(
                profile="runtime-final-image-preparation/v1",
                rootfs=result.record(),
                native_snapshot_registered=False,
                space_reserved=False,
                allocation_fence_release_accounting_authority=False,
            ),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
