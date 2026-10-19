"""One native seal for prospective task -> file/typed generations."""

import ctypes as c
import struct

from gpu_platform_agent import rm_task_file_program as program
from gpu_platform_agent.rm_file_custody_capture import _FileCapture, _FileTrace
from gpu_platform_agent.rm_native_graph_capture import _NativeGraphCapture
from gpu_platform_agent.rm_task_generations_capture import _InitialWakeTrace, _TaskNative
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_export_private import _public_layout


class _TaskFileNative(_TaskNative):
    # New immutable birth per object/start pair; the legacy task-only map stays8.
    MAP_SHAPES = ((1, 16, 16, 256, 0), *_TaskNative.MAP_SHAPES[1:])
    INCARNATIONS = True


class _TaskGraph(_NativeGraphCapture):
    def _native_type(self):
        return _TaskFileNative


class _TaskFileTrace(_FileTrace):
    SHAPES = (*_FileTrace.SHAPES, (2, 4, 4, 1025, 0))

    def instructions(self, kind):
        check(self.shared is not None and self.native.task_binding is not None)
        return program.instructions(
            self.map_fd,
            self.threads_fd,
            self.native.scope,
            (self.native.map_fd, self.native.records_fd, self.native.active_fd),
            self.shared,
            self.imported.threads_fd,
            self.owner[0] << 32 | self.owner[1],
            self.ops,
            self.event,
            kind.split("-")[-1],
            self.native.task_binding,
            capacity=self.native._capacity(),
        )


class _TaskFileCapture(_FileCapture):
    MODE = program.MODE
    TASK_ROW_BYTES = 16

    def __init__(self, current, scope):
        self.birth: _InitialWakeTrace | None = None
        self.task_read_attempted = False
        super().__init__(current, scope)

    def _graph_type(self):
        return _TaskGraph

    def _trace_type(self):
        return _TaskFileTrace

    def _prepare(self):
        super()._prepare()
        check(_public_layout(self._current, task_identity=True) == (8704, 1904, 2256))

    def __enter__(self):
        self._owned()
        check(not self.started and not self.closed)
        try:
            super().__enter__()
            self.birth = _InitialWakeTrace(self.native, rooted=True)
            self.birth_pin = self.birth
            self.stack.callback(self.birth.close)
            self.birth.__enter__()
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def final_links(self):
        rows = super().final_links()
        if self.birth is not None:
            check(self.birth is self.birth_pin and self.birth.native is self.native)
            rows += self.birth._coverage_rows()
        return rows

    def arm(self):
        check(self.birth is not None and self.birth is self.birth_pin)
        assert self.birth is not None
        self.birth._fresh()
        super().arm()

    def sample(self):
        self._owned()
        check(not self.task_read_attempted and not self.closed)
        self.task_read_attempted = True
        check(self.birth is not None and self.birth is self.birth_pin)
        assert self.birth is not None
        birth = self.birth
        birth._fresh()

        def read(fd, index, size):
            key, data = c.c_uint32(index), c.create_string_buffer(size)
            birth._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(data), 0))
            return data.raw

        before = read(birth.map_fd, 0, 64)
        original, _ = super().sample()
        assert self.native.task_binding is not None
        _, rows, calls = self.native.task_binding
        tasks = b"".join(read(rows, i, self.TASK_ROW_BYTES) for i in range(256))
        bindings = b"".join(read(calls, i, 4) for i in range(self.native._capacity()))
        births = b"".join(read(self.traces[0].shared[6], i, 4) for i in range(1025))
        after = read(birth.map_fd, 0, 64)
        status = dict(original["status"])
        status["stable"] = status["stable"] and before == after
        # Packed once with the explicitly selected profile's fixed call capacity.
        return dict(
            mode=self.MODE,
            frames=(*original["frames"], before + after + tasks + bindings + births),
            status=status,
        ), self.final_links()

    def boundary(self):
        """Read-only cut while original user is held; never seal, arm or adopt."""
        from gpu_platform_agent.rm_dispatch_completion import _stamp

        self._current()
        check(not self.task_read_attempted and not self.sample_attempted)
        check(self.native.arm_attempted and not self.native.seal_attempted)
        check(self.birth is not None and self.birth is self.birth_pin)
        assert self.birth is not None and self.identity is not None
        self.birth._fresh()
        check(self.final_links() == self.baseline_coverage)
        before = self.native._map()
        birth = self.birth._map()
        after = self.native._map()
        check(type(birth) is bytes and len(birth) == 64 and before == after)
        # Window map includes original scope stamp and a strict zero tail.
        check(before[:8] == struct.pack("<Q", self.scope.epoch))
        check(before[64:96] == _stamp(self.scope) and before[96:] == bytes(232))
        armed, count, completed, active, clock, errors, opened = struct.unpack("<7Q", before[8:64])
        head = struct.unpack("<8Q", birth)
        check(armed == 1 and count == completed <= self.native._capacity() and clock == count * 2)
        check(active == errors == opened == 0)
        check(head[1] == head[2] <= 256 and all(head[i] == 0 for i in (0, 3, 4, 5, 6, 7)))
        check(self.birth._map() == birth and self.native._map() == before)
        self._current()
        return dict(
            native_calls=count,
            native_clock=clock,
            task_count=head[2],
            observer_worker=self.owner[0] << 32 | self.owner[1],
            observer_start_ticks=self.identity.start_ticks,
        )
