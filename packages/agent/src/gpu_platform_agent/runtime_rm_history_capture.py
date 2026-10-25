"""Prospective original S1 -> SAME owned actor history -> committed raw.

Reuse original origin cleanup/CAS/owner-loss paths, not another worker/source or
accountant. Decode only after Raw COMMIT. All history remains diagnostic and
cannot replace complete GPU inventory, independent end/fence or accounting.
"""

import os
import threading
from contextlib import ExitStack
from typing import cast
from uuid import uuid4

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gsp_diagnostic as contract
from gpu_platform_evidence import runtime_task_process_window as process_windows

from gpu_platform_agent import gsp_queue_custody as queues
from gpu_platform_agent import gsp_queue_incarnation as incarnation
from gpu_platform_agent import gsp_queue_window as queue_window
from gpu_platform_agent import gsp_receipt_queue as receipt_queue
from gpu_platform_agent import gsp_reply_recognition as recognition
from gpu_platform_agent import rm_allocation_inventory as allocation_inventory
from gpu_platform_agent import rm_buffer_custody_decode as buffer_custody
from gpu_platform_agent import rm_client_context_decode as client_context
from gpu_platform_agent import rm_client_storage_decode as client_storage
from gpu_platform_agent import rm_close_span_decode as close_span
from gpu_platform_agent import rm_control_copy_decode as control_copies
from gpu_platform_agent import rm_control_queue_decode as control_queue
from gpu_platform_agent import rm_dispatch_lineage as lineage
from gpu_platform_agent import rm_file_custody_decode as file_custody
from gpu_platform_agent import rm_firmware_control_decode as firmware_control
from gpu_platform_agent import rm_gsp_call_decode as joint
from gpu_platform_agent import rm_gsp_rpc_lifetimes as rpc_lifetimes
from gpu_platform_agent import rm_import_invocation_decode as imports
from gpu_platform_agent import rm_mapping_context_custody_decode as mapping_custody
from gpu_platform_agent import rm_native_graph_decode as native_graph
from gpu_platform_agent import rm_outer_close_decode as outer_close
from gpu_platform_agent import rm_page_guard_decode as page_guards
from gpu_platform_agent import rm_policy_copy_decode as policy_copy
from gpu_platform_agent import rm_resource_ownership as ownership
from gpu_platform_agent import rm_root_free_decode as root_free
from gpu_platform_agent import rm_task_file_decode as task_file
from gpu_platform_agent import rm_task_generations_decode as tasks
from gpu_platform_agent import rm_task_lineage_decode as task_lineage
from gpu_platform_agent import rm_task_page_decode as task_pages
from gpu_platform_agent import rm_unix_file_decode as unix_files
from gpu_platform_agent import rm_unix_registration_decode as unix_registration
from gpu_platform_agent import rm_vma_custody_decode as vma_custody
from gpu_platform_agent.gsp_queue_incarnation_trace import _IncarnationTrace
from gpu_platform_agent.gsp_queue_trace import _QueueTrace
from gpu_platform_agent.gsp_queue_window_trace import _QueueWindowTrace
from gpu_platform_agent.gsp_receipt_queue_trace import _ReceiptQueueTrace
from gpu_platform_agent.gsp_reply_recognition_trace import _RecognitionTrace
from gpu_platform_agent.rm_allocation_descriptor_trace import _AllocationTrace
from gpu_platform_agent.rm_buffer_custody_capture import _BufferCapture
from gpu_platform_agent.rm_client_context_capture import _ClientContextCapture
from gpu_platform_agent.rm_client_storage_capture import _ClientStorageCapture
from gpu_platform_agent.rm_close_span_capture import _CloseSpanCapture, _OuterCloseCapture
from gpu_platform_agent.rm_control_copy_capture import _ControlCopyCapture
from gpu_platform_agent.rm_control_queue_capture import (
    _CompactControlQueueCapture,
    _ControlQueueCapture,
)
from gpu_platform_agent.rm_dispatch_history import _HistoryTrace
from gpu_platform_agent.rm_file_custody_capture import _FileCapture
from gpu_platform_agent.rm_firmware_control_capture import _FirmwareControlCapture
from gpu_platform_agent.rm_gsp_call_trace import _JointTrace
from gpu_platform_agent.rm_history_actor_port import _HistoryPort
from gpu_platform_agent.rm_import_invocation_capture import _ImportCapture
from gpu_platform_agent.rm_native_graph_capture import _NativeGraphCapture
from gpu_platform_agent.rm_policy_copy_capture import _CopyPolicyCapture
from gpu_platform_agent.rm_root_free_capture import _RootFreeCapture
from gpu_platform_agent.rm_task_file_capture import _TaskFileCapture
from gpu_platform_agent.rm_task_generations_capture import _TaskCapture
from gpu_platform_agent.rm_task_lineage_capture import (
    _LargeTaskLineageCapture,
    _PageGuardS1Capture,
    _TaskLineageCapture,
    _TaskPageOriginCapture,
)
from gpu_platform_agent.rm_unix_file_capture import _UnixFileCapture
from gpu_platform_agent.rm_unix_registration_capture import _RegistrationCapture
from gpu_platform_agent.rm_vma_custody_capture import _VMACapture
from gpu_platform_agent.runtime_gsp_origin import OriginalGSPOriginCapture
from gpu_platform_agent.runtime_gsp_raw import check, closed
from gpu_platform_agent.runtime_rm_cleanup_probe import _context
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile

PROFILE = "runtime-original-rm-dispatch-history/v1"
JOINT_PROFILE = "runtime-original-rm-gsp-call-copies/v1"
RECOGNITION_PROFILE = "runtime-original-rm-gsp-recognized-copies/v1"
QUEUE_PROFILE = "runtime-original-rm-gsp-queue-custody/v1"
RECEIPT_QUEUE_PROFILE = "runtime-original-rm-gsp-receipt-queue/v1"
QUEUE_WINDOW_PROFILE = "runtime-original-rm-gsp-queue-window/v1"
QUEUE_INCARNATION_PROFILE = "runtime-original-rm-gsp-queue-incarnation/v1"
ALLOCATION_INVENTORY_PROFILE = "runtime-original-rm-allocation-inventory/v1"
IMPORT_INVOCATION_PROFILE = "runtime-original-rm-import-generations/v1"
NATIVE_GRAPH_PROFILE = "runtime-original-rm-resource-chains/v1"
BUFFER_CUSTODY_PROFILE = "runtime-original-rm-buffer-custody/v1"
FILE_CUSTODY_PROFILE = "runtime-original-rm-file-custody/v1"
TASK_GENERATIONS_PROFILE = "runtime-original-rm-task-generations/v1"
TASK_FILE_PROFILE = "runtime-original-rm-task-file-custody/v1"
TASK_LINEAGE_PROFILE = "runtime-original-rm-task-file-lineage/v1"
TASK_LINEAGE_LARGE_PROFILE = "runtime-original-rm-task-file-lineage-1024/v1"
PAGE_GUARD_PROFILE = "runtime-original-rm-task-page-guards-1024/v1"
TASK_PAGE_PROFILE = "runtime-original-rm-task-page-origins-1024/v1"
POLICY_COPY_PROFILE = "runtime-original-rm-inherited-policy-copy-1024/v1"
UNIX_REGISTRATION_PROFILE = "runtime-original-rm-unix-registration-1024/v1"
UNIX_FILE_PROFILE = "runtime-original-rm-unix-file-generations-1024/v1"
CLIENT_CONTEXT_PROFILE = "runtime-original-rm-client-context-1024/v1"
FIRMWARE_CONTROL_PROFILE = "runtime-original-rm-firmware-control-1024/v1"
CONTROL_COPY_PROFILE = "runtime-original-rm-control-copies-1024/v1"
CONTROL_QUEUE_PROFILE = "runtime-original-rm-control-queue-1024/v1"
CONTROL_QUEUE_COMPACT_PROFILE = "runtime-original-rm-control-queue-1024/v2"
CLOSE_SPAN_PROFILE = "runtime-original-rm-private-close-span-1024/v1"
OUTER_CLOSE_PROFILE = "runtime-original-rm-private-close-span-1024/v2"
ROOT_FREE_PROFILE = "runtime-original-rm-root-free-1024/v1"
VMA_CUSTODY_PROFILE = "runtime-original-rm-vma-custody-1024/v1"
VMA_JOINT_PROFILE = "runtime-original-rm-vma-joint-custody-1024/v1"
VMA_CONTEXT_PROFILE = "runtime-original-rm-vma-context-1024/v1"
CLIENT_STORAGE_PROFILE = "runtime-original-rm-client-storage-context-candidate-1024/v1"
PROFILES = {
    PROFILE: contract.HISTORY_MODE,
    JOINT_PROFILE: contract.JOINT_MODE,
    RECOGNITION_PROFILE: contract.RECOGNITION_MODE,
    QUEUE_PROFILE: contract.QUEUE_MODE,
    RECEIPT_QUEUE_PROFILE: contract.RECEIPT_QUEUE_MODE,
    QUEUE_WINDOW_PROFILE: contract.QUEUE_WINDOW_MODE,
    QUEUE_INCARNATION_PROFILE: contract.QUEUE_INCARNATION_MODE,
    ALLOCATION_INVENTORY_PROFILE: contract.ALLOCATION_INVENTORY_MODE,
    IMPORT_INVOCATION_PROFILE: contract.IMPORT_INVOCATION_MODE,
    NATIVE_GRAPH_PROFILE: contract.NATIVE_GRAPH_MODE,
    BUFFER_CUSTODY_PROFILE: contract.BUFFER_CUSTODY_MODE,
    FILE_CUSTODY_PROFILE: contract.FILE_CUSTODY_MODE,
    TASK_GENERATIONS_PROFILE: contract.TASK_GENERATIONS_MODE,
    TASK_FILE_PROFILE: contract.TASK_FILE_MODE,
    TASK_LINEAGE_PROFILE: contract.TASK_LINEAGE_MODE,
    TASK_LINEAGE_LARGE_PROFILE: contract.TASK_LINEAGE_LARGE_MODE,
    PAGE_GUARD_PROFILE: contract.PAGE_GUARD_MODE,
    TASK_PAGE_PROFILE: contract.TASK_PAGE_MODE,
    POLICY_COPY_PROFILE: contract.POLICY_COPY_MODE,
    UNIX_REGISTRATION_PROFILE: contract.UNIX_REGISTRATION_MODE,
    UNIX_FILE_PROFILE: contract.UNIX_FILE_MODE,
    CLIENT_CONTEXT_PROFILE: contract.CLIENT_CONTEXT_MODE,
    FIRMWARE_CONTROL_PROFILE: contract.FIRMWARE_CONTROL_MODE,
    CONTROL_COPY_PROFILE: contract.CONTROL_COPY_MODE,
    CONTROL_QUEUE_PROFILE: contract.CONTROL_QUEUE_MODE,
    CONTROL_QUEUE_COMPACT_PROFILE: contract.CONTROL_QUEUE_COMPACT_MODE,
    CLOSE_SPAN_PROFILE: contract.CLOSE_SPAN_MODE,
    OUTER_CLOSE_PROFILE: contract.OUTER_CLOSE_MODE,
    ROOT_FREE_PROFILE: contract.ROOT_FREE_MODE,
    VMA_CUSTODY_PROFILE: contract.VMA_CUSTODY_MODE,
    VMA_JOINT_PROFILE: contract.VMA_JOINT_MODE,
    VMA_CONTEXT_PROFILE: contract.VMA_CONTEXT_MODE,
    CLIENT_STORAGE_PROFILE: contract.CLIENT_STORAGE_MODE,
}


class OriginalRMHistoryCapture(OriginalGSPOriginCapture):
    MODE = contract.HISTORY_MODE
    started: bool

    def __init__(self, capture, *, profile=PROFILE):
        check(type(profile) is str and profile in PROFILES)
        self.profile = self.profile_pin = profile
        self.MODE = PROFILES[profile]
        self.scope = self.scope_pin = None
        self.last_diagnostic = None  # No persisted shadow authority/state.
        self.last_page_guards = None  # Diagnostic only, never a user-window/authority.
        self.last_task_pages = None
        self.last_policy_copy = None
        self.last_unix_registration = None
        self.last_unix_files = None
        self.last_client_context = None
        self.last_rpc_lifetimes = None  # Pure replay only; no extra journal or grants.
        self.last_recognition = None  # Same Raw/current; never persisted shadow authority.
        self.last_queues = None
        self.last_incarnation = None
        self.last_resource_inventory = None  # Derived only after SAME original Raw COMMIT.
        self.last_allocation_inventory = None
        self.last_import_inventory = None
        self.last_native_graph = None
        self.last_buffer_custody = None
        self.last_file_custody = None
        self.last_task_generations = None
        self.last_task_file_custody = None
        self.last_user_task_view = None
        self.last_firmware_control = None
        self.last_control_copies = None
        self.last_control_queue = None
        self.last_close_spans = None
        self.last_outer_closes = None
        self.last_root_free = None
        self.last_vma_custody = None
        self.last_client_storage = None  # Same Raw/Root graph; never physical retirement.
        self.user_window_pin = self.user_holder = None
        self._retained_decode = None  # Same-owner object graph, never recovered authority.
        self._exited_attempt = self._retaining_exited = None
        super().__init__(capture)

    def __repr__(self):
        return "OriginalRMHistoryCapture(<diagnostic; no physical/accounting authority>)"

    def _owned(self):
        super()._owned()
        check(self.scope is self.scope_pin)
        check(self.profile == self.profile_pin and PROFILES.get(self.profile) == self.MODE)

    def _dispatch_scope(self):
        if self.MODE == contract.HISTORY_MODE:
            return self.recorder.dispatch_scope()
        return self.recorder.dispatch_scope(mode=self.MODE)

    def _trace_factory(self):
        if self.MODE == contract.CLIENT_STORAGE_MODE:
            return _ClientStorageCapture
        if self.MODE in {
            contract.VMA_CUSTODY_MODE,
            contract.VMA_JOINT_MODE,
            contract.VMA_CONTEXT_MODE,
        }:
            return _VMACapture
        if self.MODE == contract.ROOT_FREE_MODE:
            return _RootFreeCapture
        if self.MODE == contract.OUTER_CLOSE_MODE:
            return _OuterCloseCapture
        if self.MODE == contract.CLOSE_SPAN_MODE:
            return _CloseSpanCapture
        if self.MODE == contract.CONTROL_QUEUE_COMPACT_MODE:
            return _CompactControlQueueCapture
        if self.MODE == contract.CONTROL_QUEUE_MODE:
            return _ControlQueueCapture
        if self.MODE == contract.CONTROL_COPY_MODE:
            return _ControlCopyCapture
        if self.MODE == contract.FIRMWARE_CONTROL_MODE:
            return _FirmwareControlCapture
        if self.MODE == contract.CLIENT_CONTEXT_MODE:
            return _ClientContextCapture
        if self.MODE == contract.UNIX_FILE_MODE:
            return _UnixFileCapture
        if self.MODE == contract.UNIX_REGISTRATION_MODE:
            return _RegistrationCapture
        if self.MODE == contract.POLICY_COPY_MODE:
            return _CopyPolicyCapture
        if self.MODE == contract.TASK_PAGE_MODE:
            return _TaskPageOriginCapture
        if self.MODE == contract.PAGE_GUARD_MODE:
            return _PageGuardS1Capture
        if self.MODE == contract.TASK_LINEAGE_LARGE_MODE:
            return _LargeTaskLineageCapture
        if self.MODE == contract.TASK_LINEAGE_MODE:
            return _TaskLineageCapture
        if self.MODE == contract.TASK_FILE_MODE:
            return _TaskFileCapture
        if self.MODE == contract.TASK_GENERATIONS_MODE:
            return _TaskCapture
        if self.MODE == contract.FILE_CUSTODY_MODE:
            return _FileCapture
        if self.MODE == contract.BUFFER_CUSTODY_MODE:
            return _BufferCapture
        if self.MODE == contract.NATIVE_GRAPH_MODE:
            return _NativeGraphCapture
        if self.MODE == contract.IMPORT_INVOCATION_MODE:
            return _ImportCapture
        if self.MODE == contract.ALLOCATION_INVENTORY_MODE:
            return _AllocationTrace
        if self.MODE == contract.QUEUE_INCARNATION_MODE:
            return _IncarnationTrace
        if self.MODE == contract.QUEUE_WINDOW_MODE:
            return _QueueWindowTrace
        if self.MODE == contract.RECEIPT_QUEUE_MODE:
            return _ReceiptQueueTrace
        if self.MODE == contract.QUEUE_MODE:
            return _QueueTrace
        if self.MODE == contract.RECOGNITION_MODE:
            return _RecognitionTrace
        return _HistoryTrace if self.MODE == contract.HISTORY_MODE else _JointTrace

    def _trace_types(self):
        return {self._trace_factory(), _HistoryPort}

    @closed
    def start(self, *, expected_head):
        self._owned()
        r = self.recorder
        with r.owner.metadata, r.authority.lease(r.target, "state"):
            self._current()
            check(not self.started and not self.closed and r._entry(self.MODE) is None)
            r._cas(expected_head)
            if self.threaded:
                assert self.actor is not None
                port = self.actor.history.port
                port.prepare(self._current)
                original = None
            else:
                original, _, _ = _context(
                    r.journal.binding["boot_id"], self._current, driver=True, thread_bound=True
                )
                _compiled_profile(original)
            self.started = True
            try:
                r.begin(self.MODE, str(uuid4()), expected_head=expected_head)
                self.scope = self.scope_pin = self._dispatch_scope()
                if self.threaded:
                    self.trace = port
                    port.install(self.scope, self._current, mode=self.MODE)
                else:
                    self.trace = (
                        _VMACapture(original, self.scope, joint=True, mapping_context=True)
                        if self.MODE == contract.VMA_CONTEXT_MODE
                        else _VMACapture(original, self.scope, joint=True)
                        if self.MODE == contract.VMA_JOINT_MODE
                        else self._trace_factory()(original, self.scope)
                    )
                    self.trace.__enter__()
                r.ready(
                    self.MODE, self.trace.baseline_coverage, expected_head=r.journal.state()["head"]
                )
                self._current()
                if self.threaded:
                    port.arm(self._current)
                else:
                    self.trace.arm()
                self._current()
            except BaseException:
                self._finish("Gap")
                raise
            return r._entry(self.MODE)["ready"]

    def _sample(self):
        # Called ONLY after the original Read intent commits. An ambiguous
        # seal or subsequent sample is consumed; never seal/sample again.
        if self.threaded:
            trace = cast(_HistoryPort, self.trace)
            trace.seal(self._current)
            return trace.sample(self._current)
        native_trace = cast(_HistoryTrace, self.trace)
        native_trace.seal()
        return native_trace.sample()

    def _boundary(self, *, init_pid=None):
        self._current()
        check(self.MODE in process_windows.WINDOW_PROFILES and self.started and not self.closed)
        descendants = self.MODE in process_windows.DESCENDANT_MODES
        check(descendants or init_pid is None)
        if self.threaded:
            result = (
                cast(_HistoryPort, self.trace).boundary(self._current, init_pid=init_pid)
                if descendants
                else cast(_HistoryPort, self.trace).boundary(self._current)
            )
        elif descendants:
            check(type(self.trace) is self._trace_factory())
            result = cast(_TaskLineageCapture, self.trace).boundary(init_pid=init_pid)
        else:
            check(type(self.trace) is _TaskFileCapture)
            result = cast(_TaskFileCapture, self.trace).boundary()
        self._current()
        return result

    def process_window(self, reader):
        from gpu_platform_evidence import canonical, digest

        from gpu_platform_agent.scoped_runc import _CREATE_COMPLETION

        self._current()
        check(reader.native._create_completion.get() is _CREATE_COMPLETION)
        check(self.user_window_pin is self.user_holder is None)
        state, held = self.recorder.capture._process_custody(reader)
        check(state["operations"]["create"]["exit_code"] is None)
        check(state.get("gpu_driver_process") is None)
        entry = self.recorder._entry(self.MODE)
        check(entry is not None)
        held.inspect()
        result = dict(
            profile=process_windows.WINDOW_PROFILES[self.MODE],
            mode=self.MODE,
            begin_sha256=digest(entry["begin"]),
            ready_sha256=digest(entry["ready"]),
            **(
                self._boundary(init_pid=state["gpu_process"]["process"]["pid"])
                if self.MODE in process_windows.DESCENDANT_MODES
                else self._boundary()
            ),
        )
        process_windows.before_create(result, state["gsp_diagnostics"])
        held.inspect()
        reader._base(self.recorder.target, "state")
        self._current()
        self.user_holder = (reader, held, canonical(state["gpu_process"]))
        self.user_window_pin = canonical(result)
        return result

    def check_user_holder(self, reader):
        self._owned()  # BEFORE another State/reader could restore a replacement handle.
        check(self.user_holder is not None and reader is self.user_holder[0])
        assert self.user_holder is not None
        check(reader.custody is self.user_holder[1])

    def check_process_window(self, reader, value, *, live_window):
        from gpu_platform_evidence import canonical

        self._current()
        self._check_window(value)
        self.check_user_holder(reader)
        assert self.user_holder is not None
        state, held = self.recorder.capture._process_custody(reader)
        check(self.user_holder == (reader, held, canonical(state["gpu_process"])))
        held.inspect()
        reader._base(self.recorder.target, "state")
        if live_window:
            now = (
                self._boundary(init_pid=state["gpu_process"]["process"]["pid"])
                if self.MODE in process_windows.DESCENDANT_MODES
                else self._boundary()
            )
            check(now["native_calls"] >= value["native_calls"])
            check(now["task_count"] >= value["task_count"])
            check(all(now[n] == value[n] for n in ("observer_worker", "observer_start_ticks")))
            if self.MODE in process_windows.DESCENDANT_MODES:
                check(now["origin_task"] == value["origin_task"])
        held.inspect()
        self._current()

    def _check_window(self, value):
        from gpu_platform_evidence import canonical

        process_windows.window(value)
        check(
            self.MODE in process_windows.WINDOW_PROFILES
            and value["mode"] == self.MODE
            and value["profile"] == process_windows.WINDOW_PROFILES[self.MODE]
            and self.user_window_pin == canonical(value)
        )

    def _check_exited_window(self, reader, value):
        from gpu_platform_evidence import canonical

        from gpu_platform_agent.runtime_sandbox_process import (
            OriginalNativeCurrentReader,
            SandboxProcessCustody,
        )

        self._exited_current()
        self._check_window(value)
        self.check_user_holder(reader)
        check(type(reader) is OriginalNativeCurrentReader)
        reader._check()
        r = self.recorder
        check(reader.authority is r.authority and reader.native is r.capture.node.handler.native)
        state, held = r.journal.state(), reader.custody
        check(type(held) is SandboxProcessCustody)
        check(state["operations"]["create"]["process_observation_required"] is True)
        check(held.original.record() == state["gpu_process"])
        check(self.user_holder == (reader, held, canonical(state["gpu_process"])))
        check(held.observe_state() == "Exited")
        try:
            reader._base(r.target, "state")
        except BaseException:
            self._lose_exited_scope()
            raise
        self._exited_current()
        check(held.observe_state() == "Exited")

    def _lose_exited_scope(self):
        # Sticky BEFORE uncertain End admission; restoring permissions cannot
        # turn an already observed loss into continuous diagnostic custody.
        self.recorder._scope_lost(self.MODE)
        self._finish("ScopeLost")  # Local original FDs close before signed I/O.

    def _exited_current(self):
        try:
            self._current()
        except BaseException:
            self._lose_exited_scope()
            raise

    def _check_decoding_window(self, reader, value):
        if self._retaining_exited is None:
            self.check_process_window(reader, value, live_window=False)
        else:
            check(self._retaining_exited == (os.getpid(), threading.get_ident()))
            check(self._exited_attempt == (self.user_holder, self.user_window_pin))
            self._check_exited_window(reader, value)

    @closed
    def retain_exited(self, *, expected_head):
        """Explicit mode41 terminal sampling; no live-error fallback or authority.

        Requires the original Create cut, pidfd and still-held cgroup. No new
        holder may adopt an old Read/Raw. An uncertain COMMIT can replay only
        this same attempt, using the existing one-shot journal path.
        """
        self._owned()  # BEFORE inherited locks in a fork/foreign thread.
        check(self.started and not self.closed)
        check(self.MODE == contract.CLIENT_STORAGE_MODE)
        r = self.recorder
        with r.owner.metadata, ExitStack() as lease:
            try:
                lease.enter_context(r.authority.lease(r.target, "state"))
                self._current()
            except BaseException:
                self._lose_exited_scope()
                raise
            check(self._retaining_exited is None)
            if self._retained_decode is not None:
                check(self._exited_attempt is not None)  # Never relabel a live decode.
                return self.retain(expected_head=expected_head)  # Metadata replay only.
            if self._exited_attempt is None:
                r._cas(expected_head)  # Stale callers do not inspect/consume/close custody.
                entry = r._entry(self.MODE)
                check(entry is not None and "ready" in entry)
                check(not any(k in entry for k in ("read", "raw", "end")))
            check(self.user_holder is not None)
            bound = r.journal.state()["gpu_driver_process"]
            self._check_exited_window(r.authority.gpu_native_reader, bound["task_window"])
            if self._exited_attempt is None:
                self._exited_attempt = self.user_holder, self.user_window_pin
            check(self._exited_attempt == (self.user_holder, self.user_window_pin))
            self._retaining_exited = os.getpid(), threading.get_ident()
            try:
                return self.retain(expected_head=expected_head)
            finally:
                self._retaining_exited = None

    def _retain_task_result(self, combined):
        """Same committed derived lineage and ORIGINAL held-user cut only.

        No new sensor read, pre-cut/PID adoption, source or authority. Existing
        journals without a cut remain diagnostic; they cannot gain one later.
        """
        r = self.recorder
        state = r.journal.state()
        bound = state.get("gpu_driver_process", {})
        if self.MODE in process_windows.DERIVED_MODES and "task_window" not in bound:
            # Preserve the existing unbound diagnostic API: its explicit typed
            # view remains available, but no generic user/custody view is made
            # merely because a derived decoder exposed the same lineage.
            return
        self.last_task_file_custody = combined
        self.last_task_generations = combined.tasks
        self.last_file_custody = combined.files
        self.last_buffer_custody = combined.files.buffers
        self.last_native_graph = combined.files.buffers.graph
        self.last_allocation_inventory = combined.tasks.allocations
        self.last_resource_inventory = combined.tasks.allocations.references
        self.last_diagnostic = combined.tasks.allocations.native
        if "task_window" in bound and self.last_user_task_view is None:
            from gpu_platform_evidence import digest

            from gpu_platform_agent.runtime_rm_user_tasks import select

            reader = r.authority.gpu_native_reader
            self._check_decoding_window(reader, bound["task_window"])
            view = select(
                combined,
                bound["task_window"],
                state["gpu_process"]["process"],
                digest(state["gpu_process"]),
                **(
                    {"root_inventory": self.last_root_free}
                    if self.MODE
                    in {
                        contract.ROOT_FREE_MODE,
                        contract.VMA_CUSTODY_MODE,
                        contract.VMA_JOINT_MODE,
                        contract.VMA_CONTEXT_MODE,
                        contract.CLIENT_STORAGE_MODE,
                    }
                    else {}
                ),
                **(
                    {"vma_inventory": self.last_vma_custody}
                    if self.MODE
                    in {
                        contract.VMA_CUSTODY_MODE,
                        contract.VMA_JOINT_MODE,
                        contract.VMA_CONTEXT_MODE,
                        contract.CLIENT_STORAGE_MODE,
                    }
                    else {}
                ),
                **(
                    {"storage_inventory": self.last_client_storage}
                    if self.MODE == contract.CLIENT_STORAGE_MODE
                    else {}
                ),
            )
            self._check_decoding_window(reader, bound["task_window"])
            self.last_user_task_view = view

    def _decoded_views(self):
        # All typed views from ONE successful decode. Do not silently replace a
        # component on retry while keeping a user's references to the first graph.
        return tuple(
            (name, value) for name, value in vars(self).items() if name.startswith("last_")
        )

    def _check_retained_decode(self, raw_sha256):
        check(self._retained_decode is not None)
        assert self._retained_decode is not None
        original_sha256, original_views = self._retained_decode
        current_views = self._decoded_views()
        check(raw_sha256 == original_sha256 and len(current_views) == len(original_views))
        check(
            all(
                name == original_name and value is original
                for (name, value), (original_name, original) in zip(
                    current_views, original_views, strict=True
                )
            )
        )

    @closed
    def retain(self, *, expected_head):
        self._owned()
        if self._exited_attempt is not None and self._retained_decode is None:
            check(self._retaining_exited == (os.getpid(), threading.get_ident()))
        # Let the inherited path distinguish stale CAS / uncertain Raw COMMIT
        # BEFORE semantic checks. Only a fully committed Raw reaches us below.
        value = super().retain(expected_head=expected_head)
        r = self.recorder
        try:
            with r.owner.metadata, r.authority.lease(r.target, "state"):
                self._current()
                check(self.scope is not None and self.scope == self._dispatch_scope())
                assert self.scope is not None
                raw_sha256 = digest(value)
                if self._retained_decode is not None:
                    # The inherited journal still checks current scope, Raw and
                    # immutable Gap/owner-loss BEFORE this same-object shortcut.
                    # No holder restoration, new read, decode or authority cache.
                    self._check_retained_decode(raw_sha256)
                    self._current()
                    self._check_retained_decode(raw_sha256)
                    return value
                projection = dict(
                    mode=self.MODE,
                    frames=contract.decode_frames(self.MODE, value["frames"]),
                    status=value["status"],
                )
                if self.MODE in {
                    contract.CLIENT_CONTEXT_MODE,
                    contract.FIRMWARE_CONTROL_MODE,
                    contract.CONTROL_COPY_MODE,
                    contract.CONTROL_QUEUE_MODE,
                    contract.CONTROL_QUEUE_COMPACT_MODE,
                    contract.CLOSE_SPAN_MODE,
                    contract.OUTER_CLOSE_MODE,
                    contract.ROOT_FREE_MODE,
                    contract.VMA_CUSTODY_MODE,
                    contract.VMA_JOINT_MODE,
                    contract.VMA_CONTEXT_MODE,
                    contract.CLIENT_STORAGE_MODE,
                }:
                    if self.MODE == contract.CLIENT_STORAGE_MODE:
                        self.last_client_storage = client_storage.decode(
                            projection, self.scope, current=self._dispatch_scope
                        )
                        self.last_vma_custody = self.last_client_storage.original
                        self.last_root_free = self.last_vma_custody.original
                        self.last_client_context = self.last_root_free.original
                    elif self.MODE in {
                        contract.VMA_CUSTODY_MODE,
                        contract.VMA_JOINT_MODE,
                        contract.VMA_CONTEXT_MODE,
                    }:
                        vma_decoder = (
                            mapping_custody.decode
                            if self.MODE == contract.VMA_CONTEXT_MODE
                            else vma_custody.decode_joint
                            if self.MODE == contract.VMA_JOINT_MODE
                            else vma_custody.decode
                        )
                        self.last_vma_custody = vma_decoder(
                            projection, self.scope, current=self._dispatch_scope
                        )
                        self.last_root_free = self.last_vma_custody.original
                        self.last_client_context = self.last_root_free.original
                    elif self.MODE == contract.ROOT_FREE_MODE:
                        self.last_root_free = root_free.decode(
                            projection, self.scope, current=self._dispatch_scope
                        )
                        self.last_client_context = self.last_root_free.original
                    elif self.MODE == contract.OUTER_CLOSE_MODE:
                        self.last_outer_closes = outer_close.decode(
                            projection, self.scope, current=self._dispatch_scope
                        )
                        self.last_close_spans = self.last_outer_closes.original
                        self.last_control_queue = self.last_close_spans.original
                        self.last_control_copies = self.last_control_queue.original
                        self.last_client_context = self.last_control_copies.original
                    elif self.MODE == contract.CLOSE_SPAN_MODE:
                        self.last_close_spans = close_span.decode(
                            projection, self.scope, current=self._dispatch_scope
                        )
                        self.last_control_queue = self.last_close_spans.original
                        self.last_control_copies = self.last_control_queue.original
                        self.last_client_context = self.last_control_copies.original
                    elif self.MODE in contract.CONTROL_QUEUE_MODES:
                        self.last_control_queue = control_queue.decode(
                            projection, self.scope, current=self._dispatch_scope
                        )
                        self.last_control_copies = self.last_control_queue.original
                        self.last_client_context = self.last_control_copies.original
                    elif self.MODE == contract.CONTROL_COPY_MODE:
                        self.last_control_copies = control_copies.decode(
                            projection, self.scope, current=self._dispatch_scope
                        )
                        self.last_client_context = self.last_control_copies.original
                    elif self.MODE == contract.FIRMWARE_CONTROL_MODE:
                        self.last_firmware_control = firmware_control.decode(
                            projection, self.scope, current=self._dispatch_scope
                        )
                        self.last_client_context = self.last_firmware_control.original
                    else:
                        self.last_client_context = client_context.decode(
                            projection, self.scope, current=self._dispatch_scope
                        )
                    self.last_unix_files = self.last_client_context.original
                    self.last_unix_registration = self.last_unix_files.original
                    self.last_policy_copy = self.last_unix_registration.original
                    self.last_task_pages = self.last_policy_copy.original
                    self.last_page_guards = self.last_task_pages.guard_diagnostic
                elif self.MODE == contract.UNIX_FILE_MODE:
                    self.last_unix_files = unix_files.decode(
                        projection, self.scope, current=self._dispatch_scope
                    )
                    self.last_unix_registration = self.last_unix_files.original
                    self.last_policy_copy = self.last_unix_registration.original
                    self.last_task_pages = self.last_policy_copy.original
                    self.last_page_guards = self.last_task_pages.guard_diagnostic
                elif self.MODE == contract.UNIX_REGISTRATION_MODE:
                    self.last_unix_registration = unix_registration.decode(
                        projection, self.scope, current=self._dispatch_scope
                    )
                    self.last_policy_copy = self.last_unix_registration.original
                    self.last_task_pages = self.last_policy_copy.original
                    self.last_page_guards = self.last_task_pages.guard_diagnostic
                elif self.MODE == contract.POLICY_COPY_MODE:
                    self.last_policy_copy = policy_copy.decode(
                        projection, self.scope, current=self._dispatch_scope
                    )
                    self.last_task_pages = self.last_policy_copy.original
                    self.last_page_guards = self.last_task_pages.guard_diagnostic
                elif self.MODE == contract.TASK_PAGE_MODE:
                    self.last_task_pages = task_pages.decode(
                        projection, self.scope, current=self._dispatch_scope
                    )
                    self.last_page_guards = self.last_task_pages.guard_diagnostic
                elif self.MODE == contract.PAGE_GUARD_MODE:
                    # Raw and both tables are already one immutable signed S1
                    # record. Preserve the report even when the original typed
                    # chain rejects and the SAME capture closes with Gap.
                    original = dict(
                        projection,
                        mode=contract.TASK_LINEAGE_LARGE_MODE,
                        frames=projection["frames"][:20],
                    )
                    self.last_page_guards = page_guards.diagnose_native(
                        original,
                        projection["frames"][20:],
                        self.scope,
                        current=self._dispatch_scope,
                    )
                    combined = task_lineage.decode(
                        original, self.scope, current=self._dispatch_scope
                    )
                    self._retain_task_result(combined)
                elif self.MODE in {
                    contract.TASK_FILE_MODE,
                    contract.TASK_LINEAGE_MODE,
                    contract.TASK_LINEAGE_LARGE_MODE,
                }:
                    task_decoder = (
                        task_lineage.decode
                        if self.MODE
                        in {contract.TASK_LINEAGE_MODE, contract.TASK_LINEAGE_LARGE_MODE}
                        else task_file.decode
                    )
                    combined = task_decoder(projection, self.scope, current=self._dispatch_scope)
                    self._retain_task_result(combined)
                elif self.MODE == contract.TASK_GENERATIONS_MODE:
                    task_result = tasks.decode(projection, self.scope, current=self._dispatch_scope)
                    self.last_task_generations = task_result
                    self.last_allocation_inventory = task_result.allocations
                    self.last_resource_inventory = task_result.allocations.references
                    self.last_diagnostic = task_result.allocations.native
                elif self.MODE in {contract.BUFFER_CUSTODY_MODE, contract.FILE_CUSTODY_MODE}:
                    if self.MODE == contract.FILE_CUSTODY_MODE:
                        file_result = file_custody.decode(
                            projection, self.scope, current=self._dispatch_scope
                        )
                        self.last_file_custody = file_result
                        buffer_result = file_result.buffers
                    else:
                        buffer_result = buffer_custody.decode(
                            projection, self.scope, current=self._dispatch_scope
                        )
                    self.last_buffer_custody = buffer_result
                    self.last_native_graph = buffer_result.graph
                    self.last_allocation_inventory = buffer_result.graph.allocations
                    self.last_resource_inventory = buffer_result.graph.allocations.references
                    self.last_diagnostic = buffer_result.graph.allocations.native
                elif self.MODE == contract.NATIVE_GRAPH_MODE:
                    graph_result = native_graph.decode(
                        projection, self.scope, current=self._dispatch_scope
                    )
                    self.last_native_graph = graph_result
                    self.last_allocation_inventory = graph_result.allocations
                    self.last_resource_inventory = graph_result.allocations.references
                    self.last_diagnostic = graph_result.allocations.native
                elif self.MODE == contract.IMPORT_INVOCATION_MODE:
                    observed_imports = imports.decode(
                        projection, self.scope, current=self._dispatch_scope
                    )
                    self.last_import_inventory = observed_imports
                    self.last_allocation_inventory = observed_imports.allocations
                    self.last_resource_inventory = observed_imports.allocations.references
                    self.last_diagnostic = observed_imports.allocations.native
                elif self.MODE == contract.ALLOCATION_INVENTORY_MODE:
                    allocation_result = allocation_inventory.decode(
                        projection, self.scope, current=self._dispatch_scope
                    )
                    self.last_allocation_inventory = allocation_result
                    self.last_diagnostic = allocation_result.native
                    self.last_resource_inventory = allocation_result.references
                elif self.MODE == contract.QUEUE_INCARNATION_MODE:
                    observed = incarnation.decode(
                        projection, self.scope, current=self._dispatch_scope
                    )
                    self.last_incarnation = observed
                    self.last_queues = observed.queues
                    self.last_recognition = observed.queues.recognition
                    self.last_diagnostic = observed.queues.recognition.native
                    self.last_rpc_lifetimes = observed.queues.lifetimes
                elif self.MODE in {
                    contract.QUEUE_MODE,
                    contract.RECEIPT_QUEUE_MODE,
                    contract.QUEUE_WINDOW_MODE,
                }:
                    decoder = receipt_queue if self.MODE == contract.RECEIPT_QUEUE_MODE else queues
                    if self.MODE == contract.QUEUE_WINDOW_MODE:
                        decoder = queue_window
                    result = decoder.decode(projection, self.scope, current=self._dispatch_scope)
                    self.last_queues = result
                    self.last_recognition = result.recognition
                    self.last_diagnostic = result.recognition.native
                    self.last_rpc_lifetimes = result.lifetimes
                elif self.MODE == contract.RECOGNITION_MODE:
                    result = recognition.decode(
                        projection, self.scope, current=self._dispatch_scope
                    )
                    self.last_diagnostic = result.native
                    self.last_rpc_lifetimes = rpc_lifetimes.replay(result.native)
                    self.last_recognition = result
                elif self.MODE == contract.JOINT_MODE:
                    self.last_diagnostic = joint.decode(
                        projection, self.scope, current=self._dispatch_scope
                    )
                    self.last_rpc_lifetimes = rpc_lifetimes.replay(self.last_diagnostic)
                else:
                    batch = lineage.decode(projection, self.scope, current=r.dispatch_scope)
                    self.last_diagnostic = lineage.lineage(batch)
                if self.MODE in process_windows.DERIVED_MODES and self.last_task_pages is not None:
                    self._retain_task_result(self.last_task_pages.lineage)
                if type(self.last_diagnostic) is joint.Batch:
                    self.last_resource_inventory = ownership.replay(
                        self.last_diagnostic, self.scope.capture_epoch
                    )
                self._current()
                # Publish only after every parser, original held-user check and
                # final current succeeds. Partial/uncertain decode has no pin.
                self._retained_decode = raw_sha256, self._decoded_views()
                return value  # EXACT retained raw; no private handles in public output.
        except Exception:
            self._finish("Gap")  # Raw stays immutable; cleanup before failed admission.
            raise
