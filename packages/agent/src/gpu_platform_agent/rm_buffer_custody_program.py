"""Public DMA-BUF birth/get/release, SAME original import frame and seal.

Opaque return pointers remain private. No file/private driver layout reads,
FD-number joins, adoption, eviction, physical/end/fence or accounting authority.
"""

from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODE = "rm-native-buffer-custody"
LIMIT = 1024


class _BufferProgram(_BoundImportProgram):
    RELEASE_ARGUMENT_OFFSET = 0
    safe: int
    objects: int
    gets: int
    import_threads: int

    def select_actor(self, owner):
        self.constant(1, owner)
        self.branch(0x5D, "exit", dst=0, src=1)

    def actor_frame(self):
        pass

    def actor_return(self):
        pass

    def lookup(self, fd, slot):
        self.map(fd)
        self.address(2, slot)
        self.emit(0x85, imm=1)

    def flag(self, ordinal_slot, before, after):
        self.lookup(self.safe, ordinal_slot)
        self.branch(0x15, "error", dst=0, imm=0)
        self.emit(0xBF, dst=3, src=0)
        self.emit(0xB7, imm=before)
        self.emit(0xB7, dst=1, imm=after)
        self.emit(0xC3, dst=3, src=1, imm=0xF1)
        self.branch(0x55, "error", dst=0, imm=before)

    def object_cas(self):
        # R3 original map value; R0 original stamp; R1 desired. No retry.
        self.emit(0x7B, dst=10, src=0, off=-224)
        self.emit(0xDB, dst=3, src=1, imm=0xF1)
        self.emit(0x79, dst=2, src=10, off=-224)
        self.branch(0x5D, "error", dst=0, src=2)

    def import_frame(self, returning):
        e, b = self.emit, self.branch
        e(0x79, dst=1, src=10, off=-8)
        self.constant(2, 1 << 63)
        e(0x4F, dst=1, src=2)
        e(0x7B, dst=10, src=1, off=-24)
        self.lookup(self.import_threads, -24)
        b(0x15, "exit" if not returning else "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        e(0x79, dst=1, src=8, off=8)
        b(0x55, "error", dst=1, imm=1)
        for original, saved in ((24, 0), (72, 16), (80, 24), (88, 32)):
            e(0x79, dst=1, src=8, off=original)
            if returning or saved == 0:
                e(0x79, dst=2, src=9 if returning else 10, off=saved if returning else -128)
                b(0x5D, "error", dst=1, src=2)
            else:
                e(0x7B, dst=10, src=1, off=-128 + saved)
        # The original typed frame itself must STILL name the same active native
        # slot/arg-copy/worker/class. Reuse the original admission contract.
        e(0x7B, dst=10, src=9, off=-240)
        e(0xBF, dst=9, src=8)
        self.invocation(entry=False)
        e(0x79, dst=9, src=10, off=-240)

    def born(self):
        e, b = self.emit, self.branch
        e(0x79, dst=8, src=6, off=0)
        b(0x15, "error", dst=8, imm=0)
        b(0x35, "error", dst=8, imm=-4095)
        e(0x7B, dst=10, src=8, off=-16)
        self.lookup(self.counter, -192)
        b(0x15, "error", dst=0, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=0, src=1, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x07, dst=1, imm=1)
        e(0x63, dst=10, src=1, off=-208)
        e(0x67, dst=1, imm=8)
        e(0x47, dst=1, imm=3)
        e(0x7B, dst=10, src=1, off=-216)
        self.flag(-208, 0, 3)
        self.lookup(self.objects, -16)
        b(0x55, "reuse", dst=0, imm=0)
        self.map(self.objects)
        self.address(2, -16)
        self.address(3, -216)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        b(0x05, "object-published")
        self.label("reuse")
        e(0x7B, dst=10, src=0, off=-248)
        e(0x79, dst=1, src=0, off=0)
        e(0x7B, dst=10, src=1, off=-256)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=255)
        b(0x55, "error", dst=2, imm=27)
        e(0x77, dst=1, imm=8)
        e(0x63, dst=10, src=1, off=-260)
        self.lookup(self.safe, -260)
        b(0x15, "error", dst=0, imm=0)
        e(0x61, dst=1, src=0, off=0)
        b(0x55, "error", dst=1, imm=27)
        e(0x79, dst=3, src=10, off=-248)
        e(0x79, dst=0, src=10, off=-256)
        e(0x79, dst=1, src=10, off=-216)
        self.object_cas()
        self.label("object-published")
        self.increment(8)

    def releasing(self, returning):
        e, b = self.emit, self.branch
        e(
            0x79,
            dst=8,
            src=9 if returning else 6,
            off=0 if returning else self.RELEASE_ARGUMENT_OFFSET,
        )
        e(0x7B, dst=10, src=8, off=-16)
        self.lookup(self.objects, -16)
        b(0x15, "error" if returning else "exit", dst=0, imm=0)
        e(0x7B, dst=10, src=0, off=-248)
        e(0x79, dst=1, src=0, off=0)
        e(0x7B, dst=10, src=1, off=-256)
        if returning:
            e(0x79, dst=2, src=9, off=16)
            b(0x5D, "error", dst=1, src=2)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=255)
        b(0x55, "error", dst=2, imm=11 if returning else 3)
        e(0x77, dst=1, imm=8)
        e(0x63, dst=10, src=1, off=-208)
        self.flag(-208, 11 if returning else 3, 27 if returning else 11)
        e(0x79, dst=3, src=10, off=-248)
        e(0x79, dst=0, src=10, off=-256)
        e(0xBF, dst=1, src=0)
        e(0x57, dst=1, imm=-256)
        e(0x47, dst=1, imm=27 if returning else 11)
        if not returning:
            e(0x7B, dst=10, src=8, off=-128)
            e(0x7B, dst=10, src=1, off=-112)
        self.object_cas()

    def acquired(self):
        e, b = self.emit, self.branch
        self.import_frame(True)
        e(0x79, dst=8, src=6, off=0)
        b(0x15, "error", dst=8, imm=0)
        b(0x35, "error", dst=8, imm=-4095)
        e(0x7B, dst=10, src=8, off=-16)
        e(0x7A, dst=10, off=-216, imm=3)  # completed, unobserved birth is explicit0
        self.lookup(self.objects, -16)
        b(0x15, "unobserved-birth", dst=0, imm=0)
        e(0x79, dst=1, src=0, off=0)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=255)
        b(0x55, "error", dst=2, imm=3)
        e(0x7B, dst=10, src=1, off=-216)
        self.label("unobserved-birth")
        e(0x79, dst=1, src=9, off=16)
        e(0x07, dst=1, imm=-1)
        b(0x35, "error", dst=1, imm=self.NATIVE_CAPACITY)
        e(0x63, dst=10, src=1, off=-208)
        self.lookup(self.gets, -208)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=3, src=0)
        e(0xB7, imm=0)
        e(0x79, dst=1, src=10, off=-216)
        e(0xDB, dst=3, src=1, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)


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
    _factory=_BufferProgram,
    capacity=256,
):
    check(type(capacity) is int and capacity in {256, 1024})
    check(event in {"birth", "get", "release"} and kind in {"entry", "return"})
    check(type(owner) is int and 0 < owner < 2**63)
    fds = (state, threads, *native, *shared, imported)
    check(all(type(f) is int and 0 <= f < 2**31 for f in fds) and len(set(fds)) == len(fds))
    check(type(ops) is int and 2**32 <= ops < 2**64)
    p = _factory((scope, *native, shared[2]))
    p.NATIVE_CAPACITY = capacity
    p.counter, p.objects, p.safe, p.gets = shared
    p.import_threads = imported
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    p.callback_init()
    e(0x62, dst=10, off=-4, imm=0)
    e(0x62, dst=10, off=-192, imm=0)
    p.lookup(state, -4)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    p.admit()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-8)
    if event != "release":
        p.select_actor(owner)
        e(0xB7, dst=1, imm=scope.level)
        e(0x85, imm=123)
        p.constant(1, scope.group_id)
        b(0x5D, "error", dst=0, src=1)
    p.lookup(threads, -8)
    e(0xBF, dst=9, src=0)
    if kind == "entry":
        b(0x55, "error", dst=9, imm=0)  # no shared nested frame
        for off in range(-128, -80, 8):
            e(0x7A, dst=10, off=off, imm=0)
        if event == "birth":
            e(0x79, dst=8, src=6, off=0)
            b(0x15, "error", dst=8, imm=0)
            e(0xBF, dst=3, src=8)
            e(0x07, dst=3, imm=16)  # public export_info.ops only, fixed BTF checked
            p.address(1, -128)
            e(0xB7, dst=2, imm=8)
            e(0x85, imm=113)
            b(0x55, "error", dst=0, imm=0)
            e(0x79, dst=1, src=10, off=-128)
            p.constant(2, ops)
            b(0x5D, "exit", dst=1, src=2)
        elif event == "get":
            e(0x61, dst=1, src=6, off=0)
            b(0x35, "error", dst=1, imm=2**31 - 1)
            e(0x7B, dst=10, src=1, off=-128)
            p.import_frame(False)
        else:
            p.releasing(False)
        if event != "release":
            p.actor_frame()
        e(0x7A, dst=10, off=-120, imm=1)
        p.map(threads)
        p.address(2, -8)
        p.address(3, -128)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        p.increment(16)
    else:
        b(0x15, "exit", dst=9, imm=0)
        e(0x79, dst=1, src=9, off=8)
        b(0x55, "error", dst=1, imm=1)
        if event != "release":
            p.actor_return()
        if event == "birth":
            p.born()
        elif event == "get":
            p.acquired()
        else:
            p.releasing(True)
        p.increment(24)
        p.map(threads)
        p.address(2, -8)
        e(0x85, imm=3)
        b(0x55, "error", dst=0, imm=0)
    b(0x05, "exit")
    return p.finish()
