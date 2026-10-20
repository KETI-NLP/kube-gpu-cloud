"""Typed public-resource generations and prospective page-to-DMA edges.

Only owned metadata is read/CASed. A DMA edge captures the page's live stamp
at map ENTRY and rechecks that SAME stamp at map RETURN. No late address join,
private driver fields, erased generations, adoption or GPU-return authority.
"""

from typing import cast

from gpu_platform_agent.runtime_rm_retirement_program import _OS, _Lifecycle
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _Program


class _Resource(_Lifecycle, _Program):
    backings: tuple[int, ...] | None
    dma: bool
    imported: bool
    sgt: bool

    def entry_frame(self, frame):
        for offset in range(16, 72, 8):
            self.emit(0x7A, dst=10, off=frame + offset, imm=0)
        if self.kind.startswith("destroy"):
            self.emit(0x79, dst=1, src=10, off=-200)
            self.emit(0x7B, dst=10, src=1, off=frame + 48)

    def backing_frame(self, frame):
        e, b = self.emit, self.branch
        e(0x79, dst=1, src=10, off=frame + 32)
        e(0x7B, dst=10, src=1, off=-256)
        # The public compiler checked backing presence for DMA/SGT before
        # constructing this program; other profiles never call this callback.
        for index, fd in enumerate(cast(tuple[int, ...], self.backings), 3 if self.sgt else 1):
            done = "backing-entry-done-" + str(index)
            self.map(fd)
            self.address(2, -256)
            e(0x85, imm=1)
            b(0x15, done, dst=0, imm=0)
            e(0x79, dst=1, src=0, off=0)
            e(0xBF, dst=2, src=1)
            e(0x57, dst=2, imm=15)
            b(0x55, done, dst=2, imm=1)  # retired/preexisting is NOT a live edge
            e(0x79, dst=2, src=10, off=frame + 64)
            b(0x55, "error", dst=2, imm=0)  # ambiguous typed ownership
            e(0x7B, dst=10, src=1, off=frame + 56)
            e(0x7A, dst=10, off=frame + 64, imm=index)
            self.label(done)

    def check_backing(self):
        e, b = self.emit, self.branch
        e(0x79, dst=1, src=9, off=32)
        e(0x7B, dst=10, src=1, off=-256)
        e(0x79, dst=1, src=9, off=64)
        b(0x15, "backing-checked", dst=1, imm=0)  # never discover a later generation
        for index, fd in enumerate(cast(tuple[int, ...], self.backings), 3 if self.sgt else 1):
            done = "backing-return-done-" + str(index)
            b(0x55, done, dst=1, imm=index)
            self.map(fd)
            self.address(2, -256)
            e(0x85, imm=1)
            b(0x15, "error", dst=0, imm=0)
            e(0x79, dst=1, src=0, off=0)
            e(0x79, dst=2, src=9, off=56)
            b(0x5D, "error", dst=1, src=2)
            b(0x05, "backing-checked")
            self.label(done)
        b(0x05, "error")
        self.label("backing-checked")

    def link_value(self, value):
        e, b = self.emit, self.branch
        if self.dma or self.sgt:
            self.check_backing()
        e(0x62, dst=10, off=-192, imm=0)
        self.map(self.counter)
        self.address(2, -192)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=0, src=1, off=0, imm=1)
        b(0x35, "error", dst=1, imm=1024)
        e(0x07, dst=1, imm=1)
        e(0x63, dst=10, src=1, off=-208)
        e(0x67, dst=1, imm=4)
        e(0x47, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=value)
        self.map(self.history_fd)
        self.address(2, -208)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        self.flags(0, 1)  # reserves a new immutable row; failures are never cleared
        e(0x7B, dst=3, src=8, off=0)
        e(0x79, dst=1, src=10, off=value)
        e(0x7B, dst=3, src=1, off=8)
        for off in range(24, 72, 8):
            e(0x7A, dst=3, off=off, imm=0)
        if self.dma or self.imported or self.sgt:
            for source, destination in ((16, 24), (24, 32)):
                e(0x79, dst=1, src=9, off=source)
                e(0x7B, dst=3, src=1, off=destination)
        if self.dma or self.sgt:
            for source, destination in ((32, 40), (56, 48), (64, 56)):
                e(0x79, dst=1, src=9, off=source)
                e(0x7B, dst=3, src=1, off=destination)
        if self.imported:
            e(0xBF, dst=4, src=3)  # helper clobbers R1..R5, preserve map value via stack
            e(0x7B, dst=10, src=4, off=-264)
            e(0x85, imm=14)
            e(0x79, dst=3, src=10, off=-264)
            e(0x7B, dst=3, src=0, off=64)
        e(0x79, dst=1, src=10, off=value)
        e(0x7B, dst=9, src=1, off=16)  # publication uses the original frame's new stamp

    publish = _OS.publish

    def after_publish(self):
        pass

    def extra_destroy_count(self, offset):
        pass

    def dma_identity(self):
        # Match the existing compiler's public device/count comparison offsets.
        self.history()
        self.emit(0x07, dst=0, imm=16)

    def finish_destroy(self):
        # Same generation CAS as OS/RW; our larger typed entry frame uses +48.
        e, b = self.emit, self.branch
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        e(0x7B, dst=10, src=0, off=-240)
        e(0x79, dst=1, src=9, off=48)
        e(0x7B, dst=10, src=1, off=-216)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=15)
        b(0x55, "error", dst=2, imm=2)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-200)
        self.master_CAS(-216, -200)
        self.history()
        self.flags(11, 27)


def resource_program(
    generation,
    backings,
    kind,
    dma,
    imported,
    *,
    sgt=False,
    native_invocation=None,
    native_graph=None,
    error_sites=None,
    native_page_sites=False,
    page_tasks=None,
):
    p: _Resource
    if native_graph is not None:
        from gpu_platform_agent.rm_native_graph_program import _GraphResource

        if error_sites is None:
            p = _GraphResource(native_graph)
        else:
            from gpu_platform_agent.rm_page_guard_program import (
                _NativePageGuardProgram,
                _PageGuardProgram,
            )

            if page_tasks is None:
                cls = _NativePageGuardProgram if native_page_sites else _PageGuardProgram
                p = cls(native_graph, error_sites, kind, generation[1])
            else:
                from gpu_platform_agent.rm_task_page_program import _TaskPageProgram

                p = _TaskPageProgram(native_graph, error_sites, kind, generation[1], page_tasks)
    elif native_invocation is None:
        p = _Resource()
    else:
        from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram

        p = _BoundImportProgram(native_invocation)
    p.counter, p.objects_fd, p.history_fd = generation
    p.backings, p.kind, p.dma, p.imported, p.rw = backings, kind, dma, imported, False
    p.sgt = sgt
    return p
