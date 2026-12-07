"""Read the identity of one mounted Unix socket without opening it."""

import json
import os
import stat
from pathlib import Path

boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
if boot != os.environ["BOOT_ID"] or 0 in {*os.getresuid(), *os.getresgid(), *os.getgroups()}:
    raise SystemExit("unexpected boot or process identity")
info = Path("/endpoint").lstat()
if not (
    stat.S_ISSOCK(info.st_mode)
    and stat.S_IMODE(info.st_mode) in (0o600, 0o660)
    and info.st_uid == info.st_gid == 0
    and info.st_nlink == 1
    and not os.access("/endpoint", os.W_OK)
):
    raise SystemExit("unexpected socket permissions")
result = {
    "boot_id": boot,
    "attempt_id": os.environ["ATTEMPT_ID"],
    "node_uid": os.environ["NODE_UID"],
    "pin": dict(device=info.st_dev, inode=info.st_ino, owner=0, group=0, mode=info.st_mode),
}
Path("/dev/termination-log").write_text(json.dumps(result))
