"""Closed map-free public task/VMA readers; pointers stay in stack scratch.

VMA's mm count is read ONLY under the iterator's held mm reference/mmap lock.
Never dereference task->files or task->mm; task pointers are equality flags.
"""

import struct
from dataclasses import astuple

from gpu_platform_agent.runtime_task_file_layout import TaskCoverageLayout, TaskVMALayout, check

TASK_MAGIC = 0x32544B5047
VMA_MAGIC = 0x314D564B5047
TASK_RECORD = struct.Struct("<12Q")
VMA_RECORD = struct.Struct("<14Q")


class _Code:
    def __init__(self, size, magic, scratch, endpoint):
        self.rows, self.branches, self.labels = [], [], {}
        self.size = size
        self.emit(0xBF, 6, 1)
        for offset in range(-scratch, 0, 8):
            self.emit(0x7A, 10, off=offset)
        self.emit(0x18, imm=(magic & 0xFFFFFFFF) - (2**32 if magic & 2**31 else 0))
        self.emit(0, imm=magic >> 32)
        self.emit(0x7B, 10, 0, -size)
        self.emit(0x7A, 10, off=-size + 8, imm=1)
        self.emit(0x79, 2, 6)
        self.emit(0x79, 7, 2)
        for offset in (8, 16):
            self.emit(0x79, 0, 2, offset)
            self.emit(0x7B, 10, 0, -size + 8 + offset)
        self.emit(0x79, 8, 6, 8)
        self.emit(0x79, 9, 6, endpoint)
        self.jump(0x15, 9, "end")
        self.jump(0x15, 8, "error")

    def emit(self, op, dst=0, src=0, off=0, imm=0):
        self.rows.append((op, dst, src, off, imm))

    def jump(self, op, dst, label, src=0):
        self.branches.append((len(self.rows), label))
        self.emit(op, dst, src)

    def label(self, name):
        check(name not in self.labels)
        self.labels[name] = len(self.rows)

    def read(self, source, field, width, dest):
        self.emit(0xBF, 1, 10)
        self.emit(0x07, 1, imm=dest)
        self.emit(0xB7, 2, imm=width)
        self.emit(0xBF, 3, source)
        self.emit(0x07, 3, imm=field)
        self.emit(0x85, imm=113)
        self.jump(0x55, 0, "error")

    def task(self, layout):
        for field, width, offset in (
            (layout.task_tgid, 4, 32),
            (layout.task_pid, 4, 40),
            (layout.task_birth, 8, 48),
        ):
            self.read(8, field, width, -self.size + offset)

    def finish(self):
        self.jump(0x05, 0, "write")
        self.label("end")
        self.emit(0x7A, 10, off=-self.size + 8, imm=2)
        self.jump(0x05, 0, "write")
        self.label("error")
        self.emit(0x7A, 10, off=-self.size + 8, imm=3)
        self.label("write")
        self.emit(0xBF, 1, 7)
        self.emit(0xBF, 2, 10)
        self.emit(0x07, 2, imm=-self.size)
        self.emit(0xB7, 3, imm=self.size)
        self.emit(0x85, imm=127)
        self.emit(0xB7, 0)
        self.emit(0x95)
        for index, label in self.branches:
            op, dst, src, _, imm = self.rows[index]
            off = self.labels[label] - index - 1
            check(0 <= off <= 32767)
            self.rows[index] = op, dst, src, off, imm
        return b"".join(
            struct.pack("<BBhi", op, dst | src << 4, off, imm)
            for op, dst, src, off, imm in self.rows
        )


def task_coverage_program(layout):
    check(type(layout) is TaskCoverageLayout)
    check(all(type(v) is int and 0 <= v <= 32767 for v in astuple(layout)[1:]))
    code = _Code(96, TASK_MAGIC, 120, 8)
    code.task(layout)
    for field, scratch, dest, name in (
        (layout.task_files, -104, -40, "files"),
        (layout.task_mm, -112, -24, "mm"),
    ):
        code.read(8, field, 8, scratch)
        code.emit(0x79, 9, 10, scratch)
        code.jump(0x15, 9, name + "-null")
        code.emit(0x7A, 10, off=dest, imm=1)
        code.label(name + "-null")
    for field, scratch, dest, name in (
        (layout.task_files, -104, -32, "files"),
        (layout.task_mm, -112, -16, "mm"),
    ):
        code.read(8, layout.task_leader, 8, -120)
        code.emit(0x79, 9, 10, -120)
        code.jump(0x15, 9, "error")
        code.read(9, field, 8, -120)
        code.emit(0x79, 9, 10, -120)
        code.emit(0x79, 0, 10, scratch)
        code.jump(0x5D, 9, name + "-private", src=0)
        code.emit(0x7A, 10, off=dest, imm=1)
        code.label(name + "-private")
    return code.finish()


def vma_program(layout):
    check(type(layout) is TaskVMALayout)
    check(all(type(v) is int and 0 <= v <= 32767 for v in astuple(layout)[1:]))
    code = _Code(112, VMA_MAGIC, 136, 16)
    code.task(layout)
    code.read(9, layout.vma_start, 8, -56)
    code.read(9, layout.vma_end, 8, -48)
    code.read(9, layout.vma_mm, 8, -136)
    code.emit(0x79, 8, 10, -136)
    code.jump(0x15, 8, "error")
    code.read(8, layout.mm_count, 4, -8)
    code.read(9, layout.vma_file, 8, -120)
    code.emit(0x79, 9, 10, -120)
    code.jump(0x15, 9, "write")  # Positive anonymous VMA, not an omitted row.
    code.read(9, layout.file_inode, 8, -128)
    code.emit(0x79, 9, 10, -128)
    code.jump(0x15, 9, "error")
    code.read(9, layout.inode_number, 8, -32)
    code.read(9, layout.inode_mode, 2, -24)
    code.read(9, layout.inode_rdev, 4, -16)
    code.read(9, layout.inode_superblock, 8, -128)
    code.emit(0x79, 9, 10, -128)
    code.jump(0x15, 9, "error")
    code.read(9, layout.superblock_device, 4, -40)
    return code.finish()
