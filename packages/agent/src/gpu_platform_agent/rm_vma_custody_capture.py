"""One original Root/native seal with six additional public VMA callbacks.

Compose the EXACT original Root capture, retaining its closed type contracts.
Owned maps/links are local only; never install a source or grant GPU authority.
"""

from __future__ import annotations

import ctypes as c
import os
import struct
import threading
from contextlib import ExitStack

from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_CUSTODY_MODE as MODE
from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_JOINT_MODE

from gpu_platform_agent import rm_vma_callback_program as callbacks
from gpu_platform_agent import rm_vma_mmap_program as mmap
from gpu_platform_agent.rm_root_free_capture import _RootFreeCapture
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_vma_layout import LAYOUT, public_layout
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace

EXTRA_SHAPES = (*mmap.SHAPES[1:], *callbacks.SHAPES)
EVENTS = ("mmap", "close", "open")
JOINT_EVENTS = (*EVENTS, "dup", "free")


def _extra_shapes(joint):
    if not joint:
        return EXTRA_SHAPES
    from gpu_platform_agent import rm_vma_dup_program as dup
    from gpu_platform_agent import rm_vma_free_program as free

    return (
        dup.SHARED_MAPPING_SHAPE,
        *mmap.SHAPES[2:],
        *callbacks.JOINT_SHAPES,
        dup.SHAPES[0],
        dup.SHAPES[2],
        free.SHAPES[0],
        free.SHAPES[2],
    )


class _VMATrace(_UVMTrace):
    KERNEL_MODULE = "nvidia"
    capture: _VMACapture
    event: str
    shared: _VMATrace | None

    def __init__(self, capture, event, shared=None):
        check(type(self) is _VMATrace and type(capture) is _VMACapture)
        check(event in capture.events)
        check((event == "mmap") == (shared is None))
        if shared is not None:
            check(
                type(shared) is _VMATrace and shared.event == "mmap" and shared.capture is capture
            )
        self.capture, self.native, self.event, self.shared = capture, capture.native, event, shared
        self.extra: tuple[int, ...] | None = None
        self.maps_pin = None
        self.THREAD_VALUE_BYTES = 48 if event == "mmap" else 96 if event == "free" else 88
        self.KERNEL_MODULE = "" if event in {"dup", "free"} else "nvidia"
        super().__init__(capture.inner._current, thread_bound=True)
        self.pin = (
            capture,
            self.native,
            event,
            shared,
            self.owner,
            self.cpus,
            self.THREAD_VALUE_BYTES,
            self.KERNEL_MODULE,
        )

    def kinds(self):
        return ("return", "entry")

    def function(self, kind):
        check(kind in self.kinds())
        if self.event == "dup":
            from gpu_platform_agent.rm_vma_dup_program import SYMBOL

            return SYMBOL
        if self.event == "free":
            from gpu_platform_agent.rm_vma_free_program import SYMBOL

            return SYMBOL
        return mmap.SYMBOL if self.event == "mmap" else callbacks.SYMBOLS[self.event]

    def create_threads_map(self):
        if self.shared is None:
            return super().create_threads_map()
        self.shared._fresh()
        check(self.shared.extra is not None)
        assert self.shared.extra is not None
        index = 6 if self.event == "dup" else 8 if self.event == "free" else 3
        return self.shared.extra[index]  # owned once by the original mmap trace

    def _identity(self, fd, shape):
        data = c.create_string_buffer(88)
        self._bpf(15, struct.pack("=IIQ", fd, 88, c.addressof(data)))
        values = struct.unpack_from("=6I", data.raw)
        check((values[0], *values[2:]) == shape and values[1] > 0)
        return fd, values[1]

    def _identities(self):
        values = [
            (self.map_fd, (2, 4, 64, 1, 0)),
            (self.threads_fd, (1, 8, self.THREAD_VALUE_BYTES, 64, 0)),
        ]
        if self.extra is not None:
            values.extend(zip(self.extra, self.capture.extra_shapes, strict=True))
        return tuple(self._identity(fd, shape) for fd, shape in values)

    def extra_maps(self):
        check(self.extra is self.maps_pin is None)
        if self.event == "mmap":
            self.extra = tuple(
                self._keep(self._bpf(0, struct.pack("=5I", *shape)))
                for shape in self.capture.extra_shapes
            )
        self.maps_pin = self._identities()

    def _fresh(self):
        super()._fresh()
        self.capture._owned()
        self.native._fresh()
        check(
            self.pin
            == (
                self.capture,
                self.native,
                self.event,
                self.shared,
                self.owner,
                self.cpus,
                self.THREAD_VALUE_BYTES,
                self.KERNEL_MODULE,
            )
        )
        check(self.KERNEL_MODULE == ("" if self.event in {"dup", "free"} else "nvidia"))
        check(
            self.THREAD_VALUE_BYTES
            == (48 if self.event == "mmap" else 96 if self.event == "free" else 88)
        )
        check(
            self.capture.native is self.native
            and self.native.owner == self.owner
            and self.native.cpus == self.cpus
        )
        if self.shared is not None:
            self.shared._fresh()
        if self.maps_pin is not None:
            check(self._identities() == self.maps_pin)

    def instructions(self, kind):
        check(kind in self.kinds())
        n = self.native
        check(n.file_maps is not None and n.task_binding is not None)
        assert n.file_maps is not None and n.task_binding is not None
        shared = self if self.event == "mmap" else self.shared
        check(type(shared) is _VMATrace and shared.extra is not None)
        assert shared is not None and shared.extra is not None
        objects, mc, mr, threads, cc, cr = shared.extra[:6]
        common = n.scope, (n.map_fd, n.records_fd, n.active_fd), n.file_maps, n.task_binding[2]
        if self.event == "mmap":
            return mmap.instructions(self.threads_fd, objects, mc, mr, *common, kind == "return")
        if self.event == "dup":
            from gpu_platform_agent import rm_vma_dup_program as dup

            return dup.instructions(
                shared.extra[6], cc, shared.extra[7], objects, *common, kind == "return"
            )
        if self.event == "free":
            from gpu_platform_agent import rm_vma_free_program as free

            return free.instructions(
                shared.extra[8],
                cc,
                shared.extra[9],
                objects,
                n.scope,
                (n.map_fd, n.records_fd, n.active_fd),
                n.task_binding[2],
                kind == "return",
            )
        options = dict(joint=True, duplicate_rows=shared.extra[7]) if self.capture.joint else {}
        return callbacks.instructions(
            threads, cc, cr, objects, *common, self.event, kind == "return", **options
        )

    def read(self, fd, index, size):
        key, data = c.c_uint32(index), c.create_string_buffer(size)
        self._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(data), 0))
        return data.raw


class _VMACapture:
    MODE = MODE

    def __init__(self, current, scope, *, joint=False):
        check(type(self) is _VMACapture and type(joint) is bool)
        self.joint = joint
        self.MODE = VMA_JOINT_MODE if joint else MODE
        self.events = JOINT_EVENTS if joint else EVENTS
        self.extra_shapes = _extra_shapes(joint)
        self.upstream, self.scope, self.owner = (
            current,
            scope,
            (os.getpid(), threading.get_native_id()),
        )
        self.inner = _RootFreeCapture(current, scope)
        self.native = self.inner.native
        self.pin = (
            current,
            scope,
            self.owner,
            self.inner,
            self.native,
            joint,
            self.MODE,
            self.events,
            self.extra_shapes,
        )
        self.stack = ExitStack()
        self.traces: tuple[_VMATrace, ...] = ()
        self.traces_pin: tuple[_VMATrace, ...] = ()
        self.started = self.closed = self.read_attempted = False
        self.close_result = None

    def _owned(self):
        check(type(self) is _VMACapture and type(self.joint) is bool)
        check(self.MODE == (VMA_JOINT_MODE if self.joint else MODE))
        check(self.events == (JOINT_EVENTS if self.joint else EVENTS))
        check(self.extra_shapes == _extra_shapes(self.joint))
        check(self.owner == (os.getpid(), threading.get_native_id()))
        check(
            self.pin
            == (
                self.upstream,
                self.scope,
                self.owner,
                self.inner,
                self.native,
                self.joint,
                self.MODE,
                self.events,
                self.extra_shapes,
            )
        )
        check(type(self.inner) is _RootFreeCapture and self.inner.native is self.native)
        self.inner._owned()

    def __enter__(self):
        self._owned()
        check(not self.started and not self.closed)
        self.started = True
        try:
            if self.joint:
                check(public_layout(self.upstream, joint=True) == LAYOUT)
            else:
                check(public_layout(self.upstream) == LAYOUT)
            # Both preconditions run BEFORE any new map/attach.
            self.stack.callback(self.inner.close)
            self.inner.__enter__()
            values: list[_VMATrace] = []
            for event in self.events:
                trace = _VMATrace(self, event, None if event == "mmap" else values[0])
                self.stack.callback(trace.close)
                trace.__enter__()
                values.append(trace)
            self.traces = self.traces_pin = tuple(values)
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def final_links(self):
        self._owned()
        check(self.traces is self.traces_pin)
        rows = self.inner.final_links()
        for trace in self.traces:
            check(
                type(trace) is _VMATrace and trace.capture is self and trace.native is self.native
            )
            rows += [dict(r, kind=f"vma-{trace.event}:{r['kind']}") for r in trace._coverage_rows()]
        return rows

    def _fresh(self):
        self._owned()
        check(
            not self.closed
            and self.traces is self.traces_pin
            and len(self.traces) == len(self.events)
        )
        check(tuple(t.event for t in self.traces) == self.events)
        for trace in self.traces:
            trace._fresh()

    def arm(self):
        self._fresh()
        check(not self.read_attempted)
        return self.inner.arm()

    def seal(self):
        self._fresh()
        return self.inner.seal()

    def boundary(self, *, init_pid=None):
        self._fresh()
        return self.inner.boundary(init_pid=init_pid)

    def sample(self):
        self._fresh()
        check(not self.read_attempted)
        self.read_attempted = True
        native = self.native._map()
        check(
            struct.unpack_from("<Q", native, 8)[0] == 2
            and struct.unpack_from("<Q", native, 32)[0] == 0
        )
        t = self.traces[0]
        assert t.extra is not None
        _, mc, mr, _, cc, cr = t.extra[:6]
        joint_bytes = 96 if self.joint else 32
        before = (t.read(mc, 0, 32), t.read(cc, 0, joint_bytes))
        raw, _ = self.inner.sample()
        tables: tuple[bytes, ...] = (
            b"".join(t.read(mr, i, 32) for i in range(64)),
            b"".join(t.read(cr, i, 32) for i in range(64)),
        )
        if self.joint:
            tables += tuple(
                b"".join(t.read(fd, i, 32) for i in range(64)) for fd in (t.extra[7], t.extra[9])
            )
        after = (t.read(mc, 0, 32), t.read(cc, 0, joint_bytes))
        status = dict(raw["status"])
        status["stable"] = status["stable"] and before == after and self.native._map() == native
        return dict(
            mode=self.MODE,
            frames=(
                *raw["frames"],
                before[0] + after[0],
                tables[0],
                before[1] + after[1],
                tables[1],
                *(tables[2:] if self.joint else ()),
            ),
            status=status,
        ), self.final_links()

    def close(self):
        self._owned()
        if self.closed:
            check(self.close_result is True)
            return
        self.closed = True
        self.close_result = False
        self.stack.close()
        self.close_result = True
