"""Create only the missing NRI journal parent on a pinned, approved host.

Trusted installer utility, not a source/lease/fence or accounting grant. Existing
directories, partial attempts and changed parents are refused, never repaired.
Run inside the approved host mount; no credential, network or socket access.
"""

import argparse
import json
import os
import stat
from pathlib import Path

from gpu_platform_agent.scoped_runc import opened
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence.node_observation import uuid

PARENT = Path("/var/lib/gpu-platform")
LEAF = "boundary-observer"
BOOT = Path("/proc/sys/kernel/random/boot_id")
CONTRACT = "gpu-platform-nri-journal-parent-creation/v1"


def check(value):
    if not value:
        raise ValueError("NRIJournalParentPreparationRejected")


def pin(info):
    return dict(
        device=info.st_dev,
        inode=info.st_ino,
        owner=info.st_uid,
        group=info.st_gid,
        mode=info.st_mode,
    )


def prepare(expected_parent, expected_boot):
    uuid(expected_boot)
    check(
        type(expected_parent) is dict
        and set(expected_parent) == {"device", "inode", "owner", "group", "mode"}
    )
    check(all(type(v) is int and v >= 0 for v in expected_parent.values()))
    check(
        expected_parent["inode"] > 0
        and expected_parent["owner"] == os.geteuid()
        and expected_parent["group"] == os.getegid()
        and expected_parent["mode"] == 0o40755
    )
    check(BOOT.read_text().strip() == expected_boot)
    with opened(str(PARENT), directory=True) as parent:
        check(pin(os.fstat(parent)) == expected_parent)
        # mkdir is exclusive: no adoption of a directory/symlink or an old
        # response-lost attempt. Preserve created bytes on all later failures.
        os.mkdir(LEAF, mode=0o700, dir_fd=parent)
        created = os.stat(LEAF, dir_fd=parent, follow_symlinks=False)
        check(
            stat.S_ISDIR(created.st_mode)
            and created.st_uid == os.geteuid()
            and created.st_gid == os.getegid()
            and stat.S_IMODE(created.st_mode) == 0o700
        )
        child = os.open(
            LEAF, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent
        )
        try:
            check(pin(os.fstat(child)) == pin(created))
            os.fchmod(child, 0o755)
            os.fsync(child)
            result = pin(os.fstat(child))
            check(result == {**pin(created), "mode": 0o40755})
            check(pin(os.stat(LEAF, dir_fd=parent, follow_symlinks=False)) == result)
        finally:
            os.close(child)
        os.fsync(parent)
        check(pin(os.fstat(parent)) == expected_parent)
        with opened(str(PARENT), directory=True) as current:
            check(pin(os.fstat(current)) == expected_parent)
        check(BOOT.read_text().strip() == expected_boot)
    return dict(
        contract=CONTRACT,
        path=str(PARENT / LEAF),
        boot_id=expected_boot,
        parent=expected_parent,
        created=result,
        existing_directory_adopted=False,
        source_created=False,
        socket_connected_or_leased=False,
        allocation_fence_release_or_accounting_authority=False,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent-pin", required=True)
    parser.add_argument("--boot-id", required=True)
    args = parser.parse_args(argv)
    try:
        check(os.geteuid() == os.getegid() == 0)
        raw = args.parent_pin.encode()
        check(len(raw) <= 4096)
        expected = decode_json(raw, "NRIJournalParentPreparationRejected")
        result = prepare(expected, args.boot_id)
    except Exception:
        print("NRIJournalParentPreparationRejected")
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
