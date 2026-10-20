"""Original initial-wake + same native call window, one arm/seal/Raw read."""

import ctypes as c
import os
import struct
import threading
from contextlib import ExitStack

from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_task_generations_program as program
from gpu_platform_agent.rm_allocation_descriptor_trace import _AllocationTrace
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_export_private import _public_layout
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace

SHAPES = ((1, 8, 16, 256, 0), (2, 4, 16, 256, 0), (2, 4, 4, 256, 0))


class _TaskNative(_AllocationTrace):
    MAP_SHAPES = SHAPES
    INCARNATIONS = False
    SHARE_POLICY = False
    POLICY_COPY = False
    UNIX_REGISTRATION = False

    def __init__(self, current, scope):
        self.task_layout_pin = (
            self.MAP_SHAPES,
            self.INCARNATIONS,
            self.SHARE_POLICY,
            self.POLICY_COPY,
            self.UNIX_REGISTRATION,
        )
        self.task_binding = self.task_pin = None
        super().__init__(current, scope)

    def _fresh(self):
        super()._fresh()
        check(
            self.task_layout_pin
            == (
                self.MAP_SHAPES,
                self.INCARNATIONS,
                self.SHARE_POLICY,
                self.POLICY_COPY,
                self.UNIX_REGISTRATION,
            )
        )
        if self.task_binding is not None:
            check(
                tuple(
                    self._identity(fd, shape)
                    for fd, shape in zip(self.task_binding, self.MAP_SHAPES, strict=True)
                )
                == self.task_pin
            )

    def extra_maps(self):
        check(self.task_binding is self.task_pin is None)
        self.task_binding = tuple(
            self._keep(self._bpf(0, struct.pack("=5I", *s))) for s in self.MAP_SHAPES
        )
        self.task_pin = tuple(
            self._identity(fd, shape)
            for fd, shape in zip(self.task_binding, self.MAP_SHAPES, strict=True)
        )
        super().extra_maps()

    def instructions(self, kind):
        check(self.task_binding is not None and self.allocation_pin is not None)
        return windows.instructions(
            self.map_fd,
            self.records_fd,
            self.active_fd,
            self.scope,
            kind,
            allocation_fd=self.allocation_fd,
            task_binding=self.task_binding,
            task_incarnations=self.INCARNATIONS,
            capacity=self._capacity(),
            _typed=self._capacity() == windows.LARGE_LIMIT,
            _share_policy=self.SHARE_POLICY,
            _policy_copy=self.POLICY_COPY,
            _unix_registration=self.UNIX_REGISTRATION,
        )


class _InitialWakeTrace(_UVMTrace):
    KERNEL_MODULE = ""

    def __init__(self, native, *, rooted=False):
        check(type(rooted) is bool)
        self.rooted = rooted
        self.lineage = getattr(native, "LINEAGE", False)
        check(type(self.lineage) is bool and (not self.lineage or rooted))
        self.native = native
        super().__init__(native.current, thread_bound=True)
        self.pin = native, self.owner, self.cpus, rooted, self.lineage

    def _fresh(self):
        super()._fresh()
        check(self.pin == (self.native, self.owner, self.cpus, self.rooted, self.lineage))
        check(self.lineage == getattr(self.native, "LINEAGE", False))
        self.native._fresh()
        check(self.native.owner == self.owner and self.native.cpus == self.cpus)

    def kinds(self):
        return ("task-birth",)

    def function(self, kind):
        check(kind == "task-birth")
        return b"wake_up_new_task\0"

    def instructions(self, kind):
        check(kind == "task-birth" and self.native.task_binding is not None)
        objects, rows, _ = self.native.task_binding
        return program.instructions(
            self.map_fd,
            objects,
            rows,
            self.native.scope,
            (self.native.map_fd, self.native.records_fd, self.native.active_fd),
            **({"owner": self.owner[0]} if self.rooted else {}),
            incarnations=self.native.INCARNATIONS,
            lineage=self.lineage,
        )

    def _map(self):
        self._fresh()
        key, value = c.c_uint32(0), c.create_string_buffer(64)
        self._bpf(1, struct.pack("=IIQQQ", self.map_fd, 0, c.addressof(key), c.addressof(value), 0))
        self._fresh()
        return value.raw


class _TaskCapture:
    def __init__(self, current, scope):
        self.upstream, self.scope = current, scope
        self.native = _TaskNative(current, scope)
        self.birth = _InitialWakeTrace(self.native)
        self.owner = os.getpid(), threading.get_native_id()
        self.pin = current, scope, self.native, self.birth, self.owner
        self.stack = ExitStack()
        self.started = self.closed = self.sample_attempted = False
        self.close_result = None

    def _owned(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))
        check(self.pin == (self.upstream, self.scope, self.native, self.birth, self.owner))
        check(
            self.birth.native is self.native
            and self.native.current is self.upstream
            and self.native.scope is self.scope
        )

    def __enter__(self):
        self._owned()
        check(not self.started and not self.closed)
        self.started = True
        try:
            check(_public_layout(self.upstream, task_identity=True) == (8704, 1904, 2256))
            for t in (self.native, self.birth):
                self.stack.callback(t.close)
                t.__enter__()
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def arm(self):
        self._owned()
        self.birth._fresh()
        check(self.final_links() == self.baseline_coverage)
        self.native.arm()

    def seal(self):
        self.native.seal()

    def final_links(self):
        self._owned()
        return self.native.final_links() + self.birth._coverage_rows()

    def sample(self):
        self._owned()
        check(not self.sample_attempted and not self.closed)
        self.sample_attempted = True
        self.birth._fresh()

        def read(fd, index, size):
            key, data = c.c_uint32(index), c.create_string_buffer(size)
            self.birth._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(data), 0))
            return data.raw

        before = read(self.birth.map_fd, 0, 64)
        original, _ = self.native.sample()
        assert self.native.task_binding is not None
        _, rows, calls = self.native.task_binding
        tasks = b"".join(read(rows, i, 16) for i in range(256))
        bindings = b"".join(read(calls, i, 4) for i in range(256))
        after = read(self.birth.map_fd, 0, 64)
        status = dict(original["status"])
        status["stable"] = status["stable"] and before == after
        return dict(
            mode=program.MODE,
            frames=(*original["frames"], before + after + tasks + bindings),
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
