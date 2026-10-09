"""Release-source credentials through the SAME sealed material engine.

Explicit release-only profile; never allocation key reuse, fact construction,
native fence/deadline/physical return, signed custody, or accounting authority.
Each independently declared capability owns a fresh source/epoch/key/token.
Explicit v2 changes epoch/key/token for the same source through existing CAS.
No outbox/session/history is created here. Partial roots are retained.
"""

import argparse
import sys

from gpu_platform_evidence import canonical

from gpu_platform_agent import runtime_allocation_material as core
from gpu_platform_agent.strict_json import decode_json

PROFILE = core.RELEASE_PROFILE
ROTATION_PROFILE = core.RELEASE_ROTATION_PROFILE
FILES, NAME = core.FILES, core.NAME


class ReleaseMaterialError(ValueError):
    def __init__(self):
        super().__init__("RuntimeReleaseMaterialRejected")


def prepare(value):
    try:
        return core._prepare(value, "release")
    except Exception:
        raise ReleaseMaterialError() from None


def show(value):
    try:
        return core._show(value, "release")
    except Exception:
        raise ReleaseMaterialError() from None


def register(value):
    try:
        return core._register(value, "release")
    except Exception:
        raise ReleaseMaterialError() from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for name in ("prepare", "show", "register"):
        action.add_argument("--" + name, metavar="PRIVATE_CONFIG")
    args = parser.parse_args()
    try:
        name = next(n for n in ("prepare", "show", "register") if getattr(args, n))
        value = decode_json(core._read(getattr(args, name)), "release material config")
        print(canonical(globals()[name](value)).decode("ascii"))
    except Exception:
        print("RuntimeReleaseMaterialRejected", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
