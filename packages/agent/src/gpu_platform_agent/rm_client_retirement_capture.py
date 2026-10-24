"""Owned diagnostic42 collector, not registered as a user/S1/physical profile.

Compose the EXACT original39 VMA/context capture. New global hooks share its
native admission/seal, never own/close/reopen its FDs. New maps are born here.
The compiled/loaded build precondition is not new parameter-ABI or live BPF
acceptance; those qualification steps remain required before actual use.
"""

import ctypes as c
import os
import platform
import struct
import threading
from contextlib import ExitStack
from pathlib import Path

from gpu_platform_agent import rm_client_retirement_context_decode as decoder
from gpu_platform_agent import rm_client_retirement_program as program
from gpu_platform_agent import rm_dispatch_completion as completion
from gpu_platform_agent.rm_client_context_capture import _ClientContextNative
from gpu_platform_agent.rm_dispatch_windows import STATE_BYTES
from gpu_platform_agent.rm_vma_custody_capture import CONTEXT_MODE, _VMACapture
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile, _loaded_profile
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace


def _abi(current):
    """Exact old compiled/loaded build + new public symbols, BEFORE effects.

    This is a build/symbol precondition, not a substitute for qualifying the
    new parameter offsets against the compiled public ARM64 declarations.
    """
    check(current() is None and platform.machine() == "aarch64")
    before = _compiled_profile(current)
    check(Path("/sys/module/nvidia/version").read_text().strip() == "580.178.04")
    found: dict[str, list[list[str]]] = {s[:-1].decode(): [] for s in program.SYMBOLS}
    with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
        for i, line in enumerate(stream):
            check(i < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if fields and fields[0] in found:
                found[fields[0]].append(fields[1:])
    check(all(rows == [["[nvidia]"]] for rows in found.values()))
    check(current() is None and _compiled_profile(current) == before)


class _ClientRetirementTrace(_UVMTrace):
    KERNEL_MODULE = "nvidia"
    STATE_BYTES = 32

    def __init__(self, native):
        check(type(self) is _ClientRetirementTrace and type(native) is _ClientContextNative)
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
        _abi(self.current)
        return super().__enter__()

    def kinds(self):
        return program.KINDS

    def function(self, kind):
        check(kind in self.kinds())
        return program.SYMBOLS[0 if kind.startswith("birth") else 1]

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
        return dict(births=0, attempts=0, clock=0, foreign_inflight=0)

    def read(self, fd, index, size):
        # Only fixed public ARRAY values. No private HASH traversal/reopening.
        fds = self._maps()
        check((fd, size) in {(fds[0], 32), (fds[4], 24), (fds[5], 48)})
        maximum = 1 if fd == fds[0] else 64 if fd == fds[4] else 128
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
        births = b"".join(self.read(fds[4], i, 24) for i in range(64))
        attempts = b"".join(self.read(fds[5], i, 48) for i in range(128))
        after = self.read(fds[0], 0, 32)
        self._fresh()
        stable = before == after and self.native._map() == native
        return (before + after, births, attempts), stable


class _ClientRetirementCapture:
    MODE = decoder.MODE

    def __init__(self, current, scope):
        check(type(self) is _ClientRetirementCapture)
        self.owner = os.getpid(), threading.get_native_id()
        self.upstream, self.scope = current, scope
        self.inner = _VMACapture(current, scope, joint=True, mapping_context=True)
        self.native = self.inner.native
        self.pin = self.owner, current, scope, self.inner, self.native
        self.trace: _ClientRetirementTrace | None = None
        self.trace_pin: _ClientRetirementTrace | None = None
        self.stack = ExitStack()
        self.started = self.closed = self.read_attempted = False
        self.close_result = None

    def _owned(self):
        check(type(self) is _ClientRetirementCapture and self.MODE == decoder.MODE)
        check(self.owner == (os.getpid(), threading.get_native_id()))
        check(self.pin == (self.owner, self.upstream, self.scope, self.inner, self.native))
        check(type(self.inner) is _VMACapture and self.inner.MODE == CONTEXT_MODE)
        check(self.inner.mapping_context is True and self.inner.joint is True)
        check(self.inner.upstream is self.upstream and self.inner.scope is self.scope)
        check(self.inner.native is self.native and self.trace is self.trace_pin)
        self.inner._owned()

    def __enter__(self):
        self._owned()
        check(not self.started and not self.closed)
        self.started = True
        try:
            _abi(self.upstream)  # BEFORE even the original39 allocates/attaches
            self.stack.callback(self.inner.close)
            self.inner.__enter__()
            trace = _ClientRetirementTrace(self.native)
            self.stack.callback(trace.close)
            trace.__enter__()
            self.trace = self.trace_pin = trace
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def _fresh(self):
        self._owned()
        check(not self.closed and self.started)
        check(type(self.trace) is _ClientRetirementTrace)
        assert self.trace is not None
        check(self.trace.native is self.native)
        self.inner._fresh()
        self.trace._fresh()

    def final_links(self):
        self._fresh()
        assert self.trace is not None
        return self.inner.final_links() + [
            dict(row, kind="client-retirement:" + row["kind"])
            for row in self.trace._coverage_rows()
        ]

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
