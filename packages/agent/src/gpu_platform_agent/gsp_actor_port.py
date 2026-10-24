"""Fixed GSP FD work on the SAME retained actor; no S1/authority callbacks.

Only the waiting original caller executes authorization via the existing
rendezvous. Failed observation is sticky but never destroys unrelated old
RM/UVM evidence. Private addresses/FDs never enter public diagnostic output.
"""

from collections.abc import Callable
from typing import TYPE_CHECKING

from gpu_platform_agent.gsp_allocation_origin import Scope
from gpu_platform_agent.gsp_origin_trace import _OriginTrace, resolve_send
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile

OPERATIONS = frozenset({"prepare", "install", "arm", "sample", "links", "close"})
FAILED = object()

if TYPE_CHECKING:
    from gpu_platform_agent.rm_buffer_custody_capture import _BufferCapture
    from gpu_platform_agent.rm_client_storage_capture import _ClientStorageCapture
    from gpu_platform_agent.rm_import_invocation_capture import _ImportCapture
    from gpu_platform_agent.rm_native_graph_capture import _NativeGraphCapture
    from gpu_platform_agent.rm_task_generations_capture import _TaskCapture
    from gpu_platform_agent.rm_vma_custody_capture import _VMACapture


class _OriginPort:
    def __init__(self, owned):
        self.owned, self.actor = owned, owned.actor
        self.close_result = None

    def __repr__(self):
        return "_OriginPort(<same original actor; diagnostic only>)"

    def prepare(self, current):
        return self.actor.origin_call(self, "prepare", before_io=current)

    def install(self, scope, current):
        self.baseline_coverage = self.actor.origin_call(self, "install", scope, before_io=current)

    def arm(self, current):
        return self.actor.origin_call(self, "arm", before_io=current)

    def sample(self, current):
        return self.actor.origin_call(self, "sample", before_io=current)

    def final_links(self):
        return self.actor.origin_call(self, "links")

    def close(self):
        self.close_result = self.actor.origin_call(self, "close")
        check(self.close_result is True)


class _ActorOrigin:
    def __init__(self, actor):
        self.actor = actor
        self.port = _OriginPort(self)
        self.trace: (
            _OriginTrace
            | _ImportCapture
            | _NativeGraphCapture
            | _BufferCapture
            | _TaskCapture
            | _VMACapture
            | _ClientStorageCapture
            | None
        ) = None
        self.attempted = self.installed = self.failed = False
        self.send = self.final = self.close_result = None
        self.authorize: Callable[[], None] | None = None

    def __repr__(self):
        return "_ActorOrigin(<private original FD custody>)"

    def _current(self):
        # A trace survives many mailbox requests; NEVER retain the cancelled
        # rendezvous of its install request as the next request's authorization.
        check(self.authorize is not None)
        assert self.authorize is not None
        self.authorize()

    def close(self):
        # On FD thread only. Consume BEFORE IO; a second call never retries an
        # uncertain numeric FD. cached final links are metadata, not a sample.
        if self.close_result is None:
            self.close_result = False
            if self.trace is None:
                self.final, self.close_result = [], True
            else:
                try:
                    self.final = self.trace.final_links()
                except BaseException:
                    self.final = None
                try:
                    self.trace.close()
                    self.close_result = self.trace.close_result is True
                except BaseException:
                    pass
        return self.close_result

    def dispatch(self, operation, request, current):
        try:
            check(self.authorize is None)
            self.authorize = current
            port, payload = request
            check(port is self.port and port.owned is self and port.actor is self.actor)
            check(operation in OPERATIONS)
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
                self.attempted = True
                _compiled_profile(current)
                self.send = resolve_send(current)
                return self.send  # Internal caller only, NEVER RPC/JSON output.
            if operation == "install":
                check(self.attempted and not self.installed and self.send is not None)
                check(type(payload) is Scope)
                check(
                    (payload.boot_id, payload.group_id, payload.level, payload.send_function)
                    == (self.actor.boot_id, self.actor.group_id, self.actor.level, self.send)
                )
                self.installed = True  # No replacement after partial construction.
                self.trace = _OriginTrace(self._current, payload)
                self.trace.__enter__()
                return self.trace.baseline_coverage
            check(payload is None and self.installed and self.trace is not None)
            assert self.trace is not None
            if operation == "arm":
                self.trace.arm()
                return None
            # NO post-sample authorization here: preserve already-read raw for
            # the caller's durable Raw -> ScopeLost handling after a revocation.
            return self.trace.sample()
        except BaseException:
            self.failed = True
            self.close()
            return FAILED  # Never retain a sensitive exception/traceback.
        finally:
            self.authorize = None
