"""Explicit native OR original observed task origin, never a late native join.

Only pages have task origins. The original native branch remains exact; a
task branch requires the SAME already-observed task/birth at entry AND return.
Tagged task ordinals are disjoint from native1..1024 and never imply ownership
of a user's workload, whole GPU coverage, physical return or accounting.
"""

from gpu_platform_agent.rm_page_guard_program import _NativePageGuardProgram
from gpu_platform_agent.rm_task_generations_program import current_task

TASK_BASE = 1024


class _TaskPageProgram(_NativePageGuardProgram):
    def __init__(self, binding, fd, kind, objects_fd, tasks):
        super().__init__(binding, fd, kind, objects_fd)
        self.tasks = tasks

    def invocation(self, *, entry, memory_class=None):
        e, b = self.emit, self.branch
        self.guard("error")
        if not entry:
            e(0x79, dst=1, src=9, off=72)
            b(0x35, "task-origin", dst=1, imm=TASK_BASE + 1)
        else:
            e(0x85, imm=14)
            e(0x7B, dst=10, src=0, off=-280)
            self.map(self.native_active)
            self.address(2, -280)
            e(0x85, imm=1)
            b(0x15, "task-origin", dst=0, imm=0)
        # Never reinterpret a failed original native binding as task origin.
        super().invocation(entry=entry, memory_class=memory_class)
        b(0x05, "origin-done")
        self.label("task-origin")
        current_task(self, self.tasks, stack=-336, incarnations=True, missing="error")
        e(0x61, dst=1, src=10, off=-336)
        e(0x07, dst=1, imm=TASK_BASE)
        if entry:
            e(0x7B, dst=10, src=1, off=-56)
            e(0x79, dst=2, src=10, off=-360)
            e(0x7B, dst=10, src=2, off=-48)
            e(0x79, dst=2, src=10, off=-376)
            e(0x7B, dst=10, src=2, off=-40)
        else:
            e(0x79, dst=2, src=9, off=72)
            b(0x5D, "error", dst=1, src=2)
            for saved, original in ((-360, 80), (-376, 88)):
                e(0x79, dst=1, src=10, off=saved)
                e(0x79, dst=2, src=9, off=original)
                b(0x5D, "error", dst=1, src=2)
        # Both ends of a task-origin operation stay outside a native window.
        # In particular, a later call must not retroactively adopt this entry.
        e(0x79, dst=1, src=10, off=-376)
        e(0x7B, dst=10, src=1, off=-280)
        self.map(self.native_active)
        self.address(2, -280)
        e(0x85, imm=1)
        b(0x55, "error", dst=0, imm=0)
        self.guard("error")
        self.label("origin-done")
