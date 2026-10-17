"""Original CPU store/CID source registration, never first-client execution.

The existing enrollment and source transport/record/drain are reused. Accepted
central/Pod identity permits metadata routing ONLY. Publication requires the
typed original launch assembly; unconfigured CPU publication stays closed.
Neither an ACK nor an endpoint receipt is a native/current/deadline grant.
"""

import base64
import hashlib
import os
import threading
from contextlib import ExitStack

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_daemon_endpoint import OriginalDaemonEndpointReceipt
from gpu_platform_agent.runtime_daemon_enrollment import OriginalDaemonMemberPlan
from gpu_platform_agent.runtime_daemon_supply import (
    ROOT,
    DaemonSupplyError,
    OriginalDaemonMember,
    check,
)
from gpu_platform_agent.runtime_member_graph import name
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxMemberTarget,
    SandboxSourceTarget,
)
from gpu_platform_agent.scoped_runc import path_parts
from gpu_platform_agent.strict_json import decode_json


class OriginalDaemonSandboxMember(OriginalDaemonMember):
    """Same one-shot metadata lifetime, independent CPU member/receipt only.

    options/endpoint policy/preparation/original creator are installation-owned,
    not selected by CID or incoming source data. No GPU target/factory fallback.
    """

    source_role = "cpu-sandbox"

    def __init__(
        self, *, target, options, endpoint_reader, preparation, creator, launch_inputs=None
    ):
        from gpu_platform_agent.runtime_sandbox_launch import OriginalSandboxLaunchInputs

        try:
            check(type(target) is SandboxSourceTarget)
            check(type(preparation) is OriginalSandboxMemberPreparation)
            check(preparation.target == target.member)
            check(type(options) is bytes and 0 < len(options) <= 32768)
            check(type(endpoint_reader) is OriginalDaemonEndpointReceipt)
            check(not endpoint_reader.attempted and endpoint_reader.target == target)
            check(endpoint_reader.namespace == "k8s.io")
            check(
                type(creator) is KernelProcessHandle and creator.inspect().boot_id == target.boot_id
            )
            self.target, self.options, self.endpoint_reader = target, options, endpoint_reader
            self.preparation, self.creator, self.namespace = preparation, creator, "k8s.io"
            check(launch_inputs is None or type(launch_inputs) is OriginalSandboxLaunchInputs)
            self.launch_assembly = launch_inputs
            self.membership = preparation.graph
            # Compatibility with the SAME transport publisher's original lease.
            # This is not a native factory and has no current-positive inputs.
            self.factory = {"creation_lease": preparation.creation_lease}
            self.handoff = {"directory": endpoint_reader.bundle}
            self.pid = os.getpid()
            self.identity = self._policy()
            self.mutex = threading.RLock()
            self.begun = self.attempted = self.finished = self.closed = False
            self.control = self.owner = self.plan = self.thread = self.original = None
            self.held, self.stop, self.errors = ExitStack(), threading.Event(), []
            self.approved = None
            self.current()
        except Exception:
            raise DaemonSupplyError() from None

    def _policy(self):
        return (
            self.target.sha256,
            self.options,
            self.endpoint_reader,
            self.preparation,
            self.creator,
            self.namespace,
            self.membership,
            dict(self.factory),
            dict(self.handoff),
            self.pid,
            self.source_role,
            self.launch_assembly,
        )

    def _current(self):
        check(not self.closed and self.pid == os.getpid() and self.identity == self._policy())
        check(self.source_role == "cpu-sandbox")
        self.creator.inspect()
        self.preparation.current()
        check(self.membership is self.preparation.graph)
        check(self.membership.receipt is not None)
        receipt = decode_json(self.membership.receipt, "original sandbox source")
        check(receipt["container_id"] == self.target.container_id)
        check(digest(receipt) == self.target.receipt_sha256)
        self.endpoint_reader.current()
        if self.launch_assembly is None:
            check(self.control is self.owner is self.plan is self.thread is self.original is None)
        else:
            self.launch_assembly.current(self)
            if self.original is not None:
                self.original.current()
            if self.owner is not None:
                self.owner._current()
                if self.thread is not None:
                    check(self.thread.is_alive() and not self.errors)

    def enroll(self, original_container):
        check(self.pid == os.getpid())
        with self.mutex:
            self.current()
            check(not self.begun and not self.attempted and not self.finished)
            check(canonical(original_container) == self.membership.receipt)
            self.preparation.accept(original_container)  # Exact original replay + current only.
            self.current()

    def prepare(self, approved, endpoint_receipt):
        """Retain original post-Start metadata, but NEVER ACK native readiness.

        Only the typed original image/OCI/deferred first factory assembly can
        publish launch metadata. Unconfigured and uncertain attempts remain
        consumed; no fake GPU target or missing-record runc fallback.
        """
        check(self.pid == os.getpid())
        with self.mutex:
            check(type(approved) is bytes and 0 < len(approved) <= 32768)
            check(self.begun and not self.attempted and not self.finished)
            self.attempted = True
            self.current()
            with self.preparation.creation_lease(self.target):
                self.endpoint_reader.accept(endpoint_receipt)
                self.approved = approved
                self.current()
                if self.launch_assembly is None:
                    raise DaemonSupplyError()  # Unconfigured CPU never gets launch-ready ACK.
                self.launch_assembly.prepare(self, approved)
            self.launch_assembly.serve(self)


class OriginalSandboxSourcePlan(OriginalDaemonMemberPlan):
    """Original pre-CID Pod UID plan on the existing enrollment/publisher.

    Builder receives the real CID/receipt identity and same typed preparation.
    It cannot supply an allocation or a substitute preparation/creator lease.
    One consumed build/receipt/CID survives replay, failure and ACK loss.
    """

    def __init__(
        self, preparation, *, build_member, creator, daemon_handle, source_root=ROOT, producer=None
    ):
        from gpu_platform_agent.runtime_sandbox_oci import SandboxOCIApproval

        try:
            check(type(preparation) is OriginalSandboxMemberPreparation)
            check(type(preparation.target) is SandboxMemberTarget)
            check(not preparation.graph.attempted and not preparation.lost)
            check(callable(build_member))
            check(type(creator) is type(daemon_handle) is KernelProcessHandle)
            check(producer is None or type(producer) is SandboxOCIApproval)
            if producer is not None:
                producer.current()
                check(producer.member_sha256 == preparation.target.sha256)
                check(producer.deadline_parent and producer.deadline_naming == "original-cid-v1")
            self.preparation = preparation
            self.binding = preparation.target.binding
            self.builder, self.creation_lease = build_member, preparation.creation_lease
            self.creator, self.daemon_handle, self.source_root = creator, daemon_handle, source_root
            self.producer = producer
            self.original_request = self.original_bytes = self.original_network = None
            self.original_image = None
            self.original_user = None
            path_parts(source_root)
            self.pid = os.getpid()
            self.policy = self._policy()
            self.mutex = threading.RLock()
            self.attempted = self.closed = False
            self.receipt = self.target = self.member = self.source = self.thread = None
            self.stop, self.errors = threading.Event(), []
            self.current()
        except Exception:
            from gpu_platform_agent.runtime_daemon_enrollment import EnrollmentError

            raise EnrollmentError() from None

    @property
    def pod_uid(self):
        return self.preparation.target.pod_uid

    def _policy(self):
        return (
            self.preparation,
            self.preparation.target.sha256,
            digest(self.binding.model_dump(mode="json")),
            self.builder,
            self.creation_lease,
            self.creator,
            self.daemon_handle,
            self.source_root,
            self.producer,
            None if self.producer is None else self.producer.identity(),
            self.pid,
        )

    def current(self):
        check(self.pid == os.getpid() and not self.closed and self.policy == self._policy())
        check(self.creation_lease is self.preparation.creation_lease)
        check(
            self.creator.inspect().boot_id
            == self.daemon_handle.inspect().boot_id
            == self.preparation.target.boot_id
        )
        self.preparation._original()  # No CID/graph needed before original enrollment.
        if self.producer is not None:
            self.producer.current()

    def original_oci(
        self,
        container_id,
        original_network=None,
        original_image=None,
        original_user=None,
        original_create=None,
    ):
        """Authenticated daemon metadata BEFORE store insertion; not native permission.

        ONE CID is retained before renderer/current I/O. A lost reply may replay
        the same pending bytes after current checks, never another CID or a
        failed render. Enrollment MUST later use this exact CID. No store write,
        new execution journal/key, native call, allocation or accounting here.
        """
        check(self.pid == os.getpid())
        try:
            with self.mutex:
                self.current()
                # Match the generic plan method without accepting GPU-only
                # metadata. The CPU packet dispatcher still forbids this field.
                check(original_create is None)
                check(self.producer is not None and not self.attempted)
                check(self.preparation.graph.receipt is None)
                check(not self.preparation.graph.attempted)
                sha(container_id)
                network_raw = None if original_network is None else canonical(original_network)
                image_raw = None if original_image is None else canonical(original_image)
                user_raw = None if original_user is None else canonical(original_user)
                if self.original_request is None:
                    self.original_request = container_id  # Consume BEFORE renderer/current I/O.
                    self.original_network = network_raw
                    self.original_image = image_raw
                    self.original_user = user_raw
                    self.producer.bind_original_image(original_image)
                    self.producer.bind_original_user(original_user)
                    self.producer.bind_original_network(
                        self.preparation, container_id, original_network
                    )
                    raw = self.producer.original(self.preparation, container_id)
                    check(len(raw) <= 32768)  # Existing bounded enrollment packet, no new channel.
                    self.original_bytes = raw
                check(self.original_request == container_id and self.original_bytes is not None)
                check(self.original_network == network_raw)
                check(self.original_image == image_raw)
                check(self.original_user == user_raw)
                self.producer.bind_original_image(original_image)
                self.producer.bind_original_user(original_user)
                self.producer.bind_original_network(
                    self.preparation, container_id, original_network
                )
                # Replays return only the same explicit policy under its ORIGINAL
                # lease/current gates. No incoming OCI or accepted store adoption.
                raw = self.producer.original(self.preparation, container_id)
                check(raw == self.original_bytes)
                self.current()
                return {
                    "state": "original-oci",
                    "namespace": "k8s.io",
                    "container_id": container_id,
                    "member_sha256": self.preparation.target.sha256,
                    "spec_sha256": hashlib.sha256(raw).hexdigest(),
                    "original_oci": base64.b64encode(raw).decode("ascii"),
                }
        except Exception:
            from gpu_platform_agent.runtime_daemon_enrollment import EnrollmentError

            raise EnrollmentError() from None

    def close(self):
        super().close()
        from gpu_platform_agent.runtime_sandbox_cni import OriginalSandboxCNI

        if (
            self.producer is not None
            and type(self.producer.network_namespace) is OriginalSandboxCNI
        ):
            self.producer.network_namespace.close()

    def _validate_receipt(self, receipt):
        check(
            type(receipt) is dict
            and set(receipt)
            == {
                "namespace",
                "container_id",
                "kind",
                "runtime",
                "pod_namespace",
                "pod_name",
                "pod_uid",
                "container_record_sha256",
                "sandbox_record_sha256",
            }
        )
        check(receipt["namespace"] == "k8s.io" and receipt["pod_uid"] == self.pod_uid)
        check(receipt["pod_namespace"] == self.binding.namespace.name)
        check(
            receipt["runtime"] == "io.containerd.gpu-platform.v1" and receipt["kind"] == "sandbox"
        )
        if self.producer is not None:
            check(self.original_bytes is not None)
            check(receipt["container_id"] == self.original_request)
        name(receipt["pod_name"])
        for key in ("container_id", "container_record_sha256", "sandbox_record_sha256"):
            sha(receipt[key])

    def _derive(self, receipt):
        return SandboxSourceTarget(
            self.preparation.target, receipt["container_id"], digest(receipt)
        ), None

    def _build(self, intent):
        check(intent is None)
        assert self.receipt is not None
        self.preparation.accept(decode_json(self.receipt, "original sandbox source"))
        return self.builder(self.target, self.preparation)

    def _member_binding(self, intent):
        check(intent is None and type(self.member) is OriginalDaemonSandboxMember)
        assert self.member is not None
        check(self.member.preparation is self.preparation)
