"""One owned fork alias of an existing own CPU VMA, never return authority.

Operator-only prospective qualification. No caller PID/FD/command, adoption,
explicit GPU ioctl in the child, memory access, source/S1/signature or accounting. The
child's kernel VMA and inherited references disappear on its original exit;
that observation is NOT proof of whole backing/firmware/physical completion.
"""

import fcntl
import os
import select
import signal
import stat
import threading
from pathlib import Path

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_user_mapping import OwnRMUserMapping

EXIT = 86
TIMEOUT_MS = 2000


def preflight():
    """Read-only compatibility before mapping, repeated at the original fork.

    This does not reserve or authenticate a source, and cannot make a later
    fork safe after the process gains another thread or loses pidfd support.
    """
    check(len(list(Path("/proc/self/task").iterdir())) == 1)
    check(callable(getattr(os, "pidfd_open", None)))
    check(callable(getattr(signal, "pidfd_send_signal", None)))


class OwnedVMAClone:
    def __init__(self, mapping):
        check(type(mapping) is OwnRMUserMapping)
        mapping._fresh()
        check(mapping.mapped and mapping.context_verified and mapping._mapping is not None)
        check(mapping._clone_attempted is False)
        self.mapping = mapping
        self.original_mapping = mapping._mapping
        self.pin = mapping, mapping.current, mapping.owner, self.original_mapping
        self.owner = os.getpid(), threading.get_native_id()
        self.fds = {}
        self.pid = None
        self.original_pid = None
        self.started = self.closed = self.ready = self.parent_was_closed = False
        self.reaped = self.cleanup_failed = self.forced = False

    def __repr__(self):
        return "<OwnedVMAClone private original fork alias>"

    def _owned(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))
        check(
            self.pin
            == (self.mapping, self.mapping.current, self.mapping.owner, self.original_mapping)
        )
        self.mapping._owned()

    def _fresh(self):
        self._owned()
        check(self.started and not self.closed)
        check(self.mapping._clone_attempted is True)
        check(self.ready or not self.mapping.closed)
        check(self.mapping.closed or self.mapping._mapping is self.original_mapping)
        check(self.pid == self.original_pid)
        state = self.pid, self.original_pid, self.ready, self.parent_was_closed
        check(self.mapping.current() is None)
        self._owned()
        check(
            not self.closed
            and state == (self.pid, self.original_pid, self.ready, self.parent_was_closed)
        )
        check(self.mapping._clone_attempted is True)
        check(self.ready or not self.mapping.closed)
        check(self.mapping.closed or self.mapping._mapping is self.original_mapping)

    def _keep(self, name, fd, *, pipe=False):
        self.fds[name] = fd, None  # Retain original open before metadata failure.
        info = os.fstat(fd)
        self.fds[name] = fd, (info.st_dev, info.st_ino, info.st_mode)
        check(type(fd) is int and fd >= 0)
        check(not pipe or stat.S_ISFIFO(info.st_mode))
        self._fd(name)
        return fd

    def _fd(self, name):
        fd, pin = self.fds[name]
        check(pin is not None)  # Unknown/replaced identity is not adopted by cleanup.
        info = os.fstat(fd)
        check((info.st_dev, info.st_ino, info.st_mode) == pin)
        check(fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC)
        return fd

    def _close(self, name):
        if name in self.fds:
            fd = self._fd(name)
            del self.fds[name]  # Consume BEFORE IO, including ambiguous close.
            os.close(fd)

    def _poll(self, name, timeout):
        fd = self._fd(name)
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        rows = poll.poll(timeout)
        self._fd(name)
        check(all(row[0] == fd and not row[1] & select.POLLNVAL for row in rows))
        return rows

    @staticmethod
    def _child(ready_read, ready_write, release_read, release_write):
        # No mapping method, GPU ioctl, data access or Python teardown in child.
        # Close only these protocol pipes. Other inherited references close at
        # kernel process exit, never by calling a foreign parent's RM owner.
        try:
            os.close(ready_read)
            os.close(release_write)
            if os.write(ready_write, b"R") != 1:
                os._exit(91)
            os.close(ready_write)
            value = os.read(release_read, 2)
            os.close(release_read)
            os._exit(EXIT if value == b"X" else 91)
        except BaseException:
            os._exit(91)

    def __enter__(self):
        self._owned()
        check(not self.started and not self.closed)
        self.mapping._fresh()
        check(self.mapping._clone_attempted is False)
        # Do not fork an actor/observer's multi-threaded process or its locks.
        preflight()
        self.mapping._clone_attempted = True  # Consume before pipe/fork effects.
        self.started = True
        try:
            self._fresh()
            for prefix in ("ready", "release"):
                read, write = os.pipe2(os.O_CLOEXEC)
                # Retain both exact opens before a callback/current check.
                self.fds[prefix + "_read"] = read, None
                self.fds[prefix + "_write"] = write, None
                self._keep(prefix + "_read", read, pipe=True)
                self._keep(prefix + "_write", write, pipe=True)
                self._fresh()
            self._fresh()
            preflight()
            pid = os.fork()  # Started is consumed: never retry unknown fork.
            if pid == 0:
                if self.mapping.closed or self.mapping._mapping is not self.original_mapping:
                    os._exit(91)  # Never acknowledge a missing inherited mapping.
                self._child(
                    *(
                        self.fds[n][0]
                        for n in ("ready_read", "ready_write", "release_read", "release_write")
                    )
                )
                os._exit(91)
            check(type(pid) is int and pid > 0)
            self.pid = self.original_pid = pid  # Retain original fork receipt before current.
            self._close("ready_write")
            self._close("release_read")
            self._keep("pidfd", os.pidfd_open(pid, 0))
            # Child is blocked on this original private pipe: no PID discovery.
            pid_field = f"Pid:\t{pid}"
            check(
                pid_field in Path(f"/proc/self/fdinfo/{self._fd('pidfd')}").read_text().splitlines()
            )
            self._fresh()
            check(self._poll("ready_read", TIMEOUT_MS))
            self._fresh()
            check(os.read(self._fd("ready_read"), 2) == b"R")
            self._close("ready_read")
            check(not self._poll("pidfd", 0))
            self.ready = True
            self._fresh()
            return self
        except BaseException:
            self.close()
            raise

    def parent_closed(self):
        self._fresh()
        check(self.ready and not self.parent_was_closed)
        report = self.mapping.report()  # Exact parent VMA/Unmap/root/FD cleanup.
        check(report["whole_return_or_fence_or_accounting_authority"] is False)
        check(not self._poll("pidfd", 0))
        self.parent_was_closed = True
        self._fresh()

    def close(self):
        # IPC cleanup needs its original parent, NOT fresh mapping admission or
        # an unchanged callback. Never let unrelated mapping drift strand it.
        check(self.owner == (os.getpid(), threading.get_native_id()))
        if self.closed:
            return
        self.closed = True  # Cleanup never needs fresh admission/current.
        errors = []
        try:
            if self.ready and "release_write" in self.fds:
                check(os.write(self._fd("release_write"), b"X") == 1)
        except BaseException as error:
            errors.append(error)
        # EOF also lets a partially initialized child exit. No repeated write.
        for name in ("ready_read", "ready_write", "release_read", "release_write"):
            try:
                self._close(name)
            except BaseException as error:
                errors.append(error)
        if self.original_pid is not None:
            if self.pid != self.original_pid:
                errors.append(ValueError("OwnedVMACloneOriginalChildChanged"))
            pid, self.original_pid, self.pid = self.original_pid, None, None
            # Consume the ORIGINAL receipt before wait; never a changed PID.
            try:
                if "pidfd" in self.fds:
                    if not self._poll("pidfd", TIMEOUT_MS):
                        self.forced = True
                        signal.pidfd_send_signal(self._fd("pidfd"), signal.SIGKILL)
                        check(self._poll("pidfd", TIMEOUT_MS))
                waited, status = os.waitpid(pid, os.WNOHANG)
                check(waited == pid)
                self.reaped = True
                check(os.WIFEXITED(status) and os.WEXITSTATUS(status) == EXIT and not self.forced)
            except BaseException as error:
                errors.append(error)
        try:
            self._close("pidfd")
        except BaseException as error:
            errors.append(error)
        self.cleanup_failed = bool(errors)
        if errors:
            raise RuntimeError("OwnedVMACloneCleanupIncomplete") from None

    def __exit__(self, *_):
        self.close()

    def report(self):
        self._owned()
        check(self.closed and self.parent_was_closed and self.reaped and not self.cleanup_failed)
        check(not self.fds and not self.forced)
        check(self.mapping._clone_attempted is True)
        return dict(
            profile="own-CPU-VMA-fork-alias/v1",
            original_fork_child_alive_after_parent_closed=True,
            original_child_exit=EXIT,
            child_explicit_GPU_ioctl_or_memory_access=False,
            kernel_VMA_callback_or_backing_identity_verified=False,
            original_source_S1_or_callback_observation=False,
            complete_FD_VMA_or_physical_or_accounting_authority=False,
        )
