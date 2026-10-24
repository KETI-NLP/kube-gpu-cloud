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
from pathlib import Path

from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_CONTEXT_MODE, VMA_JOINT_MODE
from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_CUSTODY_MODE as MODE

from gpu_platform_agent import rm_mapping_context_program as context
from gpu_platform_agent import rm_vma_callback_program as callbacks
from gpu_platform_agent import rm_vma_mmap_program as mmap
from gpu_platform_agent.rm_root_free_capture import _RootFreeCapture
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_resource_graph import (
    _Contiguous,
    _Import,
    _ResourceTrace,
    _System,
)
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile
from gpu_platform_agent.runtime_rm_vma_layout import LAYOUT, public_layout
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace

EXTRA_SHAPES = (*mmap.SHAPES[1:], *callbacks.SHAPES)
EVENTS = ("mmap", "close", "open")
JOINT_EVENTS = (*EVENTS, "dup", "free")
CONTEXT_EVENTS = (*JOINT_EVENTS, "setter", "resolver")
CONTEXT_MODE = VMA_CONTEXT_MODE
RESOURCE_TYPES = (_System, _Contiguous, _Import)


def _context_abi(current):
    """Exact reviewed compiled ABI; no private offset/instance read or cache."""
    before = _compiled_profile(current)
    found: dict[str, list[list[str]]] = {
        name[:-1].decode(): [] for name in context.SYMBOLS.values()
    }
    with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
        for i, line in enumerate(stream):
            check(i < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if fields and fields[0] in found:
                found[fields[0]].append(fields[1:])
    check(all(rows == [["[nvidia]"]] for rows in found.values()))
    check(current() is None and _compiled_profile(current) == before)


def _mode(joint, mapping_context):
    return CONTEXT_MODE if mapping_context else VMA_JOINT_MODE if joint else MODE


def _events(joint, mapping_context):
    return CONTEXT_EVENTS if mapping_context else JOINT_EVENTS if joint else EVENTS


def _thread_bytes(event, mapping_context):
    if event in context.SYMBOLS:
        return 104
    if event == "mmap":
        return 56 if mapping_context else 48
    return 96 if event == "free" else 88


def _extra_shapes(joint, mapping_context=False):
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
        *(context.SHAPES if mapping_context else ()),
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
        self.THREAD_VALUE_BYTES = _thread_bytes(event, capture.mapping_context)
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
        if self.event in context.SYMBOLS:
            return context.SYMBOLS[self.event]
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
        index = (
            10
            if self.event in context.SYMBOLS
            else 6
            if self.event == "dup"
            else 8
            if self.event == "free"
            else 3
        )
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
        check(self.THREAD_VALUE_BYTES == _thread_bytes(self.event, self.capture.mapping_context))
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
            options = dict(context_objects=shared.extra[11]) if self.capture.mapping_context else {}
            return mmap.instructions(
                self.threads_fd, objects, mc, mr, *common, kind == "return", **options
            )
        if self.event in context.SYMBOLS:
            self.capture._resources_current()
            return context.instructions(
                shared.extra[10],
                shared.extra[11],
                shared.extra[12],
                shared.extra[13],
                n.scope,
                (n.map_fd, n.records_fd, n.active_fd),
                tuple(row[1] for row in self.capture.resource_pin),
                n.file_maps,
                n.task_binding,
                self.event,
                kind == "return",
            )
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

    def __init__(self, current, scope, *, joint=False, mapping_context=False, client_storage=False):
        check(type(self) is _VMACapture and type(joint) is type(mapping_context) is bool)
        check(not mapping_context or joint)
        check(type(client_storage) is bool and (not client_storage or mapping_context))
        self.client_storage = client_storage
        self.joint, self.mapping_context = joint, mapping_context
        self.MODE = _mode(joint, mapping_context)
        self.events = _events(joint, mapping_context)
        self.extra_shapes = _extra_shapes(joint, mapping_context)
        self.upstream, self.scope, self.owner = (
            current,
            scope,
            (os.getpid(), threading.get_native_id()),
        )
        self.inner = (
            _RootFreeCapture(current, scope, client_storage=True)
            if client_storage
            else _RootFreeCapture(current, scope)
        )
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
            mapping_context,
            client_storage,
        )
        self.resource_pin: tuple[
            tuple[_ResourceTrace, int, tuple[int, int], tuple[int, ...]], ...
        ] = ()
        self.resource_map_pin: tuple[tuple[int, int], ...] = ()
        self.stack = ExitStack()
        self.traces: tuple[_VMATrace, ...] = ()
        self.traces_pin: tuple[_VMATrace, ...] = ()
        self.started = self.closed = self.read_attempted = False
        self.close_result = None

    def _owned(self):
        check(type(self) is _VMACapture and type(self.joint) is type(self.mapping_context) is bool)
        check(not self.mapping_context or self.joint)
        check(
            type(self.client_storage) is bool and (not self.client_storage or self.mapping_context)
        )
        check(self.MODE == _mode(self.joint, self.mapping_context))
        check(self.events == _events(self.joint, self.mapping_context))
        check(self.extra_shapes == _extra_shapes(self.joint, self.mapping_context))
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
                self.mapping_context,
                self.client_storage,
            )
        )
        check(type(self.inner) is _RootFreeCapture and self.inner.native is self.native)
        self.inner._owned()
        if self.client_storage:
            check(self.inner.client_storage is True)
        if self.resource_pin:
            check(self._resource_descriptors() == self.resource_pin)

    def _resource_descriptors(self):
        graph = self.inner.graph
        check(graph.native is self.native and len(graph.traces) == 5)
        values = tuple(graph.traces[:3])
        check(tuple(type(t) for t in values) == RESOURCE_TYPES)
        check(
            all(
                t.native is self.native
                and t.owner == self.native.owner
                and t.cpus == self.native.cpus
                for t in values
            )
        )
        return tuple((t, t.objects_fd, t.owner, t.cpus) for t in values)

    def _resources_current(self):
        check(self.mapping_context and len(self.resource_pin) == 3)
        check(self._resource_descriptors() == self.resource_pin)
        for t, _, _, _ in self.resource_pin:
            t._fresh()
            check(not t.closed)
        check(
            tuple(
                self.native._identity(fd, (1, 8, 8, 1024, 0)) for _, fd, _, _ in self.resource_pin
            )
            == self.resource_map_pin
        )

    def __enter__(self):
        self._owned()
        check(not self.started and not self.closed)
        self.started = True
        try:
            if self.joint:
                check(public_layout(self.upstream, joint=True) == LAYOUT)
            else:
                check(public_layout(self.upstream) == LAYOUT)
            if self.mapping_context:
                _context_abi(self.upstream)
            # Both preconditions run BEFORE any new map/attach.
            self.stack.callback(self.inner.close)
            self.inner.__enter__()
            if self.mapping_context:
                self.resource_pin = self._resource_descriptors()
                self.resource_map_pin = tuple(
                    self.native._identity(fd, (1, 8, 8, 1024, 0))
                    for _, fd, _, _ in self.resource_pin
                )
                self._resources_current()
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
        if self.client_storage:
            self.inner._storage_current()
        check(
            not self.closed
            and self.traces is self.traces_pin
            and len(self.traces) == len(self.events)
        )
        check(tuple(t.event for t in self.traces) == self.events)
        for trace in self.traces:
            trace._fresh()
        if self.mapping_context:
            self._resources_current()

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
        context_before = t.read(t.extra[12], 0, 32) if self.mapping_context else None
        raw, _ = self.inner.sample()
        tables: tuple[bytes, ...] = (
            b"".join(t.read(mr, i, 32) for i in range(64)),
            b"".join(t.read(cr, i, 32) for i in range(64)),
        )
        if self.joint:
            tables += tuple(
                b"".join(t.read(fd, i, 32) for i in range(64)) for fd in (t.extra[7], t.extra[9])
            )
        context_rows = (
            b"".join(t.read(t.extra[13], i, 48) for i in range(64))
            if self.mapping_context
            else None
        )
        context_after = t.read(t.extra[12], 0, 32) if self.mapping_context else None
        additional_frames: tuple[bytes, ...] = ()
        if self.mapping_context:
            assert (
                context_before is not None
                and context_after is not None
                and context_rows is not None
            )
            additional_frames = (context_before + context_after, context_rows)
        after = (t.read(mc, 0, 32), t.read(cc, 0, joint_bytes))
        status = dict(raw["status"])
        status["stable"] = status["stable"] and before == after and self.native._map() == native
        if self.mapping_context:
            status["stable"] = status["stable"] and context_before == context_after
        return dict(
            mode=self.MODE,
            frames=(
                *raw["frames"],
                before[0] + after[0],
                tables[0],
                before[1] + after[1],
                tables[1],
                *(tables[2:] if self.joint else ()),
                *additional_frames,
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
