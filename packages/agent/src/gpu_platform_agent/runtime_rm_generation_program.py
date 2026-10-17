"""Private original-publication tokens, NOT allocation/fence/return authority.

Only a successful OS NOEXIST publication inside the SAME original RW-create
frame can pair a token. Never adopt a stale OS row after a failed publication.
Tokens/addresses stay in owned bounded maps; no private driver field reads.
"""

from gpu_platform_agent.runtime_rm_os_error_program import _ErrorProgram
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _Program


class _OSProgram(_ErrorProgram):
    # Set by linked_program before the compiler invokes any callback.
    counter: int
    os_objects: int
    rw_objects: int
    rw_threads: int

    def entry_frame(self, frame):
        self.emit(0x7A, dst=10, off=frame + 16, imm=0)

    def link_value(self, value):
        e, b = self.emit, self.branch
        e(0x62, dst=10, off=-192, imm=0)
        self.map(self.counter)
        self.address(2, -192)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=0, src=1, off=0, imm=1)  # atomic FETCH_ADD, unique old value
        b(0x35, "error", dst=1, imm=1024)  # no token reuse, including failed inserts
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=9, src=1, off=16)
        e(0x7B, dst=10, src=1, off=value + 8)

    def after_publish(self):
        e, b = self.emit, self.branch
        self.map(self.rw_threads)
        self.address(2, -8)  # same PID/TID + original allocator-frame high bit
        e(0x85, imm=1)
        b(0x15, "pair-done", dst=0, imm=0)  # ordinary OS call, no RW parent
        e(0x79, dst=1, src=0, off=8)
        b(0x55, "error", dst=1, imm=1)
        for offset in (16, 24):
            e(0x79, dst=1, src=0, off=offset)
            b(0x55, "error", dst=1, imm=0)  # multiple candidate outputs reject
        e(0x7B, dst=0, src=8, off=16)
        e(0x79, dst=1, src=9, off=16)
        e(0x7B, dst=0, src=1, off=24)
        self.label("pair-done")

    def linked_lookup(self, slot):
        e = self.emit
        # Avoid recursive diagnostic branches inside the diagnostic epilogue.
        b = super(_ErrorProgram, self).branch
        done = "linked-done-" + str(slot)
        e(0x7A, dst=10, off=-184, imm=0)
        e(0x79, dst=1, src=10, off=-160)
        e(0x87, dst=1)
        b(0x55, done, dst=1, imm=17)
        self.map(self.objects_fd)
        self.address(2, -16)
        e(0x85, imm=1)
        b(0x15, done, dst=0, imm=0)
        e(0x79, dst=1, src=0, off=0)
        b(0x55, done, dst=1, imm=1)
        e(0x79, dst=1, src=0, off=8)
        b(0x15, done, dst=1, imm=0)
        e(0x7B, dst=10, src=1, off=-176)
        self.map(self.rw_objects)
        self.address(2, -16)
        e(0x85, imm=1)
        b(0x15, done, dst=0, imm=0)
        e(0x79, dst=1, src=0, off=0)
        b(0x55, done, dst=1, imm=3)  # same typed positive free RETURN required
        e(0x79, dst=1, src=0, off=8)
        e(0x79, dst=2, src=10, off=-176)
        b(0x5D, done, dst=1, src=2)
        self.map(self.objects_fd)
        self.address(2, -16)
        e(0x85, imm=1)
        b(0x15, done, dst=0, imm=0)
        e(0x79, dst=1, src=0, off=0)
        b(0x55, done, dst=1, imm=1)
        e(0x79, dst=1, src=0, off=8)
        e(0x79, dst=2, src=10, off=-176)
        b(0x5D, done, dst=1, src=2)
        e(0x7A, dst=10, off=-184, imm=1)
        self.label(done)

    def linked_count(self):
        self.emit(0x79, dst=1, src=10, off=-184)
        self.emit(0xDB, dst=0, src=1, off=24)


class _RWProgram(_Program):
    counter: int
    os_objects: int
    rw_objects: int
    rw_threads: int

    def entry_frame(self, frame):
        for offset in (16, 24):
            self.emit(0x7A, dst=10, off=frame + offset, imm=0)

    def link_value(self, value):
        e, b = self.emit, self.branch
        e(0x79, dst=1, src=9, off=16)
        b(0x5D, "error", dst=1, src=8)  # exact original public output, not size/caller
        e(0x79, dst=1, src=9, off=24)
        b(0x15, "error", dst=1, imm=0)
        e(0x7B, dst=10, src=1, off=value + 8)
        self.map(self.os_objects)
        self.address(2, -16)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        e(0x79, dst=1, src=0, off=0)
        b(0x55, "error", dst=1, imm=1)
        e(0x79, dst=1, src=0, off=8)
        e(0x79, dst=2, src=10, off=value + 8)
        b(0x5D, "error", dst=1, src=2)

    def after_publish(self):
        pass


def linked_program(link, error_fd, kind, objects_fd):
    p = _RWProgram() if error_fd is None else _OSProgram(error_fd, kind, objects_fd)
    p.counter, p.os_objects, p.rw_objects, p.rw_threads = link
    return p
