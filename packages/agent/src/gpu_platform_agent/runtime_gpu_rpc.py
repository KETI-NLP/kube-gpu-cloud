"""Original GPU StartContainer IO on the existing creator/enrollment/source path.

Installer-only approved request, not a kubelet-facing server or arbitrary user
RPC. No create/adoption, allocation/fence/Ready verdict, retry, native cancel,
new journal/accountant or stop/remove. The v5 daemon installation remains
mandatory; Unix socket pins and gRPC responses are NOT peer/native authority.
"""

import hashlib
import os
import threading

import grpc
from gpu_platform_evidence.node_observation import sha
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE, start_request, start_response

from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease
from gpu_platform_agent.runtime_daemon_enrollment import (
    OriginalDaemonEnrollmentOwner,
    OriginalDaemonMemberPlan,
)
from gpu_platform_agent.runtime_member_graph import validate_store_receipt
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts
from gpu_platform_agent.strict_json import decode_json


class GPUStartRPCError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalGPUStartRPCRejected")


def check(value):
    if not value:
        raise GPUStartRPCError()


class OriginalGPUStartRPC:
    """One independently approved Start request and the SAME pre-CID plan.

    The installation must already approve the original CreateContainer inputs,
    original CID, destination daemon and full workload policy. A hash alone is
    not approval. This client cannot establish that installation or allocator.
    Retain this object and plan/listeners across metadata-worker restarts.
    Whole creator loss requires original signed recovery, never client adoption.
    """

    def __init__(
        self,
        *,
        owner,
        container_id,
        request,
        request_sha256,
        path,
        parent_pin,
        socket_pin,
        timeout,
        creation=None,
        received_request=None,
    ):
        self.pid, self.closed, self.attempted = os.getpid(), False, False
        self.lock = threading.Lock()  # One client attempt; callbacks never acquire it.
        try:
            check(type(owner) is OriginalDaemonEnrollmentOwner)
            plan = owner.plan
            check(type(plan) is OriginalDaemonMemberPlan)
            lease = plan.creation_lease
            check(type(lease) is OriginalGPUPlanCreationLease)
            sha(container_id)
            check(type(request) is bytes)
            sha(request_sha256)
            check(hashlib.sha256(request).hexdigest() == request_sha256)
            start_request(request, container_id=container_id)
            path_parts(path)
            check(len(path.encode()) <= 107)
            check(type(parent_pin) is DirectoryPin and type(socket_pin) is DaemonGRPCSocketPin)
            check(type(timeout) in {int, float} and 0 < timeout <= 60)
            self.owner, self.plan, self.lease = owner, plan, lease
            self.creation = creation
            self.received_request = received_request
            self.cri_capture = None if creation is None else creation.cri_capture
            from gpu_platform_evidence.runtime_cri_wire import incoming_request

            check(self.cri_capture is not None or received_request is None)
            check(
                received_request is None
                or incoming_request(received_request, "StartContainerRequest") == request
            )
            self.container_id, self.request, self.request_sha256 = (
                container_id,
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
            raise GPUStartRPCError() from None

    def __repr__(self):
        return "OriginalGPUStartRPC()"

    def _policy(self):
        return (
            self.owner,
            self.plan,
            self.lease,
            self.cri_capture,
            self.received_request,
            self.container_id,
            self.request,
            self.request_sha256,
            self.path,
            self.parent_pin,
            self.socket_pin,
            self.timeout,
            self.pid,
            self.lock,
            self.creation,
        )

    def current(self):
        check(self.pid == os.getpid() and not self.closed and self.policy == self._policy())
        self.owner._current()
        check(self.owner.plan is self.plan and self.plan.creation_lease is self.lease)
        check(self.owner.published is not None)
        self.lease.check_plan(
            self.plan.binding,
            decode_json(self.plan.allocation_json, "original plan"),
            self.plan.start_before,
            self.plan.creator,
            self.plan.daemon_handle,
        )
        if self.lease._create_rpc is not None or self.creation is not None:
            from gpu_platform_agent.runtime_gpu_create_rpc import OriginalGPUCreateRPC

            check(type(self.creation) is OriginalGPUCreateRPC)
            check(self.lease._create_rpc is self.creation and self.creation.owner is self.owner)
            self.creation.current()
            check(self.lease._created is not None)
            check(self.container_id == self.lease._created[1])
            check(
                (self.path, self.parent_pin, self.socket_pin)
                == (self.creation.path, self.creation.parent_pin, self.creation.socket_pin)
            )
        check(hashlib.sha256(self.request).hexdigest() == self.request_sha256)
        start_request(self.request, container_id=self.container_id)
        with opened(self.path.rsplit("/", 1)[0], directory=True) as fd:
            self.parent_pin.matches(fd)
            self.socket_pin.matches(fd, self.path.rsplit("/", 1)[1])

    def _pristine(self):
        check(not self.attempted and not self.plan.attempted)
        check(self.plan.receipt is self.plan.target is self.plan.member is self.plan.source is None)
        check(self.lease._bound is None and self.lease._start_rpc is None)

    def run(self):
        """Return original store routing target only, NEVER execution/Ready proof."""
        check(self.pid == os.getpid())  # Reject fork view before touching inherited locks.
        try:
            with self.lock:
                self.current()
                self._pristine()
                check(self.owner.running.locked() and self.owner.accept_ready.is_set())
                # Shared same-plan reservation before RPC serialization. A second
                # object cannot send another Start or poison the accepted client's
                # coordinator merely by joining the RPC queue.
                self.lease.retain_start_rpc(self)
                self.attempted = True
                with self.lease.rpc():
                    self.current()
                    check(self.lease._start_rpc is self)
                    check(self.owner.running.locked() and self.owner.accept_ready.is_set())
                    if self.cri_capture is not None:
                        self.cri_capture.begin(
                            "StartContainer", self.request, self.received_request
                        )
                        self.current()
                        self.cri_capture.creation_mount_current("StartContainer")
                    with grpc.insecure_channel(
                        "unix:" + self.path,
                        options=[
                            ("grpc.enable_retries", 0),
                            ("grpc.enable_http_proxy", 0),
                            ("grpc.max_send_message_length", MAX_WIRE),
                            ("grpc.max_receive_message_length", MAX_WIRE),
                        ],
                    ) as channel:
                        raw = channel.unary_unary("/runtime.v1.RuntimeService/StartContainer")(
                            self.request,
                            timeout=self.timeout,
                            wait_for_ready=False,
                        )
                    start_response(raw)
                    if self.cri_capture is not None:
                        self.cri_capture.result("StartContainer", raw)
                    self.current()
                    plan = self.plan
                    check(
                        plan.target is not None
                        and plan.member is not None
                        and plan.source is not None
                    )
                    check(plan.attempted and plan.member.begun)
                    check(plan.target.container_id == self.container_id)
                    check(plan.member.target is plan.target and self.lease._bound is plan.target)
                    check(plan.member.factory["creation_lease"] is self.lease)
                    check(plan.member.membership.receipt == plan.receipt)
                    validate_store_receipt(plan.target, decode_json(plan.receipt, "original store"))
                    plan.member.current()  # Original source/current/central, not response approval.
                    return plan.target
        except Exception:
            raise GPUStartRPCError() from None

    def close(self):
        """Close metadata admission only; preserve in-flight effects and history."""
        check(self.pid == os.getpid())
        with self.lease.owner.metadata:
            self.closed = True
