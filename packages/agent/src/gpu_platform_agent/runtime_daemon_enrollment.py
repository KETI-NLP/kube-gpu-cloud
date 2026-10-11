"""Original store rendezvous for an independently installed pre-CID plan.

Same original member/source/creator lease/central policy, not first-client
adoption, allocation/fence, a new journal/key or an operational native provider.
The installation's builder MUST retain its original listeners/resources and
provide the same existing current/factory inputs. No default builder or grant.
"""

import base64
import hashlib
import os
import threading
import time

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_allocation as allocation
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_cri_launch_owner import (
    publish_transport_record,
    transport_peer_record,
)
from gpu_platform_agent.runtime_cri_owner import _ListenerOwner
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, socket_peer_handle
from gpu_platform_agent.runtime_cri_transport import peer, receive, send
from gpu_platform_agent.runtime_daemon_supply import (
    LIMIT,
    ROOT,
    OriginalDaemonMember,
    OriginalDaemonOwner,
)
from gpu_platform_agent.runtime_member_graph import name
from gpu_platform_agent.scoped_runc import file_bytes, file_identity, opened, path_parts
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget, aware
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-runtime-daemon-enrollment/v1"
RECORD_PROFILE = "gpu-platform-runtime-daemon-enrollment-client/v1"
PRODUCER_RECORD_PROFILE = "gpu-platform-runtime-daemon-enrollment-client/v2"


class EnrollmentError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalEnrollmentRejected")


def check(value):
    if not value:
        raise EnrollmentError()


class OriginalDaemonMemberPlan:
    """One original Pod/rank, independent allocation PLAN without a CID.

    Builder is installation composition, never an RPC-selected callback, boolean
    current provider or positive allocator. It receives only the derived typed
    target and detached original intent. The existing member still checks all
    central/native permissions, allocation/head/deadline and original journal.
    """

    def __init__(
        self,
        binding,
        allocation_plan,
        start_before,
        *,
        build_member,
        creation_lease,
        creator,
        daemon_handle,
        source_root=ROOT,
        producer=None,
    ):
        try:
            check(type(binding) is WorkloadBinding and binding.runtime_class is not None)
            check(type(allocation_plan) is dict)
            value = allocation.intent_plan(decode_json(canonical(allocation_plan), "member plan"))
            check(value["attempt_id"] == str(binding.attempt_id))
            check(value["node_uid"] == str(binding.nodes[value["rank"]].uid))
            check(len(binding.nodes) == 2 and binding.queue is not None)
            check(binding.issued_at <= aware(start_before) < binding.deadline)
            check(callable(build_member) and callable(creation_lease))
            check(
                type(creator) is KernelProcessHandle and type(daemon_handle) is KernelProcessHandle
            )
            check(creator.inspect().boot_id == daemon_handle.inspect().boot_id == value["boot_id"])
            from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease

            if type(creation_lease) is OriginalGPUPlanCreationLease:
                creation_lease.check_plan(binding, value, start_before, creator, daemon_handle)
            path_parts(source_root)
            from gpu_platform_agent.runtime_gpu_oci import OriginalGPUOCIApproval

            check(producer is None or type(producer) is OriginalGPUOCIApproval)
            if producer is not None:
                producer.current()
                check(producer.execution.gpu_lease is creation_lease)
            self.producer = producer
            self.original_request = self.original_inputs = self.original_bytes = None
            self.original_attempted = False
            self.original_pin = (None, None, None, False)
            self.binding, self.allocation_json = binding, canonical(value)
            self.start_before = aware(start_before)
            self.builder, self.creation_lease = build_member, creation_lease
            self.creator, self.daemon_handle, self.source_root = creator, daemon_handle, source_root
            self.pid = os.getpid()
            self.policy = self._policy()
            self.mutex = threading.RLock()  # metadata only, NOT native/fence authority
            self.attempted = self.closed = False
            self.receipt = self.target = self.member = self.source = self.thread = None
            self.stop, self.errors = threading.Event(), []
        except Exception:
            raise EnrollmentError() from None

    def __repr__(self):
        return "OriginalDaemonMemberPlan()"

    def _policy(self):
        value = (
            digest(self.binding.model_dump(mode="json")),
            self.allocation_json,
            self.start_before,
            self.builder,
            self.creation_lease,
            self.creator,
            self.daemon_handle,
            self.source_root,
            self.pid,
        )
        return value if self.producer is None else value + (self.producer, self.producer.identity())

    @property
    def pod_uid(self):
        return decode_json(self.allocation_json, "member plan")["pod_uid"]

    def current(self):
        check(self.pid == os.getpid() and not self.closed and self.policy == self._policy())
        if self.producer is not None:
            check(type(self.original_attempted) is bool)
            check(
                self.original_pin
                == (
                    self.original_request,
                    self.original_inputs,
                    self.original_bytes,
                    self.original_attempted,
                )
            )
            self.producer.current()
        from gpu_platform_agent.runtime_gpu_host_member import OriginalGPUHostMemberBuilder

        if type(self.builder) is OriginalGPUHostMemberBuilder:
            self.builder.current()  # Same owner already checks both original kernel handles.
            return
        value = decode_json(self.allocation_json, "member plan")
        check(
            self.creator.inspect().boot_id
            == self.daemon_handle.inspect().boot_id
            == value["boot_id"]
        )

    def _serve(self):
        try:
            assert self.source is not None
            self.source.run(self.stop)
        except Exception:
            self.errors.append(True)  # opaque; never retain private exceptions

    def _validate_receipt(self, receipt):
        check(
            type(receipt) is dict
            and set(receipt)
            == {
                "namespace",
                "container_id",
                "sandbox_id",
                "kind",
                "runtime",
                "pod_namespace",
                "pod_name",
                "pod_uid",
                "container_name",
                "container_record_sha256",
                "sandbox_record_sha256",
            }
        )
        check(receipt["namespace"] == "k8s.io" and receipt["pod_uid"] == self.pod_uid)
        check(receipt["pod_namespace"] == self.binding.namespace.name)
        check(receipt["kind"] == "container" and receipt["container_name"] == "engine")
        check(receipt["runtime"] == "io.containerd.gpu-platform.v1")
        name(receipt["pod_name"])
        for key in (
            "container_id",
            "sandbox_id",
            "container_record_sha256",
            "sandbox_record_sha256",
        ):
            sha(receipt[key])

    def _derive(self, receipt):
        intent = allocation.intent(
            decode_json(self.allocation_json, "member plan")
            | {"container_id": receipt["container_id"]}
        )
        target = RuntimeTarget(
            self.binding,
            intent["group_id"],
            intent["allocation_id"],
            intent["generation"],
            intent["rank"],
            intent["boot_id"],
            intent["pod_uid"],
            intent["container_id"],
            "0" * 64,
            self.start_before,
            allocation.intent_sha256(intent),
            allocation.INTENT,
        )
        return target, intent

    def _build(self, intent):
        return self.builder(self.target, decode_json(canonical(intent), "original intent"))

    def original_oci(
        self, container_id, original_network, original_image, original_user, original_create
    ):
        """Same original pre-CID plan: one CID consumed before any producer IO.

        No builder, bound native target, store receipt, source publication or
        execution authority. Reply loss may replay only identical inputs/bytes
        while the SAME original Create RPC and creator lease remain current.
        """
        check(self.pid == os.getpid())  # Before inherited lock.
        try:
            with self.mutex:
                self.current()
                check(self.producer is not None and not self.attempted)
                sha(container_id)
                check(
                    all(
                        type(v) is dict
                        for v in (original_network, original_image, original_user, original_create)
                    )
                )
                inputs = canonical(
                    [original_network, original_image, original_user, original_create]
                )
                if self.original_request is None:
                    self.original_request, self.original_inputs = container_id, inputs
                    self.original_pin = (
                        self.original_request,
                        self.original_inputs,
                        self.original_bytes,
                        self.original_attempted,
                    )
                check(self.original_request == container_id and self.original_inputs == inputs)
                target, intent = self._derive({"container_id": container_id})
                with self.creation_lease(self.creation_lease.target):
                    if self.original_bytes is None:
                        # A failed first producer must NOT get a fresh renderer
                        # attempt. Consume its metadata latch before IO.
                        check(not self.original_attempted)
                        self.original_attempted = True
                        self.original_pin = (
                            self.original_request,
                            self.original_inputs,
                            self.original_bytes,
                            self.original_attempted,
                        )
                        raw = self.producer.original(
                            self,
                            target,
                            intent,
                            original_network,
                            original_image,
                            original_user,
                            original_create,
                        )
                        check(type(raw) is bytes and 0 < len(raw) <= 32768)
                        self.original_bytes = raw
                        self.original_pin = (
                            self.original_request,
                            self.original_inputs,
                            self.original_bytes,
                            self.original_attempted,
                        )
                    else:
                        raw = self.producer.original(
                            self,
                            target,
                            intent,
                            original_network,
                            original_image,
                            original_user,
                            original_create,
                        )
                        check(raw == self.original_bytes)
                    self.current()
                return dict(
                    state="original-oci",
                    namespace="k8s.io",
                    container_id=container_id,
                    member_sha256=self.producer.member_sha256,
                    spec_sha256=hashlib.sha256(raw).hexdigest(),
                    original_oci=base64.b64encode(raw).decode("ascii"),
                )
        except Exception:
            raise EnrollmentError() from None

    def _member_binding(self, intent):
        check(type(self.member) is OriginalDaemonMember)
        assert self.member is not None
        check(canonical(self.member.handoff["allocation"]) == canonical(intent))

    def install(self, receipt):
        check(self.pid == os.getpid())  # no inherited fork lock
        try:
            with self.mutex:
                self.current()
                self._validate_receipt(receipt)
                if self.producer is not None:
                    check(
                        self.original_request == receipt["container_id"]
                        and self.original_bytes is not None
                    )
                raw = canonical(receipt)
                if not self.attempted:
                    self.attempted = True  # BEFORE builder/I/O; never a fresh composition on loss
                    self.receipt = raw
                    self.target, intent = self._derive(receipt)
                    from gpu_platform_agent.runtime_creator_lease import (
                        OriginalGPUPlanCreationLease,
                    )

                    if type(self.creation_lease) is OriginalGPUPlanCreationLease:
                        self.creation_lease.bind_original(self, self.target)
                    # Not exposed to a source worker until the builder and first
                    # graph acceptance finish. Builder holds the ORIGINAL lease.
                    with self.creation_lease(self.target):
                        self.member, self.source = self._build(intent)
                        self.current()
                        self._member_binding(intent)
                        check(type(self.source) is OriginalDaemonOwner)
                        check(
                            self.member.target == self.target and self.source.member is self.member
                        )
                        check(
                            self.member.namespace == "k8s.io"
                            and self.member.creator is self.creator
                        )
                        check(self.source.daemon_handle is self.daemon_handle)
                        check(self.member.factory["creation_lease"] is self.creation_lease)
                        self.member.enroll(receipt)
                check(self.receipt == raw and self.member is not None and self.source is not None)
                assert (
                    self.target is not None and self.member is not None and self.source is not None
                )
                check(self.target is not None and self.member.target == self.target)
                check(self.member.membership.receipt == raw)
                # Existing metadata -> creator lease order. Never take member
                # mutex while holding the creator lease against a source worker.
                with self.member.mutex, self.creation_lease(self.target):
                    self.current()
                    self.member.current()
                    record_sha = self.source.publish(root=self.source_root)
                    self.current()
                if self.thread is None:
                    self.thread = threading.Thread(target=self._serve)
                    self.thread.start()
                    until = time.monotonic() + 5
                    while not self.source.accept_ready.is_set():
                        check(
                            self.thread.is_alive() and not self.errors and time.monotonic() < until
                        )
                        self.stop.wait(0.001)
                check(
                    self.thread.is_alive() and not self.errors and self.source.accept_ready.is_set()
                )
                return {
                    "state": "enrolled",
                    "namespace": "k8s.io",
                    "container_id": self.target.container_id,
                    "source_record_sha256": record_sha,
                    "target_sha256": self.target.sha256,
                }
        except Exception:
            raise EnrollmentError() from None

    def close(self):
        from gpu_platform_agent.runtime_sandbox_source import OriginalDaemonSandboxMember

        check(self.pid == os.getpid())
        with self.mutex:
            if not self.closed:
                self.stop.set()
                if self.thread is not None:
                    self.thread.join()  # accepted metadata/effects drain; no timeout cancellation
                if type(self.source) is OriginalDaemonOwner:
                    self.source.close()
                if type(self.member) in {OriginalDaemonMember, OriginalDaemonSandboxMember}:
                    assert self.member is not None
                    self.member.close()
                self.closed = True  # no original record/bundle/history unlink or budget release


class OriginalDaemonEnrollmentOwner(_ListenerOwner):
    """Installer's original Pod UID listener, BEFORE the CID is known.

    Listener/creator/daemon handles are independent inputs. Native RecordPresent
    selects it ONLY when the CID record is absent, never after a stale record or
    failed source Begin. Same retained plan can replay its original metadata ACK,
    but cannot build a second member/CID or adopt a whole-manager restart.
    """

    def __init__(self, plan, listener, path, parent_pin, socket_pin, *, workers=4):
        from gpu_platform_agent.runtime_sandbox_source import OriginalSandboxSourcePlan

        try:
            check(type(plan) in {OriginalDaemonMemberPlan, OriginalSandboxSourcePlan})
            plan.current()
            self.plan = plan
            self.creator, self.daemon_handle = plan.creator, plan.daemon_handle
            self.policy = plan, self.creator, self.daemon_handle
            self.published = None
            super().__init__(listener, path, parent_pin, socket_pin, server=self, workers=workers)
        except Exception:
            raise EnrollmentError() from None

    def _current(self):
        super()._current()
        check(self.policy == (self.plan, self.creator, self.daemon_handle) and self.server is self)
        self.plan.current()  # immutable metadata/held handles ONLY, no central polling
        if self.published is not None:
            path, hash_, identity, root, root_pin, directory, directory_pin = self.published
            with opened(root, directory=True) as fd:
                root_pin.matches(fd)
            with opened(directory, directory=True) as fd:
                directory_pin.matches(fd)
            with opened(path, directory=False) as fd:
                check(file_identity(os.fstat(fd)) == identity)
                check(hashlib.sha256(file_bytes(fd, LIMIT)).hexdigest() == hash_)

    def client_record(self, namespace):
        from gpu_platform_agent.runtime_sandbox_source import OriginalSandboxSourcePlan

        check(namespace == "k8s.io")
        record = transport_peer_record(self, self.creator) | {
            "profile": RECORD_PROFILE,
            "namespace": namespace,
            "pod_uid": self.plan.pod_uid,
        }
        if type(self.plan) is OriginalSandboxSourcePlan and self.plan.producer is not None:
            record["profile"] = PRODUCER_RECORD_PROFILE
            record["member_sha256"] = self.plan.preparation.target.sha256
        elif type(self.plan) is OriginalDaemonMemberPlan and self.plan.producer is not None:
            record["profile"] = PRODUCER_RECORD_PROFILE
            record["member_sha256"] = self.plan.producer.member_sha256
        return record

    def publish(self):
        check(self.owner_pid == os.getpid())
        # Same original installer serializes declaration publication. No new
        # native lease/state/journal; creation uses plan.creation_lease(target).
        with self.plan.mutex:
            return publish_transport_record(
                self,
                "k8s.io",
                root=self.plan.source_root + "/enrollment",
                name=self.plan.pod_uid + ".json",
            )

    def _handle(self, channel, available):
        # Original GPU consumer needs four bounded checks on the SAME pinned
        # connection: fetch, install, pre-snapshot NRI check, pre-store check.
        # Ordinary/CPU traffic retains the original one-packet dispatcher.
        if type(self.plan) is not OriginalDaemonMemberPlan or self.plan.producer is None:
            return super()._handle(channel, available)
        try:
            expected = None
            for _ in range(4):
                actual = self.handle(channel, expected_request=expected)
                if actual is None:
                    break
                expected = actual
        except Exception:
            with self.mutex:
                self.rejected += 1
        finally:
            channel.close()
            with self.mutex:
                self.active -= 1
                self.completed += 1
            available.release()

    def handle(self, channel, *, expected_request=None):
        try:
            self._current()
            channel.settimeout(5)  # bounded enrollment metadata, not native effect life
            expected = self.daemon_handle.inspect()
            check(peer(channel) == (expected.pid, expected.uid, expected.gid))
            with (
                socket_peer_handle(channel) as fd,
                KernelProcessHandle(expected, kernel_fd=fd) as held,
            ):
                with receive(channel, LIMIT) as (query, fds):
                    check(not fds and type(query) is dict)
                    check(query["profile"] == PROFILE)
                    check(query["namespace"] == "k8s.io")
                    check(expected_request is None or digest(query) == expected_request)
                    if query["operation"] == "original-oci":
                        from gpu_platform_agent.runtime_sandbox_source import (
                            OriginalSandboxSourcePlan,
                        )

                        check(
                            type(self.plan) is OriginalSandboxSourcePlan
                            or (
                                type(self.plan) is OriginalDaemonMemberPlan
                                and self.plan.producer is not None
                            )
                        )
                        fields = {"profile", "operation", "namespace", "container_id", "pod_uid"}
                        check(
                            fields
                            <= set(query)
                            <= fields
                            | {
                                "original_network",
                                "original_image",
                                "original_user",
                                "original_create",
                            }
                        )
                        for optional in ("original_network", "original_image", "original_user"):
                            if optional in query:
                                check(type(query[optional]) is dict)
                        if type(self.plan) is OriginalSandboxSourcePlan:
                            check("original_create" not in query)
                        else:
                            check(
                                set(query)
                                == fields
                                | {
                                    "original_network",
                                    "original_image",
                                    "original_user",
                                    "original_create",
                                }
                            )
                            check(type(query["original_create"]) is dict)
                        check(query["pod_uid"] == self.plan.pod_uid)
                    else:
                        check(query["operation"] == "enroll")
                        check(
                            set(query)
                            == {
                                "profile",
                                "operation",
                                "namespace",
                                "container_id",
                                "original_container",
                            }
                        )
                        check(query["container_id"] == query["original_container"]["container_id"])
                held.inspect()
                self._current()
                if query["operation"] == "original-oci":
                    result = self.plan.original_oci(
                        query["container_id"],
                        query.get("original_network"),
                        query.get("original_image"),
                        query.get("original_user"),
                        **(
                            {"original_create": query["original_create"]}
                            if "original_create" in query
                            else {}
                        ),
                    )
                else:
                    result = self.plan.install(query["original_container"])
                held.inspect()
                self._current()
                send(
                    channel, {"profile": PROFILE, "request_sha256": digest(query), **result}, LIMIT
                )
                held.inspect()
                if (
                    type(self.plan) is OriginalDaemonMemberPlan
                    and self.plan.producer is not None
                    and query["operation"] == "original-oci"
                ):
                    return digest(query)
        except Exception:
            raise EnrollmentError() from None
