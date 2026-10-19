"""Original process handle + original graph + prospective public buffer birth.

No fresh PID/FD adoption, global process trust, physical or accounting issuer.
"""

import ctypes as c
import os
import struct
import threading
from contextlib import ExitStack

from gpu_platform_agent import rm_buffer_custody_program as program
from gpu_platform_agent.rm_buffer_custody_trace import _BufferTrace
from gpu_platform_agent.rm_native_graph_capture import _NativeGraphCapture
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_export_private import _ops
from gpu_platform_agent.runtime_sandbox_process import NativeProcessIdentity, _InitHandle


class _BufferCapture:
    MODE = program.MODE
    EVENTS: tuple[str, ...] = ("birth", "get", "release")

    def _trace_type(self):
        return _BufferTrace

    def _graph_type(self):
        return _NativeGraphCapture

    def _prepare(self):
        pass

    def __init__(self, current, scope):
        self.upstream, self.scope, self.owner = (
            current,
            scope,
            (os.getpid(), threading.get_native_id()),
        )
        self.process: _InitHandle | None = None
        self.identity: NativeProcessIdentity | None = None
        self.closed = self.started = self.sample_attempted = False
        self.close_result = None
        self.stack = ExitStack()
        self.graph = self._graph_type()(self._current, scope, compact=True)
        self.native = self.graph.native
        self.traces = []
        self.pin = current, scope, self.owner, self.graph, self.native
        self.process_pin = None

    def _owned(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))

    def _current(self):
        self._owned()
        check(self.pin == (self.upstream, self.scope, self.owner, self.graph, self.native))
        check(not self.closed and self.process is not None and self.identity is not None)
        check(type(self.process) is _InitHandle and self.process is self.process_pin)
        assert self.process is not None and self.identity is not None
        check(self.process.inspect() == self.identity and self.identity.pid == self.owner[0])
        check(self.identity.boot_id == self.scope.boot_id and self.upstream() is None)

    def __enter__(self):
        self._owned()
        check(not self.started and not self.closed)
        self.started = True
        try:
            self.identity = NativeProcessIdentity.inspect_kernel(self.owner[0])
            self.process = _InitHandle(self.identity)
            self.process_pin = self.process
            self.stack.callback(self.process.close)
            self._current()
            self._prepare()
            self.stack.callback(self.graph.close)
            self.graph.__enter__()
            _, _, ops = _ops(self._current)
            for event in self.EVENTS:
                t = self._trace_type()(
                    self.native,
                    self.graph.traces[2],
                    event,
                    ops,
                    None if event == "birth" else self.traces[0],
                )
                self.traces.append(t)
                self.stack.callback(t.close)
                t.__enter__()
            self.trace_pin = tuple(self.traces)
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def arm(self):
        self._current()
        check(tuple(self.traces) == self.trace_pin and self.final_links() == self.baseline_coverage)
        for t in self.traces:
            t._fresh()
        self.graph.arm()

    def seal(self):
        self.graph.seal()

    def final_links(self):
        self._owned()
        rows = self.graph.final_links()
        for t in self.traces:
            rows += [dict(r, kind=f"buffer-{t.event}:{r['kind']}") for r in t._coverage_rows()]
        return rows

    def sample(self):
        self._owned()
        check(not self.sample_attempted)
        self.sample_attempted = True
        self._current()
        check(tuple(self.traces) == self.trace_pin)
        for t in self.traces:
            t._fresh()
        birth = self.traces[0]

        def read(t, fd, index, size):
            key, data = c.c_uint32(index), c.create_string_buffer(size)
            t._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(data), 0))
            return data.raw

        before = [read(t, t.map_fd, 0, 64) for t in self.traces]
        original, _ = self.graph.sample()
        counter = read(birth, birth.shared[0], 0, 8)
        rows = b"".join(read(birth, birth.shared[2], i, 4) for i in range(1025))
        gets = b"".join(read(birth, birth.shared[3], i, 8) for i in range(self.native._capacity()))
        after = [read(t, t.map_fd, 0, 64) for t in self.traces]
        extra: tuple[bytes, ...] = ()
        if len(self.traces) == 4:
            file_rows = b"".join(read(birth, birth.shared[5], i, 4) for i in range(1025))
            extra = (before[3] + after[3], file_rows)
        identity = self.identity
        assert identity is not None
        process = struct.pack(
            "<7Q",
            self.owner[0] << 32 | self.owner[1],
            identity.start_ticks,
            identity.uid,
            identity.gid,
            identity.namespaces[1][1],
            identity.namespaces[2][1],
            self.scope.group_id,
        )
        status = dict(original["status"])
        status["stable"] = status["stable"] and before == after
        return dict(
            mode=self.MODE,
            frames=(
                *original["frames"],
                b"".join(a + b for a, b in zip(before[:3], after[:3], strict=True)) + counter,
                rows,
                gets,
                process,
                *extra,
            ),
            status=status,
        ), self.final_links()

    def close(self):
        self._owned()
        if self.closed:
            check(self.close_result is True)
            return
        try:
            self.stack.close()
        finally:
            self.closed = True
        self.close_result = True
