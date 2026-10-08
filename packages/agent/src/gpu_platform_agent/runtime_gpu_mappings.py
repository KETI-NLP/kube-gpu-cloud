"""Bounded original-host file-backed VMA metadata, NOT physical GPU return.

Closing a device FD does not remove its mappings. Resolve the kernel-held
map_files entries, not display path names or the filesystem device column of
maps. No mapped bytes, process arguments, environment or executable are read.
The caller must separately retain original namespace/process/cgroup/kernel
custody and check identity/current authority around the complete host census.
Anonymous allocations, pending driver work and context-less GPU resources are
NOT established absent by this complementary file-backed mapping inspection.
"""

import os
import re
import stat

from gpu_platform_agent.oci_deadline import bounded_read, start_ticks


class GPUDeviceMappingsError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUDeviceMappingsRejected")


def check(value):
    if not value:
        raise GPUDeviceMappingsError()


def device_mappings(pid, tid, protected, *, remaining):
    """Return protected rdev metadata and total entries examined for ONE task.

    Every file-backed mapping is examined, including aliases/unlinked device
    nodes and thread-private memory maps. Unknown, unreadable, overflowing or
    disappearing entries fail closed; a caller may retry a fresh observation,
    never convert that failure into absence. An empty result is not authority.
    """
    try:
        check(all(type(v) is int and 0 < v < 2**31 for v in (pid, tid)))
        check(
            type(protected) is set
            and protected
            and all(type(v) is int and 0 < v < 2**32 for v in protected)
        )
        check(type(remaining) is int and 0 <= remaining <= 1048576)
        # Linux exposes map_files through /proc/TID, NOT task/TID/map_files.
        # /proc/TID lookup works for nonleaders although readdir omits them.
        # The enclosing census brackets this read using /proc/PID/task/TID
        # birth/cgroup checks, binding the TID to its enumerated original TGID.
        base = f"/proc/{tid}/map_files"
        names = os.listdir(base)
        check(len(names) <= remaining and len(names) == len(set(names)))
        rows = []
        for name in sorted(names):
            check(type(name) is str and re.fullmatch(r"[0-9a-f]{1,16}-[0-9a-f]{1,16}", name))
            start, end = (int(v, 16) for v in name.split("-"))
            check(0 <= start < end < 2**64)
            info = os.stat(base + "/" + name)
            if stat.S_ISCHR(info.st_mode) and os.major(info.st_rdev) in protected:
                rows.append(
                    (name, info.st_dev, info.st_ino, os.major(info.st_rdev), os.minor(info.st_rdev))
                )
        check(sorted(os.listdir(base)) == sorted(names))
        return rows, len(names)
    except Exception:
        # Do not leak FileNotFoundError to a caller's task-exit branch: an
        # incomplete mapping sweep is not an empty observation.
        raise GPUDeviceMappingsError() from None


def observer_idle(original, protected):
    """Same SELF's complete task FD/VMA sweep outside an NVML session.

    No device contents, task adoption or absence-as-return. Incomplete reads,
    disappearing FDs/tasks and thread-private retained mappings deny. Identity
    and current host authority are separately bracketed by the original owner.
    """
    try:
        from gpu_platform_agent.runtime_cri_peer import ShimIdentity

        check(type(original) is ShimIdentity and original.pid == os.getpid())
        check(type(protected) is set and protected)
        check(all(type(v) is int and 0 < v < 2**32 for v in protected))
        base = f"/proc/{original.pid}/task"
        names = os.listdir(base)
        check(0 < len(names) <= 65536 and len(names) == len(set(names)))
        check(str(original.pid) in names)
        fds = mappings = 0
        for name in sorted(names):
            check(name.isdecimal() and 0 < int(name) < 2**31)
            tid, task = int(name), base + "/" + name
            before = bounded_read(task + "/stat")
            birth = start_ticks(before, tid)
            if tid == original.pid:
                check(birth == original.start_ticks)
            group = ("0::" + original.cgroup + "\n").encode("ascii")
            check(bounded_read(task + "/cgroup") == group)
            # Keep the listing descriptor alive while resolving entries. A
            # listdir of SELF includes its own just-closed directory FD; do
            # not invent an FD-exit exception that could hide a real race.
            with os.scandir(task + "/fd") as entries:
                for entry in entries:
                    check(entry.name.isdecimal())
                    fds += 1
                    check(fds <= 1048576)
                    info = os.stat(task + "/fd/" + entry.name)
                    check(not stat.S_ISCHR(info.st_mode) or os.major(info.st_rdev) not in protected)
            rows, count = device_mappings(
                original.pid, tid, protected, remaining=1048576 - mappings
            )
            mappings += count
            check(not rows)
            check(start_ticks(bounded_read(task + "/stat"), tid) == birth)
            check(bounded_read(task + "/cgroup") == group)
        check(sorted(os.listdir(base)) == sorted(names))
    except Exception:
        raise GPUDeviceMappingsError() from None
