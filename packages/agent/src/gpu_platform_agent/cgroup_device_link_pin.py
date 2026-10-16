"""Exact known bpffs link custody. No mount, discovery, unlink or accounting.

Only trusted original installation inputs. Persist intent before pin(), and
persist its complete receipt before permitting recovery. A pathname alone or
an uncertain pin effect NEVER proves original ownership. Recovery opens the
recorded inode O_PATH and OBJ_GET resolves that SAME held inode, not a raced
pathname. This port supplies neither central permission nor release evidence.
"""

import ctypes
import os
import stat
import struct
from contextlib import contextmanager
from dataclasses import dataclass
from threading import RLock

from gpu_platform_agent.cgroup_device_link import (
    BpfCgroupDeviceLink,
    LinkPin,
    OriginalCgroupDeviceLink,
)
from gpu_platform_agent.cgroup_devices import ProgramPin, check
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened, path_parts

BPF_FS_MAGIC = 0xCAFE4A11


@dataclass(frozen=True)
class LinkFilePin:
    device: int
    inode: int
    owner: int
    mode: int
    links: int
    size: int
    mtime_ns: int
    ctime_ns: int

    def __post_init__(self):
        check(all(type(v) is int and v >= 0 for v in self.__dict__.values()))
        check(self.inode > 0 and self.links == 1 and self.size == 0)
        check(stat.S_ISREG(self.mode) and stat.S_IMODE(self.mode) == 0o600)

    @classmethod
    def capture(cls, fd):
        pin = cls(*file_identity(os.fstat(fd)))
        check(pin.owner == os.getuid())
        return pin


class OriginalLinkPinPort:
    """One fixed original destination; closed BPF_OBJ_PIN/GET UAPI only.

    Caller provisions the private existing bpffs directory independently. This
    constructor performs no filesystem mutation and cannot accept a preexisting
    leaf as the outcome of a new installation. Unknown effects are not retried.
    """

    def __init__(self, link_port, directory, directory_pin, token):
        check(type(link_port) is BpfCgroupDeviceLink)
        check(type(directory_pin) is DirectoryPin)
        check(all(type(v) is int and v >= 0 for v in directory_pin.__dict__.values()))
        check(directory_pin.inode > 0 and directory_pin.mode == 0o40700)
        path_parts(directory)
        check(type(token) is str and len(token) == 64)
        check(all(c in "0123456789abcdef" for c in token))
        self.link_port, self.directory, self.directory_pin = link_port, directory, directory_pin
        self.leaf = "gpu_root_" + token
        self.pid, self.lock, self.attempted = os.getpid(), RLock(), False
        self.policy = self._policy()
        with self._directory():
            pass

    def _policy(self):
        return self.link_port, self.directory, self.directory_pin, self.leaf, self.pid, self.lock

    def _filesystem(self, fd):
        fs = ctypes.create_string_buffer(256)
        check(self.link_port.kernel.libc.fstatfs(ctypes.c_int(fd), ctypes.byref(fs)) == 0)
        check(ctypes.c_ulong.from_buffer(fs).value == BPF_FS_MAGIC)

    @contextmanager
    def _directory(self):
        check(os.getpid() == self.pid and self.policy == self._policy())
        check(type(self.link_port) is BpfCgroupDeviceLink)
        with opened(self.directory, directory=True) as fd:
            self.directory_pin.matches(fd)
            self._filesystem(fd)
            yield fd
            self.directory_pin.matches(fd)
            self._filesystem(fd)

    @contextmanager
    def _file(self, directory_fd, expected=None):
        fd = os.open(self.leaf, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=directory_fd)
        try:
            self._filesystem(fd)
            pin = LinkFilePin.capture(fd)
            check(pin.device == self.directory_pin.device)
            check(expected is None or pin == expected)
            yield fd, pin
            check(LinkFilePin.capture(fd) == pin)
        finally:
            os.close(fd)

    def _object(self, command, path, *, fd=0, read_only=False):
        check(type(command) is int and command in {6, 7})
        check(type(fd) is int and 0 <= fd < 2**32)
        check(type(read_only) is bool and (not read_only or command == 7 and fd == 0))
        check(type(path) is str and path.startswith("/proc/self/fd/") and "\x00" not in path)
        check(self.policy == self._policy() and os.getpid() == self.pid)
        kernel = self.link_port.kernel
        check(kernel is self.link_port.kernel_pin)
        name = ctypes.create_string_buffer(path.encode())
        # Classic 16-byte attr; no new path_fd feature or process-global chdir.
        raw = struct.pack("=QII", ctypes.addressof(name), fd, 8 if read_only else 0)
        buffer = ctypes.create_string_buffer(raw, len(raw))
        result = kernel.libc.syscall(
            ctypes.c_long(kernel.number),
            ctypes.c_int(command),
            ctypes.byref(buffer),
            ctypes.c_uint(len(raw)),
        )
        check(result >= 0)
        return result

    def _same(self, directory_fd, pin):
        with self._directory() as current_fd:
            check(os.fstat(current_fd).st_ino == os.fstat(directory_fd).st_ino)
            with self._file(current_fd, pin):
                pass

    def current(self, receipt):
        check(type(receipt) is LinkFilePin)
        with self.lock, self._directory() as fd, self._file(fd, receipt):
            self._same(fd, receipt)
        return receipt

    def _pin_fd(self, object_fd, *, before_effect):
        """Shared closed OBJ_PIN IO, not an authority or caller-FD public API.

        Typed device/trace owners validate their original object and durably
        retain intent BEFORE calling. Missing/uncertain receipts never adopt.
        """
        check(type(object_fd) is int and object_fd >= 0 and callable(before_effect))
        with self.lock, self._directory() as directory_fd:
            check(not self.attempted)
            try:
                os.stat(self.leaf, dir_fd=directory_fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                check(False)
            self.attempted = True
            before_effect()
            with self._directory():
                pass
            check(self._object(6, f"/proc/self/fd/{directory_fd}/{self.leaf}", fd=object_fd) == 0)
            with self._file(directory_fd) as (_, pin):
                self._same(directory_fd, pin)
                return pin

    def pin(self, original, *, before_effect):
        check(type(original) is OriginalCgroupDeviceLink and original.port is self.link_port)
        check(callable(before_effect))
        # Same order as detach -> before_effect -> pin.current. Never hold the
        # pin mutex while waiting on an already-public original link mutex.
        with original.lock, self.lock:

            def current():
                original.current()
                before_effect()
                original.current()

            pin = self._pin_fd(original.fd, before_effect=current)
            recovered = self.restore(
                pin, original.program, original.link, original.group_fd, before_read=before_effect
            )
            recovered.close()  # Pin retains lifetime; close is NOT a receipt.
            original.current()
            self.current(pin)
            return pin

    def restore(self, receipt, program, link, group_fd, *, before_read):
        """Reopen ONLY a complete, durably Known original receipt supplied by caller.

        No attach/update/detach occurs. The caller must separately validate its
        original signed history, boot/namespace and current central permission.
        A detached object cannot be restored as current, or resolve Unknown.
        """
        check(type(receipt) is LinkFilePin and type(program) is ProgramPin)
        check(type(link) is LinkPin and callable(before_read))
        check(program.program_id == link.program_id)
        fd = None
        try:
            with (
                self.lock,
                self._directory() as directory_fd,
                self._file(directory_fd, receipt) as (
                    path_fd,
                    _,
                ),
            ):
                before_read()
                self._same(directory_fd, receipt)
                group = self.link_port.kernel.group(group_fd)
                check(group[1] == link.cgroup_id)
                fd = self._object(7, f"/proc/self/fd/{path_fd}")
                check(
                    self.link_port.info(fd)
                    == (
                        link.link_id,
                        program.program_id,
                        link.cgroup_id,
                        link.attach_type,
                    )
                )
                held = OriginalCgroupDeviceLink(self.link_port, fd, group_fd, group, program, link)
                held.current()
                before_read()
                self._same(directory_fd, receipt)
                held.current()
            return held
        except BaseException:
            if fd is not None:
                os.close(fd)  # Only our own candidate FD; never remove the pin.
            raise
