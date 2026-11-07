"""Provider-only GPU node composition from ORIGINAL retained custody.

No default current provider, registration, key, journal creation, grant, retry or
accounting. A trusted deployment supplies the real cooperating current reader.
The GPU profile is mandatory here; this is not a generic CPU fallback.
"""

import os
from contextlib import contextmanager, nullcontext
from datetime import UTC, datetime

from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel
from gpu_platform_agent.gpu_device_spec import GPUSpec
from gpu_platform_agent.runtime_device_install import RuntimeDeviceInstaller
from gpu_platform_agent.runtime_handler import RuntimeHandler


class GPUNodeError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUNodeRejected")


def check(value):
    if not value:
        raise GPUNodeError()


class GPUNode:
    """One original target; callers cannot supply paths, booleans or new plans."""

    def __init__(self, handler):
        check(type(handler) is RuntimeHandler and type(handler.native.gpu_spec) is GPUSpec)
        check(handler.authority.device_gate is None)
        self.handler = handler
        self.target_sha256 = handler.target_sha256
        self.custody_sha256 = handler.custody_sha256
        self.spec_sha256 = handler.native.gpu_spec.sha256
        self.policy_sha256 = handler.native.gpu_spec.policy.sha256
        self.device = RuntimeDeviceInstaller(
            handler.authority,
            handler.installer.reader,
            handler.native.gpu_spec.policy,
            clock=handler.clock,
        )
        handler.authority.device_gate = self.device

    def _binding(self, target_sha256, custody_sha256):
        sha(target_sha256)
        sha(custody_sha256)
        check(target_sha256 == self.target_sha256 and custody_sha256 == self.custody_sha256)
        self.handler._binding()
        check(self.handler.native.gpu_spec.sha256 == self.spec_sha256)
        check(self.handler.native.gpu_spec.policy.sha256 == self.policy_sha256)
        check(self.device.authority is self.handler.authority)

    def retain_allocation(self, snapshot):
        """Provider-only original raw publication; not public controller input.

        No allocation is inferred from install/dispatch success. The actual
        issuer must supply its original snapshot, not a request or fixture.
        """
        from gpu_platform_agent.runtime_allocation_publish import RuntimeAllocationPublisher

        self._binding(self.target_sha256, self.custody_sha256)
        return RuntimeAllocationPublisher(
            self.handler.authority, self.handler.native.target
        ).retain(snapshot)

    def flush_allocation(self):
        """Recover original journal raw and use the existing source relay."""
        from gpu_platform_agent.runtime_allocation_publish import RuntimeAllocationPublisher

        self._binding(self.target_sha256, self.custody_sha256)
        return RuntimeAllocationPublisher(
            self.handler.authority, self.handler.native.target
        ).flush()

    def _observation_capture(self, request):
        """Caller holds original metadata/lease; never enroll or restore a source."""
        from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
        from gpu_platform_agent.runtime_gsp_observer import OriginalGSPObserverRelay
        from gpu_platform_agent.runtime_gsp_origin import OriginalGSPOriginCapture
        from gpu_platform_agent.runtime_target_driver import OriginalTargetDriverLifecycle

        self._binding(request["target_sha256"], request["custody_sha256"])
        issuer = self.handler.authority.gpu_allocation_issuer
        check(type(issuer) is OriginalGPUAllocationIssuer and issuer.node is self)
        capture = issuer.driver_lifecycle
        check(type(capture) is OriginalTargetDriverLifecycle)
        check(capture.issuer is issuer and capture.threaded)
        capture._binding()
        relay, origin = capture.gsp_relay, capture.gsp_origin
        check(type(relay) is OriginalGSPObserverRelay and relay is capture.gsp_relay_pin)
        check(type(origin) is OriginalGSPOriginCapture and origin is capture.gsp_origin_pin)
        assert relay is not None and origin is not None
        check(relay.recorder is origin.recorder and relay.bound is not None)
        relay._owned()
        return issuer, capture, relay

    def _flush_observations(self, request):
        h = self.handler
        with self._creator_metadata(), h.authority.lease(h.native.target, "state"):
            issuer, capture, relay = self._observation_capture(request)
        # Existing copy/head/ACK/archive transport, with NO creator/journal
        # lease across network IO. Permission loss cannot cancel committed
        # uploads/ACKs or authorize replacement, settlement or another source.
        result = capture.relay_gsp_origin(flush=True)
        with self._creator_metadata(), h.authority.lease(h.native.target, "state"):
            current = self._observation_capture(request)
            check(all(a is b for a, b in zip(current, (issuer, capture, relay), strict=True)))
            check(result["physical_authority"] is False)
            return {
                "target_sha256": self.target_sha256,
                "operation": request["operation"],
                "native_invoked": False,
                **{name: result[name] for name in ("sessions", "retained", "delivered")},
                **{
                    name: False
                    for name in (
                        "allocation_authority_verified",
                        "independent_deadline_verified",
                        "physical_release_verified",
                        "settlement_authorized",
                        "accounting_eligible",
                        "release_verified",
                        "execution_enabled",
                    )
                },
            }

    def dispatch(self, request):
        """Internal controller port, NOT a public unauthenticated endpoint.

        Transport must authenticate/authorize its peer. Fresh current permission
        is still rechecked by the original handler/installer under its lease.
        No execution/settlement eligibility is inferred from a successful call.
        """
        try:
            check(type(request) is dict)
            request = dict(request)  # detach the controller's mutable JSON object
            from gpu_platform_agent.runtime_control_transport import request_valid

            request_valid(request)
            op = request["operation"]
            check(
                type(op) is str
                and op
                in {
                    "deadline-anchor",
                    "deadline-timer",
                    "device-allow",
                    "device-deny",
                    "allocation-observe",
                    "allocation-flush",
                    "allocation-close",
                    "allocation-close-retired",
                    "allocation-close-operational",
                    "rm-history-finish-exited",
                    "observation-flush",
                    "claim-release",
                    "release-deadline",
                    "release-deadline-recover",
                    "release-fence",
                    "release-fence-recover",
                    "release-physical",
                    "release-physical-recover",
                    "release-operational",
                    "release-operational-recover",
                    "release-operational-review",
                    "release-operational-flush",
                    "create",
                    "start",
                    "terminate",
                    "kill",
                    "delete",
                    "state",
                    "deadline-helper",
                    "deadline-stop-anchor",
                    "deadline-stop-timer",
                    "deadline-stop-helper",
                }
            )
            h = self.handler
            if op == "observation-flush":
                return self._flush_observations(request)
            with self._creator_metadata(), h.authority.lease(h.native.target, "state"):
                self._binding(request["target_sha256"], request["custody_sha256"])
                if op == "allocation-flush":
                    return self.flush_allocation() | {"operation": op, "native_invoked": False}
                if op == "rm-history-finish-exited":
                    from gpu_platform_agent.runtime_gpu_allocation import (
                        OriginalGPUAllocationIssuer,
                    )
                    from gpu_platform_agent.runtime_target_driver import (
                        OriginalTargetDriverLifecycle,
                    )

                    issuer = h.authority.gpu_allocation_issuer
                    check(type(issuer) is OriginalGPUAllocationIssuer and issuer.node is self)
                    capture = issuer.driver_lifecycle
                    check(type(capture) is OriginalTargetDriverLifecycle)
                    check(capture.issuer is issuer and capture.threaded)
                    return capture.finish_exited_rm_history() | {
                        "operation": op,
                        "native_invoked": False,
                    }
                if op == "claim-release":
                    from gpu_platform_agent.runtime_gpu_allocation import (
                        OriginalGPUAllocationIssuer,
                    )

                    issuer = h.authority.gpu_allocation_issuer
                    check(type(issuer) is OriginalGPUAllocationIssuer and issuer.node is self)
                    return issuer.release_claim(request["settlement_id"]) | {"operation": op}
                if op in {
                    "release-operational",
                    "release-operational-recover",
                    "release-operational-review",
                    "release-operational-flush",
                }:
                    from gpu_platform_agent.runtime_gpu_operational_fact import (
                        OriginalGPUOperationalReleaseFactIssuer,
                    )

                    issuer = h.authority.gpu_operational_fact_issuer
                    check(
                        type(issuer) is OriginalGPUOperationalReleaseFactIssuer
                        and issuer.node is self
                    )
                    result = (
                        issuer.observe()
                        if op == "release-operational"
                        else issuer.retain_review()
                        if op == "release-operational-review"
                        else issuer.flush()
                        if op == "release-operational-flush"
                        else issuer.recover()
                    )
                    return result | {"operation": op, "native_invoked": False}
                if op in {"release-physical", "release-physical-recover"}:
                    from gpu_platform_agent.runtime_gpu_physical_fact import (
                        OriginalGPUPhysicalReleaseFactIssuer,
                    )

                    issuer = h.authority.gpu_physical_fact_issuer
                    check(
                        type(issuer) is OriginalGPUPhysicalReleaseFactIssuer and issuer.node is self
                    )
                    result = issuer.observe() if op == "release-physical" else issuer.recover()
                    return result | {"operation": op, "native_invoked": False}
                if op in {"release-fence", "release-fence-recover"}:
                    from gpu_platform_agent.runtime_gpu_fence_fact import (
                        OriginalGPULaunchFenceFactIssuer,
                    )

                    issuer = h.authority.gpu_fence_fact_issuer
                    check(type(issuer) is OriginalGPULaunchFenceFactIssuer and issuer.node is self)
                    result = issuer.observe() if op == "release-fence" else issuer.recover()
                    return result | {"operation": op, "native_invoked": False}
                if op in {"release-deadline", "release-deadline-recover"}:
                    from gpu_platform_agent.runtime_gpu_deadline_fact import (
                        OriginalGPUDeadlineFactIssuer,
                    )

                    issuer = h.authority.gpu_deadline_fact_issuer
                    check(type(issuer) is OriginalGPUDeadlineFactIssuer and issuer.node is self)
                    result = issuer.observe() if op == "release-deadline" else issuer.recover()
                    return result | {"operation": op, "native_invoked": False}
                if op in {
                    "allocation-observe",
                    "allocation-close",
                    "allocation-close-retired",
                    "allocation-close-operational",
                }:
                    from gpu_platform_agent.runtime_gpu_allocation import (
                        OriginalGPUAllocationIssuer,
                    )

                    issuer = h.authority.gpu_allocation_issuer
                    check(type(issuer) is OriginalGPUAllocationIssuer and issuer.node is self)
                    capture = issuer.driver_lifecycle
                    check(
                        issuer.creation_lease.owner.gpu_driver_captures.get(issuer.target.sha256)
                        is capture
                    )
                    if capture is not None:
                        from gpu_platform_agent.runtime_target_driver import (
                            OriginalTargetDriverLifecycle,
                        )

                        check(type(capture) is OriginalTargetDriverLifecycle)
                        check(capture.issuer is issuer and capture.threaded)
                        if capture.closed:
                            # Repeated terminal request reads SAME durable end only.
                            check(op != "allocation-observe")
                            check(any(r["capture_closed"] for r in capture.retained()))
                        elif op == "allocation-observe":
                            capture.retain()
                    publication = (
                        issuer.observe()
                        if op == "allocation-observe"
                        else issuer.close_allocation()
                        if op == "allocation-close"
                        else issuer.close_operational_allocation()
                        if op == "allocation-close-operational"
                        else issuer.close_retired_allocation()
                    )
                    observation = {}
                    if capture is not None and op != "allocation-observe":
                        if (
                            not capture.closed
                            and h.authority.journal.state().get("gpu_allocation_close") is not None
                        ):
                            # Completed pre-end raw -> immutable Close -> terminal.
                            # Pending Open/driver cleanup keeps SAME actor alive.
                            capture.retain(close=True, require_drained=True)
                        observation = {"driver_observation_closed": capture.closed}
                    return publication | {
                        "operation": op,
                        "native_invoked": False,
                        "independent_deadline_verified": False,
                        **observation,
                    }
                if (
                    op in {"create", "start"}
                    and op not in h.authority.journal.state()["operations"]
                ):
                    check(h.authority.device_gate is self.device)
                if op in {"deadline-anchor", "deadline-timer"}:
                    return h.install_deadline(op.removeprefix("deadline-"))
                if op in {"device-allow", "device-deny"}:
                    if op == "device-allow" and h.authority.gpu_allocation_issuer is not None:
                        from gpu_platform_agent.runtime_gpu_allocation import (
                            OriginalGPUAllocationIssuer,
                        )

                        issuer = h.authority.gpu_allocation_issuer
                        check(type(issuer) is OriginalGPUAllocationIssuer and issuer.node is self)
                        invoked = "device-allow" not in h.authority.journal.state()["operations"]
                        publication = issuer.allocate()
                        # Preserve the existing authenticated control result.
                        # Raw retention alone is not a device/current verdict;
                        # all authority/return/settlement flags remain false.
                        owned = h.authority.journal.state()["operations"]["device-allow"]
                        return self.device._result(op, owned, invoked=invoked) | publication
                    return self.device.install(deny=op == "device-deny")
                if op == "state":
                    return h.observe_state()
                if op == "deadline-helper":
                    return h.observe_deadline_helper()
                if op.startswith("deadline-stop-"):
                    return h.stop_deadline(op.removeprefix("deadline-stop-"))
                return h.invoke(op)
        except Exception:
            raise GPUNodeError() from None

    def _creator_metadata(self):
        # SAME lock order as issuer/capture/direct metadata callers. A controller
        # request must not hold the journal while waiting for creator metadata.
        from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer

        issuer = self.handler.authority.gpu_allocation_issuer
        if issuer is None:
            return nullcontext()
        check(type(issuer) is OriginalGPUAllocationIssuer and issuer.node is self)
        check(issuer.pid == os.getpid())  # Before touching any fork-inherited lock.
        return issuer.creation_lease.owner.metadata


@contextmanager
def restore(
    directory,
    bootstrap_sha256,
    *,
    current_reader,
    head_reader=None,
    recovery_only=False,
    os_reader=None,
    permission_remote=None,
    clock=lambda: datetime.now(UTC),
    kernel=None,
):
    """Explicit GPU provisioning, unlike the inspection-only bootstrap CLI.

    Reconstruct the SAME policy object without load/attach/install or recapture.
    A kernel may be injected by trusted tests/provisioning, never request data.
    The default is the existing actual BPF kernel; no default positive reader.
    """
    try:
        with bootstrap.restore(
            directory,
            bootstrap_sha256,
            current_reader=current_reader,
            head_reader=head_reader,
            recovery_only=recovery_only,
            os_reader=os_reader,
            permission_remote=permission_remote,
            clock=clock,
        ) as handler:
            node = GPUNode(handler)
            if kernel is not None:
                check(type(kernel) is BpfDeviceKernel)
                node.device.kernel = kernel
            yield node
    except Exception:
        raise GPUNodeError() from None


@contextmanager
def restore_owned(
    directory,
    bootstrap_sha256,
    *,
    actor,
    permission_remote,
    clock=lambda: datetime.now(UTC),
    host_graph=None,
):
    """Approved actor; original member cleanup, optionally in exact host graph.

    No source, live old creator/shim, callback, OS override or new creator lease.
    Existing signed journal, central Owned AND, native/device/deadline installers
    own all effects and Unknown behavior. Borrowers require the closed original
    host graph, never a caller-selected root callback or discovery. Root/parent
    themselves are not stopped.
    """
    from gpu_platform_agent.runtime_gpu_owned import OwnedGPUCurrent

    reader = None
    try:
        reader = OwnedGPUCurrent(directory, bootstrap_sha256, actor=actor, host_graph=host_graph)
        with restore(
            directory,
            bootstrap_sha256,
            current_reader=reader,
            recovery_only=True,
            permission_remote=permission_remote,
            clock=clock,
        ) as node:
            yield node
    except Exception:
        raise GPUNodeError() from None
    finally:
        if reader is not None:
            reader.close()
