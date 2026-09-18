"""Compatibility entry point for the shared bounded process guard."""

import sys

from gpu_platform.domain.serving_guard import run

if __name__ == "__main__":
    sys.exit(run(sys.argv[1], sys.argv[2:]))
