"""Owned client storage maps/free hooks; no private pointer export or authority."""

import ctypes as c
import struct

from gpu_platform_agent import rm_client_context_program as getter
from gpu_platform_agent import rm_client_storage_program as program
from gpu_platform_agent import rm_dispatch_completion as completion
from gpu_platform_agent.rm_client_context_capture import _ClientContextNative, _ClientTrace
from gpu_platform_agent.rm_dispatch_windows import STATE_BYTES
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _loaded_profile
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace


class _ClientStorageTrace(_UVMTrace):
    KERNEL_MODULE = "nvidia"
    STATE_BYTES = 32

    def __init__(self, native):
        check(type(self) is _ClientStorageTrace and type(native) is _ClientContextNative)
        self.native, self.scope = native, native.scope
        self.extra: tuple[int, ...] | None = None
        self.maps_pin: tuple[tuple[int, int], ...] | None = None
        self.read_attempted = False
        self.read_finished = False
        self.read_pin: tuple[bytes, bytes] | None = None
        self.entry_attempted = False
        super().__init__(native.current, thread_bound=True)
        self.pin = native, self.scope, self.owner, self.cpus, self.current
        self.native_fds = native.map_fd, native.records_fd, native.active_fd
        check(all(type(fd) is int and 0 <= fd < 2**31 for fd in self.native_fds))
        self.native_pins = self._native_identities()
        self._fresh()
        self._snapshot(armed=0, initial=True)

    def _native_identities(self):
        n = self.native
        check(self.native_fds == (n.map_fd, n.records_fd, n.active_fd))
        return tuple(
            n._identity(fd, shape)
            for fd, shape in zip(
                self.native_fds,
                ((2, 4, STATE_BYTES, 1, 0), (2, 4, 128, 1024, 0), (1, 8, 128, 1024, 0)),
                strict=True,
            )
        )

    def _identity(self, fd, shape):
        raw = c.create_string_buffer(88)
        self._bpf(15, struct.pack("=IIQ", fd, 88, c.addressof(raw)))
        values = struct.unpack_from("=6I", raw.raw)
        check((values[0], *values[2:]) == shape and values[1] > 0)
        return fd, values[1]

    def _maps(self):
        check(type(self.extra) is tuple and len(self.extra) == 4)
        assert self.extra is not None
        fds = (self.map_fd, self.threads_fd, *self.extra)
        check(all(type(fd) is int and 0 <= fd < 2**31 for fd in (*fds, *self.native_fds)))
        check(len(set((*fds, *self.native_fds))) == 9)
        check(all(fd in self.fds for fd in fds))
        return fds

    def _identities(self):
        return tuple(
            self._identity(fd, shape)
            for fd, shape in zip(self._maps(), program.SHAPES, strict=True)
        )

    def _fresh(self):
        super()._fresh()
        check(type(self.native) is _ClientContextNative)
        check(self.pin == (self.native, self.scope, self.owner, self.cpus, self.current))
        check(self.native.scope is self.scope and self.native.current is self.current)
        check(self.native.owner == self.owner and self.native.cpus == self.cpus)
        self.native._fresh()
        _loaded_profile(self.current)
        check(self._native_identities() == self.native_pins)
        if self.maps_pin is not None:
            check(self._identities() == self.maps_pin)

    def __enter__(self):
        # Do not let a repeated entry or an armed parent install more hooks.
        self._owned()
        check(not self.entry_attempted)
        self.entry_attempted = True
        self._fresh()
        check(not self.started and not self.read_attempted)
        self._snapshot(armed=0, initial=True)
        return super().__enter__()

    def kinds(self):
        return program.KINDS

    def function(self, kind):
        check(kind in self.kinds())
        return program.SYMBOL

    def create_threads_map(self):
        return self._keep(self._bpf(0, struct.pack("=5I", *program.SHAPES[1])))

    def extra_maps(self):
        check(self.extra is self.maps_pin is None)
        self.extra = tuple(
            self._keep(self._bpf(0, struct.pack("=5I", *shape))) for shape in program.SHAPES[2:]
        )
        self.maps_pin = self._identities()

    def instructions(self, kind):
        self._fresh()
        return program.instructions(self.scope, self.native_fds, self._maps(), kind)

    def initial_state(self):
        return dict(births=0, free_entries=0, free_returns=0, clock=0)

    def read(self, fd, index, size):
        # Only fixed public ARRAY values. No private HASH traversal/reopening.
        fds = self._maps()
        check((fd, size) in {(fds[0], 32), (fds[2], program.ROW_BYTES)})
        maximum = 1 if fd == fds[0] else program.LIMIT
        check(type(index) is int and 0 <= index < maximum)
        key, data = c.c_uint32(index), c.create_string_buffer(size)
        self._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(data), 0))
        return data.raw

    def state(self):
        self._fresh()
        raw = self.read(self._maps()[0], 0, 32)
        self._fresh()
        return dict(zip(self.initial_state(), struct.unpack("<4Q", raw), strict=True))

    def _snapshot(self, *, armed, initial=False):
        raw = self.native._map()
        check(type(raw) is bytes and len(raw) == STATE_BYTES)
        stamp = completion._stamp(self.scope)
        check(struct.unpack_from("<Q", raw)[0] == self.scope.epoch)
        check(raw[64 : 64 + len(stamp)] == stamp)
        check(struct.unpack_from("<Q", raw, 8)[0] == armed)
        check(struct.unpack_from("<Q", raw, 32)[0] == 0)
        if initial:
            check(struct.unpack_from("<Q", raw, 48)[0] == 0)
        return raw

    def begin_read(self):
        self._owned()
        check(not self.read_attempted and not self.read_finished)
        self.read_attempted = True  # Even early failure consumes this reader.
        self._fresh()
        check(self.started)
        native = self._snapshot(armed=2)
        self.read_pin = native, self.read(self._maps()[0], 0, 32)

    def finish_read(self):
        self._owned()
        check(not self.read_finished)
        self.read_finished = True
        self._fresh()
        check(self.read_attempted and self.started and self.read_pin is not None)
        assert self.read_pin is not None
        native, before = self.read_pin
        fds = self._maps()
        rows = b"".join(self.read(fds[2], i, program.ROW_BYTES) for i in range(program.LIMIT))
        after = self.read(fds[0], 0, 32)
        self._fresh()
        stable = before == after and self.native._map() == native
        return (before + after, rows), stable


class _StorageGetterTrace(_ClientTrace):
    """Replace instructions of the SAME original getter; no duplicate observer."""

    def __init__(self, native, storage):
        check(type(self) is _StorageGetterTrace and type(storage) is _ClientStorageTrace)
        self.storage = self.storage_pin = storage
        check(storage.native is native and storage.started and not storage.closed)
        super().__init__(native)
        self._fresh()

    def _fresh(self):
        super()._fresh()
        check(type(self.storage) is _ClientStorageTrace and self.storage is self.storage_pin)
        check(self.storage.native is self.native and self.storage.owner == self.owner)
        check(self.storage.cpus == self.cpus and self.storage.current is self.current)
        self.storage._fresh()
        check(self.storage.started and not self.storage.closed)

    def instructions(self, kind):
        self._fresh()
        n = self.native
        check(n.task_binding is not None and n.file_maps is not None)
        maps = self.storage._maps()
        return getter.instructions(
            n.scope,
            (n.map_fd, n.records_fd, n.active_fd),
            n.task_binding,
            n.file_maps[0],
            kind,
            self.returns,
            storage_binding=(maps[0], maps[1], maps[2], maps[5]),
        )
