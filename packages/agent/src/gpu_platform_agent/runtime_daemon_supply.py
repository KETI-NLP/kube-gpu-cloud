"""Original daemon metadata to the SAME Python first-create launch owner.

Installation-owned members only. Original endpoint receipts/creator leases,
central current/program, held listeners/pidfds and factory/journal remain
mandatory. No request enrollment, allocator, fence, key or accounting path.
"""

import base64
import hashlib
import os
import re
import threading
import time
from contextlib import ExitStack
from dataclasses import asdict, dataclass
from math import isfinite

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_allocation import INTENT

from gpu_platform_agent.runtime_cri_control import PreCreateControl
from gpu_platform_agent.runtime_cri_launch import OriginalLaunch
from gpu_platform_agent.runtime_cri_launch_owner import (
    OriginalLaunchOwner,
    publish_record,
    transport_record,
)
from gpu_platform_agent.runtime_cri_mount_inputs import capture
from gpu_platform_agent.runtime_cri_origin import ManagedShimEndpoint, ShimOrigin
from gpu_platform_agent.runtime_cri_owner import _ListenerOwner
from gpu_platform_agent.runtime_cri_peer import (
    KernelProcessHandle,
    socket_peer_handle,
)
from gpu_platform_agent.runtime_cri_transport import peer, receive, send
from gpu_platform_agent.runtime_daemon_endpoint import OriginalDaemonEndpointReceipt
from gpu_platform_agent.runtime_member_graph import OriginalMemberGraph
from gpu_platform_agent.scoped_runc import file_bytes, file_identity, opened
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget, aware, validate_current

PROFILE = "gpu-platform-runtime-original-daemon-supply/v3"
ROOT = "/var/lib/gpu-platform/runtime-custody/daemon-supply"
LIMIT = 65536
FAILURE_STAGES = frozenset(
    {
        "source-binding",
        "original-peer",
        "source-request",
        "source-fields",
        "peer-recheck",
        "source-current",
        "source-begin",
        "source-prepare",
        "post-current",
        "source-finish",
        "source-ack",
        "post-ack-peer",
    }
)


@dataclass(frozen=True)
class SourceFailure:
    """Bounded local diagnostic only; no raw request, exception or authority."""

    stage: str
    operation: str
    sequence: int
    finish_received: bool
    elapsed_seconds: float
    stage_elapsed_seconds: float

    def __post_init__(self):
        check(type(self.stage) is str and self.stage in FAILURE_STAGES)
        check(
            type(self.operation) is str
            and self.operation in {"pending", "begin", "current", "publish", "finish"}
        )
        check(type(self.sequence) is int and 0 <= self.sequence < 2**63)
        check(type(self.finish_received) is bool)
        for value in (self.elapsed_seconds, self.stage_elapsed_seconds):
            check(type(value) is float and isfinite(value) and value >= 0)
        check(self.stage_elapsed_seconds <= self.elapsed_seconds)
        check(not self.finish_received or self.operation == "finish")


class DaemonSupplyError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalDaemonSupplyRejected")


def check(value):
    if not value:
        raise DaemonSupplyError()


def binary(value):
    check(type(value) is str and 0 < len(value) <= 43692)
    raw = base64.b64decode(value, validate=True)
    check(0 < len(raw) <= 32768 and base64.b64encode(raw).decode() == value)
    return raw


class OriginalDaemonMember:
    """One installer-enrolled GPU member, prepared AFTER original shim start.

    endpoint_reader is the independently installed typed receipt port. It takes
    ONLY the authenticated original daemon's post-Start endpoint, under the
    existing creation lease, never CID/argv-selected discovery. Other members
    use the SAME retained group origin;
    they cannot Connect again while the shared native map mutex may be held.
    Missing sandbox/app authority is not filled with a default-positive source.
    """

    source_role = "gpu-application"

    def __init__(
        self,
        namespace,
        *,
        target,
        options,
        endpoint_reader,
        membership,
        handoff,
        factory,
        runtime_environment,
        archive,
        caller_executable_sha256,
        argv_prefix,
        native_listener,
        native_path,
        native_parent_pin,
        native_socket_pin,
        launch_listener,
        launch_path,
        launch_parent_pin,
        launch_socket_pin,
        launch_root,
        creator,
        group_origin=None,
        workers=4,
    ):
        try:
            check(
                type(namespace) is str
                and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", namespace)
            )
            check(
                type(target) is RuntimeTarget
                and type(options) is bytes
                and 0 < len(options) <= 32768
            )
            check(target.allocation_binding_profile == INTENT and target.spec_sha256 == "0" * 64)
            check(target.binding.runtime_class is not None)
            check(type(handoff) is dict and type(factory) is dict)
            handoff, factory = dict(handoff), dict(factory)
            check(
                type(endpoint_reader) is OriginalDaemonEndpointReceipt
                and not endpoint_reader.attempted
            )
            check(
                endpoint_reader.namespace == namespace
                and endpoint_reader.target == target
                and endpoint_reader.bundle == handoff["directory"]
            )
            check(type(creator) is KernelProcessHandle)
            check(
                type(membership) is OriginalMemberGraph
                and membership.target == target
                and not membership.attempted
            )
            check(group_origin is None or type(group_origin) is ShimOrigin)
            check(not handoff.keys() & {"program", "image"})
            check(handoff["creation_lease"] is factory["creation_lease"])
            if factory.keys() & {"gpu_host_runtime", "gpu_kernel_policy", "gpu_native_inputs"}:
                from gpu_platform_agent.runtime_gpu_host_member import validate_factory

                validate_factory(target, handoff, factory, creator)
            self.namespace, self.target, self.options = namespace, target, options
            self.handoff, self.factory = dict(handoff), dict(factory)
            self.host_pair_pin = (
                (
                    factory["gpu_host_runtime"],
                    factory["gpu_kernel_policy"],
                    factory["gpu_native_inputs"],
                )
                if "gpu_host_runtime" in factory
                else None
            )
            self.endpoint_reader = endpoint_reader
            self.membership = membership
            self.runtime_environment, self.archive = runtime_environment, archive
            self.caller_sha, self.argv_prefix = caller_executable_sha256, argv_prefix
            self.native_inputs = native_listener, native_path, native_parent_pin, native_socket_pin
            self.launch_inputs = launch_listener, launch_path, launch_parent_pin, launch_socket_pin
            self.launch_root, self.creator, self.group_origin, self.workers = (
                launch_root,
                creator,
                group_origin,
                workers,
            )
            self.pid = os.getpid()
            self.identity = (
                target.sha256,
                namespace,
                options,
                endpoint_reader,
                membership,
                dict(handoff),
                dict(factory),
                digest(runtime_environment),
                archive,
                self.caller_sha,
                argv_prefix,
                self.native_inputs,
                self.launch_inputs,
                launch_root,
                creator,
                group_origin,
                workers,
                self.pid,
            )
            self.mutex = threading.RLock()
            self.begun = self.attempted = self.finished = self.closed = False
            self.control = self.owner = self.plan = self.thread = None
            self.original = None
            self.held, self.stop, self.errors = ExitStack(), threading.Event(), []
            self.current()
        except Exception:
            raise DaemonSupplyError() from None

    def current(self):
        check(self.pid == os.getpid())  # Never acquire an inherited fork lock.
        with self.mutex:
            self._current()

    def _current(self):
        check(not self.closed and self.pid == os.getpid())
        check(self.source_role == "gpu-application")
        if self.host_pair_pin is not None:
            check(self.factory.get("gpu_host_runtime") is self.host_pair_pin[0])
            check(self.factory.get("gpu_kernel_policy") is self.host_pair_pin[1])
            check(self.factory.get("gpu_native_inputs") is self.host_pair_pin[2])
            self.host_pair_pin[2].check_factory(self.target, self.factory)
        check(
            self.identity
            == (
                self.target.sha256,
                self.namespace,
                self.options,
                self.endpoint_reader,
                self.membership,
                self.handoff,
                self.factory,
                digest(self.runtime_environment),
                self.archive,
                self.caller_sha,
                self.argv_prefix,
                self.native_inputs,
                self.launch_inputs,
                self.launch_root,
                self.creator,
                self.group_origin,
                self.workers,
                self.pid,
            )
        )
        self.creator.inspect()
        lease = self.factory["creation_lease"]
        with lease(self.target):
            self.membership.current()
            self.endpoint_reader.current()
            state = self.factory["current_reader"](self.target, "create")
            now = aware(self.factory["clock"]())
            validate_current(state, self.target, launch=False, now=now)
            check(state.scope == self.target.scope)
            check(
                self.target.binding.issued_at
                <= now
                < min(
                    self.target.start_before,
                    self.target.binding.expires_at,
                    self.target.binding.deadline,
                )
            )
            if self.group_origin is not None:
                self.group_origin.current()
            if self.original is not None:
                self.original.current()
            if self.owner is not None:
                self.owner._current()
                check(self.thread is not None and self.thread.is_alive() and not self.errors)
            if self.host_pair_pin is not None:
                self.host_pair_pin[2].check_factory(self.target, self.factory)

    def enroll(self, original_container):
        """Original store rendezvous, BEFORE CID routing publication/Begin.

        Same typed graph/lease. No genesis, journal or positive native grant.
        Failed acceptance remains consumed by this ORIGINAL member.
        """
        check(self.pid == os.getpid())
        with self.mutex:
            self.current()
            check(not self.begun and not self.attempted and not self.finished)
            with self.factory["creation_lease"](self.target):
                self.membership.accept(original_container)
                self.current()

    def begin(self, original_container):
        check(self.pid == os.getpid())
        with self.mutex:
            self.current()
            check(not self.begun and not self.finished)
            with self.factory["creation_lease"](self.target):
                if self.membership.attempted:
                    check(self.membership.receipt == canonical(original_container))
                    self.membership.current()
                else:
                    self.membership.accept(original_container)
            self.begun = True  # Before reply; loss NEVER permits re-enrollment.

    def _serve(self):
        try:
            assert self.owner is not None
            self.owner.run(self.stop)
        except Exception:
            self.errors.append(True)  # Never retain private exceptions.

    def prepare(self, approved, endpoint_receipt):
        check(self.pid == os.getpid())
        with self.mutex:
            check(type(approved) is bytes and 0 < len(approved) <= 32768)
            check(self.begun and not self.attempted and not self.finished)
            self.attempted = True  # Capture/publication loss remains SAME attempt.
            self.current()
            lease = self.factory["creation_lease"]
            with lease(self.target):
                self.endpoint_reader.accept(endpoint_receipt)
                endpoint = self.endpoint_reader()
                check(type(endpoint) is ManagedShimEndpoint)
                check(
                    endpoint.container_id == self.target.container_id
                    and endpoint.bundle == self.handoff["directory"]
                    and endpoint.boot_id == self.target.boot_id
                )
                handoff = self.handoff | {"directory_pin": endpoint.bundle_pin}
                if "directory_pin" in self.handoff:
                    check(self.handoff["directory_pin"] == endpoint.bundle_pin)
                plan = capture(
                    self.target,
                    remote=self.factory["permission_remote"],
                    creation_lease=lease,
                    current_reader=self.factory["current_reader"],
                    clock=self.factory["clock"],
                    runtime_environment=self.runtime_environment,
                    archive=self.archive,
                    bundle=endpoint.bundle,
                    bundle_pin=endpoint.bundle_pin,
                    membership=self.membership,
                )
                original = self.held.enter_context(
                    endpoint.scope()
                    if self.group_origin is None
                    else endpoint.member_scope(self.group_origin)
                )
                self.original, self.plan = original, plan
                listener, path, parent_pin, socket_pin = self.native_inputs
                self.control = PreCreateControl(
                    endpoint,
                    self.caller_sha,
                    self.argv_prefix,
                    target=self.target,
                    handoff=handoff,
                    factory=self.factory,
                    listener=listener,
                    path=path,
                    parent_pin=parent_pin,
                    socket_pin=socket_pin,
                    workers=self.workers,
                    group_origin=original,
                    input_plan=plan,
                )
                listener, path, parent_pin, socket_pin = self.launch_inputs
                self.owner = OriginalLaunchOwner(
                    OriginalLaunch(self.control, approved),
                    listener,
                    path,
                    parent_pin,
                    socket_pin,
                    creator=self.creator,
                    workers=self.workers,
                )
                self.owner.publish(self.namespace, root=self.launch_root)
            # SAME lease is NOT held while owner/native/BinaryName workers run.
            self.thread = threading.Thread(target=self._serve)
            self.thread.start()
            until = time.monotonic() + 5
            # The running lock precedes initial validation. This is transport
            # startup only, never native/current/allocation authority.
            while not self.owner.accept_ready.is_set():
                check(self.thread.is_alive() and not self.errors and time.monotonic() < until)
                self.stop.wait(0.001)
            self.current()

    def finish(self, failed):
        check(self.pid == os.getpid())
        with self.mutex:
            check(self.begun and not self.finished and not self.closed and self.pid == os.getpid())
            check(type(failed) is bool and (failed or self.owner is not None))
            self.finished = True  # Metadata only; retain owner/control/history.

    def close(self):
        check(self.pid == os.getpid())
        with self.mutex:
            if not self.closed:
                self.stop.set()
                if self.thread is not None:
                    self.thread.join()  # Drain, NEVER timeout/cancel native effects.
                if self.owner is not None:
                    self.owner.close()
                if self.control is not None:
                    self.control.close()
                self.held.close()
                self.closed = True


class OriginalDaemonOwner(_ListenerOwner):
    """Accepted original daemon connection; installation retains member/handles.

    daemon_handle predates service acceptance. Authentication is exact kernel
    incarnation, not caller UID/PID/socket pathname or a positive callback.
    One source connection has strict sequence/current/full bytes and no rights.
    EOF/failed ACK consumes the member, never settles/reopens Unknown.
    """

    def __init__(self, member, listener, path, parent_pin, socket_pin, *, daemon_handle):
        from gpu_platform_agent.runtime_sandbox_source import OriginalDaemonSandboxMember

        try:
            check(
                type(member) in {OriginalDaemonMember, OriginalDaemonSandboxMember}
                and type(daemon_handle) is KernelProcessHandle
            )
            from gpu_platform_agent.runtime_creator_lease import (
                OriginalGPUCreationLease,
                OriginalGPUPlanCreationLease,
            )

            lease = member.factory["creation_lease"]
            if type(lease) in {OriginalGPUCreationLease, OriginalGPUPlanCreationLease}:
                # Same held originals, not a new holder of matching PID bytes.
                # Check before owning a listener; idle accept still takes no
                # creator metadata lock, and member admission keeps full current.
                lease.check_service(member.creator, daemon_handle, member.target)
            self.member, self.daemon_handle = member, daemon_handle
            self.creator = member.creator
            self.policy = member, daemon_handle, self.creator, member.source_role
            self.published = None
            self.failure = None
            super().__init__(listener, path, parent_pin, socket_pin, server=self, workers=4)
        except Exception:
            raise DaemonSupplyError() from None

    def _current(self):
        self._accept_current()
        self.member.current()  # Publication/admission retain SAME full policy.

    def _accept_current(self):
        # Idle polling must NOT enter the member metadata/creator lease. It can
        # otherwise contend with preparation/Finish or turn policy revocation
        # into loss of an already accepted metadata lifetime. A socket accept
        # is not admission; handle() keeps full current before Begin/Current/
        # Publish. Finish still authenticates held daemon and drains metadata.
        super()._current()
        check(
            self.policy == (self.member, self.daemon_handle, self.creator, self.member.source_role)
        )
        check(self.server is self)
        self.daemon_handle.inspect()
        self.creator.inspect()
        if self.published is not None:
            path, digest_, identity, root, root_pin, directory, directory_pin = self.published
            with opened(root, directory=True) as fd:
                root_pin.matches(fd)
            with opened(directory, directory=True) as fd:
                directory_pin.matches(fd)
            with opened(path, directory=False) as fd:
                check(file_identity(os.fstat(fd)) == identity)
                check(hashlib.sha256(file_bytes(fd, LIMIT)).hexdigest() == digest_)

    def client_record(self, namespace):
        check(namespace == self.member.namespace)
        return transport_record(
            self,
            self.creator,
            namespace,
            self.member.target.container_id,
            self.member.handoff["directory"],
        )

    def publish(self, *, root=ROOT):
        check(self.owner_pid == os.getpid() and self.member.pid == os.getpid())
        # Same order as prepare/current: metadata -> ORIGINAL creator lease.
        # A CAS retry must not hold that lease while waiting for preparation's
        # metadata lock, or it can deadlock the original publisher/worker.
        with self.member.mutex:
            return publish_record(
                self,
                self.member.namespace,
                root=root,
                target=self.member.target,
                creation_lease=self.member.factory["creation_lease"],
            )

    def diagnostic(self):
        """Read original local history, including after drain; None is not success.

        This is not durable custody or currentness. No native cancellation,
        replay, fence, physical return or accounting follows from any phase.
        """
        check(self.owner_pid == os.getpid())
        with self.mutex:
            check(self.failure is None or type(self.failure) is SourceFailure)
            return {
                "profile": "gpu-platform-runtime-daemon-source-diagnostic/v1",
                "failure": None if self.failure is None else asdict(self.failure),
                "native_execution_granted": False,
                "physical_release_verified": False,
                "settlement_authorized": False,
            }

    def handle(self, channel):
        check(self.owner_pid == os.getpid())  # Before a possibly inherited diagnostic mutex.
        stage, operation, sequence, finish_received = "source-binding", "pending", 0, False
        began = stage_began = time.monotonic()
        try:
            channel.settimeout(5)  # Each metadata exchange, not native effect life.
            stage, stage_began = "original-peer", time.monotonic()
            expected = self.daemon_handle.inspect()
            check(peer(channel) == (expected.pid, expected.uid, expected.gid))
            with (
                socket_peer_handle(channel) as fd,
                KernelProcessHandle(expected, kernel_fd=fd) as held,
            ):
                while True:
                    stage, operation, stage_began = "source-request", "pending", time.monotonic()
                    with receive(channel, LIMIT) as (query, fds):
                        stage, stage_began = "source-fields", time.monotonic()
                        check(not fds and type(query) is dict)
                        base = {"profile", "sequence", "operation", "namespace", "container_id"}
                        requested_operation = query.get("operation")
                        check(
                            type(requested_operation) is str
                            and requested_operation in {"begin", "current", "publish", "finish"}
                        )
                        operation = requested_operation  # Closed enum, never arbitrary input.
                        extras = (
                            {"original_container"}
                            if operation == "begin"
                            else {"approved_create", "original_endpoint"}
                            if operation == "publish"
                            else {"failed"}
                            if operation == "finish"
                            else set()
                        )
                        check(set(query) == base | extras and query["profile"] == PROFILE)
                        check(type(query["sequence"]) is int and query["sequence"] == sequence)
                        check(
                            query["namespace"] == self.member.namespace
                            and query["container_id"] == self.member.target.container_id
                        )
                    stage, stage_began = "peer-recheck", time.monotonic()
                    held.inspect()
                    check(self.daemon_handle.inspect() == expected)
                    reply = {
                        "profile": PROFILE,
                        "request_sha256": digest(query),
                        "state": operation,
                    }
                    stage, stage_began = "source-fields", time.monotonic()
                    if sequence == 0:
                        check(operation == "begin")
                        stage, stage_began = "source-current", time.monotonic()
                        self._current()
                        stage, stage_began = "source-begin", time.monotonic()
                        self.member.begin(query["original_container"])
                        reply |= {
                            "role": self.member.source_role,
                            "options": base64.b64encode(self.member.options).decode(),
                        }
                    else:
                        check(
                            operation != "begin" and self.member.begun and not self.member.finished
                        )
                        if operation == "finish":
                            check(type(query["failed"]) is bool)
                            finish_received = True  # Valid original metadata, not a release proof.
                            stage, stage_began = "source-finish", time.monotonic()
                            self.member.finish(query["failed"])  # Even after central revocation.
                        else:
                            stage, stage_began = "source-current", time.monotonic()
                            self._current()
                            if operation == "publish":
                                stage, stage_began = "source-prepare", time.monotonic()
                                self.member.prepare(
                                    binary(query["approved_create"]), query["original_endpoint"]
                                )
                            stage, stage_began = "post-current", time.monotonic()
                            self._current()
                    stage, stage_began = "peer-recheck", time.monotonic()
                    held.inspect()
                    # Idle metadata silence is not peer death, but a peer that
                    # stops reading must not retain an ACK send/drain forever.
                    # Restore the original reply IO bound ONLY after preparing
                    # the SAME consumed attempt. Timeout never cancels native
                    # work, reconnects/replays, or releases any reservation.
                    stage, stage_began = "source-ack", time.monotonic()
                    channel.settimeout(5)
                    send(channel, reply, LIMIT)
                    stage, stage_began = "post-ack-peer", time.monotonic()
                    held.inspect()
                    if operation == "finish":
                        return
                    # The original Task.Create can mount/run on another worker
                    # between metadata messages. Silence is NOT peer death or
                    # a native failure; do not expire that held lifetime.
                    channel.settimeout(None)
                    sequence += 1
        except Exception:
            # Capture only owned phase/sequence/time, never request fields or
            # private exception text. Same owner retains the FIRST failure.
            now = time.monotonic()
            with self.mutex:
                if self.failure is None:
                    self.failure = SourceFailure(
                        stage, operation, sequence, finish_received, now - began, now - stage_began
                    )
            raise DaemonSupplyError() from None
