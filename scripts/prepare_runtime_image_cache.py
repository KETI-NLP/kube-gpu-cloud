"""Explicit offline cache seed/recheck, before daemon startup or reservation."""

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.runtime_image_cache import (  # noqa: E402
    prepare_cache,
    recover_cache,
    verify_cache,
)
from gpu_platform_agent.scoped_runc import file_bytes, opened  # noqa: E402
from gpu_platform_agent.strict_json import decode_json  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("seed", "check", "recover"))
    parser.add_argument("--request", required=True)
    args = parser.parse_args(argv)
    try:
        with opened(args.request, directory=False) as fd:
            request = decode_json(file_bytes(fd, 1048576), "RuntimeOfflineImageCacheRequest")
        if args.mode == "seed":
            result = prepare_cache(**request)
        elif args.mode == "recover":
            result = recover_cache(**request)
        else:
            result = verify_cache(**request)
    except Exception:
        parser.exit(1, "RuntimeOfflineImageCacheRejected\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
