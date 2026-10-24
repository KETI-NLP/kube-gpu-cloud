"""Fixed history work on the SAME original FD actor, never a new authority.

Reuses its rendezvous and origin-owned close/handoff. Only the waiting original
caller authorizes under its locks. No callback/journal/lease runs on the FD
thread. No offset/address/bytecode, replacement actor or resampling interface.
"""

from collections.abc import Callable
from typing import cast

from gpu_platform_evidence import runtime_gsp_diagnostic as contract

from gpu_platform_agent.gsp_actor_port import FAILED, _ActorOrigin, _OriginPort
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
from gpu_platform_agent.rm_dispatch_completion import Scope
from gpu_platform_agent.rm_dispatch_history import _HistoryTrace
from gpu_platform_agent.rm_file_custody_capture import _FileCapture
from gpu_platform_agent.rm_firmware_control_capture import _FirmwareControlCapture
from gpu_platform_agent.rm_gsp_call_trace import _JointTrace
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
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile

HISTORY_OPERATIONS = frozenset(
    {"prepare", "install", "arm", "seal", "sample", "links", "close", "boundary"}
)


class _HistoryPort(_OriginPort):
    def prepare(self, current):
        return self.actor.history_call(self, "prepare", before_io=current)

    def install(self, scope, current, *, mode=contract.HISTORY_MODE):
        check(type(mode) is str and mode in contract.CHUNK_MODES)
        payload = scope if mode == contract.HISTORY_MODE else (mode, scope)
        self.baseline_coverage = self.actor.history_call(
            self, "install", payload, before_io=current
        )

    def arm(self, current):
        return self.actor.history_call(self, "arm", before_io=current)

    def seal(self, current):
        return self.actor.history_call(self, "seal", before_io=current)

    def sample(self, current):
        return self.actor.history_call(self, "sample", before_io=current)

    def boundary(self, current, *, init_pid=None):
        return self.actor.history_call(self, "boundary", init_pid, before_io=current)

    def final_links(self):
        return self.actor.history_call(self, "links")

    def close(self):
        self.close_result = self.actor.history_call(self, "close")
        check(self.close_result is True)


class _ActorHistory(_ActorOrigin):
    """Same origin cleanup semantics; different fixed trace/typed operations."""

    authorize: Callable[[], None] | None
    failed: bool
    attempted: bool
    installed: bool

    def __init__(self, actor):
        super().__init__(actor)
        self.port: _HistoryPort = _HistoryPort(self)
        self.trace: (
            _HistoryTrace
            | _ImportCapture
            | _NativeGraphCapture
            | _BufferCapture
            | _TaskCapture
            | _VMACapture
            | _ClientStorageCapture
            | None
        ) = None

    def dispatch(self, operation, request, current):
        try:
            check(self.authorize is None)
            self.authorize = current
            port, payload = request
            check(port is self.port and port.owned is self and port.actor is self.actor)
            check(operation in HISTORY_OPERATIONS)
            if operation == "close":
                check(payload is None)
                return self.close()
            if operation == "links":
                check(payload is None)
                if self.close_result is not None:
                    check(self.final is not None)
                    return self.final
                check(self.trace is not None)
                assert self.trace is not None
                return self.trace.final_links()
            check(not self.failed and self.close_result is None)
            if operation == "prepare":
                check(payload is None and not self.attempted)
                self.attempted = True  # Consume BEFORE readonly native validation.
                _compiled_profile(current)
                return None
            if operation == "install":
                check(self.attempted and not self.installed)
                vma_joint = False
                vma_context = False
                factory: (
                    type[_HistoryTrace]
                    | type[_ImportCapture]
                    | type[_NativeGraphCapture]
                    | type[_BufferCapture]
                    | type[_TaskCapture]
                    | type[_VMACapture]
                    | type[_ClientStorageCapture]
                ) = _HistoryTrace
                if type(payload) is tuple:
                    check(
                        len(payload) == 2
                        and payload[0]
                        in {
                            contract.JOINT_MODE,
                            contract.RECOGNITION_MODE,
                            contract.QUEUE_MODE,
                            contract.RECEIPT_QUEUE_MODE,
                            contract.QUEUE_WINDOW_MODE,
                            contract.QUEUE_INCARNATION_MODE,
                            contract.ALLOCATION_INVENTORY_MODE,
                            contract.IMPORT_INVOCATION_MODE,
                            contract.NATIVE_GRAPH_MODE,
                            contract.BUFFER_CUSTODY_MODE,
                            contract.FILE_CUSTODY_MODE,
                            contract.TASK_GENERATIONS_MODE,
                            contract.TASK_FILE_MODE,
                            contract.TASK_LINEAGE_MODE,
                            contract.TASK_LINEAGE_LARGE_MODE,
                            contract.PAGE_GUARD_MODE,
                            contract.TASK_PAGE_MODE,
                            contract.POLICY_COPY_MODE,
                            contract.UNIX_REGISTRATION_MODE,
                            contract.UNIX_FILE_MODE,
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
                        }
                    )
                    factory = (
                        _JointTrace if payload[0] == contract.JOINT_MODE else _RecognitionTrace
                    )
                    if payload[0] == contract.QUEUE_MODE:
                        factory = _QueueTrace
                    if payload[0] == contract.RECEIPT_QUEUE_MODE:
                        factory = _ReceiptQueueTrace
                    if payload[0] == contract.QUEUE_WINDOW_MODE:
                        factory = _QueueWindowTrace
                    if payload[0] == contract.QUEUE_INCARNATION_MODE:
                        factory = _IncarnationTrace
                    if payload[0] == contract.ALLOCATION_INVENTORY_MODE:
                        factory = _AllocationTrace
                    if payload[0] == contract.IMPORT_INVOCATION_MODE:
                        factory = _ImportCapture
                    if payload[0] == contract.NATIVE_GRAPH_MODE:
                        factory = _NativeGraphCapture
                    if payload[0] == contract.BUFFER_CUSTODY_MODE:
                        factory = _BufferCapture
                    if payload[0] == contract.FILE_CUSTODY_MODE:
                        factory = _FileCapture
                    if payload[0] == contract.TASK_GENERATIONS_MODE:
                        factory = _TaskCapture
                    if payload[0] == contract.TASK_FILE_MODE:
                        factory = _TaskFileCapture
                    if payload[0] == contract.TASK_LINEAGE_MODE:
                        factory = _TaskLineageCapture
                    if payload[0] == contract.TASK_LINEAGE_LARGE_MODE:
                        factory = _LargeTaskLineageCapture
                    if payload[0] == contract.PAGE_GUARD_MODE:
                        factory = _PageGuardS1Capture
                    if payload[0] == contract.TASK_PAGE_MODE:
                        factory = _TaskPageOriginCapture
                    if payload[0] == contract.POLICY_COPY_MODE:
                        factory = _CopyPolicyCapture
                    if payload[0] == contract.UNIX_REGISTRATION_MODE:
                        factory = _RegistrationCapture
                    if payload[0] == contract.UNIX_FILE_MODE:
                        factory = _UnixFileCapture
                    if payload[0] == contract.CLIENT_CONTEXT_MODE:
                        factory = _ClientContextCapture
                    if payload[0] == contract.CLIENT_STORAGE_MODE:
                        factory = _ClientStorageCapture
                    if payload[0] == contract.FIRMWARE_CONTROL_MODE:
                        factory = _FirmwareControlCapture
                    if payload[0] == contract.CONTROL_COPY_MODE:
                        factory = _ControlCopyCapture
                    if payload[0] == contract.CONTROL_QUEUE_MODE:
                        factory = _ControlQueueCapture
                    if payload[0] == contract.CONTROL_QUEUE_COMPACT_MODE:
                        factory = _CompactControlQueueCapture
                    if payload[0] == contract.CLOSE_SPAN_MODE:
                        factory = _CloseSpanCapture
                    if payload[0] == contract.OUTER_CLOSE_MODE:
                        factory = _OuterCloseCapture
                    if payload[0] == contract.ROOT_FREE_MODE:
                        factory = _RootFreeCapture
                    if payload[0] in {
                        contract.VMA_CUSTODY_MODE,
                        contract.VMA_JOINT_MODE,
                        contract.VMA_CONTEXT_MODE,
                    }:
                        factory = _VMACapture
                        vma_context = payload[0] == contract.VMA_CONTEXT_MODE
                        vma_joint = payload[0] in {
                            contract.VMA_JOINT_MODE,
                            contract.VMA_CONTEXT_MODE,
                        }
                    payload = payload[1]
                check(type(payload) is Scope)
                check(
                    (payload.boot_id, payload.group_id, payload.level)
                    == (self.actor.boot_id, self.actor.group_id, self.actor.level)
                )
                self.installed = True
                self.trace = (
                    _VMACapture(self._current, payload, joint=True, mapping_context=True)
                    if vma_context
                    else _VMACapture(self._current, payload, joint=True)
                    if vma_joint
                    else factory(self._current, payload)
                )
                self.trace.__enter__()
                return self.trace.baseline_coverage
            check(
                (payload is None or operation == "boundary")
                and self.installed
                and self.trace is not None
            )
            assert self.trace is not None
            if operation == "boundary":
                if type(self.trace) in {
                    _TaskLineageCapture,
                    _LargeTaskLineageCapture,
                    _PageGuardS1Capture,
                    _TaskPageOriginCapture,
                    _CopyPolicyCapture,
                    _RegistrationCapture,
                    _UnixFileCapture,
                    _ClientContextCapture,
                    _FirmwareControlCapture,
                    _ControlCopyCapture,
                    _ControlQueueCapture,
                    _CompactControlQueueCapture,
                    _CloseSpanCapture,
                    _OuterCloseCapture,
                    _RootFreeCapture,
                    _VMACapture,
                    _ClientStorageCapture,
                }:
                    if type(self.trace) in {_VMACapture, _ClientStorageCapture}:
                        return cast(_VMACapture | _ClientStorageCapture, self.trace).boundary(
                            init_pid=payload
                        )
                    return cast(_TaskLineageCapture, self.trace).boundary(init_pid=payload)
                check(payload is None)
                check(type(self.trace) is _TaskFileCapture)
                assert type(self.trace) is _TaskFileCapture
                return self.trace.boundary()
            if operation in {"arm", "seal"}:
                getattr(self.trace, operation)()
                return None
            # No post-sample admission: retain copied raw before ScopeLost.
            return self.trace.sample()
        except BaseException:
            self.failed = True
            self.close()
            return FAILED
        finally:
            self.authorize = None
