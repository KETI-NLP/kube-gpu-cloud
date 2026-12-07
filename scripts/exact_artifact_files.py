"""Owner-private exact artifact file primitives shared by transfer tooling."""

import os
import re
import stat
from pathlib import Path

MAX_ARTIFACT_BYTES = 128 * 1024 * 1024
TOKEN = re.compile(rb"[a-f0-9]{64}\n?\Z")


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def private_fd(path, *, maximum, nonempty=True):
    path = Path(path)
    try:
        parent = os.lstat(path.parent)
        before = os.lstat(path)
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError as error:
        raise ValueError("ExactArtifactPrivateFileRequired") from error
    try:
        opened = os.fstat(descriptor)
        _check(
            path.is_absolute()
            and ".." not in path.parts
            and stat.S_ISDIR(parent.st_mode)
            and parent.st_uid == os.geteuid()
            and stat.S_IMODE(parent.st_mode) == 0o700
            and stat.S_ISREG(opened.st_mode)
            and (opened.st_dev, opened.st_ino) == (before.st_dev, before.st_ino)
            and opened.st_uid == os.geteuid()
            and opened.st_nlink == 1
            and opened.st_mode & 0o077 == 0
            and (not nonempty or opened.st_size > 0)
            and opened.st_size <= maximum,
            "ExactArtifactPrivateFileRequired",
        )
        return descriptor, opened
    except BaseException:
        os.close(descriptor)
        raise


def read_private(path, *, maximum, expected_inode=None):
    descriptor, opened = private_fd(path, maximum=maximum)
    try:
        if expected_inode is not None:
            _check((opened.st_dev, opened.st_ino) == expected_inode, "ExactArtifactFileChanged")
        chunks = []
        total = 0
        while chunk := os.read(descriptor, min(4096, maximum + 1 - total)):
            total += len(chunk)
            _check(total <= maximum, "ExactArtifactFileChanged")
            chunks.append(chunk)
        raw = b"".join(chunks)
        _check(len(raw) == opened.st_size, "ExactArtifactFileChanged")
        return raw
    finally:
        os.close(descriptor)
