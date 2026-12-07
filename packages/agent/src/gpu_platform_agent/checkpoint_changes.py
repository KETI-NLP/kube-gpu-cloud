"""Wake the checkpoint sampler on kubelet's atomic replacement of the named file."""

import ctypes
import os
import select
import struct
import time
from contextlib import contextmanager

# Linux inotify ABI. Watch the directory because kubelet renames its temporary file.
_CLOSE_WRITE = 0x8
_MOVED_FROM = 0x40
_MOVED_TO = 0x80
_DELETE = 0x200
_LOST = 0x400 | 0x800 | 0x2000 | 0x4000 | 0x8000  # self delete/move, unmount, overflow, ignored
_ONLYDIR = 0x01000000
_DONT_FOLLOW = 0x02000000
_EVENT = struct.Struct("=iIII")


def _changed(events, watch, name):
    offset, changed = 0, False
    while offset < len(events):
        wd, mask, _, size = _EVENT.unpack_from(events, offset)
        offset += _EVENT.size
        if mask & _LOST or wd != watch or offset + size > len(events):
            raise OSError("Checkpoint change stream interrupted")
        if events[offset : offset + size].rstrip(b"\0") == name:
            changed = True
        offset += size
    return changed


@contextmanager
def checkpoint_changes(path):
    libc = ctypes.CDLL(None, use_errno=True)
    fd = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
    if fd < 0:
        raise OSError(ctypes.get_errno(), "Cannot create checkpoint watch")
    try:
        name = os.fsencode(path.name)
        mask = _CLOSE_WRITE | _MOVED_FROM | _MOVED_TO | _DELETE | 0x400 | 0x800
        watch = libc.inotify_add_watch(fd, os.fsencode(path.parent), mask | _ONLYDIR | _DONT_FOLLOW)
        if watch < 0:
            raise OSError(ctypes.get_errno(), "Cannot watch checkpoint directory")

        def wait(timeout):
            deadline = time.monotonic() + timeout
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
                    return False
                # A notification only prompts a fresh pair of reads. It supplies no timestamps.
                if _changed(os.read(fd, 65536), watch, name):
                    return True

        yield wait
    finally:
        os.close(fd)
