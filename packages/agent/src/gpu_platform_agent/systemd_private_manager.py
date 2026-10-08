"""Closed deadline queries / pre-CID host setup on the original PID1 stream.

The argv surface remains read-only. A separate typed deadline installer can
write only its generated units through the same original stream. Host plans create only their generated
parent slice and original SELF scope, through the trusted S1 intent owner.
A separate recovery plan can stop only its recorded creator scope once;
the original stream observes its accepted JobRemoved, never a parent stop.
No command execution, positive current callback, native permission,
independent deadline grant, allocation or release. The
installer must independently approve the manager and OS library; UID0 alone is
not authority. Unsupported kernel peer-pidfds fail closed, without bus fallback.
"""

import ctypes as c
import hashlib
import os
import re
import socket
import stat
import struct
from dataclasses import dataclass, replace
from threading import RLock
from typing import Any

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.scoped_runc import file_identity, opened, path_parts
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_deadline import (
    BASE,
    DEST,
    IFACE,
    DeadlinePlan,
    SystemdDeadlineReader,
    typed,
)


class PrivateManagerError(ValueError):
    def __init__(self):
        super().__init__("SystemdPrivateManagerRejected")


class _MissingUnit(PrivateManagerError):
    """Authenticated GetUnit absence ONLY; never ownership/release evidence."""


class _BusError(c.Structure):
    _fields_ = [("name", c.c_char_p), ("message", c.c_char_p), ("need_free", c.c_int)]


def check(value):
    if not value:
        raise PrivateManagerError()


def _job_path(raw):
    """StartTransientUnit/StopUnit accepted job ONLY; never widen GetUnit paths."""
    check(type(raw) is bytes and len(raw) <= 65536)
    value = decode_json(raw, "original host job")
    check(type(value) is dict and set(value) == {"type", "data"} and value["type"] == "o")
    data = value["data"]
    check(type(data) is list and len(data) == 1 and type(data[0]) is str)
    check(re.fullmatch(r"/org/freedesktop/systemd1/job/[1-9][0-9]*", data[0]))
    return data[0]


def thread_namespaces():
    """Invoking thread's actual view, never PID1's or a requested namespace."""
    return tuple(
        (s.st_dev, s.st_ino)
        for s in (os.stat(f"/proc/thread-self/ns/{n}") for n in ("mnt", "pid", "user"))
    )


@dataclass(frozen=True, repr=False)
class PrivateManagerPolicy:
    """Explicit installation input, not discovery or an execution credential."""

    original: ShimIdentity
    manager_sha256: str
    library: str
    library_sha256: str

    def __post_init__(self):
        check(type(self.original) is ShimIdentity)
        check(self.original.pid == 1 and self.original.parent_pid == 0)
        check(self.original.uid == self.original.gid == 0)
        sha(self.manager_sha256)
        sha(self.library_sha256)
        check(self.original.executable_sha256 == self.manager_sha256)
        path_parts(self.library)


# Exact properties already consumed by SystemdDeadlineReader. No generic D-Bus
# API, arbitrary destination, unit discovery, method, signal or caller path.
UNIT = {"Id": "s", "InvocationID": "ay", "ActiveState": "s", "SubState": "s"}
ANCHOR = {
    "KillMode": "s",
    "KillSignal": "i",
    "SendSIGKILL": "b",
    "Restart": "s",
    "Type": "s",
    "Delegate": "b",
    "TimeoutStopUSec": "t",
    "RuntimeMaxUSec": "t",
    "ControlGroup": "s",
    "MainPID": "u",
    "ExecStart": "a(sasbttttuii)",
}
STOP = {
    "Type": "s",
    "Restart": "s",
    "RemainAfterExit": "b",
    "TimeoutStartUSec": "t",
    "ExecStart": "a(sasbttttuii)",
    "Result": "s",
    "ExecMainStatus": "i",
    "ExecMainExitTimestamp": "t",
}
TIMER = {
    "Unit": "s",
    "AccuracyUSec": "t",
    "RandomizedDelayUSec": "t",
    "Persistent": "b",
    "WakeSystem": "b",
    "NextElapseUSecRealtime": "t",
    "TimersCalendar": "a(sst)",
}

_LIBRARY_LOCK = RLock()
_LIBRARY = None  # One approved OS ELF per process; held FD lives with loaded code.


def _library(policy):
    with _LIBRARY_LOCK:
        return _load_library(policy)


def _load_library(policy):
    # Loading an already-approved OS ELF is not tenant Python/argv provenance.
    check(not any(os.environ.get(n) for n in ("LD_PRELOAD", "LD_LIBRARY_PATH", "LD_AUDIT")))
    global _LIBRARY
    with _LIBRARY_LOCK, opened(policy.library, directory=False) as fd:
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and before.st_uid == before.st_gid == 0)
        check(not before.st_mode & 0o022 and before.st_nlink == 1)
        check(0 < before.st_size <= 64 * 1024 * 1024)
        raw = bytearray()
        while len(raw) <= 64 * 1024 * 1024:
            part = os.read(fd, min(65536, 64 * 1024 * 1024 + 1 - len(raw)))
            if not part:
                break
            raw.extend(part)
        check(len(raw) == before.st_size and file_identity(os.fstat(fd)) == file_identity(before))
        check(
            raw.startswith(b"\x7fELF") and hashlib.sha256(raw).hexdigest() == policy.library_sha256
        )
        if _LIBRARY is not None:
            check(_LIBRARY[0] == policy.library_sha256)
            return _LIBRARY[1]
        held = os.dup(fd)
        os.set_inheritable(held, False)
        try:
            lib = c.CDLL(f"/proc/self/fd/{held}")
            _configure_library(lib)
            check(file_identity(os.fstat(fd)) == file_identity(before))
        except Exception:
            os.close(held)
            raise PrivateManagerError() from None
        # Retain the loader pathname FD for the lifetime of the loaded OS code.
        # Otherwise ctypes/dlopen could reuse a /proc/self/fd/N cache entry for
        # an entirely different subsequently approved inode.
        _LIBRARY = policy.library_sha256, lib, held
        return lib


def _configure_library(lib):
    pointer = c.c_void_p
    signatures = {
        "sd_bus_new": ([c.POINTER(pointer)], c.c_int),
        "sd_bus_set_fd": ([pointer, c.c_int, c.c_int], c.c_int),
        "sd_bus_set_bus_client": ([pointer, c.c_int], c.c_int),
        "sd_bus_set_method_call_timeout": ([pointer, c.c_uint64], c.c_int),
        "sd_bus_start": ([pointer], c.c_int),
        "sd_bus_close_unref": ([pointer], pointer),
        "sd_bus_message_new_method_call": (
            [pointer, c.POINTER(pointer), c.c_char_p, c.c_char_p, c.c_char_p, c.c_char_p],
            c.c_int,
        ),
        "sd_bus_message_append_basic": ([pointer, c.c_char, pointer], c.c_int),
        "sd_bus_call": ([pointer, pointer, c.c_uint64, pointer, c.POINTER(pointer)], c.c_int),
        "sd_bus_message_get_signature": ([pointer, c.c_int], c.c_char_p),
        "sd_bus_message_read_basic": ([pointer, c.c_char, pointer], c.c_int),
        "sd_bus_message_enter_container": ([pointer, c.c_char, c.c_char_p], c.c_int),
        "sd_bus_message_open_container": ([pointer, c.c_char, c.c_char_p], c.c_int),
        "sd_bus_message_close_container": ([pointer], c.c_int),
        "sd_bus_message_exit_container": ([pointer], c.c_int),
        "sd_bus_message_at_end": ([pointer, c.c_int], c.c_int),
        "sd_bus_message_unref": ([pointer], pointer),
        "sd_bus_error_free": ([c.POINTER(_BusError)], None),
        "strnlen": ([pointer, c.c_size_t], c.c_size_t),
    }
    for name, (args, result) in signatures.items():
        function = getattr(lib, name)
        function.argtypes, function.restype = args, result


class _Bus:
    """Existing OS sd-bus codec, one duplicated already-authenticated stream.

    sd_bus_set_fd owns its duplicate. The original socket remains held for
    kernel peer checks; neither sd-bus nor busctl reconnects to a pathname.
    """

    def __init__(self, lib, channel):
        self.lib, self.bus = lib, c.c_void_p()
        self.job_watch: Any = None
        duplicate = None
        try:
            check(lib.sd_bus_new(c.byref(self.bus)) >= 0 and self.bus.value is not None)
            duplicate = os.dup(channel.fileno())
            os.set_inheritable(duplicate, False)
            check(lib.sd_bus_set_fd(self.bus, duplicate, duplicate) >= 0)
            duplicate = None  # Sole ownership transferred to sd-bus.
            check(lib.sd_bus_set_bus_client(self.bus, 0) >= 0)
            check(lib.sd_bus_set_method_call_timeout(self.bus, 5_000_000) >= 0)
            check(lib.sd_bus_start(self.bus) >= 0)
        except Exception:
            if duplicate is not None:
                os.close(duplicate)
            self.close()
            raise PrivateManagerError() from None

    def _basic(self, message, kind):
        types = {
            "s": c.c_void_p,
            "o": c.c_void_p,
            "y": c.c_uint8,
            "b": c.c_int,
            "i": c.c_int32,
            "u": c.c_uint32,
            "t": c.c_uint64,
        }
        check(kind in types)
        value: Any = types[kind]()
        check(self.lib.sd_bus_message_read_basic(message, kind.encode(), c.byref(value)) > 0)
        if kind in {"s", "o"}:
            check(value.value is not None)
            size = self.lib.strnlen(value, 4097)
            check(size <= 4096)
            return c.string_at(value, size).decode("utf-8")  # Bounded copy before message unref.
        if kind == "b":
            check(value.value in {0, 1})
            return bool(value.value)
        return value.value

    def _enter(self, message, kind, contents):
        check(
            self.lib.sd_bus_message_enter_container(message, kind.encode(), contents.encode()) > 0
        )

    def _exit(self, message):
        check(self.lib.sd_bus_message_at_end(message, 0) > 0)
        check(self.lib.sd_bus_message_exit_container(message) >= 0)

    def _array(self, message, contents, limit, read):
        self._enter(message, "a", contents)
        values: list[Any] = []
        while True:
            end = self.lib.sd_bus_message_at_end(message, 0)
            check(end >= 0)
            if end > 0:
                break
            check(len(values) < limit)
            values.append(read())
        self._exit(message)
        return values

    def _value(self, message, signature):
        if signature == "":
            return []
        if signature in {"s", "o", "b", "i", "u", "t"}:
            value = self._basic(message, signature)
            return [value] if signature == "o" else value
        if signature == "ay":
            return self._array(message, "y", 16, lambda: self._basic(message, "y"))
        check(signature in {"a(sst)", "a(sasbttttuii)"})
        contents = signature[2:-1]

        def row():
            self._enter(message, "r", contents)
            first = self._basic(message, "s")
            if signature == "a(sst)":
                result = [first, self._basic(message, "s"), self._basic(message, "t")]
            else:
                argv = self._array(message, "s", 32, lambda: self._basic(message, "s"))
                result = [first, argv, *[self._basic(message, k) for k in "bttttuii"]]
            self._exit(message)
            return result

        return self._array(message, "(" + contents + ")", 4, row)

    def _transient_arguments(self, message, name, properties, auxiliary=()):
        """Trusted plan codecs only; never a public property/command API."""
        lib = self.lib

        def basic(kind, value):
            pointer: Any
            if kind == "s":
                pointer = c.c_char_p(value.encode())
            elif kind == "b":
                pointer = c.byref(c.c_int(value))
            elif kind in {"i", "t"}:
                check(type(value) is int and 0 <= value < (2**31 if kind == "i" else 2**64))
                pointer = c.byref(c.c_int32(value) if kind == "i" else c.c_uint64(value))
            else:
                check(kind == "u")
                pointer = c.byref(c.c_uint32(value))
            check(lib.sd_bus_message_append_basic(message, kind.encode(), pointer) >= 0)

        def begin(kind, contents):
            check(lib.sd_bus_message_open_container(message, kind.encode(), contents.encode()) >= 0)

        def end():
            check(lib.sd_bus_message_close_container(message) >= 0)

        basic("s", name)
        basic("s", "fail")

        def props(rows):
            check(type(rows) is list and 0 < len(rows) <= 16)
            begin("a", "(sv)")
            for prop, signature, value in rows:
                check(signature in {"s", "b", "au", "i", "t", "a(sasb)", "a(ss)"})
                begin("r", "sv")
                basic("s", prop)
                begin("v", signature)
                if signature == "au":
                    check(type(value) is list and len(value) == 1)
                    check(type(value[0]) is int and 1 < value[0] < 2**31)
                    begin("a", "u")
                    basic("u", value[0])
                    end()
                elif signature in {"a(sasb)", "a(ss)"}:
                    check(type(value) is list and len(value) == 1)
                    row = value[0]
                    check(type(row) is list and len(row) == (3 if signature == "a(sasb)" else 2))
                    check(type(row[0]) is str and "\x00" not in row[0])
                    contents = "sasb" if signature == "a(sasb)" else "ss"
                    begin("a", "(" + contents + ")")
                    begin("r", contents)
                    basic("s", row[0])
                    if signature == "a(sasb)":
                        check(type(row[1]) is list and 0 < len(row[1]) <= 32 and row[2] is False)
                        begin("a", "s")
                        for arg in row[1]:
                            check(type(arg) is str and "\x00" not in arg and len(arg) <= 4096)
                            basic("s", arg)
                        end()
                        basic("b", False)
                    else:
                        check(row[0] == "OnCalendar" and type(row[1]) is str)
                        check("\x00" not in row[1] and len(row[1]) <= 4096)
                        basic("s", row[1])
                    end()
                    end()
                else:
                    check(
                        type(value)
                        is (str if signature == "s" else bool if signature == "b" else int)
                    )
                    basic(signature, value)
                end()
                end()
            end()

        props(properties)
        begin("a", "(sa(sv))")
        check(type(auxiliary) in {list, tuple} and len(auxiliary) <= 1)
        for unit, rows in auxiliary:
            check(type(unit) is str and unit != name)
            begin("r", "sa(sv)")
            basic("s", unit)
            props(rows)
            end()
        end()

    def call(self, path, interface, method, arguments, signature, *, variant):
        request, reply = c.c_void_p(), c.c_void_p()
        error = _BusError()
        lib = self.lib
        try:
            check(self.bus.value is not None)
            check(
                lib.sd_bus_message_new_method_call(
                    self.bus,
                    c.byref(request),
                    DEST.encode(),
                    path.encode(),
                    interface.encode(),
                    method.encode(),
                )
                >= 0
            )
            if method == "StartTransientUnit":
                check(
                    path == BASE
                    and interface == IFACE + "Manager"
                    and signature == "o"
                    and not variant
                )
                check(len(arguments) in {2, 3})
                self._transient_arguments(request, *arguments)
            else:
                for arg in arguments:
                    check(
                        lib.sd_bus_message_append_basic(request, b"s", c.c_char_p(arg.encode()))
                        >= 0
                    )
            result = lib.sd_bus_call(self.bus, request, 5_000_000, c.byref(error), c.byref(reply))
            if result < 0 and error.name == b"org.freedesktop.systemd1.NoSuchUnit":
                check(path == BASE and interface == IFACE + "Manager" and method == "GetUnit")
                raise _MissingUnit()
            check(result >= 0 and reply.value is not None)
            check(
                lib.sd_bus_message_get_signature(reply, 1)
                == (b"v" if variant else signature.encode())
            )
            if variant:
                self._enter(reply, "v", signature)
            value = self._value(reply, signature)
            if variant:
                self._exit(reply)
            check(lib.sd_bus_message_at_end(reply, 1) > 0)
            raw = canonical({"type": signature, "data": value})
            if method in {"StartTransientUnit", "StopUnit"}:
                _job_path(raw)
            elif method == "Subscribe":
                check(signature == "" and not arguments and not variant)
            elif method == "ResetFailedUnit":
                check(path == BASE and interface == IFACE + "Manager")
                check(signature == "" and len(arguments) == 1 and not variant)
            else:
                typed(raw, signature)  # Existing read-only unit consumer stays unchanged.
            return raw
        except _MissingUnit:
            raise
        except Exception:
            raise PrivateManagerError() from None
        finally:
            if request.value is not None:
                lib.sd_bus_message_unref(request)
            if reply.value is not None:
                lib.sd_bus_message_unref(reply)
            lib.sd_bus_error_free(c.byref(error))

    def close(self):
        if getattr(self, "job_watch", None) is not None:
            self.job_watch.close()
        if self.bus.value is not None:
            self.lib.sd_bus_close_unref(self.bus)
            self.bus = c.c_void_p()


class PrivateSystemdManager:
    """Original approved PID1, held kernel socket/pidfd, fixed plan query surface.

    Query success establishes authenticated readback ONLY. It cannot supply a
    CurrentSandboxRuntime or turn the existing false authority ceilings true.
    """

    def __init__(self, plan, policy, *, controller=None, worker=None):
        self.channel = self.peer = self.bus = None
        self.owner_pid, self.lock = os.getpid(), RLock()
        try:
            from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan, GPUHostRecoveryPlan

            host = type(plan) in {GPUHostPlan, GPUHostRecoveryPlan}
            recovery = type(plan) is GPUHostRecoveryPlan
            check(host or (type(plan) is DeadlinePlan and not plan.diagnostic))
            check(type(policy) is PrivateManagerPolicy)
            check((plan.scope if host else plan.target.scope).boot_id == policy.original.boot_id)
            self.host = host
            self.recovery = recovery
            self.host_dispatched = set()
            self.host_watch = None
            self.host_watch_pin = None
            if host:
                check(controller is worker is None and plan.init == policy.original)
                check(
                    ShimIdentity.inspect_kernel(os.getpid())
                    in (
                        {plan.controller}
                        if recovery
                        else {
                            plan.controller,
                            replace(plan.controller, cgroup=plan.group("creator")),
                        }
                    )
                )
            # A separately approved controller may have its own mount view.
            # PID/user namespaces must still expose the SAME original PID1.
            # Legacy installations keep their original three-namespace rule.
            if host:
                check(thread_namespaces() == plan.controller.namespaces)
            elif controller is None:
                check(worker is None)
                check(
                    ShimIdentity.inspect_kernel(os.getpid()).namespaces
                    == policy.original.namespaces
                )
            else:
                check(type(controller) is ShimIdentity)
                check(controller.pid == os.getpid() and controller.pid > 1)
                check(controller.uid == controller.gid == 0)
                check(controller.boot_id == policy.original.boot_id)
                check(controller.namespaces[1:] == policy.original.namespaces[1:])
                check(ShimIdentity.inspect_kernel(os.getpid()) == controller)
                if worker is not None:
                    check(type(worker) is ShimIdentity)
                    check(worker.boot_id == controller.boot_id)
                    check(worker.namespaces[1:] == controller.namespaces[1:])
                check(
                    thread_namespaces()
                    in {
                        controller.namespaces,
                        *((worker.namespaces,) if worker is not None else ()),
                    }
                )
            self.controller = controller
            self.worker = worker
            self.plan, self.policy = plan, policy
            self.pins = plan.sha256, policy, self.owner_pid, controller, worker
            view = thread_namespaces() if controller is not None else None
            self.paths = {}
            lib = _library(policy)
            with opened("/run/systemd", directory=True) as parent:
                info = os.fstat(parent)
                check(info.st_uid == info.st_gid == 0 and not info.st_mode & 0o022)
                before = os.stat("private", dir_fd=parent, follow_symlinks=False)
                check(stat.S_ISSOCK(before.st_mode) and before.st_uid == before.st_gid == 0)
                check(not before.st_mode & 0o022)
                self.channel = socket.socket(
                    socket.AF_UNIX, socket.SOCK_STREAM | socket.SOCK_CLOEXEC
                )
                self.channel.settimeout(5)
                self.channel.connect(f"/proc/self/fd/{parent}/private")
                check(
                    file_identity(os.stat("private", dir_fd=parent, follow_symlinks=False))
                    == file_identity(before)
                )
            check(self._credentials() == (1, 0, 0))
            fd = self.channel.getsockopt(socket.SOL_SOCKET, 77)  # Exact stream's SO_PEERPIDFD.
            try:
                check(type(fd) is int and fd >= 0 and not os.get_inheritable(fd))
                self.peer = KernelProcessHandle(policy.original, kernel_fd=fd)
            finally:
                if type(fd) is int and fd >= 0:
                    os.close(fd)
            self.original_channel, self.original_peer = self.channel, self.peer
            self.original_bus = None
            self._current()
            self.bus = _Bus(lib, self.channel)
            self.original_bus = self.bus
            self._current()
            check(controller is None or thread_namespaces() == view)
        except Exception:
            self.close()
            raise PrivateManagerError() from None

    def _credentials(self):
        check(self.channel is not None and self.channel.family == socket.AF_UNIX)
        assert self.channel is not None
        check(self.channel.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
        return struct.unpack(
            "3i", self.channel.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
        )

    def _current(self):
        from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan, GPUHostRecoveryPlan

        check(self.host is (type(self.plan) in {GPUHostPlan, GPUHostRecoveryPlan}))
        check(self.recovery is (type(self.plan) is GPUHostRecoveryPlan))
        check(
            (self.plan.sha256, self.policy, self.owner_pid, self.controller, self.worker)
            == self.pins
        )
        check(self.owner_pid == os.getpid() and self.peer is not None)
        if self.host:
            check(
                ShimIdentity.inspect_kernel(os.getpid())
                in (
                    {self.plan.controller}
                    if self.recovery
                    else {
                        self.plan.controller,
                        replace(self.plan.controller, cgroup=self.plan.group("creator")),
                    }
                )
            )
            check(thread_namespaces() == self.plan.controller.namespaces)
        if self.controller is not None:
            check(ShimIdentity.inspect_kernel(os.getpid()) == self.controller)
            check(
                thread_namespaces()
                in {
                    self.controller.namespaces,
                    *((self.worker.namespaces,) if self.worker is not None else ()),
                }
            )
        check(self.channel is self.original_channel and self.peer is self.original_peer)
        check(self.bus is self.original_bus)
        if self.host_watch is not None:
            check(self.bus is not None and self.bus.job_watch is self.host_watch)
            check(
                self.host_watch.bus is self.bus
                and self.host_watch.unit in {self.plan.creator_unit, self.plan.parent_unit}
                and self.host_watch_pin == (self.host_watch, self.bus, self.host_watch.unit)
            )
        check(self._credentials() == (1, 0, 0))
        assert self.peer is not None
        check(self.peer.inspect() == self.policy.original)

    def _boot(self):
        check(self.owner_pid == os.getpid())  # Never wait on an inherited lock.
        with self.lock:
            self._current()
            return self.policy.original.boot_id

    def reader(self):
        """Existing reader/installer/gate type with kernel-backed run and boot."""
        check(self.owner_pid == os.getpid())
        with self.lock:
            self._current()
            check(not self.host)
            return SystemdDeadlineReader(self.plan, run=self, boot=self._boot)

    def _start_gpu_host_unit(self, role):
        """Trusted installer only, after its sole durable S1 intent winner.

        This is not a new HTTP/controller operation or GPU current provider.
        Unknown intents must never call this on a new port instance.
        """
        check(self.owner_pid == os.getpid())
        with self.lock:
            try:
                self._current()
                check(
                    self.host
                    and not self.recovery
                    and role in {"parent", "creator"}
                    and role not in self.host_dispatched
                )
                check(self.bus is not None)
                assert self.bus is not None
                self.host_dispatched.add(role)  # Deny-only even after a lost reply.
                raw = self.bus.call(
                    BASE,
                    IFACE + "Manager",
                    "StartTransientUnit",
                    [self.plan.unit(role), self.plan.properties(role)],
                    "o",
                    variant=False,
                )
                job = _job_path(raw)
                self._current()
                return job  # Accepted job is NOT a Known result or authority.
            except Exception:
                self.close()
                raise PrivateManagerError() from None

    def gpu_infrastructure_unit(self):
        """Fixed persistence service READ ONLY, on this SAME original PID1 stream.

        No arbitrary unit/argv, adoption, execution, stop or positive authority.
        Explicit original infrastructure custody must compare returned identity.
        """
        check(self.owner_pid == os.getpid())
        with self.lock:
            try:
                self._current()
                view = thread_namespaces()
                check(self.bus is not None)
                assert self.bus is not None
                name = "nvidia-persistenced.service"
                raw = self.bus.call(BASE, IFACE + "Manager", "GetUnit", [name], "o", variant=False)
                self._current()
                check(thread_namespaces() == view)
                path = typed(raw, "o")[0]
                check(re.fullmatch(r"/org/freedesktop/systemd1/unit/[a-zA-Z0-9_]+", path))
                check(name not in self.paths or self.paths[name] == path)
                self.paths[name] = path
                result = {}
                for interface, fields in (
                    ("Unit", UNIT),
                    ("Service", {"MainPID": "u", "ControlGroup": "s"}),
                ):
                    for prop, signature in fields.items():
                        raw = self.bus.call(
                            path,
                            "org.freedesktop.DBus.Properties",
                            "Get",
                            [IFACE + interface, prop],
                            signature,
                            variant=True,
                        )
                        result[prop] = typed(raw, signature)
                        self._current()
                        check(thread_namespaces() == view)
                result["InvocationID"] = bytes(result["InvocationID"]).hex()
                check(result["Id"] == name)
                self._current()
                check(thread_namespaces() == view)
                return result
            except Exception:
                self.close()
                raise PrivateManagerError() from None

    def __call__(self, argv):
        check(self.owner_pid == os.getpid())
        with self.lock:
            try:
                self._current()
                view = thread_namespaces() if self.controller is not None else None
                check(self.bus is not None)
                assert self.bus is not None
                check(type(argv) is list and all(type(a) is str for a in argv))
                prefix = [
                    "/usr/bin/busctl",
                    "--address=" + self.plan.address,
                    "--json=short",
                    "--timeout=5s",
                ]
                check(argv[:4] == prefix)
                rest = argv[4:]
                names = (
                    {self.plan.parent_unit, self.plan.creator_unit}
                    if self.host
                    else {self.plan.service, self.plan.stop_service, self.plan.timer}
                )
                if not self.host and self.plan.gpu_managed:
                    names.add(self.plan.parent_unit)
                if len(rest) == 7 and rest[:6] == [
                    "call",
                    DEST,
                    BASE,
                    IFACE + "Manager",
                    "GetUnit",
                    "s",
                ]:
                    name = rest[6]
                    check(name in names)
                    raw = self.bus.call(
                        BASE, IFACE + "Manager", "GetUnit", [name], "o", variant=False
                    )
                    path = typed(raw, "o")[0]
                    check(re.fullmatch(r"/org/freedesktop/systemd1/unit/[a-zA-Z0-9_]+", path))
                    check(name not in self.paths or self.paths[name] == path)
                    check(all(n == name or p != path for n, p in self.paths.items()))
                    self._current()
                    self.paths[name] = path
                else:
                    check(len(rest) == 5 and rest[0:2] == ["get-property", DEST])
                    path, interface, prop = rest[2:]
                    matches = [n for n, p in self.paths.items() if p == path]
                    check(len(matches) == 1)
                    name = matches[0]
                    if self.host:
                        if interface == IFACE + "Unit":
                            properties = UNIT | {"Description": "s"}
                        else:
                            check(
                                interface
                                == IFACE + ("Slice" if name == self.plan.parent_unit else "Scope")
                            )
                            properties = {"ControlGroup": "s"}
                            if name == self.plan.creator_unit:
                                properties |= {
                                    "KillMode": "s",
                                    "KillSignal": "i",
                                    "SendSIGKILL": "b",
                                    "TimeoutStopUSec": "t",
                                }
                    elif interface == IFACE + "Unit":
                        properties = UNIT
                    elif name == self.plan.timer and interface == IFACE + "Timer":
                        properties = TIMER
                    elif (
                        self.plan.gpu_managed
                        and name == self.plan.parent_unit
                        and interface == IFACE + "Slice"
                    ):
                        properties = {"ControlGroup": "s"}
                    else:
                        check(
                            interface == IFACE + "Service"
                            and name in {self.plan.service, self.plan.stop_service}
                        )
                        properties = ANCHOR if name == self.plan.service else STOP
                        if name == self.plan.service and self.plan.gpu_managed:
                            properties = properties | {"Slice": "s"}
                    check(prop in properties)
                    raw = self.bus.call(
                        path,
                        "org.freedesktop.DBus.Properties",
                        "Get",
                        [interface, prop],
                        properties[prop],
                        variant=True,
                    )
                    typed(raw, properties[prop])
                self._current()
                check(self.controller is None or thread_namespaces() == view)
                return raw
            except _MissingUnit:
                try:
                    self._current()  # The error itself is not a peer/currentness proof.
                    check(self.controller is None or thread_namespaces() == view)
                except Exception:
                    self.close()
                    raise PrivateManagerError() from None
                # Expected semantic absence must not prevent inspecting OTHER
                # known owned units. No unpin/reconnect/recreate/release follows.
                raise
            except Exception:
                # No reconnect/discovery, even after an error or peer restart.
                self.close()
                raise PrivateManagerError() from None

    def _watch_gpu_host_stop(self, *, role="creator"):
        check(self.owner_pid == os.getpid())
        with self.lock:
            self._current()
            check(self.host and self.recovery and self.bus is not None)
            check(role in {"creator", "parent"})
            from gpu_platform_agent.systemd_host_jobs import HostJobWatch

            assert self.bus is not None
            if self.host_watch is not None:
                check(self.host_watch.unit == self.plan.unit(role))
                return  # SAME listener on SAME authenticated stream, no duplicate Subscribe.
            check(getattr(self.bus, "job_watch", None) is None)
            self.bus.job_watch = HostJobWatch(self.bus, self.plan.unit(role))
            self.host_watch = self.bus.job_watch
            self.host_watch_pin = self.host_watch, self.bus, self.host_watch.unit
            self._current()

    def _stop_gpu_host_creator(self):
        return self._stop_gpu_host_unit("creator")

    def _stop_gpu_host_parent(self):
        return self._stop_gpu_host_unit("parent")

    def _stop_gpu_host_unit(self, role):
        check(self.owner_pid == os.getpid())
        with self.lock:
            self._current()
            check(role in {"creator", "parent"})
            dispatched = "stop" if role == "creator" else "stop-parent"
            check(self.host and self.recovery and dispatched not in self.host_dispatched)
            check(self.bus is not None and getattr(self.bus, "job_watch", None) is not None)
            assert self.bus is not None
            check(self.host_watch is not None and self.host_watch.unit == self.plan.unit(role))
            self.host_dispatched.add(dispatched)
            raw = self.bus.call(
                BASE,
                IFACE + "Manager",
                "StopUnit",
                [self.plan.unit(role), "fail"],
                "o",
                variant=False,
            )
            job = _job_path(raw)
            self._current()
            return job

    def _gpu_host_stop_result(self, job, *, timeout):
        check(self.owner_pid == os.getpid())
        with self.lock:
            self._current()
            check(self.host and self.recovery and self.bus is not None)
            assert self.bus is not None
            watch = getattr(self.bus, "job_watch", None)
            check(watch is not None)
            assert watch is not None
            return watch.result(job, timeout=timeout, current=self._current)

    def close(self):
        check(self.owner_pid == os.getpid())
        with self.lock:
            if self.bus is not None:
                check(self.owner_pid == os.getpid())
                self.bus.close()
                self.bus = None
            if self.peer is not None:
                self.peer.close()
                self.peer = None
            if self.channel is not None:
                self.channel.close()
                self.channel = None

    def __enter__(self):
        check(self.owner_pid == os.getpid())
        with self.lock:
            self._current()
        return self

    def __exit__(self, *_):
        self.close()
