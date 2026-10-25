"""Original member capture -> existing signed GPUDriverObservation, no grant.

Must be constructed before device allow/native effects under the same original
owner and journal. Metadata restarts retain this SAME capture. Close/loss never
reconstructs maps, clears a GPU claim or proves whole GPU physical return.
"""

import json
import os
import threading
from dataclasses import asdict
from pathlib import Path
from typing import TYPE_CHECKING, cast

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_gpu_process_observation as process_contract
from gpu_platform_evidence import runtime_target_driver as contract

from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
from gpu_platform_agent.runtime_gpu_deadline_kernel import (
    GPUDeadlineAnchorCustody,
    GPUDeadlineKernelCustody,
)
from gpu_platform_agent.runtime_gpu_node import GPUNode
from gpu_platform_agent.runtime_rm_cleanup_probe import _context, check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile, _loaded_profile
from gpu_platform_agent.runtime_target_driver_trace import TargetTrace
from gpu_platform_agent.scoped_runtime_guard import aware, validate_current

if TYPE_CHECKING:
    from gpu_platform_agent.runtime_rm_imported_resource_graph import RMImportedResourceGraphTrace
    from gpu_platform_agent.runtime_rm_resource_graph import RMResourceGraphTrace, _Export
    from gpu_platform_agent.runtime_rm_retirement_trace import RMRetirementTrace
    from gpu_platform_agent.runtime_target_driver_actor import OriginalTargetTraceActor
    from gpu_platform_agent.runtime_target_trace_pins import RetainedTargetTracePins
    from gpu_platform_agent.runtime_uvm_release_trace import TargetUVMReleaseTrace

    type _LocalTrace = (
        TargetTrace
        | TargetUVMReleaseTrace
        | RMRetirementTrace
        | RMResourceGraphTrace
        | RMImportedResourceGraphTrace
        | _Export
    )
    _GraphFactory = type[RMImportedResourceGraphTrace] | type[RMResourceGraphTrace]


class OriginalTargetDriverLifecycle:
    def __init__(self, node, *, threaded=False, profile=contract.PROFILE, trace_pin_port=None):
        self.traces, self.closed, self.failed = [], False, False
        self.actor = None
        self.gsp_origin = self.gsp_origin_pin = None
        self.gsp_relay = self.gsp_relay_pin = None
        self.rm_history = self.rm_history_pin = None
        self.trace_pin_port = self.trace_pin_port_pin = trace_pin_port
        self.retained_pins = None
        self.process_binding_pin = None
        self.process_binding_attempted = False
        check(type(threaded) is bool)
        self.threaded = self.threaded_pin = threaded
        check(type(profile) is str and profile in contract.PROFILES)
        self.profile = self.profile_pin = profile
        self.pid = os.getpid()
        self.end_sampling = None  # Scoped SAME caller under original metadata/journal locks.
        try:
            check(type(node) is GPUNode)
            self.node, self.authority, self.target = (
                node,
                node.handler.authority,
                node.handler.native.target,
            )
            self.issuer = self.authority.gpu_allocation_issuer
            check(type(self.issuer) is OriginalGPUAllocationIssuer and self.issuer.node is node)
            self.owner = self.issuer.creation_lease.owner
            self.mapping = node.handler.native.gpu_spec.mapping
            self.mapping_raw = canonical(self.mapping.record())
            self.held = (
                self.authority.gpu_deadline_kernel_custody
                or self.authority.gpu_deadline_anchor_custody
            )
            check(type(self.held) in {GPUDeadlineAnchorCustody, GPUDeadlineKernelCustody})
            self.group, self.original = self.held.group, self.held.original
            self.group_pin = self.group.original
            self.pin = (
                node,
                self.authority,
                self.target,
                self.issuer,
                self.owner,
                self.mapping,
                self.mapping_raw,
                self.held,
                self.group,
                self.original,
                self.group_pin,
                self.pid,
            )
            if threaded:
                # Authority stays on this caller under its original locks.
                # The narrow actor alone owns kernel FDs; no cross-thread FD adoption.
                self.original_current = self._binding
            else:
                self.original_current, _, _ = _context(
                    self.owner.scope.boot_id, self._binding, driver=True
                )
            with self.owner.metadata, self.authority.lease(self.target, "state"):
                self._binding()
                state = self.authority.journal.state()
                check(state.get("gpu_driver_capture_start") is None)
                check(not state.get("gpu_driver_observations"))
                check(self.issuer.driver_lifecycle is None)
                check(self.target.sha256 not in self.owner.gpu_driver_captures)
                check(not self.issuer.attempted and state.get("gpu_allocation_open") is None)
                check(
                    not state["operations"].keys()
                    & {
                        "device-allow",
                        "device-deny",
                        "create",
                        "start",
                        "terminate",
                        "kill",
                        "delete",
                    }
                )
                self.issuer.driver_lifecycle = self  # Retain even partial failure; never re-arm.
                self.owner.gpu_driver_captures[self.target.sha256] = self
                self.issuer.custody.inspect(node, before_grant=True)
                level = len(self.group.group.split("/")) - 1
                identity = dict(
                    creator_sha256=self.owner.creator_identity.sha256,
                    mapping_sha256=digest(self.mapping.record()),
                    device_uuids=sorted(g for g, _ in self.mapping.gpus),
                    cgroup=asdict(self.group_pin),
                    ancestor_level=level,
                    start_sequence=state["sequence"],
                    start_head=state["head"],
                )
                start = dict(
                    profile=contract.START,
                    observation_profile=profile,
                    target_sha256=self.target.sha256,
                    identity=identity,
                    **{k: False for k in contract.FALSE.split()},
                    **({"trace_pins_required": True} if trace_pin_port is not None else {}),
                )
                self.start_pin = canonical(start)
                self.authority.journal.append(
                    "GPUDriverCaptureStart",
                    contract.capture_record_id(
                        self.authority.journal.binding, "GPUDriverCaptureStart", start
                    ),
                    start,
                )
                # Durable uncertainty BEFORE opening any tracing FD. A missing
                # original owner/actor must never re-arm this historical capture.
                compiled = _compiled_profile(self.original_current)
                if threaded:
                    from gpu_platform_agent.runtime_target_driver_actor import (
                        OriginalTargetTraceActor,
                    )

                    self.actor = OriginalTargetTraceActor(
                        self.owner.scope.boot_id, self.group_pin.inode, level, profile=profile
                    )
                    self.traces.extend(self.actor.start())
                    check(self.actor.compiled == compiled)
                else:
                    trace: _LocalTrace
                    for rm in (True, False):
                        if not rm and profile in {
                            contract.V2,
                            contract.V3,
                            contract.V4,
                            contract.V5,
                            contract.V6,
                        }:
                            from gpu_platform_agent.runtime_uvm_release_trace import (
                                TargetUVMReleaseTrace,
                            )

                            trace = TargetUVMReleaseTrace(
                                self._current, self.group_pin.inode, level
                            )
                        else:
                            trace = TargetTrace(self._current, self.group_pin.inode, level, rm=rm)
                        self.traces.append(trace)
                        trace.__enter__()
                    if profile in {contract.V3, contract.V4, contract.V5, contract.V6}:
                        from gpu_platform_agent.runtime_rm_retirement_trace import RMRetirementTrace

                        trace = RMRetirementTrace(self._current, self.group_pin.inode, level)
                        self.traces.append(trace)
                        trace.__enter__()
                        trace.baseline_coverage = trace.coverage()
                    if profile in {contract.V4, contract.V5, contract.V6}:
                        graph_factory: _GraphFactory
                        if profile in {contract.V5, contract.V6}:
                            from gpu_platform_agent.runtime_rm_imported_resource_graph import (
                                RMImportedResourceGraphTrace,
                            )

                            graph_factory = RMImportedResourceGraphTrace
                        else:
                            from gpu_platform_agent.runtime_rm_resource_graph import (
                                RMResourceGraphTrace,
                            )

                            graph_factory = RMResourceGraphTrace
                        trace = graph_factory(self._current, self.group_pin.inode, level)
                        self.traces.append(trace)
                        trace.__enter__()
                        trace.baseline_coverage = trace.coverage()
                    if profile == contract.V6:
                        from gpu_platform_agent.runtime_rm_export_private import trace as exported

                        trace = exported(self._current, self.group_pin.inode, level)
                        self.traces.append(trace)
                        trace.__enter__()
                        trace.baseline_coverage = trace.coverage()
                self.actor_pin = self.actor
                self.capture = canonical(
                    dict(
                        **identity,
                        compiled_profile=compiled,
                        RM_coverage=self.traces[0].baseline_coverage,
                        UVM_coverage=self.traces[1].baseline_coverage,
                        **(
                            dict(
                                generation_OS_coverage=self.traces[2].baseline_coverage[:4],
                                generation_RW_coverage=self.traces[2].baseline_coverage[4:],
                            )
                            if profile in {contract.V3, contract.V4, contract.V5, contract.V6}
                            else {}
                        ),
                        **(
                            {
                                key: self.traces[3].baseline_coverage[i * 4 : (i + 1) * 4]
                                for i, key in enumerate(
                                    (
                                        contract.IMPORTED_COVERAGE
                                        if profile in {contract.V5, contract.V6}
                                        else contract.RESOURCE_COVERAGE
                                    ).split()
                                )
                            }
                            if profile in {contract.V4, contract.V5, contract.V6}
                            else {}
                        ),
                        **(
                            {"export_private_coverage": self.traces[4].baseline_coverage}
                            if profile == contract.V6
                            else {}
                        ),
                    )
                )
                self.capture_pin = self.capture
                if trace_pin_port is not None:
                    self._install_pins(start)
                self._current()
                for trace in self.traces:
                    check(trace.coverage() == trace.baseline_coverage)
                self._current()
                ready = dict(
                    profile=contract.READY,
                    observation_profile=profile,
                    target_sha256=self.target.sha256,
                    start_sha256=digest(start),
                    capture=json.loads(self.capture),
                    capture_sha256=digest(json.loads(self.capture)),
                    **{k: False for k in contract.FALSE.split()},
                    **(
                        {"pins_sha256": digest(json.loads(self.pins_pin))}
                        if trace_pin_port is not None
                        else {}
                    ),
                )
                self.ready_pin = canonical(ready)
                self.authority.journal.append(
                    "GPUDriverCaptureReady",
                    contract.capture_record_id(
                        self.authority.journal.binding, "GPUDriverCaptureReady", ready
                    ),
                    ready,
                )
                self._ready()
        except BaseException:
            self.failed = True
            self.close()
            raise

    def _install_pins(self, start):
        from gpu_platform_evidence import runtime_target_trace_pins as pins

        from gpu_platform_agent.cgroup_device_link_pin import OriginalLinkPinPort
        from gpu_platform_agent.runtime_target_trace_pins import OriginalTargetTracePins

        root_port = self.trace_pin_port
        check(type(root_port) is OriginalLinkPinPort)
        with root_port._directory():
            pass
        port = OriginalTargetTracePins(
            root_port.link_port,
            root_port.directory,
            root_port.directory_pin,
            pins.token(self.authority.journal.binding, start),
            self.owner.scope.boot_id,
        )
        self.original_trace_pins = port
        # Actor asks this SAME caller for permission per fixed IO; never sends
        # the callback or signed journal into the actor thread.
        self._binding()
        declaration = (
            cast("OriginalTargetTraceActor", self.actor).pins(port, before_io=self._binding)
            if self.threaded
            else port.describe(tuple(self.traces))
        )
        self._binding()
        intent = dict(
            profile=pins.INTENT,
            target_sha256=self.target.sha256,
            start_sha256=digest(start),
            capture=json.loads(self.capture),
            capture_sha256=digest(json.loads(self.capture)),
            destination=dict(
                directory=port.directory, directory_pin=asdict(port.directory_pin), token=port.token
            ),
            declaration=declaration,
            declaration_sha256=digest(declaration),
            **{k: False for k in pins.FALSE.split()},
        )
        self.pin_intent_pin = canonical(intent)
        journal = self.authority.journal
        journal.append(
            "GPUDriverCapturePinIntent",
            pins.record_id(journal.binding, "GPUDriverCapturePinIntent", intent),
            intent,
        )
        self._binding()
        receipt = (
            cast("OriginalTargetTraceActor", self.actor).pins(
                port, declaration, before_io=self._binding
            )
            if self.threaded
            else port.pin_objects(tuple(self.traces), declaration, before_effect=self._binding)
        )
        self._binding()
        known = dict(
            profile=pins.KNOWN,
            target_sha256=self.target.sha256,
            intent_sha256=digest(intent),
            receipt=receipt,
            **{k: False for k in pins.FALSE.split()},
        )
        self.pins_pin = canonical(known)
        journal.append(
            "GPUDriverCapturePins",
            pins.record_id(journal.binding, "GPUDriverCapturePins", known),
            known,
        )
        self._binding()
        self.retained_pins = port.restore(receipt, before_read=self._binding)
        self.retained_pins.current()

    def _binding(self):
        check(os.getpid() == self.pid)
        check(
            self.pin
            == (
                self.node,
                self.authority,
                self.target,
                self.issuer,
                self.owner,
                self.mapping,
                self.mapping_raw,
                self.held,
                self.group,
                self.original,
                self.group_pin,
                self.pid,
            )
        )
        check(type(self) is OriginalTargetDriverLifecycle and not self.closed and not self.failed)
        check(self.threaded is self.threaded_pin)
        check(self.profile == self.profile_pin)
        check(self.trace_pin_port is self.trace_pin_port_pin)
        check(self.gsp_origin is self.gsp_origin_pin)
        check(self.gsp_relay is self.gsp_relay_pin)
        check(self.rm_history is self.rm_history_pin)
        if hasattr(self, "actor_pin"):
            check(self.actor is self.actor_pin)
        if hasattr(self, "capture_pin"):
            check(self.capture == self.capture_pin)
            check(self.owner.gpu_driver_captures.get(self.target.sha256) is self)
        check(self.issuer.driver_lifecycle in {None, self})
        self.owner.current()
        self.issuer._binding()
        check(canonical(self.mapping.record()) == self.mapping_raw)
        state = self.authority.journal.state()
        if hasattr(self, "start_pin"):
            check(canonical(state.get("gpu_driver_capture_start")) == self.start_pin)
        if hasattr(self, "pin_intent_pin"):
            check(canonical(state.get("gpu_driver_capture_pin_intent")) == self.pin_intent_pin)
        if hasattr(self, "pins_pin"):
            check(canonical(state.get("gpu_driver_capture_pins")) == self.pins_pin)
        if self.process_binding_pin is not None:
            check(self.process_binding_attempted is True)
            check(canonical(state.get("gpu_driver_process")) == self.process_binding_pin)
        closed = state.get("gpu_allocation_close")
        sampling = self.end_sampling
        check(
            sampling is None
            or (
                type(sampling) is tuple
                and len(sampling) == 2
                and sampling[0] == threading.get_ident()
                and type(sampling[1]) is bool
            )
        )
        if closed is None and sampling is None:
            check(self.group.inspect() == self.group_pin)
        check(self.original.target_sha256 == self.target.sha256)
        check(
            self.original.anchor.cgroup
            == self.group.group
            == self.node.handler.installer.plan.anchor_group
        )
        # Anchor->timer transfers the SAME original handles, never discovers a replacement.
        held = (
            self.authority.gpu_deadline_kernel_custody or self.authority.gpu_deadline_anchor_custody
        )
        check(type(held) in {GPUDeadlineAnchorCustody, GPUDeadlineKernelCustody})
        key = "deadline_kernel" if type(held) is GPUDeadlineKernelCustody else "deadline_anchor"
        check(held.original.record() == state.get(key))
        check(key == "deadline_kernel" or state.get("deadline_kernel") is None)
        check(held.group is self.group and held.original.cgroup == self.group_pin)
        if closed is None and sampling is None:
            held.inspect(self.target)
        else:
            # Original end may retire the anchor/cgroup before OR after Close.
            # Use positive original end/pidfd/root custody in the explicit mode;
            # never discover another cgroup or infer end from failed live reads.
            from gpu_platform_evidence.runtime_gpu_allocation import (
                RETIRED_PROFILE,
                close_prerequisites,
            )

            retired = (
                closed["profile"] == RETIRED_PROFILE
                if closed is not None
                else cast(tuple, sampling)[1]
            )
            close_prerequisites(state["operations"], retired=retired)

            inspect = (
                self.issuer.custody.inspect_retired_end
                if retired
                else self.issuer.custody.inspect_end
            )

            def stable(proof):
                return {
                    k: v
                    for k, v in proof.items()
                    if k not in {"census_sha256", "tasks_examined", "fds_examined"}
                }

            proof = inspect(self.node)
            if closed is not None:
                check(stable(proof) == stable(closed["proof"]))
            else:
                check(proof["boundary"] == state["gpu_allocation_open"]["boundary"])
                check(proof["anchor_invocation"] == held.original.service_invocation)
                check(proof["anchor_sha256"] == digest(held.original.record()))
        permission = self.authority.current_reader(self.target, "state")
        validate_current(
            permission, self.target, launch=False, now=aware(self.node.handler.clock())
        )

    def _current(self):
        if self.threaded:
            _context(self.owner.scope.boot_id, self._binding, driver=True, thread_bound=True)
            if self.actor is not None:
                self.actor._local()
                check(not self.actor.failed and not self.actor.finished.is_set())
                check(self.actor.thread.is_alive())
        self.original_current()
        _loaded_profile(self.original_current)
        check(Path("/sys/module/nvidia_uvm/version").read_text().strip() == "580.178.04")

    def _ready(self):
        """Original ready bytes + SAME live actor; signed readiness alone grants nothing."""
        self._current()
        for trace in self.traces:
            check(trace.coverage() == trace.baseline_coverage)
        self._current()
        state = self.authority.journal.state()
        check(canonical(state.get("gpu_driver_capture_ready")) == self.ready_pin)
        if self.trace_pin_port is not None:
            check(
                self.retained_pins is not None
                and canonical(self.retained_pins.receipt)
                == canonical(state["gpu_driver_capture_pins"]["receipt"])
            )
            check(
                cast("RetainedTargetTracePins", self.retained_pins).owner
                is self.original_trace_pins
            )
            cast("RetainedTargetTracePins", self.retained_pins).current()
        check(self.issuer.driver_lifecycle is self)
        check(self.owner.gpu_driver_captures.get(self.target.sha256) is self)

    def _process_custody(self, reader):
        from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader

        check(type(reader) is OriginalNativeCurrentReader)
        reader._check()
        check(reader is self.authority.gpu_native_reader and reader.authority is self.authority)
        check(reader.native is self.node.handler.native)
        state = self.authority.journal.state()
        check(state["operations"].get("create", {}).get("process_observation_required") is True)
        raw = state.get("gpu_process")
        check(type(raw) is dict)
        held = reader._held(raw)
        held.inspect()
        return state, held

    def _task_history(self):
        from gpu_platform_evidence.runtime_task_process_window import WINDOW_PROFILES

        from gpu_platform_agent.runtime_rm_history_capture import OriginalRMHistoryCapture

        history = self.rm_history
        check(history is self.rm_history_pin)
        if history is None:
            return None
        check(type(history) is OriginalRMHistoryCapture and history.recorder.capture is self)
        history._owned()
        return history if history.MODE in WINDOW_PROFILES else None

    def bind_process(self, reader):
        """Original Create callback only. No discovery, re-arm or new source."""
        from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader
        from gpu_platform_agent.scoped_runc import _CREATE_COMPLETION

        check(os.getpid() == self.pid)
        check(type(reader) is OriginalNativeCurrentReader)
        check(reader.native._create_completion.get() is _CREATE_COMPLETION)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            check(not self.process_binding_attempted and self.process_binding_pin is None)
            self.process_binding_attempted = True
            self._ready()
            state, held = self._process_custody(reader)
            check(state.get("gpu_driver_process") is None)
            value = dict(
                profile=state["operations"]["create"].get(
                    "process_observation_profile", process_contract.PROFILE
                ),
                target_sha256=self.target.sha256,
                capture_start_sha256=digest(state["gpu_driver_capture_start"]),
                capture_ready_sha256=digest(state["gpu_driver_capture_ready"]),
                process_sha256=digest(state["gpu_process"]),
                **{k: False for k in process_contract.FALSE.split()},
            )
            history = self._task_history()
            if history is not None:
                value["task_window"] = history.process_window(reader)
            process_contract.validate(
                value,
                self.authority.journal.binding,
                state["gpu_driver_capture_start"],
                state["gpu_driver_capture_ready"],
                state["gpu_process"],
                state["operations"]["create"],
                state.get("deadline_kernel") or state.get("deadline_anchor"),
                diagnostics=state.get("gsp_diagnostics"),
            )
            reader._base(self.target, "state")
            self._ready()
            held.inspect()
            self.authority.journal.append(
                process_contract.KIND,
                process_contract.record_id(self.authority.journal.binding, value),
                value,
            )
            self.process_binding_pin = canonical(value)
            self.check_process(reader)

    def check_process(self, reader):
        """Deny-only fresh launch check; Owned cleanup never calls this."""
        check(os.getpid() == self.pid)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            self._ready()
            state, held = self._process_custody(reader)
            check(self.process_binding_attempted and self.process_binding_pin is not None)
            value = state.get("gpu_driver_process")
            check(canonical(value) == self.process_binding_pin)
            check(value["process_sha256"] == digest(state["gpu_process"]))
            history = self._task_history()
            # Older bindings without the selected mode's cut remain immutable,
            # but cannot authorize a fresh Start after upgrading this code.
            check(("task_window" in value) == (history is not None))
            if history is not None:
                history.check_process_window(reader, value["task_window"], live_window=True)
            self._ready()
            held.inspect()

    def retain_ended(self, *, retired):
        """Same live capture BEFORE Close, with positive ORIGINAL end readback.

        Explicit end mode, not fallback from a vanished path, an incoming proof,
        an accounting time or a physical return. The original issuer alone uses
        this within its close transaction. Every binding read rechecks end/current.
        """
        check(type(retired) is bool and os.getpid() == self.pid)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            check(self.end_sampling is None)
            check(self.authority.journal.state().get("gpu_allocation_close") is None)
            self.end_sampling = (threading.get_ident(), retired)
            try:
                return self.retain()
            finally:
                self.end_sampling = None

    def retain(self, *, close=False, require_drained=False):
        check(type(close) is type(require_drained) is bool and os.getpid() == self.pid)
        check(not require_drained or close)
        check(self.threaded or threading.get_native_id() == self.pid)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            try:
                self._ready()
                check(self.issuer.driver_lifecycle is self)
                check(self.owner.gpu_driver_captures.get(self.target.sha256) is self)
                self.issuer._claimed()
                state = self.authority.journal.state()
                check(state.get("gpu_allocation_open") is not None)
                check(not require_drained or state.get("gpu_allocation_close") is not None)
                # A committed logical terminal forbids even a previously seen
                # value: idempotency must not resample a closed observation.
                check(
                    not any(
                        r.get("profile") in contract.PROFILES and r.get("capture_closed") is True
                        for r in state.get("gpu_driver_observations", [])
                    )
                )
                values = {}
                release = None
                for key, trace in zip(("RM_candidates", "UVM"), self.traces[:2], strict=True):
                    before = trace.state()
                    check(trace.coverage() == trace.baseline_coverage)
                    check(before == trace.state())
                    values[key] = {k: before[k] for k in contract.COUNTS.split()}
                    contract.counts(values[key])
                    if key == "UVM" and self.profile in {
                        contract.V2,
                        contract.V3,
                        contract.V4,
                        contract.V5,
                        contract.V6,
                    }:
                        release = {k: before[k] for k in contract.RELEASE_COUNTS.split()}
                        contract.release_counts(release, values[key])
                if self.profile in {contract.V3, contract.V4, contract.V5, contract.V6}:
                    from gpu_platform_evidence.runtime_rm_generation import validate

                    trace = self.traces[2]
                    generations = trace.state()
                    check(trace.coverage() == trace.baseline_coverage)
                    check(generations == trace.state())
                    validate(generations)
                if self.profile in {contract.V4, contract.V5, contract.V6}:
                    if self.profile in {contract.V5, contract.V6}:
                        from gpu_platform_evidence import (
                            runtime_rm_imported_resource_graph as imported_graph,
                        )
                    else:
                        from gpu_platform_evidence import runtime_rm_resource_graph as graph

                    trace = self.traces[3]
                    resources = trace.state()
                    check(trace.coverage() == trace.baseline_coverage)
                    check(resources == trace.state())
                    if self.profile in {contract.V5, contract.V6}:
                        imported_graph.validate(resources)
                    else:
                        graph.validate(resources)
                if self.profile == contract.V6:
                    from gpu_platform_evidence import runtime_rm_export_private as exports

                    trace = self.traces[4]
                    export_private = trace.state() if self.threaded else trace.sample()
                    check(trace.coverage() == trace.baseline_coverage)
                    exports.validate(export_private)
                    # Same original aggregate around the exporter snapshot.
                    check(resources == self.traces[3].state())
                    check(export_private == (trace.state() if self.threaded else trace.sample()))
                capture = json.loads(self.capture)
                value = dict(
                    profile=self.profile,
                    target_sha256=self.target.sha256,
                    capture=capture,
                    capture_sha256=digest(capture),
                    **values,
                    capture_closed=close,
                    **{k: False for k in contract.FALSE.split()},
                    **(
                        {"UVM_release": release}
                        if self.profile
                        in {contract.V2, contract.V3, contract.V4, contract.V5, contract.V6}
                        else {}
                    ),
                    **(
                        {"RM_generations": generations}
                        if self.profile in {contract.V3, contract.V4, contract.V5, contract.V6}
                        else {}
                    ),
                    **(
                        {"RM_resources": resources}
                        if self.profile in {contract.V4, contract.V5, contract.V6}
                        else {}
                    ),
                    **({"RM_exports": export_private} if self.profile == contract.V6 else {}),
                    **(
                        {"process_binding_sha256": digest(state["gpu_driver_process"])}
                        if state.get("gpu_driver_process") is not None
                        else {}
                    ),
                )
                if require_drained and not contract.objects_drained(value):
                    close = value["capture_closed"] = (
                        False  # Keep SAME actor, no wait/timeout fact.
                    )
                self._current()
                self.issuer._claimed()
                rows = state.get("gpu_driver_observations", [])
                if not any(canonical(r) == canonical(value) for r in rows):
                    self.authority.journal.append(
                        "GPUDriverObservation",
                        contract.record_id(self.authority.journal.binding, value),
                        value,
                    )
                if close:
                    self.close()
                return value
            except BaseException:
                self.failed = True
                self.close()
                raise

    def retained(self):
        """Original bytes only after uncertain append/close; never resample/re-arm."""
        check(os.getpid() == self.pid)
        with self.owner.metadata, self.authority.lease(self.target, "state") as lease:
            check(self.profile == self.profile_pin)
            self.owner.current()
            self.issuer._binding()
            self.issuer._claimed()
            check(self.issuer.driver_lifecycle is self and self.capture == self.capture_pin)
            check(self.owner.gpu_driver_captures.get(self.target.sha256) is self)
            validate_current(
                lease.current(), self.target, launch=False, now=aware(self.node.handler.clock())
            )
            return [
                json.loads(canonical(r))
                for r in self.authority.journal.state().get("gpu_driver_observations", [])
                if r.get("profile") == self.profile
                and r["capture_sha256"] == digest(json.loads(self.capture))
            ]

    def retain_gsp_origin(self, *, expected_head):
        """Explicit same-owner diagnostic read; not periodic state or GPU proof."""
        from gpu_platform_agent.runtime_gsp_origin import OriginalGSPOriginCapture

        check(os.getpid() == self.pid and self.gsp_origin is self.gsp_origin_pin)
        check(type(self.gsp_origin) is OriginalGSPOriginCapture)
        assert self.gsp_origin is not None
        check(self.gsp_origin.recorder.capture is self)
        result = self.gsp_origin.retain(expected_head=expected_head)
        if self.gsp_relay is not None:
            self.relay_gsp_origin()
        return result

    def relay_gsp_origin(self, *, flush=False):
        """Explicit original diagnostic copy/flush; NEVER read/rearm a sensor."""
        from gpu_platform_agent.runtime_gsp_observer import OriginalGSPObserverRelay
        from gpu_platform_agent.runtime_gsp_origin import OriginalGSPOriginCapture

        check(os.getpid() == self.pid and type(flush) is bool)
        check(type(self.gsp_relay) is OriginalGSPObserverRelay)
        check(type(self.gsp_origin) is OriginalGSPOriginCapture)
        assert self.gsp_relay is not None and self.gsp_origin is not None
        check(self.gsp_relay is self.gsp_relay_pin)
        check(self.gsp_origin is self.gsp_origin_pin)
        check(self.gsp_relay.recorder is self.gsp_origin.recorder)
        return self.gsp_relay.flush() if flush else self.gsp_relay.copy()

    def retain_rm_history(self, *, expected_head):
        """Same original actor, consuming Read/seal; not periodic state or a grant."""
        from gpu_platform_agent.runtime_rm_history_capture import OriginalRMHistoryCapture

        check(os.getpid() == self.pid and self.rm_history is self.rm_history_pin)
        check(type(self.rm_history) is OriginalRMHistoryCapture)
        assert self.rm_history is not None
        check(self.rm_history.recorder.capture is self)
        result = self.rm_history.retain(expected_head=expected_head)
        if self.gsp_relay is not None:
            self.relay_gsp_origin()  # SAME S1/outbox includes both diagnostic modes.
        return result

    def retain_exited_rm_history(self, *, expected_head):
        """Explicit original pidfd-exit observation, never Close/fence/return."""
        from gpu_platform_agent.runtime_rm_history_capture import OriginalRMHistoryCapture

        check(os.getpid() == self.pid and self.rm_history is self.rm_history_pin)
        check(type(self.rm_history) is OriginalRMHistoryCapture)
        assert self.rm_history is not None
        check(self.rm_history.recorder.capture is self)
        result = self.rm_history.retain_exited(expected_head=expected_head)
        if self.gsp_relay is not None:
            self.relay_gsp_origin()
        return result

    def finish_exited_rm_history(self):
        """Explicit original controller boundary, never a native cleanup gate.

        Close only the selected mode41 interval and durably copy the SAME S1
        to its prebound observer. No new sensor/source, caller paths, network
        flush, physical fact, or implicit work inside Delete/state polling.
        """
        from gpu_platform_evidence.runtime_gsp_diagnostic import CLIENT_STORAGE_MODE

        from gpu_platform_agent.runtime_gsp_observer import OriginalGSPObserverRelay
        from gpu_platform_agent.runtime_gsp_origin import OriginalGSPOriginCapture

        check(os.getpid() == self.pid)
        check(self.threaded or threading.get_native_id() == self.pid)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            self._binding()
            history = self._task_history()
            check(history is not None and history.MODE == CLIENT_STORAGE_MODE)
            check(type(self.gsp_relay) is OriginalGSPObserverRelay)
            check(self.gsp_relay is self.gsp_relay_pin)
            check(type(self.gsp_origin) is OriginalGSPOriginCapture)
            check(self.gsp_origin is self.gsp_origin_pin)
            assert self.gsp_relay is not None and self.gsp_origin is not None
            check(self.gsp_relay.recorder is self.gsp_origin.recorder)
            check(self.gsp_relay.bound is not None)
            self.gsp_relay._owned()
            r = history.recorder
            if history.closed:
                # Only an already committed Planned interval. An uncertain or
                # unrecorded End/GAP cannot be relabelled by a later request.
                check(history._exited_attempt is not None and history.close_result is True)
                entry = r._entry(history.MODE)
                check(entry is not None and entry.get("end", {}).get("reason") == "Planned")
                check(entry["end"]["resources_closed"] is True)
                value = r.retain(history.MODE, None, expected_head=r.journal.state()["head"])
                history._check_retained_decode(digest(value))
            else:
                value = history.retain_exited(expected_head=r.journal.state()["head"])
            history.close(reason="Planned", expected_head=r.journal.state()["head"])
            self.relay_gsp_origin()  # Local durable copy, including End/Cleanup.
            self._binding()
            check(self._task_history() is history)
            ended = r._entry(history.MODE)
            check(ended is not None and ended.get("end", {}).get("reason") == "Planned")
            check(ended["end"]["resources_closed"] is True)
            check(ended.get("cleanup", {}).get("resources_closed") is True)
            return dict(
                target_sha256=self.target.sha256,
                mode=history.MODE,
                raw_payload_sha256=digest(value),
                history_closed=True,
                observation_copied=True,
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
            )

    def close(self):
        check(os.getpid() == self.pid)
        check(self.threaded is self.threaded_pin)
        check(self.threaded or threading.get_native_id() == self.pid)
        self.closed = True
        failed = False
        if self.rm_history is not None:
            try:
                check(self.rm_history is self.rm_history_pin)
                self.rm_history._dispose()
            except Exception:
                failed = True
        if self.gsp_origin is not None:
            try:
                check(self.gsp_origin is self.gsp_origin_pin)
                self.gsp_origin._dispose()  # Local original FDs BEFORE signing admission.
            except Exception:
                failed = True
        if self.retained_pins is not None:
            try:
                self.retained_pins.close()  # Candidate FDs only; originals/Unknown pins stay.
            except Exception:
                failed = True
        for trace in reversed(self.traces):
            try:
                trace.close()
            except Exception:
                failed = True
        if self.actor is not None:
            try:
                self.actor.close()  # Also closes partially started actor traces.
            except Exception:
                failed = True
        if self.gsp_relay is not None:
            try:
                self.relay_gsp_origin()  # Local copy AFTER ALL owned FD cleanup; no network.
            except Exception:
                failed = True
        check(not failed)
