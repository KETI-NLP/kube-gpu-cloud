"""Prepare images in the SAME future frontend child before reserving a member.

Only original in-process SandboxImageApproval objects survive this preparation.
The private inherited socket relocates later original descriptors, not image
approvals, grants or native owners. No journal, GPU effect, restart or adoption.
"""

import json
import os
import signal
import socket
import subprocess
import sys
import threading
from dataclasses import asdict

from gpu_platform_evidence import canonical

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import receive, send
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_kubelet_frontend import envelope
from gpu_platform_agent.runtime_prepared_images import (
    LIMIT,
    PreparedExecutionImages,
    check,
    image_inputs,
)
from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval as SandboxImageApproval
from gpu_platform_agent.scoped_runc import file_identity

ROLES = ("publication", "manager", "kubelet", "primary", "primary_peer")
DESCRIPTOR_ROLES = (
    ROLES,
    (*ROLES, "observation"),
    (*ROLES, "route_listener"),
    (*ROLES, "observation", "route_listener"),
    (*ROLES, "route_listener", "startup_connection"),
    (*ROLES, "observation", "route_listener", "startup_connection"),
)
_BOOTSTRAP = """import ctypes,sys
if ctypes.CDLL(None).prctl(38,1,0,0,0)!=0: raise RuntimeError('ImageChildRejected')
from gpu_platform_agent.runtime_kubelet_images import serve_child
raise SystemExit(serve_child(int(sys.argv[1])))
"""


def serve_child(fd):
    """Fixed product child entry; no arbitrary command/code or target binding."""
    with socket.socket(fileno=fd) as channel:
        with receive(channel, LIMIT) as (request, fds):
            measured = "report_images" in request
            fields = {"images", "parent"}
            if measured:
                fields.add("report_images")
            check(set(request) == fields)
            check(len(fds) == 1 and (not measured or request["report_images"] is True))
            declared = identity(request["parent"])
            check(declared.pid == os.getppid())
            with KernelProcessHandle(declared, kernel_fd=fds[0]) as parent:
                parent.inspect()
                images = PreparedExecutionImages(request["images"])
                parent.inspect()
                reply = {"images_prepared": True, "authority": False}
                if measured:
                    reply["images"] = images.measurements()
                send(channel, reply, LIMIT)
                while True:
                    # Deny-only pre-reserve refresh of SAME objects, never a
                    # re-verification/reconstruction or a permission lease.
                    with receive(channel, LIMIT) as (request, descriptors):
                        if request == {"operation": "current"}:
                            check(not descriptors)
                            images.current()
                            parent.inspect()
                            send(channel, {"images_current": True, "authority": False}, LIMIT)
                            continue
                        return _serve_bound(channel, request, descriptors, images, parent)


def _serve_bound(channel, request, descriptors, images, parent):
    if request == {"operation": "close"}:
        check(not descriptors)
        return 0
    check(set(request) == {"operation", "roles", "pins"})
    check(request["operation"] == "descriptors")
    roles = request["roles"]
    check(type(roles) is list and tuple(roles) in DESCRIPTOR_ROLES)
    check(len(descriptors) == len(roles) == len(request["pins"]))
    check(
        all(
            list(file_identity(os.fstat(f))) == p
            for f, p in zip(descriptors, request["pins"], strict=True)
        )
    )
    images.current()
    parent.inspect()
    relocated = dict(zip(roles, descriptors, strict=True))
    send(channel, {"descriptors": relocated, "authority": False}, LIMIT)
    with receive(channel, LIMIT) as (request, extra):
        check(
            not extra and set(request) == {"operation", "path", "control", "control_pin", "route"}
        )
        check(request["operation"] == "run")
        images.current()
        parent.inspect()
        # SAME process and original Python objects, all later
        # member/current/graph/creator checks are unchanged.
        from gpu_platform_agent.runtime_kubelet_manager import serve_original_child

        return serve_original_child(
            request["path"],
            request["control"],
            request["control_pin"],
            str(relocated["kubelet"]),
            request["route"],
            prepared_images=images,
        )


class PreparedKubeletChild:
    """Original Popen/pidfd only, FIRST preparation and ONE late bind.

    A failed/lost operation never permits a new child or replay. Before run,
    close may terminate only this own image-only child. After attempted run,
    the existing manager/Owned path owns stopping and cleanup.
    """

    def __init__(self, value):
        self.raw = canonical(image_inputs(value))
        self.pid, self.lock = os.getpid(), threading.RLock()
        self.stop_lock, self.stop_requested = threading.RLock(), threading.Event()
        self.stop_policy = self.pid, self.stop_lock, self.stop_requested
        self.parent = KernelProcessHandle(ShimIdentity.inspect_kernel(self.pid))
        self.parent_identity = self.parent.inspect()
        self.channel, self.other = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        self.channel_pin = file_identity(os.fstat(self.channel.fileno()))
        self.policy = (
            self.pid,
            self.raw,
            self.parent,
            self.parent_identity,
            self.channel,
            self.channel_pin,
            self.stop_policy,
        )
        self.child = self.original_child = self.handle = None
        self.handle_pin = None
        self.state = "new"
        self._measurement_wire = None
        self.closed = self.run_attempted = self.stop_attempted = False

    def _owned(self):
        check(self.pid == os.getpid() and not self.closed)
        check(
            self.policy
            == (
                self.pid,
                self.raw,
                self.parent,
                self.parent_identity,
                self.channel,
                self.channel_pin,
                self.stop_policy,
            )
        )
        check(file_identity(os.fstat(self.channel.fileno())) == self.channel_pin)
        check(self.stop_policy == (self.pid, self.stop_lock, self.stop_requested))
        check(self.child is self.original_child)
        check((self.handle is None) == (self.handle_pin is None))
        if self.handle is not None:
            check(
                self.handle_pin
                == (
                    self.child,
                    self.handle,
                    self.handle.fd,
                    file_identity(os.fstat(self.handle.fd)),
                )
            )

    def current(self):
        self._owned()
        check(not self.stop_requested.is_set())
        check(self.state in {"ready", "descriptors", "running"})
        check(self.parent.inspect() == self.parent_identity)
        check(self.handle is not None)
        assert self.handle is not None
        assert self.child is not None
        original = self.handle.inspect()
        check(original.parent_pid == self.pid and original.pid == self.child.pid)

    def duplicate_handle(self):
        self._owned()
        with self.stop_lock:
            self.current()
            assert self.handle is not None
            fd = os.dup(self.handle.fd)
            os.set_inheritable(fd, False)
            return fd  # SAME kernel object, never reopen the numeric PID.

    def prepare(self, *, report_images=False):
        self._owned()
        check(type(report_images) is bool)
        with self.lock:
            check(self.state == "new")
            self.state = "preparing"  # BEFORE spawn; no retry, including lost ACK.
            with self.stop_lock:
                check(not self.stop_requested.is_set())
                self.child = self.original_child = subprocess.Popen(
                    [sys.executable, "-I", "-B", "-c", _BOOTSTRAP, str(self.other.fileno())],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env={"LANG": "C", "GOMAXPROCS": "2"},
                    pass_fds=(self.other.fileno(),),
                    close_fds=True,
                )
                self.other.close()
                self.handle = KernelProcessHandle(ShimIdentity.inspect_kernel(self.child.pid))
                assert self.handle.fd is not None
                self.handle_pin = (
                    self.child,
                    self.handle,
                    self.handle.fd,
                    file_identity(os.fstat(self.handle.fd)),
                )
            check(not self.stop_requested.is_set())
            child = self.handle.inspect()
            check(child.parent_pid == self.pid)
            check(
                all(
                    getattr(child, k) == getattr(self.parent_identity, k)
                    for k in ("boot_id", "uid", "gid", "executable_sha256", "cgroup", "namespaces")
                )
            )
            before = envelope(self.pid)
            send(
                self.channel,
                {"images": json.loads(self.raw), "parent": asdict(self.parent_identity)}
                | ({"report_images": True} if report_images else {}),
                LIMIT,
                (self.parent.fd,),
            )
            with receive(self.channel, LIMIT) as (reply, fds):
                measurements = reply.pop("images") if report_images else None
                check(not fds and reply == {"images_prepared": True, "authority": False})
            fields = envelope(self.child.pid)
            check(fields[b"NoNewPrivs"] == 1)
            check(
                all(
                    fields[k] == before[k]
                    for k in (b"CapEff", b"CapPrm", b"CapInh", b"CapBnd", b"CapAmb")
                )
            )
            self.state = "ready"
            self.current()
            if report_images:
                self._measurement_wire = canonical(measurements)
            return self

    def original_measurements(self):
        with self.lock:
            self.current()
            check(self.state == "ready" and self._measurement_wire is not None)
            return self._measurement_wire

    def stage(self, fds):
        self._owned()
        with self.lock:
            self.current()
            check(self.state == "ready")
            check(tuple(fds) in DESCRIPTOR_ROLES)
            self.state = "descriptors"  # Before original SCM_RIGHTS, no replay.
            send(
                self.channel,
                dict(
                    operation="descriptors",
                    roles=list(fds),
                    pins=[list(file_identity(os.fstat(f))) for f in fds.values()],
                ),
                LIMIT,
                tuple(fds.values()),
            )
            with receive(self.channel, LIMIT) as (reply, extra):
                check(
                    not extra
                    and set(reply) == {"descriptors", "authority"}
                    and reply["authority"] is False
                )
                result = reply["descriptors"]
                check(type(result) is dict and set(result) == set(fds))
                check(all(type(f) is int and f > 2 for f in result.values()))
                check(len(set(result.values())) == len(fds))
            self.current()
            return result  # FD numbers only, never an image/native approval.

    def check_images(self):
        self._owned()
        with self.lock:
            self.current()
            check(self.state == "ready")
            self.state = "checking"  # A lost reply does not allow a replay.
            send(self.channel, {"operation": "current"}, LIMIT)
            with receive(self.channel, LIMIT) as (reply, extra):
                check(not extra and reply == {"images_current": True, "authority": False})
            self.state = "ready"
            self.current()

    def run(self, path, control, control_pin, route):
        self._owned()
        with self.lock:
            self.current()
            check(self.state == "descriptors" and not self.run_attempted)
            self.run_attempted = True  # BEFORE send; uncertain run is not image-only.
            self.state = "running"
            send(
                self.channel,
                dict(
                    operation="run",
                    path=path,
                    control=control,
                    control_pin=control_pin,
                    route=route or "",
                ),
                LIMIT,
            )

    def request_stop(self):
        check(
            self.pid == os.getpid()
            and self.stop_policy == (self.pid, self.stop_lock, self.stop_requested)
        )
        self.stop_requested.set()  # Before pending spawn/IO, no preparation lock.
        with self.stop_lock:
            if self.closed:
                return False
            self._owned()
            if self.run_attempted:
                return False  # Existing bound manager owns native-capable stop.
            if self.child is None or self.handle is None or self.stop_attempted:
                return False
            if self.child.poll() is not None:
                return True
            self.stop_attempted = True
            signal.pidfd_send_signal(self.handle.fd, signal.SIGTERM)
            return self.child.poll() is not None  # Kernel exit only, not GPU return.

    def close(self):
        check(self.pid == os.getpid())
        with self.lock:
            if self.closed:
                return
            self._owned()
            if self.child is not None:
                if self.run_attempted:
                    check(self.child.poll() is not None)  # Existing manager must stop it.
                elif self.child.poll() is None:
                    if self.handle is None:
                        # No image request is sent before original pidfd pinning.
                        # Denied pinning closes only this private pre-entry gate.
                        self.channel.shutdown(socket.SHUT_RDWR)
                    else:
                        self.request_stop()
                    self.child.wait(timeout=5)  # No force/timeout-as-exit inference.
            if self.handle is not None:
                self.handle.close()
            self.parent.close()
            self.channel.close()
            self.other.close()
            self.closed = True
