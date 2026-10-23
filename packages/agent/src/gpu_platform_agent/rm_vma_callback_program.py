"""Paired public VMA open/close observations under the SAME native seal.

An open callback is a new unparented observation, NOT a guessed clone/backing
identity. Close return selects its original stamp, never a reused VMA address.
Only public VMA/file fields are read; no private allocation is dereferenced.
Local builder only: no loader, wire profile, source or physical/accountant gate.
"""

import struct

from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram, validate
from gpu_platform_agent.runtime_rm_cleanup_probe import check

LIMIT, OPEN_BASE = 64, 65536
SYMBOLS = {"open": b"nvidia_vma_open\0", "close": b"nvidia_vma_release\0"}
SHAPES = ((1, 8, 88, LIMIT, 0), (2, 4, 32, 1, 0), (2, 4, 32, LIMIT, 0))
JOINT_SHAPES = ((1, 8, 88, LIMIT, 0), (2, 4, 96, 1, 0), (2, 4, 32, LIMIT, 0))


class _VMAProgram(_BoundImportProgram):
    def lookup(self, fd, key):
        self.map(fd)
        self.address(2, key)
        self.emit(0x85, imm=1)

    def read(self, base, offset, destination):
        e = self.emit
        e(0x79, dst=3, src=10, off=base)
        e(0x07, dst=3, imm=offset)
        self.address(1, destination)
        e(0xB7, dst=2, imm=8)
        e(0x85, imm=113)
        self.branch(0x55, "error", dst=0, imm=0)

    def pointer(self, register):
        self.branch(0x15, "error", dst=register, imm=0)
        self.emit(0xBF, dst=1, src=register)
        self.emit(0x57, dst=1, imm=7)
        self.branch(0x55, "error", dst=1, imm=0)

    def same(self, left, right):
        self.emit(0x79, dst=1, src=10, off=left)
        self.emit(0x79, dst=2, src=10, off=right)
        self.branch(0x5D, "error", dst=1, src=2)

    def match(self, *, identity=True, skip_mm=False):
        # r8 is the ORIGINAL private map slot; whole stamp is CASed separately.
        for offset in range(8, 64 if identity else 56, 8):
            if skip_mm and offset == 16:
                continue
            self.emit(0x79, dst=1, src=8, off=offset)
            self.emit(0x79, dst=2, src=10, off=-208 + offset)
            self.branch(0x5D, "error", dst=1, src=2)

    def stamp(self, expected, desired):
        self.guard("error")
        self.emit(0x79, dst=0, src=10, off=-208)
        self.emit(0xBF, dst=1, src=0)
        self.emit(0x07, dst=1, imm=desired - expected)
        self.emit(0x7B, dst=10, src=1, off=-24)
        self.emit(0xDB, dst=8, src=1, imm=0xF1)
        self.emit(0x79, dst=2, src=10, off=-208)
        self.branch(0x5D, "error", dst=0, src=2)
        self.emit(0x79, dst=1, src=10, off=-24)
        self.emit(0x7B, dst=10, src=1, off=-208)

    def original_file(self, objects):
        self.lookup(objects, -184)
        self.branch(0x15, "error", dst=0, imm=0)
        self.emit(0xBF, dst=8, src=0)
        self.emit(0x79, dst=1, src=8, off=8)
        self.emit(0x79, dst=2, src=10, off=-200)
        self.branch(0x5D, "error", dst=1, src=2)
        self.guard("error")
        self.emit(0x79, dst=0, src=10, off=-176)
        self.emit(0xBF, dst=1, src=0)
        self.emit(0xDB, dst=8, src=1, imm=0xF1)
        self.emit(0x79, dst=2, src=10, off=-176)
        self.branch(0x5D, "error", dst=0, src=2)

    def finish(self):
        e, b = self.emit, self.branch
        b(0x05, "exit")
        self.label("error")
        e(0x79, dst=4, src=10, off=-304)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=4, src=1, off=48, imm=0x40)
        self.label("exit")
        e(0x79, dst=1, src=10, off=-312)
        b(0x15, "done", dst=1, imm=0)
        e(0x79, dst=4, src=10, off=-304)
        e(0xB7, dst=1, imm=-1)
        e(0xDB, dst=4, src=1, off=32)
        self.label("done")
        e(0xB7, imm=0)
        e(0x95)
        for i, label, op, dst, src, imm in self.branches:
            self.code[i] = struct.pack("=BBhi", op, dst | src << 4, self.labels[label] - i - 1, imm)
        check(len(self.code) < 1024)
        return b"".join(self.code)


def instructions(
    threads,
    counters,
    rows,
    mappings,
    scope,
    native,
    files,
    bindings,
    event,
    returning,
    *,
    joint=False,
    duplicate_rows=None,
):
    check(type(event) is str and event in SYMBOLS and type(returning) is bool)
    check(type(native) is type(files) is tuple and len(native) == len(files) == 3)
    check(type(joint) is bool and (duplicate_rows is not None if joint else duplicate_rows is None))
    validate(
        (scope, *native, bindings),
        (threads, counters, rows, mappings, *files, *((duplicate_rows,) if joint else ())),
    )
    if joint:
        from gpu_platform_agent.rm_vma_dup_program import DUP_BASE

    unbound = 3 if joint else 2
    p = _VMAProgram((scope, *native, bindings))
    e, b = p.emit, p.branch
    kind = 1 if event == "open" else 2
    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.callback_init()
    p.admit()
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    p.lookup(counters, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    p.lookup(threads, -16)
    if returning:
        b(0x15, "exit", dst=0, imm=0)
        for offset in range(0, 88, 8):
            e(0x79, dst=1, src=0, off=offset)
            e(0x7B, dst=10, src=1, off=-224 + offset)
        e(0x79, dst=1, src=10, off=-144)
        b(0x55, "error", dst=1, imm=kind)
    else:
        b(0x55, "error", dst=0, imm=0)  # nested mixed callbacks cannot steal a frame
        e(0x79, dst=3, src=6)
        p.pointer(3)
        e(0x7B, dst=10, src=3, off=-216)
        for offset, saved in ((88, -200), (16, -192), (72, -168), (96, -160)):
            p.read(-216, offset, saved)
        for saved in (-200, -192):
            e(0x79, dst=3, src=10, off=saved)
            p.pointer(3)
        # Recognize an ORIGINAL mapping before following vm_file. Otherwise a
        # changed file/private pointer could turn a known close into "foreign"
        # and silently hide loss of its original identity.
        e(0x7A, dst=10, off=-40, imm=0)
        p.lookup(mappings, -216)
        b(0x15, "public-mapping-checked", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        e(0x61, dst=1, src=8)
        b(0x15, "public-mapping-checked", dst=1, imm=27)
        if event == "open":
            if joint:
                b(0x55, "error", dst=1, imm=5)
                e(0x79, dst=1, src=8, off=56)
                b(0x55, "error", dst=1, imm=2)
                e(0x79, dst=1, src=8, off=16)
                b(0x55, "error", dst=1, imm=0)
                for offset in (8, 40, 48):
                    e(0x79, dst=1, src=8, off=offset)
                    e(0x79, dst=2, src=10, off=-208 + offset)
                    b(0x5D, "error", dst=1, src=2)
                e(0x7A, dst=10, off=-40, imm=2)
            else:
                b(0x05, "error")
        else:
            b(0x55, "error", dst=1, imm=3)
            for offset in (8, 16, 40, 48):
                e(0x79, dst=1, src=8, off=offset)
                e(0x79, dst=2, src=10, off=-208 + offset)
                b(0x5D, "error", dst=1, src=2)
            e(0x7A, dst=10, off=-40, imm=1)
        p.label("public-mapping-checked")
        p.read(-200, 24, -184)
        p.lookup(files[0], -184)
        b(0x15, "unobserved-file", dst=0, imm=0)
        e(0x61, dst=1, src=0)
        b(0x15, "unobserved-file", dst=1, imm=27)
        b(0x55, "error", dst=1, imm=3)
        e(0x79, dst=1, src=0)
        e(0x7B, dst=10, src=1, off=-176)
        e(0x79, dst=1, src=0, off=8)
        e(0x79, dst=2, src=10, off=-200)
        b(0x5D, "error", dst=1, src=2)
        p.lookup(mappings, -216)
        e(0xBF, dst=8, src=0)
        if event == "open":
            if joint:
                e(0x79, dst=1, src=10, off=-40)
                b(0x55, "independent-open", dst=1, imm=2)
                b(0x15, "error", dst=8, imm=0)
                e(0x61, dst=1, src=8)
                b(0x55, "error", dst=1, imm=5)
                e(0x79, dst=1, src=8)
                e(0x7B, dst=10, src=1, off=-208)
                e(0x7A, dst=10, off=-152, imm=2)
                p.match(skip_mm=True)
                e(0x79, dst=1, src=8, off=16)
                b(0x55, "error", dst=1, imm=0)
                e(0x79, dst=1, src=10, off=-208)
                e(0x77, dst=1, imm=32)
                e(0x07, dst=1, imm=-DUP_BASE - 1)
                b(0x35, "error", dst=1, imm=LIMIT)
                e(0x63, dst=10, src=1, off=-56)
                p.lookup(duplicate_rows, -56)
                b(0x15, "error", dst=0, imm=0)
                for offset, value in ((4, 3), (24, 2)):
                    e(0x61, dst=1, src=0, off=offset)
                    b(0x55, "error", dst=1, imm=value)
                e(0x61, dst=1, src=0)
                e(0x79, dst=2, src=10, off=-176)
                e(0x77, dst=2, imm=32)
                b(0x5D, "error", dst=1, src=2)
                b(0x05, "open-origin-selected")
                p.label("independent-open")
            b(0x15, "available", dst=8, imm=0)
            e(0x61, dst=1, src=8)
            b(0x55, "error", dst=1, imm=27)
            p.label("available")
            e(0x7A, dst=10, off=-152, imm=1)  # independent open; no parent guessed
            if joint:
                p.label("open-origin-selected")
        else:
            e(0x7A, dst=10, off=-208, imm=0)
            e(0x7A, dst=10, off=-152, imm=unbound)  # unknown close stays unbound
            b(0x15, "selected", dst=8, imm=0)
            e(0x61, dst=1, src=8)
            b(0x15, "selected", dst=1, imm=27)
            b(0x55, "error", dst=1, imm=3)
            e(0x79, dst=1, src=8)
            e(0x7B, dst=10, src=1, off=-208)
            p.match(identity=False)
            e(0x79, dst=1, src=8, off=56)
            b(0x25, "error", dst=1, imm=2 if joint else 1)
            e(0x7B, dst=10, src=1, off=-152)
            p.label("selected")
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=7, src=1, imm=1)
        b(0x35, "error", dst=1, imm=LIMIT)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-224)
        e(0x7A, dst=10, off=-144, imm=kind)

    e(0x79, dst=1, src=10, off=-224)
    e(0x07, dst=1, imm=-1)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    p.lookup(rows, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    e(0x79, dst=1, src=10, off=-176)
    e(0x77, dst=1, imm=32)
    b(0x15, "error", dst=1, imm=0)
    b(0x25, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-64)
    if not returning:
        p.original_file(files[0])
        if event == "open":
            if joint:
                e(0x79, dst=1, src=10, off=-152)
                b(0x55, "reserve-independent-open", dst=1, imm=2)
                p.lookup(mappings, -216)
                b(0x15, "error", dst=0, imm=0)
                e(0xBF, dst=8, src=0)
                p.match(skip_mm=True)
                e(0x79, dst=1, src=8, off=16)
                b(0x55, "error", dst=1, imm=0)
                p.stamp(5, 9)
                e(0x79, dst=1, src=10, off=-192)
                e(0x7B, dst=8, src=1, off=16)  # bind actual child mm ONLY after CAS
                b(0x05, "reserved")
                p.label("reserve-independent-open")
            # Reserve the new generation before publishing fields. Reuse ONLY
            # after the exact previous callback-return stamp27, never timeout.
            e(0x79, dst=1, src=10, off=-224)
            e(0x07, dst=1, imm=OPEN_BASE)
            e(0x67, dst=1, imm=32)
            e(0x47, dst=1, imm=1)
            e(0x7B, dst=10, src=1, off=-208)
            p.lookup(mappings, -216)
            b(0x15, "insert-open", dst=0, imm=0)
            e(0xBF, dst=8, src=0)
            e(0x61, dst=1, src=8)
            b(0x55, "error", dst=1, imm=27)
            e(0x79, dst=0, src=8)
            e(0x7B, dst=10, src=0, off=-32)
            e(0x79, dst=1, src=10, off=-208)
            e(0xDB, dst=8, src=1, imm=0xF1)
            e(0x79, dst=2, src=10, off=-32)
            b(0x5D, "error", dst=0, src=2)
            for offset in range(8, 64, 8):
                e(0x79, dst=1, src=10, off=-208 + offset)
                e(0x7B, dst=8, src=1, off=offset)
            b(0x05, "reserved")
            p.label("insert-open")
            p.map(mappings)
            p.address(2, -216)
            p.address(3, -208)
            e(0xB7, dst=4, imm=1)
            e(0x85, imm=2)
            b(0x55, "error", dst=0, imm=0)
            p.label("reserved")
        else:
            e(0x79, dst=1, src=10, off=-152)
            b(0x15, "unbound-entry", dst=1, imm=unbound)
            p.lookup(mappings, -216)
            b(0x15, "error", dst=0, imm=0)
            e(0xBF, dst=8, src=0)
            p.match()
            p.stamp(3, 7)
            p.label("unbound-entry")
    elif event == "open":
        for offset, saved in ((88, -200), (16, -192), (72, -168), (96, -160)):
            p.read(-216, offset, -56)
            p.same(-56, saved)
        p.read(-200, 24, -56)
        p.same(-56, -184)
        p.original_file(files[0])

    # Derive exact origin namespace/ordinal; never merge initial mmap ordinals
    # with open observations. An unbound close has no original generation.
    e(0x79, dst=1, src=10, off=-208)
    e(0x77, dst=1, imm=32)
    e(0x79, dst=2, src=10, off=-152)
    if joint:
        b(0x55, "origin-not-dup", dst=2, imm=2)
        e(0x07, dst=1, imm=-DUP_BASE)
        b(0x05, "origin-initial")
        p.label("origin-not-dup")
    b(0x15, "origin-unbound", dst=2, imm=unbound)
    b(0x55, "origin-initial", dst=2, imm=1)
    e(0x07, dst=1, imm=-OPEN_BASE)
    p.label("origin-initial")
    b(0x15, "error", dst=1, imm=0)
    b(0x25, "error", dst=1, imm=LIMIT)
    b(0x05, "origin-ready")
    p.label("origin-unbound")
    b(0x55, "error", dst=1, imm=0)
    p.label("origin-ready")
    e(0x63, dst=10, src=1, off=-60)
    if returning:
        for offset, saved in ((0, -64), (20, -152), (24, -60)):
            e(0x61, dst=1, src=9, off=offset)
            e(0x61, dst=2, src=10, off=saved)
            b(0x5D, "error", dst=1, src=2)
        e(0x61, dst=1, src=9, off=16)
        b(0x55, "error", dst=1, imm=kind)
        e(0x79, dst=1, src=10, off=-152)
        b(0x15, "unbound-return", dst=1, imm=unbound)
        p.lookup(mappings, -216)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        p.match()
        if joint and event == "open":
            e(0x79, dst=1, src=10, off=-152)
            b(0x55, "independent-open-return", dst=1, imm=2)
            p.stamp(9, 3)
            b(0x05, "open-returned")
            p.label("independent-open-return")
            p.stamp(1, 3)
            p.label("open-returned")
        else:
            p.stamp(1 if event == "open" else 7, 3 if event == "open" else 19 if joint else 27)
        p.label("unbound-return")
    else:
        for offset, saved in ((0, -64), (20, -152), (24, -60)):
            e(0x61, dst=1, src=10, off=saved)
            e(0x63, dst=9, src=1, off=offset)
        e(0x62, dst=9, off=16, imm=kind)
        e(0xB7, dst=3, imm=1)
        for saved, bit in ((-160, 2), (-168, 4)):
            e(0x79, dst=1, src=10, off=saved)
            b(0x55, "nonnull" + str(bit), dst=1, imm=0)
            e(0x47, dst=3, imm=bit)
            p.label("nonnull" + str(bit))
        e(0x63, dst=9, src=3, off=28)
    p.guard("error")
    e(0xB7, imm=1 if returning else 0)
    e(0xB7, dst=1, imm=3 if returning else 1)
    e(0xC3, dst=9, src=1, off=4, imm=0xF1)
    b(0x55, "error", dst=0, imm=1 if returning else 0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=8, imm=1)
    b(0x35, "error", dst=1, imm=LIMIT * (6 if joint else 2))
    e(0x07, dst=1, imm=1)
    e(0x63, dst=9, src=1, off=12 if returning else 8)
    p.map(threads)
    p.address(2, -16)
    if returning:
        e(0x85, imm=3)
    else:
        p.address(3, -224)
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
    b(0x55, "error", dst=0, imm=0)
    for offset, amount in ((24, 1), (16, -1)) if returning else ((16, 1),):
        e(0xB7, dst=1, imm=amount)
        e(0xDB, dst=7, src=1, off=offset)
    if not returning:
        b(0x05, "exit")
        p.label("unobserved-file")
        e(0x79, dst=1, src=10, off=-40)
        b(0x55, "error", dst=1, imm=0)
    return p.finish()
