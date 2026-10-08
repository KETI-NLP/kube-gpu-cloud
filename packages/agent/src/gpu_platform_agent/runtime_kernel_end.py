"""Positive ORIGINAL held kernel-object end, never reusable PID/path absence.

No adoption, signal, unlink, authority bit or physical driver return. The caller
must separately hold original host/root/creator custody and current permission.
"""

import os
import select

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
    """Positive held kernfs unlink OR still-owned recursively empty cgroup2."""
    check(type(handle) is CgroupHandle and handle.owner_pid == os.getpid())
    check(
        handle.fd is not None and (handle.group, handle.original, handle.owner_pid) == handle.policy
    )
    fd, original = handle.fd, handle.original
    check(CgroupIdentity.read(fd) == original)
    before = os.fstat(fd)
    if before.st_nlink == 0:
        state = "Retired"  # Original kernel inode unlink, NOT missing pathname.
    else:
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
    return {"state": state, "identity": original.__dict__.copy()}
