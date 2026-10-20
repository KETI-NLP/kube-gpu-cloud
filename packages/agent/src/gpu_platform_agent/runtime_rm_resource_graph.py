"""Owned typed page/DMA/import history, never a complete GPU return producer.

This closed composite starts page observers before DMA, retains every reused
generation and binds DMA edges prospectively. Addresses/stamps never leave
the process. Exporter/peer/preexisting/pool/firmware completeness, original
S1 custody and independent end/fence/host FD-VMA are NOT established here.
"""

import ctypes as c
import struct
from contextlib import ExitStack

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_os_block_sizes import RMOSBlockSizeTrace
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace
from gpu_platform_agent.runtime_target_driver_trace import LIMIT, instructions


class _ResourceTrace(RMOSBlockTrace):
    THREAD_VALUE_BYTES = 72
    _next_key = RMOSBlockSizeTrace._next_key
    MODE = ""
    FUNCTIONS: tuple[bytes, ...] = ()

    def __init__(
        self,
        current,
        group_id,
        level,
        *,
        thread_bound=False,
        pages=None,
        imported=None,
        registered=None,
        export_ops=None,
        native=None,
        native_graph=False,
        compact=False,
        guard_pages=False,
        native_page_sites=False,
        task_page_origins=False,
    ):
        check(type(self) in {_System, _Contiguous, _DMA, _Import, _SGT, _Export})
        check(
            export_ops is None
            if type(self) is not _Export
            else type(export_ops) is int and 2**32 <= export_ops < 2**64
        )
        self.export_ops = export_ops
        check(type(native_graph) is bool and (not native_graph or native is not None))
        check(not native_graph or type(self) in {_System, _Contiguous, _Import, _SGT, _DMA})
        self.native_graph = native_graph
        check(type(compact) is bool and (not compact or native_graph))
        self.compact = compact
        check(
            type(guard_pages) is bool
            and (
                not guard_pages or type(self) in {_System, _Contiguous} and native_graph and compact
            )
        )
        self.guard_pages = guard_pages
        check(type(native_page_sites) is bool and (not native_page_sites or guard_pages))
        self.native_page_sites = native_page_sites
        check(type(task_page_origins) is bool and (not task_page_origins or native_page_sites))
        self.task_page_origins = task_page_origins
        self.failure_fd = self.failure_pin = None
        if native is not None:
            from gpu_platform_agent.rm_allocation_descriptor_trace import _AllocationTrace
            from gpu_platform_agent.rm_client_context_capture import _ClientContextNative
            from gpu_platform_agent.rm_policy_copy_capture import _CopyPolicyNative
            from gpu_platform_agent.rm_task_file_capture import _TaskFileNative
            from gpu_platform_agent.rm_task_generations_capture import _TaskNative
            from gpu_platform_agent.rm_task_lineage_capture import (
                _LargeTaskLineageNative,
                _TaskLineageNative,
            )
            from gpu_platform_agent.rm_unix_file_capture import _UnixFileNative
            from gpu_platform_agent.rm_unix_registration_capture import _RegistrationNative

            large_native_types = {
                _LargeTaskLineageNative,
                _CopyPolicyNative,
                _RegistrationNative,
                _UnixFileNative,
                _ClientContextNative,
            }

            check(
                (type(self) is _Import or native_graph)
                and type(native)
                in {
                    _AllocationTrace,
                    _TaskNative,
                    _TaskFileNative,
                    _TaskLineageNative,
                    _LargeTaskLineageNative,
                    _CopyPolicyNative,
                    _RegistrationNative,
                    _UnixFileNative,
                    _ClientContextNative,
                }
                and (type(native) not in large_native_types or native_graph and compact)
            )
            native._fresh()
            check(not guard_pages or type(native) in large_native_types)
            check(native.started and not native.closed and not native.arm_attempted)
            check((group_id, level) == (native.scope.group_id, native.scope.level))
            self.THREAD_VALUE_BYTES = 96
        self.native = native
        check(not guard_pages or native is not None)
        check(not task_page_origins or native.task_binding is not None)
        self.binding_fd = self.binding_pin = None
        check(
            pages is None
            if self.MODE != "rm_dma"
            else type(pages) is tuple
            and len(pages) == 2
            and type(pages[0]) is _System
            and type(pages[1]) is _Contiguous
            and all(
                p.current is current
                and p.group_id == group_id
                and p.level == level
                and not p.closed
                and p.started
                for p in pages
            )
        )
        check(
            imported is None
            if self.MODE != "rm_imported_sgt"
            else type(imported) is _Import
            and imported.current is current
            and imported.group_id == group_id
            and imported.level == level
            and imported.started
            and not imported.closed
        )
        self.imported = imported
        check(
            registered is None
            or self.MODE == "rm_dma"
            and type(registered) is _SGT
            and registered.current is current
            and registered.group_id == group_id
            and registered.level == level
            and registered.started
            and not registered.closed
        )
        self.registered = registered
        self.pages = pages
        if native_graph:
            parents = (
                *(pages or ()),
                *(() if imported is None else (imported,)),
                *(() if registered is None else (registered,)),
            )
            check(all(p.native is native and p.native_graph for p in parents))
        self.resource_pins = None
        self.io_pins = None
        super().__init__(current, group_id, level, thread_bound=thread_bound)
        self.CREATE_FUNCTION, self.DESTROY_FUNCTION = self.FUNCTIONS
        self.scope_pin = self._scope()

    def _scope(self):
        result = (
            *super()._scope(),
            self.MODE,
            self.FUNCTIONS,
            self.pages,
            getattr(self, "imported", None),
            getattr(self, "registered", None),
            getattr(self, "export_ops", None),
        )
        if self.native_graph:
            result = (
                (*result, self.native, True, 4) if self.compact else (*result, self.native, True)
            )
            if self.native_page_sites:
                return (
                    (*result, "page-native-guard/v2", "task-origins/v1")
                    if self.task_page_origins
                    else (*result, "page-native-guard/v2")
                )
            return (*result, "page-guard/v1") if self.guard_pages else result
        return result if self.native is None else (*result, self.native)

    def _fresh(self):
        super()._fresh()
        if self.failure_pin is not None:
            check(self.guard_pages and self.failure_fd == self.failure_pin[0])
            check(
                self.native._identity(
                    self.failure_fd, (2, 4, 24, 128 if self.native_page_sites else 64, 0)
                )
                == self.failure_pin[1]
            )
        if self.native is not None:
            self.native._fresh()
            check(self.native.owner == self.owner and self.native.cpus == self.cpus)
            if self.binding_pin is not None:
                check(
                    self.native._identity(
                        self.binding_fd,
                        (2, 4, 4 if self.compact else 8 if self.native_graph else 32, LIMIT + 1, 0),
                    )
                    == self.binding_pin
                )
        if self.resource_pins is not None:
            check((self.counter_fd, self.objects_fd, self.history_fd) == self.resource_pins)
            check((self.map_fd, self.threads_fd, *self.resource_pins) == self.io_pins)
        if self.pages is not None:
            for page in self.pages:
                page._fresh()
                check(page.owner == self.owner and page.cpus == self.cpus and not page.closed)
        imported = getattr(self, "imported", None)
        if imported is not None:
            imported._fresh()
            check(
                imported.owner == self.owner and imported.cpus == self.cpus and not imported.closed
            )
        registered = getattr(self, "registered", None)
        if registered is not None:
            registered._fresh()
            check(
                registered.owner == self.owner
                and registered.cpus == self.cpus
                and not registered.closed
            )

    def extra_maps(self):
        fds = []
        for shape in ((2, 4, 8, 1, 0), (1, 8, 8, LIMIT, 0), (2, 4, 72, LIMIT + 1, 0)):
            fds.append(self._keep(self._bpf(0, struct.pack("=IIIII", *shape))))
        self.counter_fd, self.objects_fd, self.history_fd = self.resource_pins = tuple(fds)
        self.io_pins = (self.map_fd, self.threads_fd, *fds)
        check(len(set((self.map_fd, self.threads_fd, *fds))) == 5)
        if self.native is not None:
            size = 4 if self.compact else 8 if self.native_graph else 32
            self.binding_fd = self._keep(self._bpf(0, struct.pack("=5I", 2, 4, size, LIMIT + 1, 0)))
            self.binding_pin = self.native._identity(self.binding_fd, (2, 4, size, LIMIT + 1, 0))
        if self.guard_pages:
            shape = (2, 4, 24, 128 if self.native_page_sites else 64, 0)
            self.failure_fd = self._keep(self._bpf(0, struct.pack("=5I", *shape)))
            self.failure_pin = self.failure_fd, self.native._identity(self.failure_fd, shape)

    def instructions(self, kind):
        return instructions(
            self.map_fd,
            self.threads_fd,
            self.objects_fd,
            self.group_id,
            self.level,
            kind,
            rm=True,
            **{self.MODE: True},
            rm_resource_generation=self.resource_pins,
            rm_error_sites_fd=self.failure_fd,
            rm_native_page_sites=self.native_page_sites,
            rm_page_tasks=self.native.task_binding if self.task_page_origins else None,
            rm_page_backings=None
            if self.pages is None
            else tuple(p.objects_fd for p in self.pages),
            rm_import_backing=self.imported.objects_fd if self.MODE == "rm_imported_sgt" else None,
            rm_sgt_backing=self.registered.objects_fd
            if self.MODE == "rm_dma" and getattr(self, "registered", None) is not None
            else None,
            rm_export_ops=getattr(self, "export_ops", None),
            rm_native_invocation=None
            if self.native is None or self.native_graph
            else (
                self.native.scope,
                self.native.map_fd,
                self.native.records_fd,
                self.native.active_fd,
                self.binding_fd,
            ),
            rm_native_graph=None
            if not self.native_graph
            else (
                self.native.scope,
                self.native.map_fd,
                self.native.records_fd,
                self.native.active_fd,
                self.binding_fd,
                (_System, _Contiguous, _Import, _SGT, _DMA).index(type(self)) + 1,
                *((4,) if self.compact else ()),
                *((1024,) if self.native._capacity() == 1024 else ()),
            ),
        )

    def _read(self, fd, key, words):
        self._fresh()
        value = c.create_string_buffer(words * 8)
        self._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(value), 0))
        self._fresh()
        return struct.unpack("=" + "Q" * words, value.raw)

    def _history(self):
        from gpu_platform_agent.runtime_rm_resource_history import verify

        return verify(
            lambda: RMOSBlockTrace.sample(self),
            lambda fd, key, size: self._read(fd, key, size // 8),
            self._next_key,
            (self.counter_fd, self.objects_fd, self.history_fd),
            self.MODE,
            imported_dma=self.MODE == "rm_dma" and getattr(self, "registered", None) is not None,
        )

    def sample(self):
        from gpu_platform_agent.runtime_rm_resource_report import resource

        return resource(self.MODE, self._history())


class _System(_ResourceTrace):
    MODE = "rm_system_pages"
    FUNCTIONS = b"nv_alloc_system_pages\0", b"nv_free_system_pages\0"


class _Contiguous(_System):
    FUNCTIONS = b"nv_alloc_contig_pages\0", b"nv_free_contig_pages\0"


class _DMA(_ResourceTrace):
    MODE = "rm_dma"
    FUNCTIONS = b"nv_dma_map_alloc\0", b"nv_dma_unmap_alloc\0"


class _Import(_ResourceTrace):
    MODE = "rm_dmabuf_import"
    FUNCTIONS = b"nv_dma_import_from_fd\0", b"nv_dma_release_dma_buf\0"


class _SGT(_ResourceTrace):
    MODE = "rm_imported_sgt"
    FUNCTIONS = b"nv_register_sgt\0", b"nv_unregister_sgt\0"


class _Export(_ResourceTrace):
    """Private implementation: opaque exporter metadata, NOT GPU memory free."""

    MODE = "rm_exported_private"
    FUNCTIONS = b"dma_buf_export\0", b"kfree\0"
    compiled: dict[str, str | int]

    def __init__(self, *args, source_current=None, **kwargs):
        check(source_current is None or callable(source_current))
        self.source_current = source_current
        self.failed = False
        super().__init__(*args, **kwargs)
        self.KERNEL_MODULE = ""
        self.scope_pin = self._scope()

    def _scope(self):
        return (*super()._scope(), getattr(self, "source_current", None))

    def _fresh(self):
        check(not self.failed)
        super()._fresh()

    def coverage(self):
        try:
            rows = super().coverage()
            if hasattr(self, "baseline_coverage"):
                check(rows == self.baseline_coverage)
            return rows
        except BaseException:
            self.failed = True
            raise

    def sample(self):
        from gpu_platform_agent.runtime_rm_export_private import report

        try:
            coverage = self.coverage()
            snapshot = self._history()
            result = report(snapshot)
            check(snapshot == self._history() and coverage == self.coverage())
            return result
        except BaseException:
            self.failed = True
            raise


class RMResourceGraphTrace:
    """Single-start, reverse-close composite; no fresh observer after a failure."""

    baseline_coverage: list[dict]

    def __init__(self, current, group_id, level, *, thread_bound=False):
        check(type(thread_bound) is bool)
        # Validate scope before allocating native resources.
        instructions(0, 1, 2, group_id, level, "create-entry", rm=True)
        self.current, self.group_id, self.level = current, group_id, level
        self.thread_bound = thread_bound
        self.scope = (current, group_id, level, thread_bound)
        self.stack, self.traces = ExitStack(), []
        self.trace_pins = None
        self.started = self.failed = self.closed = False

    def __enter__(self):
        check(not self.started and not self.closed)
        self.started = True
        try:
            for cls in (_System, _Contiguous, _DMA, _Import):
                trace = cls(
                    self.current,
                    self.group_id,
                    self.level,
                    thread_bound=self.thread_bound,
                    pages=tuple(self.traces[:2]) if cls is _DMA else None,
                )
                self.traces.append(trace)  # retain partial construction before attachment
                self.stack.callback(trace.close)
                self.stack.enter_context(trace)
            self.trace_pins = tuple(self.traces)
        except BaseException:
            self.failed = True
            self.close()
            raise
        return self

    def close(self):
        try:
            self.stack.close()
        finally:
            self.closed = True

    def __exit__(self, *exc):
        self.close()

    def sample(self):
        check(self.started and not self.closed and not self.failed and len(self.traces) == 4)
        try:
            check(self.scope == (self.current, self.group_id, self.level, self.thread_bound))
            check(tuple(self.traces) == self.trace_pins)
            coverage = self.coverage()
            snapshots = [t._history() for t in self.traces]
            from gpu_platform_agent.runtime_rm_resource_report import assemble

            result = assemble(snapshots)
            check(snapshots == [t._history() for t in self.traces])
            check(coverage == self.coverage())
            return result
        except BaseException:
            self.failed = True  # failure is sticky; no resampling into a later success
            raise

    def coverage(self):
        check(self.started and not self.closed and not self.failed)
        try:
            check(tuple(self.traces) == self.trace_pins and len(self.traces) == 4)
            rows = []
            for trace in self.traces:
                current = trace.coverage()
                check(current == trace.baseline_coverage)
                rows.extend(current)
            check(len(rows) == len({r["link_id"] for r in rows}) == 16)
            check(len({r["program_id"] for r in rows}) == 16)
            return rows
        except BaseException:
            self.failed = True
            raise

    def state(self):
        """Fixed actor mailbox port; no authority/current callback injection."""
        return self.sample()
