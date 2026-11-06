"""Exclusive owner-private runtime evidence on caller-selected durable storage.

Records describe operations, never reconstructible process/FD custody. Keep
partial or existing outputs on failure; do not chmod, adopt, repair or retry.
The operator selects and backs up the storage; fsync is not an RPO guarantee.
"""

import os
import stat
from pathlib import Path


def check(value):
    if not value:
        raise ValueError("RuntimeEvidenceDirectoryRejected")


def directory_pin(path, *, parent=False):
    try:
        path = Path(path)
        check(path.is_absolute() and ".." not in path.parts and path.resolve() == path)
        s = path.lstat()
        sticky_tmp = parent and path == Path("/tmp") and stat.S_IMODE(s.st_mode) == 0o1777
        check(stat.S_ISDIR(s.st_mode))
        check(sticky_tmp or s.st_uid == os.geteuid() and stat.S_IMODE(s.st_mode) == 0o700)
        return s.st_dev, s.st_ino, s.st_uid, s.st_mode
    except Exception:
        raise ValueError("RuntimeEvidenceDirectoryRejected") from None


def current_directory(path, expected):
    check(directory_pin(path) == expected)


def create_directory(path):
    path = Path(path)
    check(path.is_absolute() and ".." not in path.parts and path.name not in {"", ".", ".."})
    parent = directory_pin(path.parent, parent=True)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        s = os.fstat(fd)
        check((s.st_dev, s.st_ino, s.st_uid, s.st_mode) == parent)
        os.mkdir(path.name, 0o700, dir_fd=fd)  # Existing/partial names remain consumed.
        child = os.open(
            path.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd
        )
        try:
            s = os.fstat(child)
            pin = s.st_dev, s.st_ino, s.st_uid, s.st_mode
            current_directory(path, pin)
            os.fsync(child)
            os.fsync(fd)
            check(directory_pin(path.parent, parent=True) == parent)
            current_directory(path, pin)
        finally:
            os.close(child)
    finally:
        os.close(fd)
    return path
