"""Bounded read of an explicit local checkpoint; reject symlinks and concurrent replacement."""

import os
import stat
from pathlib import Path

from gpu_platform_evidence.device_checkpoint import MAX_WIRE, decode, encode
from gpu_platform_evidence.node_observation import require


class CheckpointReader:
    def __init__(self, path):
        self.path = Path(path)
        require(self.path.is_absolute() and ".." not in self.path.parts)

    def snapshot(self):
        fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(stream.fileno())
            require(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= MAX_WIRE)
            wire = stream.read(MAX_WIRE + 1)
            after = os.fstat(stream.fileno())
            current = self.path.stat(follow_symlinks=False)
        fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
        require(all(getattr(before, k) == getattr(after, k) == getattr(current, k) for k in fields))
        require(len(wire) == before.st_size)
        encoded = encode(wire)
        decode(encoded)
        return encoded
