"""FIRST empty native-runc directory only, not native ownership or authority.

Trusted installer on a previously approved host mount. Original prefix manifest,
state parent and kernel boot are independent inputs. Existing or partial leaves
are refused and preserved, never deleted/repaired/adopted on response loss.
"""

import argparse
import hashlib
import json
import os
import stat
from pathlib import Path

from gpu_platform_agent.scoped_runc import opened, path_parts
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence.node_observation import sha, uuid

BOOT = Path("/proc/sys/kernel/random/boot_id")
PLATFORM = Path("/var/lib/gpu-platform")
LEAF = "native-runc"
CONTRACT = "gpu-platform-native-root-first-preparation/v1"


def check(value):
    if not value:
        raise ValueError("NativeRootPreparationRejected")


def pin(info):
    return dict(
        device=info.st_dev,
        inode=info.st_ino,
        owner=info.st_uid,
        group=info.st_gid,
        mode=info.st_mode,
    )


def manifest(prefix, expected):
    with opened(str(prefix / "manifest.json"), directory=False) as fd:
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid())
        check(before.st_nlink == 1 and not before.st_mode & 0o6022)
        check(0 < before.st_size <= 2 * 1024**2)
        raw = b""
        while part := os.read(fd, min(65536, before.st_size + 1 - len(raw))):
            raw += part
            check(len(raw) <= before.st_size)
        after = os.fstat(fd)
        check(pin(after) == pin(before))
        check(
            (after.st_size, after.st_nlink, after.st_mtime_ns, after.st_ctime_ns)
            == (before.st_size, before.st_nlink, before.st_mtime_ns, before.st_ctime_ns)
        )
        check(len(raw) == before.st_size and hashlib.sha256(raw).hexdigest() == expected)
        return pin(before)


def prepare(prefix, expected_manifest, expected_parent, expected_boot):
    path_parts(str(prefix))
    prefix = Path(prefix)
    check(prefix.parent == PLATFORM and prefix.name.startswith("runtime-pilot-"))
    check(len(prefix.name) <= 128)
    sha(expected_manifest)
    uuid(expected_boot)
    check(
        type(expected_parent) is dict
        and set(expected_parent) == {"device", "inode", "owner", "group", "mode"}
    )
    check(all(type(v) is int and v >= 0 for v in expected_parent.values()))
    check(expected_parent["device"] > 0 and expected_parent["inode"] > 0)
    check(
        expected_parent["owner"] == os.geteuid()
        and expected_parent["group"] == os.getegid()
        and expected_parent["mode"] == 0o40700
    )
    check(BOOT.read_text().strip() == expected_boot)
    original_manifest = manifest(prefix, expected_manifest)
    parent_path = prefix / "state"
    with opened(str(parent_path), directory=True) as parent:
        check(pin(os.fstat(parent)) == expected_parent)
        os.mkdir(LEAF, 0o700, dir_fd=parent)  # exclusive; uncertainty is preserved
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
            check(pin(os.fstat(child)) == pin(created) and not os.listdir(child))
            os.fsync(child)
            check(pin(os.stat(LEAF, dir_fd=parent, follow_symlinks=False)) == pin(created))
        finally:
            os.close(child)
        os.fsync(parent)
        check(pin(os.fstat(parent)) == expected_parent)
        with opened(str(parent_path), directory=True) as current:
            check(pin(os.fstat(current)) == expected_parent)
        check(BOOT.read_text().strip() == expected_boot)
        check(manifest(prefix, expected_manifest) == original_manifest)
    return dict(
        contract=CONTRACT,
        path=str(parent_path / LEAF),
        boot_id=expected_boot,
        manifest_sha256=expected_manifest,
        parent=expected_parent,
        created=pin(created),
        existing_or_partial_directory_adopted=False,
        runtime_started=False,
        source_key_or_epoch_changed=False,
        allocation_fence_release_accounting_authority=False,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--state-pin", required=True)
    parser.add_argument("--boot-id", required=True)
    args = parser.parse_args(argv)
    try:
        check(os.geteuid() == os.getegid() == 0)
        raw = args.state_pin.encode()
        check(len(raw) <= 4096)
        expected = decode_json(raw, "NativeRootPreparationRejected")
        result = prepare(args.prefix, args.manifest_sha256, expected, args.boot_id)
    except Exception:
        print("NativeRootPreparationRejected")
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
