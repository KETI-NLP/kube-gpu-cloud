"""Same original capture, PUBLIC getter boundaries; never protected hooks."""

from pathlib import Path

from gpu_platform_evidence.runtime_gsp_diagnostic import CLIENT_CONTEXT_MODE as MODE

from gpu_platform_agent import rm_client_context_program as program
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent.rm_unix_file_capture import (
    _UnixFileCapture,
    _UnixFileGraph,
    _UnixFileNative,
    _UnixFilePolicy,
    _UnixFileTrace,
)
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace


def resolve(current):
    check(current() is None)
    found = []
    with Path("/proc/kallsyms").open() as stream:
        for i, line in enumerate(stream):
            check(i < 2_000_000 and len(line) < 4096)
            parts = line.split()
            if len(parts) >= 3 and parts[2] == "rmclientConstruct_IMPL":
                check(len(parts) == 4 and parts[1] in {"t", "T"} and parts[3] == "[nvidia]")
                check(len(parts[0]) == 16 and all(c in "0123456789abcdef" for c in parts[0]))
                found.append(int(parts[0], 16))
    check(len(found) == 1 and 2**32 <= found[0] < 2**64 - 4096 and found[0] % 4 == 0)
    check(current() is None)
    return tuple(found[0] + offset for offset in program.RETURN_OFFSETS)


class _ClientContextNative(_UnixFileNative):
    ACTIVE_RECORD_BYTES = 128
    FIRMWARE_CONTROL = False

    def instructions(self, kind):
        check(self.file_maps is not None and self.task_binding is not None)
        return windows.instructions(
            self.map_fd,
            self.records_fd,
            self.active_fd,
            self.scope,
            kind,
            allocation_fd=self.allocation_fd,
            task_binding=self.task_binding,
            task_incarnations=True,
            capacity=1024,
            _typed=True,
            _share_policy=True,
            _policy_copy=True,
            _unix_registration=True,
            _unix_files=self.file_maps,
            _client_context=True,
            **({"_firmware_control": True} if self.FIRMWARE_CONTROL else {}),
        )


class _ClientContextGraph(_UnixFileGraph):
    def _native_type(self):
        return _ClientContextNative


class _ClientContextPolicy(_UnixFilePolicy):
    NATIVE = _ClientContextNative


class _ClientFileTrace(_UnixFileTrace):
    NATIVE = _ClientContextNative


class _ClientTrace(_UVMTrace):
    KERNEL_MODULE = "nvidia"
    THREAD_VALUE_BYTES = 16
    NATIVE = _ClientContextNative

    def __init__(self, native):
        check(type(native) is self.NATIVE)
        self.native = native
        self.returns = resolve(native.current)
        super().__init__(native.current, thread_bound=True)
        self.pin = native, self.returns, self.owner, self.cpus

    def kinds(self):
        return program.KINDS

    def function(self, kind):
        check(kind in self.kinds())
        return program.SYMBOLS[1 if kind.startswith("name") else 0]

    def _fresh(self):
        super()._fresh()
        self.native._fresh()
        check(self.pin == (self.native, self.returns, self.owner, self.cpus))
        check(self.native.owner == self.owner and self.native.cpus == self.cpus)
        check(resolve(self.current) == self.returns)

    def instructions(self, kind):
        n = self.native
        check(n.task_binding is not None and n.file_maps is not None)
        return program.instructions(
            n.scope,
            (n.map_fd, n.records_fd, n.active_fd),
            n.task_binding,
            n.file_maps[0],
            kind,
            self.returns,
        )


class _ClientContextCapture(_UnixFileCapture):
    MODE = MODE

    def _context_trace_type(self):
        if self.client_storage:
            from gpu_platform_agent.rm_client_storage_trace import _StorageGetterTrace

            return _StorageGetterTrace
        return _ClientTrace

    def __init__(self, current, scope, *, client_storage=False):
        check(type(client_storage) is bool)
        self.client_storage = self.storage_option_pin = client_storage
        self.storage_trace = self.storage_trace_pin = None
        self.context_trace: _ClientTrace | None = None
        self.context_trace_pin: _ClientTrace | None = None
        super().__init__(current, scope)

    def _graph_type(self):
        return _ClientContextGraph

    def _policy_type(self):
        return _ClientContextPolicy

    def _file_trace_type(self):
        return _ClientFileTrace

    def __enter__(self):
        try:
            self._storage_current()
            super().__enter__()
            if self.client_storage:
                from gpu_platform_agent.rm_client_storage_trace import _ClientStorageTrace

                storage = _ClientStorageTrace(self.native)
                self.stack.callback(storage.close)
                storage.__enter__()
                self.storage_trace = self.storage_trace_pin = storage
                trace = self._context_trace_type()(self.native, storage)
            else:
                trace = self._context_trace_type()(self.native)
            self.stack.callback(trace.close)
            trace.__enter__()
            self.context_trace = self.context_trace_pin = trace
            self.baseline_coverage = self.final_links()
            return self
        except BaseException:
            self.close()
            raise

    def _storage_current(self):
        self._owned()
        check(type(self.client_storage) is bool and self.client_storage is self.storage_option_pin)
        check(self.storage_trace is self.storage_trace_pin)
        if not self.client_storage:
            check(self.storage_trace is None)
        elif self.storage_trace is not None:
            from gpu_platform_agent.rm_client_storage_trace import _ClientStorageTrace

            check(type(self.storage_trace) is _ClientStorageTrace)
            check(self.storage_trace.native is self.native)
            self.storage_trace._fresh()

    def final_links(self):
        self._storage_current()
        rows = super().final_links()
        check(self.context_trace is self.context_trace_pin)
        if self.context_trace is not None:
            check(
                type(self.context_trace) is self._context_trace_type()
                and self.context_trace.native is self.native
            )
            rows += [
                dict(r, kind="client-process:" + r["kind"])
                for r in self.context_trace._coverage_rows()
            ]
        if self.storage_trace is not None:
            rows += [
                dict(r, kind="client-storage:" + r["kind"])
                for r in self.storage_trace._coverage_rows()
            ]
        return rows

    def arm(self):
        self._storage_current()
        check(not self.client_storage or self.storage_trace is not None)
        check(type(self.context_trace) is self._context_trace_type())
        check(self.context_trace is self.context_trace_pin)
        assert self.context_trace is not None
        self.context_trace._fresh()
        super().arm()

    def sample(self):
        self._storage_current()
        check(not self.client_storage or self.storage_trace is not None)
        check(type(self.context_trace) is self._context_trace_type())
        check(self.context_trace is self.context_trace_pin)
        assert self.context_trace is not None
        self.context_trace._fresh()
        return super().sample()
