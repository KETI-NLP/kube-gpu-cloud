"""Approved original GPU Create metadata IO on the SAME retained creator.

No user-facing proxy, image/program approval, allocator, native success, Ready,
fence, release, stop/remove, retry, new journal/key or accountant. Original v5
daemon installation and full original workload approval remain preconditions.
"""

import hashlib
import os
import threading

import grpc
from gpu_platform_evidence.node_observation import sha
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE, create_request, message

from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease
from gpu_platform_agent.runtime_daemon_enrollment import (
    OriginalDaemonEnrollmentOwner,
    OriginalDaemonMemberPlan,
)
from gpu_platform_agent.runtime_member_graph import name
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts
from gpu_platform_agent.strict_json import decode_json


class GPUCreateRPCError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalGPUCreateRPCRejected")


def check(value):
    if not value:
        raise GPUCreateRPCError()


class OriginalGPUCreateRPC:
    """Installer-only exact bytes/config/destination; a hash alone is no approval.

    Retain this object/plan/lease across metadata-worker restarts. The response
    CID is only routing: Start still requires the original independently checked
    Go store/source, full OCI/native/central policy and real allocation/current.
    """

    def __init__(
        self,
        *,
        owner,
        sandbox_id,
        sandbox_request,
        request,
        request_sha256,
        path,
        parent_pin,
        socket_pin,
        timeout,
        cri_capture=None,
        received_request=None,
    ):
        self.pid, self.closed, self.attempted = os.getpid(), False, False
        self.lock = threading.Lock()
        try:
            check(type(owner) is OriginalDaemonEnrollmentOwner)
            plan = owner.plan
            check(type(plan) is OriginalDaemonMemberPlan)
            check(type(plan.creation_lease) is OriginalGPUPlanCreationLease)
            sha(sandbox_id)
            sha(request_sha256)
            check(type(request) is type(sandbox_request) is bytes)
            path_parts(path)
            check(len(path.encode()) <= 107)
            check(type(parent_pin) is DirectoryPin and type(socket_pin) is DaemonGRPCSocketPin)
            check(type(timeout) in {int, float} and 0 < timeout <= 60)
            self.owner, self.plan, self.lease = owner, plan, plan.creation_lease
            self.sandbox_id, self.sandbox_request = sandbox_id, sandbox_request
            self.request, self.request_sha256 = request, request_sha256
            from gpu_platform_evidence.runtime_cri_wire import incoming_request

            from gpu_platform_agent.runtime_host_cri_custody import OriginalHostCRICapture

            check(cri_capture is None or type(cri_capture) is OriginalHostCRICapture)
            check(cri_capture is not None or received_request is None)
            check(
                received_request is None
                or incoming_request(received_request, "CreateContainerRequest") == request
            )
            self.cri_capture, self.received_request = cri_capture, received_request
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
            raise GPUCreateRPCError() from None

    def __repr__(self):
        return "OriginalGPUCreateRPC()"

    def _policy(self):
        return (
            self.owner,
            self.plan,
            self.lease,
            self.sandbox_id,
            self.sandbox_request,
            self.request,
            self.request_sha256,
            self.cri_capture,
            self.received_request,
            self.path,
            self.parent_pin,
            self.socket_pin,
            self.timeout,
            self.pid,
            self.lock,
        )

    @property
    def pod_name(self):
        from gpu_platform_evidence.runtime_cri_wire import decode

        return decode(self.sandbox_request, "RunPodSandboxRequest").config.metadata.name

    def current(self):
        check(self.pid == os.getpid() and not self.closed and self.policy == self._policy())
        if self.cri_capture is not None:
            self.cri_capture.current()
            check(self.cri_capture.frame.gpu.owner is self.owner)
        self.owner._current()
        check(self.owner.plan is self.plan and self.plan.creation_lease is self.lease)
        check(self.owner.published is not None)
        binding = self.plan.binding
        self.lease.check_plan(
            binding,
            decode_json(self.plan.allocation_json, "original plan"),
            self.plan.start_before,
            self.plan.creator,
            self.plan.daemon_handle,
        )
        check(hashlib.sha256(self.request).hexdigest() == self.request_sha256)
        name(self.pod_name)
        create_request(
            self.request,
            sandbox_raw=self.sandbox_request,
            sandbox_id=self.sandbox_id,
            pod_uid=self.plan.pod_uid,
            namespace=binding.namespace.name,
            runtime_handler=binding.runtime_class.handler,
            uid=binding.run_as_user,
            gid=binding.run_as_group,
        )
        with opened(self.path.rsplit("/", 1)[0], directory=True) as fd:
            self.parent_pin.matches(fd)
            self.socket_pin.matches(fd, self.path.rsplit("/", 1)[1])

    def _pristine(self):
        check(not self.attempted and not self.plan.attempted)
        check(self.plan.receipt is self.plan.target is self.plan.member is self.plan.source is None)
        check(self.lease._create_rpc is self.lease._created is self.lease._start_rpc is None)
        check(self.lease._bound is None)

    def run(self):
        """Return routing CID only. Lost/uncertain Create is never retransmitted."""
        check(self.pid == os.getpid())
        try:
            with self.lock:
                self.current()
                self._pristine()
                check(self.owner.running.locked() and self.owner.accept_ready.is_set())
                self.lease.retain_create_rpc(self)
                self.attempted = True
                with self.lease.rpc():
                    self.current()
                    check(
                        self.lease._create_rpc is self
                        and self.owner.running.locked()
                        and self.owner.accept_ready.is_set()
                    )
                    if self.cri_capture is not None:
                        self.cri_capture.begin(
                            "CreateContainer", self.request, self.received_request
                        )
                        self.current()
                        self.cri_capture.creation_mount_current("CreateContainer")
                    with grpc.insecure_channel(
                        "unix:" + self.path,
                        options=[
                            ("grpc.enable_retries", 0),
                            ("grpc.enable_http_proxy", 0),
                            ("grpc.max_send_message_length", MAX_WIRE),
                            ("grpc.max_receive_message_length", MAX_WIRE),
                        ],
                    ) as channel:
                        raw = channel.unary_unary("/runtime.v1.RuntimeService/CreateContainer")(
                            self.request,
                            timeout=self.timeout,
                            wait_for_ready=False,
                        )
                    self.current()
                    check(not self.plan.attempted and self.lease._bound is None)
                    self.lease.retain_create_response(self, raw)
                    if self.cri_capture is not None:
                        self.cri_capture.result("CreateContainer", raw)
                    return self.lease._created[1]
        except Exception:
            raise GPUCreateRPCError() from None

    def start(self, *, timeout, received_request=None):
        """Same destination/lease; derive only the routing CID, never a policy."""
        from gpu_platform_agent.runtime_gpu_rpc import OriginalGPUStartRPC

        check(self.pid == os.getpid())
        try:
            check(self.cri_capture is not None or received_request is None)
            self.current()
            check(self.lease._create_rpc is self and self.lease._created is not None)
            cid = self.lease._created[1]
            raw = message("StartContainerRequest")(container_id=cid).SerializeToString(
                deterministic=True,
            )
            return OriginalGPUStartRPC(
                owner=self.owner,
                container_id=cid,
                request=raw,
                request_sha256=hashlib.sha256(raw).hexdigest(),
                path=self.path,
                parent_pin=self.parent_pin,
                socket_pin=self.socket_pin,
                timeout=timeout,
                creation=self,
                **({"received_request": received_request} if self.cri_capture is not None else {}),
            )
        except Exception:
            raise GPUCreateRPCError() from None

    def close(self):
        """Metadata close only; no cancellation, replay, deletion or Unknown free."""
        check(self.pid == os.getpid())
        with self.lease.owner.metadata:
            self.closed = True
