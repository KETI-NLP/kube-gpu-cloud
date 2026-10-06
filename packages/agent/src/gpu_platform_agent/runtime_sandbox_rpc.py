"""One original CPU RunPodSandbox call on existing service/creator/source lease.

No gRPC peer-attestation claim, installation, spawn, policy adoption, auto retry,
stop/remove, new journal or accountant. The response is routing metadata ONLY;
independent original source and native/OS/central rights remain required.
"""

import hashlib
import os
import stat
import threading
from dataclasses import asdict, dataclass

import grpc
from gpu_platform_evidence.node_observation import sha
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE, sandbox_request, sandbox_response

from gpu_platform_agent.runtime_creator_lease import OriginalSandboxCreationLease
from gpu_platform_agent.runtime_member_graph import name
from gpu_platform_agent.runtime_sandbox_oci import SandboxOCIApproval
from gpu_platform_agent.runtime_sandbox_service import OriginalSandboxService
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts


class SandboxRPCError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalSandboxRPCRejected")


def check(value):
    if not value:
        raise SandboxRPCError()


@dataclass(frozen=True, repr=False)
class DaemonGRPCSocketPin:
    """Private original daemon socket metadata, NOT same-wire peer proof."""

    device: int
    inode: int
    owner: int
    group: int
    mode: int

    @classmethod
    def capture(cls, path, parent_pin):
        path_parts(path)
        check(type(parent_pin) is DirectoryPin)
        with opened(path.rsplit("/", 1)[0], directory=True) as fd:
            parent_pin.matches(fd)
            info = os.stat(path.rsplit("/", 1)[1], dir_fd=fd, follow_symlinks=False)
        value = cls(info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode)
        value.validate()
        return value

    def validate(self):
        check(all(type(v) is int and v >= 0 for v in asdict(self).values()))
        check(stat.S_ISSOCK(self.mode) and stat.S_IMODE(self.mode) in {0o600, 0o660})
        check((self.owner, self.group) == (os.getuid(), os.getgid()))

    def matches(self, fd, leaf):
        self.validate()
        info = os.stat(leaf, dir_fd=fd, follow_symlinks=False)
        check(
            (info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode)
            == tuple(asdict(self).values())
        )


class OriginalSandboxRPC:
    """Installer-owned immutable request, one attempt, existing source result.

    Trusted installation independently installs v5 ingress and approves the full
    original request; a hash alone is NOT approval. gRPC responses or socket pins
    are not execution proof. Do not expose this as arbitrary user RPC access.
    """

    def __init__(
        self, *, service, pod_name, request, request_sha256, path, parent_pin, socket_pin, timeout
    ):
        self.pid, self.closed, self.attempted = os.getpid(), False, False
        self.lock = threading.Lock()  # One attempt only, never held by source callbacks.
        try:
            check(type(service) is OriginalSandboxService)
            lease = service.factory["creation_lease"]
            check(type(lease) is OriginalSandboxCreationLease)
            lease.check_service(
                service.creator, service.daemon_handle, service.factory["preparation"].target
            )
            check(type(service.plan.producer) is SandboxOCIApproval)
            check(service.plan.producer.deadline_naming == "original-cid-v1")
            check(type(request) is bytes)
            sha(request_sha256)
            check(hashlib.sha256(request).hexdigest() == request_sha256)
            path_parts(path)
            check(len(path.encode()) <= 107)
            check(type(parent_pin) is DirectoryPin and type(socket_pin) is DaemonGRPCSocketPin)
            check(type(timeout) in {int, float} and 0 < timeout <= 60)
            self.service, self.lease, self.target = (
                service,
                lease,
                service.factory["preparation"].target,
            )
            self.pod_name, self.request, self.request_sha256 = (
                name(pod_name),
                request,
                request_sha256,
            )
            self.path, self.parent_pin, self.socket_pin, self.timeout = (
                path,
                parent_pin,
                socket_pin,
                timeout,
            )
            self.policy = self._policy()
            self.current()
            self._pristine()
        except Exception:
            raise SandboxRPCError() from None

    def __repr__(self):
        return "OriginalSandboxRPC()"

    def _policy(self):
        return (
            self.service,
            self.lease,
            self.target.sha256,
            self.pod_name,
            self.request,
            self.request_sha256,
            self.path,
            self.parent_pin,
            self.socket_pin,
            self.timeout,
            self.pid,
            self.lock,
        )

    def current(self):
        check(self.pid == os.getpid() and not self.closed and self.policy == self._policy())
        self.service.current()
        self.lease.check_service(self.service.creator, self.service.daemon_handle, self.target)
        check(self.service.factory["creation_lease"] is self.lease)
        check(hashlib.sha256(self.request).hexdigest() == self.request_sha256)
        runtime = self.target.binding.runtime_class
        check(runtime is not None)
        sandbox_request(
            self.request,
            pod_name=self.pod_name,
            pod_uid=self.target.pod_uid,
            namespace=self.target.binding.namespace.name,
            runtime_handler=runtime.handler,
        )
        with opened(self.path.rsplit("/", 1)[0], directory=True) as fd:
            self.parent_pin.matches(fd)
            self.socket_pin.matches(fd, self.path.rsplit("/", 1)[1])

    def _pristine(self):
        plan = self.service.plan
        check(not self.attempted and not plan.attempted)
        check(plan.original_request is plan.receipt is plan.target is plan.member is None)
        check(not plan.preparation.graph.attempted and plan.preparation.graph.receipt is None)

    def run(self):
        """Return same SandboxSourceTarget only; NEVER a runtime Ready verdict."""
        check(self.pid == os.getpid())  # Do not touch an inherited original lock.
        try:
            with self.lock:
                self.current()
                self._pristine()  # Duplicate callers rejected BEFORE entering the RPC frame.
                with self.lease.rpc(self.target):
                    self.current()
                    self.service.factory["preparation"].before_store(self.pod_name)
                    check(self.service.thread is not None and self.service.thread.is_alive())
                    self.attempted = True  # Before channel/RPC I/O; no retry on response loss.
                    with grpc.insecure_channel(
                        "unix:" + self.path,
                        options=[
                            ("grpc.enable_retries", 0),
                            ("grpc.enable_http_proxy", 0),
                            ("grpc.max_send_message_length", MAX_WIRE),
                            ("grpc.max_receive_message_length", MAX_WIRE),
                        ],
                    ) as channel:
                        raw = channel.unary_unary("/runtime.v1.RuntimeService/RunPodSandbox")(
                            self.request, timeout=self.timeout, wait_for_ready=False
                        )
                    cid = sandbox_response(raw)
                    self.current()
                    plan = self.service.plan
                    check(
                        plan.original_request == cid
                        and plan.target is not None
                        and plan.member is not None
                    )
                    check(plan.target.container_id == plan.member.target.container_id == cid)
                    check(
                        plan.target.member == self.target
                        and plan.member.preparation is plan.preparation
                    )
                    plan.member.current()  # Existing independent source/receipt/central, not gRPC proof.
                    return plan.target
        except Exception:
            raise SandboxRPCError() from None

    def close(self):
        """Metadata close only. No wait for in-flight RPC or native cancellation."""
        check(self.pid == os.getpid())
        with self.lease.owner.metadata:
            self.closed = True
