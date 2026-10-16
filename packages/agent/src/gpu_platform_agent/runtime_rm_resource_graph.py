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
    FUNCTIONS = ()

    def __init__(self, current, group_id, level, *, thread_bound=False, pages=None):
        check(type(self) in {_System, _Contiguous, _DMA, _Import})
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
        self.pages = pages
        self.resource_pins = None
        self.io_pins = None
        super().__init__(current, group_id, level, thread_bound=thread_bound)
        self.CREATE_FUNCTION, self.DESTROY_FUNCTION = self.FUNCTIONS
        self.scope_pin = self._scope()

    def _scope(self):
        return (*super()._scope(), self.MODE, self.FUNCTIONS, self.pages)

    def _fresh(self):
        super()._fresh()
        if self.resource_pins is not None:
            check((self.counter_fd, self.objects_fd, self.history_fd) == self.resource_pins)
            check((self.map_fd, self.threads_fd, *self.resource_pins) == self.io_pins)
        if self.pages is not None:
            for page in self.pages:
                page._fresh()
                check(page.owner == self.owner and page.cpus == self.cpus and not page.closed)

    def extra_maps(self):
        fds = []
        for shape in ((2, 4, 8, 1, 0), (1, 8, 8, LIMIT, 0), (2, 4, 72, LIMIT + 1, 0)):
            fds.append(self._keep(self._bpf(0, struct.pack("=IIIII", *shape))))
        self.counter_fd, self.objects_fd, self.history_fd = self.resource_pins = tuple(fds)
        self.io_pins = (self.map_fd, self.threads_fd, *fds)
        check(len(set((self.map_fd, self.threads_fd, *fds))) == 5)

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
            rm_page_backings=None
            if self.pages is None
            else tuple(p.objects_fd for p in self.pages),
        )

    def _read(self, fd, key, words):
        self._fresh()
        value = c.create_string_buffer(words * 8)
        self._bpf(1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(value), 0))
        self._fresh()
        return struct.unpack("=" + "Q" * words, value.raw)

    def _history(self):
        before = RMOSBlockTrace.sample(self)
        check(before["errors"] == 0 and before["created_entries"] == before["created_returns"])
        count = self._read(self.counter_fd, c.c_uint32(0), 1)[0]
        check(count == before["captured_blocks"] <= LIMIT)
        rows, latest = {}, {}
        for token in range(1, count + 1):
            row = self._read(self.history_fd, c.c_uint32(token), 9)
            pointer, initial, flags, device, quantity, backing, stamp, kind, creator = row
            check(pointer > 0 and initial == token * 16 + 1 and flags in {3, 11, 27})
            check(pointer not in latest or rows[latest[pointer]][2] == 27)
            if self.MODE == "rm_dma":
                check(device > 0 and quantity > 0 and creator == 0 and kind in {0, 1, 2})
                check((stamp == 0) if kind == 0 else backing > 0 and stamp % 16 == 1)
            elif self.MODE == "rm_dmabuf_import":
                check(device > 0 and quantity < 2**31 and creator > 0)
                check(backing == stamp == kind == 0)
            else:
                check(device == quantity == backing == stamp == kind == creator == 0)
            rows[token], latest[pointer] = row, token
        master, previous = {}, None
        while True:
            key = self._next_key(previous)
            if key is None:
                break
            check(key not in master and len(master) < LIMIT)
            master[key] = self._read(self.objects_fd, c.c_uint64(key), 1)[0]
            previous = key
        check(set(master) == set(latest))
        for pointer, token in latest.items():
            row = rows[token]
            check(master[pointer] == row[1] + {3: 0, 11: 1, 27: 2}[row[2]])
        check(sum(r[2] in {11, 27} for r in rows.values()) == before["destroy_entries"])
        check(sum(r[2] == 27 for r in rows.values()) == before["destroy_returns"])
        check(count == self._read(self.counter_fd, c.c_uint32(0), 1)[0])
        check(before == RMOSBlockTrace.sample(self))
        return before, rows, latest

    def sample(self):
        before, rows, latest = self._history()
        return {
            **before,
            "profile": "runtime-target-typed-resource-generations/v1",
            "resource_kind": self.MODE,
            "retained_generations": len(rows),
            "reused_generations": len(rows) - len(latest),
            "positive_free_returns": before["destroy_returns"],
            "whole_GPU_return_verified": False,
        }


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


class RMResourceGraphTrace:
    """Single-start, reverse-close composite; no fresh observer after a failure."""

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
            pages = [s[1] for s in snapshots[:2]]
            edges = complete = unresolved = 0
            for row in snapshots[2][1].values():
                if row[7] == 0:
                    unresolved += 1
                    continue
                backing = pages[row[7] - 1].get(row[6] >> 4)
                check(backing is not None and backing[:2] == (row[5], row[6]))
                edges += 1
                complete += row[2] == backing[2] == 27
            # Read all original maps again: no count-only or newly discovered pointer join.
            resources = [t.sample() for t in self.traces]
            check(snapshots == [t._history() for t in self.traces])
            check(coverage == self.coverage())
            return dict(
                profile="runtime-target-typed-resource-graph/v1",
                resources=resources,
                prospective_page_DMA_edges=edges,
                positive_unmap_and_same_generation_page_free=complete,
                unresolved_or_preexisting_DMA_inputs=unresolved,
                exporter_peer_pool_firmware_completeness_verified=False,
                whole_GPU_or_fence_or_accounting_or_execution_authority=False,
            )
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
