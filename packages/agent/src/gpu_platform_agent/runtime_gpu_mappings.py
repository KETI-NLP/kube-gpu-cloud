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

from gpu_platform_agent.oci_deadline import bounded_read, host_start_ticks, start_ticks


class GPUDeviceMappingsError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUDeviceMappingsRejected")


def check(value):
    if not value:
        raise GPUDeviceMappingsError()


def _descriptor_entries(path):
    return os.scandir(path)


def _file_identity(info):
    return info.st_dev, info.st_ino, info.st_mode, info.st_rdev


def host_task_inventory():
    """Bounded original-host membership/birth/cgroup cut for a metadata sweep.

    Compare another complete cut AFTER FD/VMA and infrastructure checks. A
    disappearing task is incomplete coverage, not a proven exit. These cuts
    detect membership drift, not every transient fork/ABA or queued reference;
    original kernel gates, custody and independent driver proof remain required.
    No retry, task adoption, device access or physical-return claim occurs here.
    """
    try:

        def identifiers(path):
            values = [name for name in os.listdir(path) if name.isdecimal()]
            check(len(values) <= 65536 and len(values) == len(set(values)))
            check(all(re.fullmatch(r"[1-9][0-9]{0,9}", name) for name in values))
            result = sorted(map(int, values))
            check(all(pid < 2**31 for pid in result))
            return result

        pids = identifiers("/proc")
        result: dict[tuple[int, int], tuple[int, bytes]] = {}
        membership = {}
        for pid in pids:
            tids = identifiers(f"/proc/{pid}/task")
            check(tids and len(result) + len(tids) <= 65536)
            membership[pid] = tids
            for tid in tids:
                base = f"/proc/{pid}/task/{tid}"
                birth = host_start_ticks(bounded_read(base + "/stat"), tid)
                group = bounded_read(base + "/cgroup")
                check(
                    group.startswith(b"0::/") and group.count(b"\n") == 1 and group.endswith(b"\n")
                )
                check(host_start_ticks(bounded_read(base + "/stat"), tid) == birth)
                check(bounded_read(base + "/cgroup") == group)
                result[pid, tid] = birth, group
        for pid, tids in membership.items():
            check(identifiers(f"/proc/{pid}/task") == tids)
        check(identifiers("/proc") == pids)
        return result
    except Exception:
        raise GPUDeviceMappingsError() from None


def device_descriptors(pid, tid, protected, *, remaining):
    """Two bounded metadata reads of ONE task's FD table, not file lifetimes.

    Resolve entries while scandir's own descriptor is still held, including
    SELF. Never suppress an unresolved FD as an exit. Matching inode/rdev is
    NOT open-file-description identity, alias birth, or absence of queued SCM
    references. Original process/cgroup/current brackets remain mandatory.
    """
    return _device_descriptors(pid, tid, protected, remaining=remaining, deny_exports=False)


def admission_device_descriptors(pid, tid, protected, *, remaining):
    """Complete admission cuts with stable PROTECTED descriptor identities.

    Resolve every entry in BOTH bounded cuts. Known unprotected identities may
    differ, but missing/unreadable entries are never skipped. Every protected
    name/inode/rdev/mode must match. No transient FD/lifetime/queued-reference
    or return claim; original process/host/driver/kernel gates remain required.
    Retirement and observer-idle use their separate unchanged strict reader.
    """
    return _device_descriptors(
        pid, tid, protected, remaining=remaining, deny_exports=False, admission=True
    )


def end_device_descriptors(pid, tid, protected, *, remaining):
    """Same bounded FD cut, denying a known unresolved NVIDIA export reference.

    nv_dmabuf is not a protected character device: its rdev is zero. Its
    exporter label is only a denial hint, NEVER backing/GPU identity or a
    permission. An infrastructure rdev allowance cannot authorize this opaque
    reference. Other exporters/regular files are not declared GPU resources.
    This does NOT cover closed-FD mappings, kernel/queued refs or firmware.
    The original independent driver/end/fence proof remains mandatory.
    """
    return _device_descriptors(pid, tid, protected, remaining=remaining, deny_exports=True)


def _deny_known_export(path, info):
    raw = bounded_read(path)
    check(type(raw) is bytes and 0 < len(raw) <= 65536 and b"\x00" not in raw)
    rows = [line.partition(b":") for line in raw.splitlines()]
    inodes = [value.strip() for key, separator, value in rows if key == b"ino" and separator]
    check(len(inodes) == 1 and re.fullmatch(rb"[0-9]{1,20}", inodes[0]))
    check(int(inodes[0]) == info.st_ino)
    exporters = [
        value.strip() for key, separator, value in rows if key == b"exp_name" and separator
    ]
    check(len(exporters) <= 1 and all(exporters))
    check(exporters != [b"nv_dmabuf"])


def _device_descriptors(pid, tid, protected, *, remaining, deny_exports, admission=False):
    try:
        check(type(admission) is bool and not (admission and deny_exports))
        check(all(type(v) is int and 0 < v < 2**31 for v in (pid, tid)))
        check(type(protected) is set and protected)
        check(all(type(v) is int and 0 < v < 2**32 for v in protected))
        check(type(remaining) is int and 0 <= remaining <= 1048576)
        base = f"/proc/{pid}/task/{tid}/fd"

        def read():
            rows: dict[str, tuple[int, int, int, int]] = {}
            with _descriptor_entries(base) as entries:
                for entry in entries:
                    name = entry.name
                    check(type(name) is str and re.fullmatch(r"0|[1-9][0-9]{0,9}", name))
                    check(int(name) < 2**31 and name not in rows and len(rows) < remaining)
                    path = base + "/" + name
                    info = os.stat(path)
                    original = _file_identity(info)
                    if deny_exports and stat.S_ISREG(info.st_mode):
                        _deny_known_export(f"/proc/{pid}/task/{tid}/fdinfo/{name}", info)
                        check(_file_identity(os.stat(path)) == original)
                    rows[name] = original
            return rows

        before = read()
        after = read()
        if admission:
            # These are fully observed negative entries, NOT unresolved FDs.
            # Never use this narrower stability predicate for end/retirement.
            def relevant(values):
                return {
                    name: value
                    for name, value in values.items()
                    if stat.S_ISCHR(value[2]) and os.major(value[3]) in protected
                }

            check(relevant(before) == relevant(after))
        else:
            check(after == before)
        rows = [
            (name, device, inode, os.major(rdev), os.minor(rdev))
            for name, (device, inode, mode, rdev) in sorted(before.items())
            if stat.S_ISCHR(mode) and os.major(rdev) in protected
        ]
        return rows, max(len(before), len(after))
    except Exception:
        raise GPUDeviceMappingsError() from None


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

        def read():
            names = os.listdir(base)
            check(len(names) <= remaining and len(names) == len(set(names)))
            rows: dict[str, tuple[int, int, int, int]] = {}
            for name in sorted(names):
                check(type(name) is str and re.fullmatch(r"[0-9a-f]{1,16}-[0-9a-f]{1,16}", name))
                start, end = (int(v, 16) for v in name.split("-"))
                check(0 <= start < end < 2**64)
                rows[name] = _file_identity(os.stat(base + "/" + name))
            check(sorted(os.listdir(base)) == sorted(names))
            return rows

        before = read()
        check(read() == before)
        rows = [
            (name, device, inode, os.major(rdev), os.minor(rdev))
            for name, (device, inode, mode, rdev) in sorted(before.items())
            if stat.S_ISCHR(mode) and os.major(rdev) in protected
        ]
        return rows, len(before)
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
            held, count = end_device_descriptors(
                original.pid, tid, protected, remaining=1048576 - fds
            )
            fds += count
            check(not held)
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
