"""Original native + existing five typed histories, fixed compact safe Raw.

Start dependencies prospectively, preserve all 1024 generations, reverse close.
No new provider, accounting, offset choice, late source/FD adoption or authority.
"""

import ctypes as c
import os
import struct
import threading
from contextlib import ExitStack

from gpu_platform_agent import rm_native_graph_program as program
from gpu_platform_agent.rm_allocation_descriptor_trace import _AllocationTrace
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_resource_graph import _DMA, _SGT, _Contiguous, _Import, _System


class _NativeGraphCapture:
    def _native_type(self):
        return _AllocationTrace

    def __init__(
        self,
        current,
        scope,
        *,
        compact=False,
        guard_pages=False,
        native_page_sites=False,
        task_page_origins=False,
    ):
        check(type(compact) is type(guard_pages) is bool and (not guard_pages or compact))
        self.guard_pages = self.guard_pin = guard_pages
        check(type(native_page_sites) is bool and (not native_page_sites or guard_pages))
        self.native_page_sites = self.native_sites_pin = native_page_sites
        check(type(task_page_origins) is bool and (not task_page_origins or native_page_sites))
        self.task_page_origins = self.task_origins_pin = task_page_origins
        self.guard_rows = None
        self.word_bytes = 4 if compact else 8
        self.native = self._native_type()(current, scope)
        self.owner = os.getpid(), threading.get_native_id()
        self.traces = []
        self.stack = ExitStack()
        self.closed = self.sample_attempted = False
        self.started = False
        self.close_result = None

    def __enter__(self):
        self.native._owned()
        check(not self.started and not self.closed)
        self.started = True
        try:
            self.stack.callback(self.native.close)
            self.native.__enter__()
            s = self.native.scope
            for cls in (_System, _Contiguous, _Import, _SGT, _DMA):
                trace = cls(
                    self.native.current,
                    s.group_id,
                    s.level,
                    thread_bound=True,
                    native=self.native,
                    native_graph=True,
                    **({"compact": True} if self.word_bytes == 4 else {}),
                    **(
                        {
                            "guard_pages": True,
                            **({"native_page_sites": True} if self.native_page_sites else {}),
                            **({"task_page_origins": True} if self.task_page_origins else {}),
                        }
                        if self.guard_pages and cls in {_System, _Contiguous}
                        else {}
                    ),
                    pages=tuple(self.traces[:2]) if cls is _DMA else None,
                    imported=self.traces[2] if cls is _SGT else None,
                    registered=self.traces[3] if cls is _DMA else None,
                )
                self.traces.append(trace)
                self.stack.callback(trace.close)
                trace.__enter__()
            self.trace_pin = tuple(self.traces)
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def _fresh(self):
        self.native._fresh()
        check(
            not self.closed
            and self.guard_pages is self.guard_pin
            and self.native_page_sites is self.native_sites_pin
            and self.task_page_origins is self.task_origins_pin
            and tuple(self.traces) == self.trace_pin
        )
        for trace in self.traces:
            trace._fresh()

    def arm(self):
        self._fresh()
        check(self.final_links() == self.baseline_coverage)
        self.native.arm()

    def seal(self):
        self.native.seal()

    def sample(self):
        self.native._owned()
        check(not self.sample_attempted)
        self.sample_attempted = True
        self._fresh()

        def read(t, fd, index, size):
            key, data = c.c_uint32(index), c.create_string_buffer(size)
            t._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(data), 0))
            return data.raw

        before = [read(t, t.map_fd, 0, 64) for t in self.traces]
        native, _ = self.native.sample()
        safe = []
        for t in self.traces:
            # Full safe maps, including partial/orphan rows. Never synthesize
            # a clean tail, enumerate private pointers or decode before COMMIT.
            safe.append(
                b"".join(
                    read(t, t.binding_fd, i, self.word_bytes) for i in range(program.LIMIT + 1)
                )
            )
        if self.guard_pages:
            self.guard_rows = tuple(
                b"".join(
                    read(t, t.failure_fd, i, 24)
                    for i in range(128 if self.native_page_sites else 64)
                )
                for t in self.traces[:2]
            )
        after = [read(t, t.map_fd, 0, 64) for t in self.traces]
        status = dict(native["status"])
        status["stable"] = status["stable"] and before == after
        return dict(
            mode=program.MODE,
            frames=(*native["frames"], *[a + b for a, b in zip(before, after, strict=True)], *safe),
            status=status,
        ), self.final_links()

    def final_links(self):
        self.native._owned()
        rows = self.native.final_links()
        for i, t in enumerate(self.traces):
            rows += [dict(r, kind=f"{program.KINDS[i]}:{r['kind']}") for r in t._coverage_rows()]
        return rows

    def close(self):
        if self.closed:
            check(
                self.owner == (os.getpid(), threading.get_native_id()) and self.close_result is True
            )
            return
        self.native._owned()
        try:
            self.stack.close()
        finally:
            self.closed = True
        self.close_result = True
