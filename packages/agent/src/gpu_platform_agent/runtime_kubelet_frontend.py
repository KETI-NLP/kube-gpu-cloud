"""Original inherited CRI frontend child, no native/permission/return authority.

Installer holds the exact kubelet pidfd and private listening socket BEFORE
clients. Only a sealed approved ELF is spawned once, with E/P/I/A=0, NNP=1.
No bind/discovery/shell/ambient env/preexec/restart/new journal or accountant.
"""

import fcntl
import os
import select
import signal
import socket
import stat
import struct
import subprocess
import threading
import time

from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.oci_deadline import bounded_read
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
from gpu_platform_agent.runtime_kubelet_ingress import OriginalKubeletIngress, _socket_pin
from gpu_platform_agent.runtime_kubelet_preface import connection_pin
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import (
    DirectoryPin,
    directory_identity,
    opened,
    path_parts,
    sealed_binary,
)
from gpu_platform_agent.systemd_private_manager import thread_namespaces


class KubeletFrontendError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalKubeletFrontendRejected")


def check(value):
    if not value:
        raise KubeletFrontendError()


def envelope(pid):
    fields = {}
    names = {b"CapEff", b"CapPrm", b"CapInh", b"CapBnd", b"CapAmb", b"NoNewPrivs"}
    for row in bounded_read(f"/proc/{pid}/status").splitlines():
        name, _, value = row.partition(b":")
        if name in names:
            check(name not in fields)
            fields[name] = int(value.strip(), 10 if name == b"NoNewPrivs" else 16)
    check(fields.keys() == names)
    return fields


_BOOTSTRAP = """import ctypes,os,sys
if os.read(0,1)!=b'1': raise RuntimeError('OriginalKubeletBootstrapRejected')
os.close(0)
class H(ctypes.Structure):
 _fields_=[('version',ctypes.c_uint32),('pid',ctypes.c_int)]
class D(ctypes.Structure):
 _fields_=[('effective',ctypes.c_uint32),('permitted',ctypes.c_uint32),('inheritable',ctypes.c_uint32)]
lib=ctypes.CDLL(None,use_errno=True)
if lib.prctl(38,1,0,0,0)!=0: raise RuntimeError('OriginalKubeletBootstrapRejected')
if lib.prctl(47,4,0,0,0)!=0: raise RuntimeError('OriginalKubeletBootstrapRejected')
h=H(0x20080522,0);d=(D*2)()
if lib.capset(ctypes.byref(h),d)!=0: raise RuntimeError('OriginalKubeletBootstrapRejected')
binary,kubelet,channel,listener=map(int,sys.argv[1:5])
primary=list(map(int,sys.argv[5:]))
if len(primary) not in (0,2,3): raise RuntimeError('OriginalKubeletBootstrapRejected')
os.set_inheritable(binary,False)
extra=['--whole-original',*map(str,primary)] if primary else []
os.execve('/proc/self/fd/'+str(binary),['kubeletbridge',str(kubelet),str(channel),str(listener),*extra],os.environ)
"""


def primary_pin(primary):
    """Borrowed connected nonblocking fd + original kernel peer, no connect/PID search."""
    check(type(primary) is tuple and len(primary) == 2)
    channel, handle = primary
    check(type(channel) is socket.socket and type(handle) is KernelProcessHandle)
    check(channel.family == socket.AF_UNIX)
    check(channel.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
    check(channel.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 0)
    check(fcntl.fcntl(channel.fileno(), fcntl.F_GETFL) & os.O_NONBLOCK)
    channel.getpeername()  # Connected only; never bind/connect/adopt here.
    identity = handle.inspect()
    peer = struct.unpack("3i", channel.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    check(peer == (identity.pid, identity.uid, identity.gid))
    info = os.fstat(channel.fileno())
    return channel.fileno(), info.st_dev, info.st_ino, info.st_mode, identity


def primary_socket_pins(path):
    """Pin the external CRI socket and its owner-writable directory.

    RKE2 makes this directory searchable by other users (0711). Only the
    primary CRI may use that layout. Private listeners still use DirectoryPin.
    """
    path_parts(path)
    directory, name = path.rsplit("/", 1)
    with opened(directory, directory=True) as fd:
        before = directory_identity(os.fstat(fd))
        parent = DirectoryPin(*before)
        check(parent.owner == os.getuid() and not parent.mode & 0o022)
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        leaf = DaemonGRPCSocketPin(info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode)
        leaf.validate()
        check(info.st_nlink == 1 and stat.S_ISDIR(parent.mode))
        check(directory_identity(os.fstat(fd)) == before)
        leaf.matches(fd, name)
    return parent, leaf


class OriginalKubeletFrontend:
    """One retained prepared execution; stop ONLY own original metadata child.

    Borrowed creator/kubelet/listener stay open. Metadata stop/close is not native
    cleanup/cancel/fence/settlement. A failed spawn never creates a replacement.
    """

    def __init__(
        self,
        execution,
        *,
        creator,
        kubelet,
        binary,
        binary_sha256,
        listener,
        path,
        parent_pin,
        socket_pin,
        timeout=10,
        primary=None,
        startup_connection=None,
    ):
        self.pid, self.closed, self.attempted = os.getpid(), False, False
        self.lock = threading.RLock()
        self.child = self.raw_pidfd = self.frontend = self.ingress = None
        self.channel = self.child_channel = None
        try:
            check(type(execution) is OriginalGPUHostExecution)
            check(type(creator) is type(kubelet) is KernelProcessHandle)
            check(creator is execution.runtime.owner.creator)
            check(execution.stage == "prepared" and execution.kubelet_ingress is None)
            check(type(parent_pin) is DirectoryPin and type(socket_pin) is DaemonGRPCSocketPin)
            check(type(listener) is socket.socket and listener.family == socket.AF_UNIX)
            check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
            check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
            check(listener.getsockname() == path and len(path.encode()) <= 107)
            path_parts(path)
            path_parts(binary)
            sha(binary_sha256)
            check(type(timeout) in {int, float} and 0 < timeout <= 30)
            self.execution, self.creator, self.kubelet = execution, creator, kubelet
            self.binary, self.binary_sha256 = binary, binary_sha256
            self.listener, self.path, self.parent_pin, self.socket_pin = (
                listener,
                path,
                parent_pin,
                socket_pin,
            )
            self.timeout = timeout
            self.original, self.kubelet_identity = creator.inspect(), kubelet.inspect()
            self.primary = primary
            self.startup_connection = startup_connection
            self.startup_connection_pin = None
            self.primary_pin = None if primary is None else primary_pin(primary)
            check(self.original == execution.runtime.owner.creator_identity)
            check(self.original.pid == self.pid and self.kubelet_identity.pid != self.pid)
            check(self.kubelet_identity.boot_id == self.original.boot_id)
            check(
                (self.kubelet_identity.uid, self.kubelet_identity.gid)
                == (self.original.uid, self.original.gid)
            )
            if self.primary_pin is not None:
                identity = self.primary_pin[-1]
                check(identity.boot_id == self.original.boot_id)
                check((identity.uid, identity.gid) == (self.original.uid, self.original.gid))
                check(identity.pid != self.kubelet_identity.pid)
                check(len({primary[0].fileno(), primary[1].fd, kubelet.fd, listener.fileno()}) == 4)
            if startup_connection is not None:
                check(primary is not None and startup_connection.getsockname() == path)
                self.startup_connection_pin = connection_pin(startup_connection, kubelet)
            info = os.fstat(listener.fileno())
            self.listener_pin = listener.fileno(), info.st_dev, info.st_ino, info.st_mode
            self.policy = self._policy()
            self._inputs()
        except Exception:
            raise KubeletFrontendError() from None

    def __repr__(self):
        return "OriginalKubeletFrontend()"

    def _policy(self):
        return (
            self.execution,
            self.creator,
            self.kubelet,
            self.binary,
            self.binary_sha256,
            self.listener,
            self.path,
            self.parent_pin,
            self.socket_pin,
            self.timeout,
            self.original,
            self.kubelet_identity,
            self.listener_pin,
            self.pid,
            self.lock,
            self.primary,
            self.primary_pin,
            self.startup_connection,
            self.startup_connection_pin,
        )

    def _inputs(self):
        check(not self.closed and self.pid == os.getpid() and self.policy == self._policy())
        check(
            self.creator.inspect() == self.original
            and self.kubelet.inspect() == self.kubelet_identity
        )
        check(self.primary_pin == (None if self.primary is None else primary_pin(self.primary)))
        check(thread_namespaces() == self.original.namespaces)
        check(
            bounded_read("/proc/thread-self/cgroup")
            == b"0::" + self.original.cgroup.encode() + b"\n"
        )
        self.execution._local()  # Owned/failed allowed after launch; no new source/admission.
        check(self.creator is self.execution.runtime.owner.creator)
        info = os.fstat(self.listener.fileno())
        check((self.listener.fileno(), info.st_dev, info.st_ino, info.st_mode) == self.listener_pin)
        check(self.listener.getsockname() == self.path)
        with opened(self.path.rsplit("/", 1)[0], directory=True) as fd:
            self.parent_pin.matches(fd)
            self.socket_pin.matches(fd, self.path.rsplit("/", 1)[1])

    def start(self):
        check(self.pid == os.getpid())
        try:
            with self.lock:
                check(not self.attempted)
                self._inputs()
                self.execution.current()
                with sealed_binary(self.binary, self.binary_sha256) as binary:
                    self._inputs()
                    self.channel, self.child_channel = socket.socketpair(
                        socket.AF_UNIX, socket.SOCK_SEQPACKET
                    )
                    self.channel_pin = _socket_pin(self.channel)
                    self.bounding = envelope(self.pid)[b"CapBnd"]
                    transport_fds = (
                        ()
                        if self.primary is None
                        else (self.primary[0].fileno(), self.primary[1].fd)
                    )
                    if self.startup_connection is not None:
                        check(
                            connection_pin(self.startup_connection, self.kubelet)
                            == self.startup_connection_pin
                        )
                        transport_fds += (self.startup_connection.fileno(),)
                    self.attempted = True  # Before spawn; no uncertain automatic retry.
                    self.child = subprocess.Popen(
                        [
                            "/proc/self/exe",
                            "-I",
                            "-S",
                            "-B",
                            "-c",
                            _BOOTSTRAP,
                            str(binary),
                            str(self.kubelet.fd),
                            str(self.child_channel.fileno()),
                            str(self.listener.fileno()),
                            *map(str, transport_fds),
                        ],
                        stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        env={"LANG": "C", "GOMAXPROCS": "2"},
                        pass_fds=(
                            binary,
                            self.kubelet.fd,
                            self.child_channel.fileno(),
                            self.listener.fileno(),
                            *transport_fds,
                        ),
                        close_fds=True,
                    )
                    self.spawned_child = self.child
                    self.child_channel.close()  # No parent duplicate hiding original child EOF.
                    self.child_channel = None
                    try:
                        self.raw_pidfd = os.pidfd_open(self.child.pid, 0)
                        info = os.fstat(self.raw_pidfd)
                        self.raw_pin = info.st_dev, info.st_ino, info.st_mode
                        self.child_policy = self.child, self.raw_pidfd, self.raw_pin, self.bounding
                        self._inputs()
                        assert self.child.stdin is not None
                        self.child.stdin.write(b"1")
                        self.child.stdin.flush()
                    finally:
                        assert self.child.stdin is not None
                        self.child.stdin.close()  # Failure before pidfd -> bootstrap EOF, never native exec.
                expires = time.monotonic() + self.timeout
                while True:
                    self._inputs()
                    poll = select.poll()
                    poll.register(self.raw_pidfd, select.POLLIN)
                    check(not poll.poll(0) and time.monotonic() < expires)
                    identity = ShimIdentity.inspect_kernel(self.child.pid)
                    if identity.executable_sha256 == self.binary_sha256:
                        self.frontend = KernelProcessHandle(identity, kernel_fd=self.raw_pidfd)
                        self.frontend_policy = self.frontend, identity
                        self._child_current()
                        assert self.child.stdout is not None
                        marker = b"original-kubelet-ingress-started\n"
                        if self.primary is not None:
                            marker = b"original-kubelet-whole-ingress-started\n"
                        received = b""
                        while received != marker:
                            ready = select.select(
                                [self.child.stdout], [], [], max(0, expires - time.monotonic())
                            )[0]
                            check(ready and time.monotonic() < expires)
                            part = os.read(self.child.stdout.fileno(), len(marker) - len(received))
                            check(part)
                            received += part
                            check(marker.startswith(received))
                        self._inputs()
                        self.ingress = self._make_ingress()
                        self.current()
                        return self.ingress
                    check(identity.executable_sha256 == self.original.executable_sha256)
                    time.sleep(0.01)  # Bounded exec observation only, no dispatch/retry.
        except Exception:
            raise KubeletFrontendError() from None

    def _make_ingress(self):
        return OriginalKubeletIngress(
            self.execution,
            kubelet=self.kubelet,
            frontend=self.frontend,
            frontend_sha256=self.binary_sha256,
            channel=self.channel,
        )

    def _same_child(self):
        check(self.child is not None and self.raw_pidfd is not None)
        assert self.raw_pidfd is not None
        check((self.child, self.raw_pidfd, self.raw_pin, self.bounding) == self.child_policy)
        info = os.fstat(self.raw_pidfd)
        check((info.st_dev, info.st_ino, info.st_mode) == self.raw_pin)

    def _child_current(self):
        self._same_child()
        assert self.frontend is not None
        identity = self.frontend.inspect()
        check((self.frontend, identity) == self.frontend_policy)
        check(identity.parent_pid == self.pid and identity.executable_sha256 == self.binary_sha256)
        check(
            identity.boot_id == self.original.boot_id
            and identity.namespaces == self.original.namespaces
        )
        check(identity.cgroup == self.original.cgroup)
        check((identity.uid, identity.gid) == (self.original.uid, self.original.gid))
        fields = envelope(identity.pid)
        check(all(fields[k] == 0 for k in (b"CapEff", b"CapPrm", b"CapInh", b"CapAmb")))
        check(fields[b"NoNewPrivs"] == 1 and fields[b"CapBnd"] == self.bounding)
        self.frontend.inspect()

    def current(self):
        check(self.pid == os.getpid())
        try:
            with self.lock:
                self._inputs()
                self._child_current()
                check(self.ingress is self.execution.kubelet_ingress)
                assert self.ingress is not None
                check(_socket_pin(self.channel) == self.channel_pin)
                self.ingress._transport_current()  # No vanished NewAdmission on Owned path.
                self._inputs()
        except Exception:
            raise KubeletFrontendError() from None

    def stop(self, *, timeout=10):
        """Own original child only, even when input/current/source disappeared."""
        check(self.pid == os.getpid() and type(timeout) in {int, float} and 0 < timeout <= 30)
        try:
            with self.lock:
                check(not self.closed)
                if self.raw_pidfd is None:
                    # Capture failed before the gate: EOF makes the ORIGINAL
                    # bootstrap exit. Wait/reap only; never signal a numeric PID.
                    check(self.child is not None and self.child is self.spawned_child)
                    assert self.child is not None
                    check(self.child.stdin is not None and self.child.stdin.closed)
                    return self.child.wait(timeout=timeout)
                self._same_child()
                assert self.raw_pidfd is not None and self.child is not None
                poll = select.poll()
                poll.register(self.raw_pidfd, select.POLLIN)
                if not poll.poll(0):
                    signal.pidfd_send_signal(self.raw_pidfd, signal.SIGTERM)
                return self.child.wait(timeout=timeout)
        except Exception:
            raise KubeletFrontendError() from None

    def close(self):
        check(self.pid == os.getpid())
        with self.lock:
            if self.closed:
                return
            check(self.child is None or self.child.poll() is not None)
            if self.ingress is not None:
                self.ingress.close()
            if self.frontend is not None:
                self.frontend.close()
            for s in (self.channel, self.child_channel):
                if s is not None:
                    s.close()
            if self.raw_pidfd is not None:
                os.close(self.raw_pidfd)
            if self.child is not None:
                for pipe in (self.child.stdout, self.child.stderr):
                    if pipe is not None:
                        pipe.close()
            self.closed = True
