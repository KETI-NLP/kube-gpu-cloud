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
from gpu_platform_agent.strict_json import decode_json


class SandboxRPCError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalSandboxRPCRejected")


def check(value):
    if not value:
        raise SandboxRPCError()


def _annotation_policy(capture, request, approval):
    """Same original deferred execution policy, never borrowed CRI custody."""
    from gpu_platform_evidence import canonical
    from gpu_platform_evidence.runtime_kubelet_annotations import policy

    from gpu_platform_agent.runtime_host_cri_custody import OriginalHostCRICapture

    check(type(capture) is OriginalHostCRICapture)
    capture.current()
    frame = capture.frame
    check(frame.deferred_run() and frame.deferred_create())
    policy(approval)
    result = canonical(approval)
    check(canonical(frame.value["rpc"].get("kubelet_annotations")) == result)
    frame.check_deferred_run(request)  # Same independently approved opaque/member.
    capture.current()
    return result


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
        self,
        *,
        service,
        pod_name,
        request,
        request_sha256,
        path,
        parent_pin,
        socket_pin,
        timeout,
        container_template=None,
        runtime_environment=None,
        application_image=None,
        deferred_create=False,
        cri_capture=None,
        received_request=None,
        kubelet_annotations=None,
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
            from gpu_platform_evidence import canonical

            from gpu_platform_agent.runtime_program import RUNTIME_ENV

            check(type(deferred_create) is bool)
            self.deferred_create = deferred_create
            from gpu_platform_evidence.runtime_cri_wire import incoming_request

            from gpu_platform_agent.runtime_host_cri_custody import OriginalHostCRICapture

            check(cri_capture is None or type(cri_capture) is OriginalHostCRICapture)
            check(cri_capture is not None or received_request is None)
            check(
                received_request is None
                or incoming_request(received_request, "RunPodSandboxRequest") == request
            )
            self.cri_capture, self.received_request = cri_capture, received_request
            self.kubelet_annotations = None
            if kubelet_annotations is not None:
                # Only the original authenticated, received deferred first Run
                # can opt in, never the CPU-only/full-request legacy caller.
                check(deferred_create and cri_capture is not None and received_request is not None)
                self.kubelet_annotations = _annotation_policy(
                    cri_capture, request, kubelet_annotations
                )
            if deferred_create:
                check(container_template is None and application_image is not None)
                check(
                    type(runtime_environment) is dict and runtime_environment.keys() <= RUNTIME_ENV
                )
                self.container_template = None
                self.runtime_environment = canonical(runtime_environment)
                check(len(self.runtime_environment) <= 32768)
            elif container_template is None:
                check(runtime_environment is application_image is None)  # Original CPU-only caller.
                self.container_template = self.runtime_environment = None
            else:
                check(type(container_template) is bytes and 0 < len(container_template) <= MAX_WIRE)
                check(
                    type(runtime_environment) is dict and runtime_environment.keys() <= RUNTIME_ENV
                )
                self.container_template = container_template
                self.runtime_environment = canonical(runtime_environment)
                check(len(self.runtime_environment) <= 32768)
            from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval

            check(application_image is None or type(application_image) is SandboxImageApproval)
            self.application_image = application_image
            self.application_image_pin = (
                application_image.identity() if application_image is not None else None
            )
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
            self.container_template,
            self.runtime_environment,
            self.application_image,
            self.application_image_pin,
            self.deferred_create,
            self.cri_capture,
            self.received_request,
            self.kubelet_annotations,
            self.path,
            self.parent_pin,
            self.socket_pin,
            self.timeout,
            self.pid,
            self.lock,
        )

    def current(self):
        check(self.pid == os.getpid() and not self.closed and self.policy == self._policy())
        if self.cri_capture is not None:
            self.cri_capture.current()
            check(
                self.cri_capture.frame.sandbox is self.service
                and self.cri_capture.target == self.target
            )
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
        if self.container_template is not None:
            from gpu_platform_evidence.runtime_cri_wire import create_template

            create_template(
                self.container_template,
                sandbox_raw=self.request,
                pod_uid=self.target.pod_uid,
                namespace=self.target.binding.namespace.name,
                runtime_handler=runtime.handler,
                uid=self.target.binding.run_as_user,
                gid=self.target.binding.run_as_group,
            )
        if self.application_image is not None:
            self.application_image.current()
            check(self.application_image.identity() == self.application_image_pin)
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
                    preparation = self.service.factory["preparation"]
                    before = preparation.before_store(self.pod_name)
                    if self.container_template is not None or self.deferred_create:
                        from gpu_platform_agent.runtime_member_requests import (
                            pod_view,
                            validate_requests,
                            validate_sandbox_request,
                        )

                        check(type(before) is bytes and self.runtime_environment is not None)
                        pod = decode_json(before, "original pre-store Pod")
                        if self.deferred_create:
                            validate_sandbox_request(
                                self.target,
                                preparation.prepared,
                                pod,
                                self.request,
                                kubelet_annotations=(
                                    decode_json(
                                        self.kubelet_annotations, "kubelet annotation policy"
                                    )
                                    if self.kubelet_annotations is not None
                                    else None
                                ),
                            )
                            check(self.application_image is not None)
                            self.application_image.current()
                            check(
                                self.application_image.reference
                                == pod["spec"]["containers"][0]["image"]
                            )
                        else:
                            validate_requests(
                                self.target,
                                preparation.prepared,
                                pod,
                                self.request,
                                self.container_template,
                                decode_json(
                                    self.runtime_environment, "original runtime environment"
                                ),
                                api=preparation.graph.upstream,
                                application_image=self.application_image,
                                kubelet_annotations=(
                                    decode_json(
                                        self.kubelet_annotations, "kubelet annotation policy"
                                    )
                                    if self.kubelet_annotations is not None
                                    else None
                                ),
                            )
                        after = preparation.before_store(self.pod_name)
                        check(type(after) is bytes)
                        check(
                            pod_view(pod) == pod_view(decode_json(after, "original pre-store Pod"))
                        )
                        self.current()  # Fresh source/owner before actual RPC, not cached metadata.
                    check(self.service.thread is not None and self.service.thread.is_alive())
                    self.attempted = True  # Before channel/RPC I/O; no retry on response loss.
                    if self.cri_capture is not None:
                        self.cri_capture.begin("RunPodSandbox", self.request, self.received_request)
                        self.current()  # Durable write is not a cached permission grant.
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
                    if self.cri_capture is not None:
                        self.cri_capture.result("RunPodSandbox", raw)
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
