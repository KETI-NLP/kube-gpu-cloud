"""Local diagnostic41: SAME original39 capture, opt-in getter and free2.

Diagnostic only, not source/physical authority. The original inner stack owns all new
FDs and cleans partial installs. No additional getter observer or historical join.
"""

import os
import threading
from contextlib import ExitStack

from gpu_platform_agent import rm_client_storage_decode as decoder
from gpu_platform_agent.rm_client_storage_trace import _ClientStorageTrace
from gpu_platform_agent.rm_vma_custody_capture import CONTEXT_MODE, _VMACapture
from gpu_platform_agent.runtime_rm_cleanup_probe import check


class _ClientStorageCapture:
    MODE = decoder.MODE

    def __init__(self, current, scope):
        check(type(self) is _ClientStorageCapture)
        self.owner = os.getpid(), threading.get_native_id()
        self.upstream, self.scope = current, scope
        self.inner = _VMACapture(
            current, scope, joint=True, mapping_context=True, client_storage=True
        )
        self.native = self.inner.native
        self.pin = self.owner, current, scope, self.inner, self.native
        self.trace: _ClientStorageTrace | None = None
        self.trace_pin: _ClientStorageTrace | None = None
        self.stack = ExitStack()
        self.started = self.closed = self.read_attempted = False
        self.close_result = None

    def _owned(self):
        check(type(self) is _ClientStorageCapture and self.MODE == decoder.MODE)
        check(self.owner == (os.getpid(), threading.get_native_id()))
        check(self.pin == (self.owner, self.upstream, self.scope, self.inner, self.native))
        check(type(self.inner) is _VMACapture and self.inner.MODE == CONTEXT_MODE)
        check(self.inner.mapping_context is True and self.inner.joint is True)
        check(self.inner.client_storage is True)
        check(self.inner.upstream is self.upstream and self.inner.scope is self.scope)
        check(self.inner.native is self.native and self.trace is self.trace_pin)
        self.inner._owned()

    def __enter__(self):
        self._owned()
        check(not self.started and not self.closed)
        self.started = True
        try:
            self.stack.callback(self.inner.close)
            self.inner.__enter__()
            trace = self.inner.inner.storage_trace
            check(type(trace) is _ClientStorageTrace)
            self.trace = self.trace_pin = trace
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def _fresh(self):
        self._owned()
        check(not self.closed and self.started)
        check(type(self.trace) is _ClientStorageTrace)
        assert self.trace is not None
        check(self.trace.native is self.native and self.trace is self.inner.inner.storage_trace)
        self.inner._fresh()
        self.trace._fresh()

    def final_links(self):
        self._fresh()
        assert self.trace is not None
        return self.inner.final_links()

    def arm(self):
        self._fresh()
        check(not self.read_attempted)
        assert self.trace is not None
        check(not self.trace.read_attempted)
        return self.inner.arm()

    def seal(self):
        self._fresh()
        return self.inner.seal()

    def boundary(self, *, init_pid=None):
        self._fresh()
        return self.inner.boundary(init_pid=init_pid)

    def sample(self):
        self._owned()
        check(not self.read_attempted)
        self.read_attempted = True
        self._fresh()
        assert self.trace is not None
        self.trace.begin_read()
        original, _ = self.inner.sample()
        check(type(original) is dict and set(original) == {"mode", "frames", "status"})
        check(original["mode"] == CONTEXT_MODE)
        frames = original["frames"]
        check(type(frames) is tuple and all(type(f) is bytes for f in frames))
        check(tuple(map(len, frames)) == decoder.FRAME_SIZES[:39])
        extra, stable = self.trace.finish_read()
        self._fresh()
        status = dict(original["status"])
        status["stable"] = status["stable"] and stable
        return dict(mode=self.MODE, frames=(*frames, *extra), status=status), self.final_links()

    def close(self):
        self._owned()
        if self.closed:
            check(self.close_result is True)
            return
        self.closed, self.close_result = True, False
        self.stack.close()
        self.close_result = True

    def __exit__(self, *_):
        self.close()
