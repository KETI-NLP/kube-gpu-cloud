"""Prospective public dma_buf.file identity; no FD/inode join or authority.

Same append-only buffer ordinal, native admission/seal and original import
frame. File pointers are private map keys, never exported. A file release
callback is not backing/fence completion or generic delegation closure.
"""

from gpu_platform_agent import rm_buffer_custody_program as buffer
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODE = "rm-native-file-custody"


class _FileProgram(buffer._BufferProgram):
    safe: int
    objects: int

    files: int
    file_safe: int
    file_event: bool

    def public_file(self):
        e, b = self.emit, self.branch
        e(0x79, dst=3, src=10, off=-16)  # original successful dma_buf pointer
        e(0x07, dst=3, imm=8)  # public BTF-checked dma_buf.file
        self.address(1, -272)
        e(0xB7, dst=2, imm=8)
        e(0x85, imm=113)
        b(0x55, "error", dst=0, imm=0)
        e(0x79, dst=1, src=10, off=-272)
        b(0x15, "error", dst=1, imm=0)
        b(0x35, "error", dst=1, imm=-4095)

    def file_flag(self, before, after):
        saved, self.safe = self.safe, self.file_safe
        self.flag(-208, before, after)
        self.safe = saved

    def born(self):
        super().born()
        self.public_file()
        self.file_flag(0, 3)
        e, b = self.emit, self.branch
        self.lookup(self.files, -272)
        b(0x55, "file-reuse", dst=0, imm=0)
        self.map(self.files)
        self.address(2, -272)
        self.address(3, -216)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        b(0x05, "file-published")
        self.label("file-reuse")
        e(0x7B, dst=10, src=0, off=-280)
        e(0x79, dst=1, src=0, off=0)
        e(0x7B, dst=10, src=1, off=-288)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=255)
        b(0x55, "error", dst=2, imm=27)
        e(0x77, dst=1, imm=8)
        e(0x63, dst=10, src=1, off=-292)
        # Reuse only AFTER BOTH the original file and exporter callbacks.
        for fd in (self.file_safe, self.safe):
            self.lookup(fd, -292)
            b(0x15, "error", dst=0, imm=0)
            e(0x61, dst=1, src=0, off=0)
            b(0x55, "error", dst=1, imm=27)
        e(0x79, dst=3, src=10, off=-280)
        e(0x79, dst=0, src=10, off=-288)
        e(0x79, dst=1, src=10, off=-216)
        self.object_cas()
        self.label("file-published")

    def acquired(self):
        super().acquired()
        e, b = self.emit, self.branch
        e(0x79, dst=1, src=10, off=-216)
        # Unobserved birth remains explicitly unresolved, never late adoption.
        b(0x15, "file-get-done", dst=1, imm=3)
        self.public_file()
        self.lookup(self.files, -272)
        b(0x15, "error", dst=0, imm=0)
        e(0x79, dst=1, src=0, off=0)
        e(0x79, dst=2, src=10, off=-216)
        b(0x5D, "error", dst=1, src=2)
        e(0x77, dst=1, imm=8)
        e(0x63, dst=10, src=1, off=-208)
        self.lookup(self.file_safe, -208)
        b(0x15, "error", dst=0, imm=0)
        e(0x61, dst=1, src=0, off=0)
        b(0x55, "error", dst=1, imm=3)
        self.label("file-get-done")

    def releasing(self, returning):
        if self.file_event:
            if returning:
                self.emit(0x61, dst=1, src=6, off=0)
                self.branch(0x55, "error", dst=1, imm=0)
            objects, safe = self.objects, self.safe
            self.objects, self.safe = self.files, self.file_safe
            self.RELEASE_ARGUMENT_OFFSET = 8  # dma_buf_file_release(inode, file)
            super().releasing(returning)
            self.objects, self.safe = objects, safe
            return
        if not returning:
            e, b = self.emit, self.branch
            e(0x79, dst=1, src=6, off=0)
            e(0x7B, dst=10, src=1, off=-16)
            self.lookup(self.objects, -16)
            b(0x15, "exit", dst=0, imm=0)
            e(0x79, dst=1, src=0, off=0)
            e(0x77, dst=1, imm=8)
            e(0x63, dst=10, src=1, off=-208)
            self.lookup(self.file_safe, -208)
            b(0x15, "error", dst=0, imm=0)
            e(0x61, dst=1, src=0, off=0)
            b(0x55, "error", dst=1, imm=27)
        super().releasing(returning)


def instructions(
    state,
    threads,
    scope,
    native,
    shared,
    imported,
    owner,
    ops,
    event,
    kind,
    *,
    _factory=_FileProgram,
    capacity=256,
):
    check(event in {"birth", "get", "release", "file-release"} and len(shared) == 6)
    fds = (state, threads, *native, *shared, imported)
    check(all(type(f) is int and 0 <= f < 2**31 for f in fds) and len(set(fds)) == len(fds))

    def factory(args):
        p = _factory(args)
        p.files, p.file_safe = shared[4:]
        p.file_event = event == "file-release"
        return p

    return buffer.instructions(
        state,
        threads,
        scope,
        native,
        shared[:4],
        imported,
        owner,
        ops,
        "release" if event == "file-release" else event,
        kind,
        _factory=factory,
        capacity=capacity,
    )
