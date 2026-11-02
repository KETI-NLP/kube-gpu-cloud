"""Original census PID object, NEVER an executable/role/GPU authority handle.

Bind the already-enumerated process birth/cgroup to one owned pidfd. No name,
ELF trust, process adoption/reopen, device FD extraction, journal or grant.
"""

import os
import select
from dataclasses import dataclass

from gpu_platform_agent.oci_deadline import bounded_read, host_start_ticks
from gpu_platform_agent.runtime_task_file_layout import TaskFileObservationError, check


@dataclass(frozen=True)
class HostTaskIdentity:
    pid: int
    start_ticks: int
    cgroup: str
    zombie: bool = False


class HostTaskHandle:
    def __init__(self, pid, expected):
        self.fd = None
        try:
            check(os.getuid() == os.getgid() == 0)
            check(type(pid) is int and 0 < pid < 2**31)
            check(type(expected) is tuple and len(expected) == 2)
            birth, group = expected
            check(type(birth) is int and 0 <= birth < 2**64)
            check(type(group) is bytes and 5 <= len(group) <= 65536)
            check(group.startswith(b"0::/") and group.endswith(b"\n"))
            check(group.count(b"\n") == 1 and b"\x00" not in group)
            self.original = HostTaskIdentity(pid, birth, group[3:-1].decode("ascii"))
            self.owner = os.getpid()
            self.boot = bounded_read("/proc/sys/kernel/random/boot_id")
            ns, init = os.stat("/proc/self/ns/pid"), os.stat("/proc/1/ns/pid")
            self.namespace = ns.st_dev, ns.st_ino
            check(self.namespace == (init.st_dev, init.st_ino))
            self.fd = os.pidfd_open(pid, 0)
            check(type(self.fd) is int and self.fd >= 0)
            os.set_inheritable(self.fd, False)
            info = os.fstat(self.fd)
            self.fd_identity = info.st_dev, info.st_ino, info.st_mode
            raw = bounded_read(f"/proc/{pid}/task/{pid}/stat")
            check(host_start_ticks(raw, pid) == birth)
            state = raw.rpartition(b") ")[2].split()[0]
            check(state not in {b"X", b"x"})
            self.original = HostTaskIdentity(pid, birth, self.original.cgroup, state == b"Z")
            self.pin = (
                self.original,
                self.owner,
                self.boot,
                self.namespace,
                self.fd,
                self.fd_identity,
            )
            self.inspect()
        except BaseException:
            self.close()
            raise

    def inspect(self):
        try:
            check(type(self) is HostTaskHandle and self.fd is not None)
            fd = self.fd
            assert fd is not None
            check(
                self.pin
                == (self.original, self.owner, self.boot, self.namespace, self.fd, self.fd_identity)
            )
            check(self.owner == os.getpid() and not os.get_inheritable(fd))
            info = os.fstat(fd)
            check((info.st_dev, info.st_ino, info.st_mode) == self.fd_identity)
            poll = select.poll()
            poll.register(fd, select.POLLIN)

            def lifetime():
                events = poll.poll(0)
                # A still-enumerated ORIGINAL zombie is metadata, not an
                # executable authority. Reaped/HUP and live->zombie transitions
                # are rejected, never skipped or converted into empty FDs.
                check(events == ([(fd, select.POLLIN)] if self.original.zombie else []))

            lifetime()
            fdinfo = bounded_read(f"/proc/self/fdinfo/{fd}").splitlines()
            check(
                [r[4:].strip() for r in fdinfo if r.startswith(b"Pid:")]
                == [str(self.original.pid).encode()]
            )
            ns = os.stat("/proc/self/ns/pid")
            check((ns.st_dev, ns.st_ino) == self.namespace)
            check(bounded_read("/proc/sys/kernel/random/boot_id") == self.boot)
            base = f"/proc/{self.original.pid}/task/{self.original.pid}"
            for _ in range(2):
                raw = bounded_read(base + "/stat")
                check(host_start_ticks(raw, self.original.pid) == self.original.start_ticks)
                state = raw.rpartition(b") ")[2].split()[0]
                check(state not in {b"X", b"x"} and (state == b"Z") == self.original.zombie)
                check(
                    bounded_read(base + "/cgroup") == ("0::" + self.original.cgroup + "\n").encode()
                )
            lifetime()
            return self.original
        except Exception:
            raise TaskFileObservationError() from None

    def close(self):
        if self.fd is not None:
            fd, self.fd = self.fd, None
            os.close(fd)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
