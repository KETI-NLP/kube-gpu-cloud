"""Explicit FIRST release raw custody, sharing the original empty-source engine.

Never adopt/repair a lost root or synthesize allocation, fence or return facts.
"""

import argparse
import json
import sys

from gpu_platform_agent.runtime_allocation_source_install import NAME as NAME
from gpu_platform_agent.runtime_allocation_source_install import _initialize
from gpu_platform_agent.scoped_runc import file_bytes, opened
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-runtime-release-source-initialize/v1"


class ReleaseSourceInstallError(ValueError):
    def __init__(self):
        super().__init__("RuntimeReleaseSourceInitializeRejected")


def initialize(value):
    try:
        return _initialize(value, "release")
    except Exception:
        raise ReleaseSourceInstallError() from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--initialize", required=True, metavar="PRIVATE_CONFIG")
    args = parser.parse_args(argv)
    try:
        with opened(args.initialize, directory=False) as fd:
            value = decode_json(file_bytes(fd, 32768), "release source initialize")
        result = initialize(value)
    except Exception:
        print("RuntimeReleaseSourceInitializeRejected", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
