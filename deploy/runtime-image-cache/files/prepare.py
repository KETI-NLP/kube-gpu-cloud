"""Seed one new cache for a specific run from the already approved OCI archives."""

import fcntl
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from uuid import UUID

from gpu_platform_agent.runtime_daemon_process import image_store_inventory
from gpu_platform_agent.runtime_image_cache import current_root, pin, prepare_cache
from gpu_platform_agent.scoped_runc import file_bytes, opened


def require(condition):
    if not condition:
        raise ValueError("AttemptImageCacheRejected")


def prepare(value):
    prefix = Path(value["prefix"])
    require(re.fullmatch(r"/var/lib/gpu-platform/runtime-pilot-[a-f0-9]{32}", str(prefix)))
    attempt = UUID(value["attemptID"])
    require(str(attempt) == value["attemptID"])
    boot_file = Path("/proc/sys/kernel/random/boot_id")
    require(Path("/etc/hostname").read_text().strip() == value["name"])
    require(boot_file.read_text().strip() == value["bootID"])
    require(os.getresuid() == os.getresgid() == (0, 0, 0))
    with opened(str(prefix / "manifest.json"), directory=False) as fd:
        raw = file_bytes(fd, 16 * 1024**2)
    require(hashlib.sha256(raw).hexdigest() == value["manifestSHA"])
    manifest = json.loads(raw)
    helper = "bin/containerd-shim-gpu-platform-v1"
    helper_sha = manifest["files"][helper]["sha256"]
    require(helper_sha == value["helperSHA"])
    images = value["images"]
    require(len(images) == 2 and len({image["reference"] for image in images}) == 2)
    for image in images:
        require(set(image) == {"archive", "reference", "architecture"})
        require(image["architecture"] == manifest["architecture"])
        require(
            re.fullmatch(
                r"/var/lib/gpu-platform/runtime-pilot-[a-f0-9]{32}/images/[A-Za-z0-9._-]+\.tar",
                image["archive"],
            )
        )
        require(re.fullmatch(r"[^\s@]+@sha256:[a-f0-9]{64}", image["reference"]))

    base = prefix / "tmp"
    name = "offline-cache-" + attempt.hex
    target = base / name
    with opened(str(base), directory=True) as parent:
        require(os.fstat(parent).st_uid == 0 and not os.fstat(parent).st_mode & 0o022)
        # An existing path, including an interrupted preparation, belongs to its
        # original attempt. The installer never overwrites or adopts it.
        os.mkdir(name, 0o700, dir_fd=parent)
        os.fsync(parent)
    with opened(str(target), directory=True) as attempt_fd:
        require(os.fstat(attempt_fd).st_uid == 0 and os.fstat(attempt_fd).st_mode == 0o40700)
        os.mkdir("root", 0o700, dir_fd=attempt_fd)
        os.mkdir("stage", 0o700, dir_fd=attempt_fd)
        os.fsync(attempt_fd)
    cache = str(target / "root")
    with opened(cache, directory=True) as fd:
        root_pin = pin(fd)
    outcome = prepare_cache(
        images,
        root=cache,
        expected_root_pin=root_pin,
        stage=str(target / "stage"),
        helper=str(prefix / helper),
        helper_sha256=helper_sha,
        max_regular_bytes=64 * 1024**3,
        max_entries=600_000,
        storage_policy=dict(
            active_copies=[1, 1],
            archive_copies_to_write=[0, 0],
            additional_bytes=1024**3,
            additional_inodes=2048,
            headroom_bytes=512 * 1024**2,
            headroom_inodes=8192,
        ),
    )
    require(outcome["status"] == "OfflineImageCacheVerifiedNotAdmitted")
    require(boot_file.read_text().strip() == value["bootID"])
    store = {k: root_pin[k] for k in ("device", "inode", "owner", "mode")}
    with opened(cache, directory=True) as fd:
        current_root(cache, root_pin, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        image_store_inventory(
            dict(root=cache, root_pin=store, helper_sha256=helper_sha), str(prefix), fd
        )
    result = {
        "node": value["name"],
        "boot_id": value["bootID"],
        "attempt_id": str(attempt),
        "state": outcome["status"],
        "image_store": dict(root=cache, root_pin=store, helper_sha256=helper_sha),
    }
    if "storage" in value:
        # This chroot-only alias is not the host-side CSI publish path.
        result["volume_relative_root"] = name + "/root"
        del result["image_store"]["root"]
    return result


if __name__ == "__main__":
    require(len(sys.argv) == 2 and len(sys.argv[1]) <= 32768)
    try:
        result = prepare(json.loads(sys.argv[1]))
    except Exception as error:
        print(
            json.dumps({"state": "AttemptImageCacheRejected", "error_type": type(error).__name__})
        )
        raise SystemExit(1) from None
    print(json.dumps(result))
