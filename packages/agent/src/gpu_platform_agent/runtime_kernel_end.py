"""Positive ORIGINAL held kernel-object end, never reusable PID/path absence.

No adoption, signal, unlink, authority bit or physical driver return. The caller
must separately hold original host/root/creator custody and current permission.
"""

import os
import select
import stat

from gpu_platform_agent.oci_deadline import bounded_read
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity


def check(value):
    if not value:
        raise ValueError("RuntimeOriginalKernelEndRejected")


def pidfd_exit(handle):
    """POLLIN on the SAME retained original pidfd, including after reaping."""
    check(type(handle) is KernelProcessHandle)
    check(handle.owner_pid == os.getpid() and type(handle.fd) is int)
    original, fd = handle.original, handle.fd

    def current():
        s = os.fstat(fd)
        check((s.st_dev, s.st_ino, s.st_mode) == handle.fd_identity)
        check(os.readlink(f"/proc/self/fd/{fd}") == "anon_inode:[pidfd]")
        check(bounded_read("/proc/sys/kernel/random/boot_id").decode().strip() == original.boot_id)
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        result = poll.poll(0)
        check(len(result) == 1 and result[0][0] == fd)
        mask = result[0][1]
        check(mask & select.POLLIN and not mask & ~(select.POLLIN | select.POLLHUP))
        pids = [
            row.split(b":", 1)[1].strip()
            for row in bounded_read(f"/proc/self/fdinfo/{fd}").splitlines()
            if row.startswith(b"Pid:")
        ]
        check(pids in ([str(original.pid).encode()], [b"-1"]))
        return s

    before = current()
    after = current()
    check(handle.fd == fd and handle.owner_pid == os.getpid())
    check(
        handle.original == original
        and handle.fd_identity == (after.st_dev, after.st_ino, after.st_mode)
    )
    check((before.st_dev, before.st_ino, before.st_mode) == handle.fd_identity)
    return {
        "profile": "original-pidfd-exit/v1",
        "original_sha256": original.sha256,
        "device": after.st_dev,
        "inode": after.st_ino,
        "mode": after.st_mode,
        "exited": True,
    }


def cgroup_end(handle):
    """Positive held kernfs unlink OR still-owned recursively empty cgroup2.

    kernfs can report a deleted directory's nlink as subdirs+2. Its SAME held
    FD's exact kernel d_path deletion marker is positive dentry unlink, not a
    missing/recreated pathname. Keep original cgroup2/inode and policy checks;
    neither this marker nor an empty cgroup establishes GPU physical return.
    """
    check(type(handle) is CgroupHandle and handle.owner_pid == os.getpid())
    check(
        handle.fd is not None and (handle.group, handle.original, handle.owner_pid) == handle.policy
    )
    fd, original = handle.fd, handle.original
    policy = handle.policy
    check(CgroupIdentity.read(fd) == original)
    before = os.fstat(fd)
    path = "/sys/fs/cgroup" + (handle.group if handle.group != "/" else "")
    link = None if before.st_nlink == 0 else os.readlink(f"/proc/self/fd/{fd}")
    if before.st_nlink == 0 or link == path + " (deleted)":
        state = "Retired"  # Original kernel inode unlink, NOT missing pathname.
    else:
        check(link == path)
        check(handle.inspect() == original)
        file = os.open("cgroup.events", os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW, dir_fd=fd)
        try:
            data = os.read(file, 4097)
            check(len(data) <= 4096 and not os.read(file, 1))
        finally:
            os.close(file)
        values = {}
        for row in data.splitlines():
            parts = row.split()
            check(len(parts) == 2 and parts[0] in {b"populated", b"frozen"})
            check(parts[0] not in values and parts[1] in {b"0", b"1"})
            values[parts[0]] = parts[1]
        check(values.get(b"populated") == b"0")  # Includes descendant tasks.
        check(handle.inspect() == original)
        state = "Empty"
    check(CgroupIdentity.read(fd) == original)
    check(os.fstat(fd).st_nlink == before.st_nlink and handle.fd == fd)
    if link is not None:
        check(os.readlink(f"/proc/self/fd/{fd}") == link)
    check(
        handle.fd == fd
        and handle.policy == policy
        and (handle.group, handle.original, handle.owner_pid) == policy
    )
    return {"state": state, "identity": original.__dict__.copy()}


def _member_file(fd, name, limit):
    file = os.open(name, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW, dir_fd=fd)
    try:
        data = os.read(file, limit + 1)
        check(len(data) <= limit and not os.read(file, 1))
        return data
    finally:
        os.close(file)


def _member_ids(fd, name):
    raw = _member_file(fd, name, 1048576)
    check(raw == b"" or raw.endswith(b"\n"))
    rows = raw.splitlines()
    check(len(rows) <= 65536 and len(rows) == len(set(rows)))
    check(all(row.isdigit() and 1 < int(row) < 2**31 for row in rows))
    return sorted(int(row) for row in rows)


def _child_groups(fd):
    names = os.listdir(fd)
    check(len(names) <= 65536 and len(names) == len(set(names)))
    children = {}
    for name in sorted(names):
        check(type(name) is str and name not in {"", ".", ".."} and "/" not in name)
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        check(not stat.S_ISLNK(info.st_mode))
        if stat.S_ISDIR(info.st_mode):
            children[name] = info.st_dev, info.st_ino, info.st_mode
    return children


def anchor_only(handle, anchor):
    """ORIGINAL live anchor only, positive empty descendant subtrees; no authority.

    /proc enumeration is not an atomic member census: a forking parent can exit
    before its turn and leave an unenumerated child. Bracket the host FD/VMA
    sweep with these same held cgroup2/pidfd checks. The caller must still hold
    original root/member deny, serialized claim/current and deadline custody.
    No freeze/kill, discovery/adoption, inode-unlink fallback or GPU return.
    """
    try:
        check(type(handle) is CgroupHandle and type(anchor) is KernelProcessHandle)
        check(handle.owner_pid == anchor.owner_pid == os.getpid())
        fd, group, original = handle.fd, handle.original, anchor.original
        check(type(fd) is int and fd >= 0 and handle.group != "/")
        check(original.cgroup == handle.group and original.pid > 1)

        def current():
            check(handle.fd == fd and handle.original == group and anchor.original == original)
            check(handle.owner_pid == anchor.owner_pid == os.getpid())
            check(handle.inspect() == group and anchor.inspect() == original)
            check(os.fstat(fd).st_nlink > 0)

        def snapshot():
            current()
            check(_member_ids(fd, "cgroup.procs") == [original.pid])
            check(_member_ids(fd, "cgroup.threads") == [original.pid])
            children = _child_groups(fd)
            for name, pin in children.items():
                child = os.open(
                    name, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW, dir_fd=fd
                )
                try:
                    identity = CgroupIdentity.read(child)
                    check((identity.device, identity.inode, identity.mode) == pin)
                    check(os.fstat(child).st_nlink > 0)
                    raw = _member_file(child, "cgroup.events", 4096)
                    values = {}
                    for row in raw.splitlines():
                        parts = row.split()
                        check(len(parts) == 2 and parts[0] in {b"populated", b"frozen"})
                        check(parts[0] not in values and parts[1] in {b"0", b"1"})
                        values[parts[0]] = parts[1]
                    # Kernel 'populated' includes every descendant, even tasks
                    # absent from the earlier /proc PID/TID list.
                    check(values.get(b"populated") == b"0")
                    check(CgroupIdentity.read(child) == identity and os.fstat(child).st_nlink > 0)
                finally:
                    os.close(child)
            check(_child_groups(fd) == children)
            check(_member_ids(fd, "cgroup.procs") == [original.pid])
            check(_member_ids(fd, "cgroup.threads") == [original.pid])
            current()
            return children

        check(snapshot() == snapshot())
    except Exception:
        raise ValueError("RuntimeOriginalAnchorOnlyRejected") from None
