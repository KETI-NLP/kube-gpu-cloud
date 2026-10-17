"""Generation+phase CAS of owned observation metadata, never a release fact.

No deletion, BPF_ANY replacement, rollback, retry or pointer-only completion.
History fields are write-once; flags only add observed lifecycle stages.
Only the pinned build's public ordinary/RW free RETURN retires a generation.
"""

from typing import TYPE_CHECKING

from gpu_platform_agent.runtime_rm_generation_program import _OSProgram
from gpu_platform_agent.runtime_rm_os_error_program import _ErrorProgram
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _Program


class _Lifecycle:
    # Factory-owned fields, not defaults or an additional runtime base class.
    counter: int
    objects_fd: int
    history_fd: int
    rw_threads: int
    os_state: int
    kind: str
    rw: bool

    if TYPE_CHECKING:
        # Real dispatch MUST continue through _ErrorProgram for OS guards.
        # Runtime stubs/aliases here would mask that branch override.
        def emit(self, op, dst=0, src=0, off=0, imm=0): ...
        def branch(self, op, name, dst=0, src=0, imm=0): ...
        def map(self, fd): ...
        def address(self, register, offset): ...

    def entry_frame(self, frame):
        e = self.emit
        e(0x7A, dst=10, off=frame + 16, imm=0)
        e(0x7A, dst=10, off=frame + 24, imm=0)
        if self.kind.startswith("destroy"):
            e(0x79, dst=1, src=10, off=-200)
            e(0x7B, dst=10, src=1, off=frame + 16)

    def history(self):
        """Validate private immutable identity at token(stamp>>4), same pointer."""
        e, b = self.emit, self.branch
        e(0x79, dst=1, src=10, off=-216)
        e(0x77, dst=1, imm=4)
        e(0x63, dst=10, src=1, off=-208)
        self.map(self.history_fd)
        self.address(2, -208)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        e(0x79, dst=1, src=0, off=0)
        b(0x5D, "error", dst=1, src=8)
        e(0x79, dst=1, src=0, off=8)
        e(0x79, dst=2, src=10, off=-216)
        e(0x57, dst=2, imm=-4)
        e(0x47, dst=2, imm=1)
        b(0x5D, "error", dst=1, src=2)

    def flags(self, expected, desired):
        e, b = self.emit, self.branch
        e(0xBF, dst=3, src=0)
        e(0xB7, dst=0, imm=expected)
        e(0xB7, dst=1, imm=desired)
        e(0xDB, dst=3, src=1, off=16, imm=0xF1)  # UAPI CMPXCHG, expected in R0
        b(0x55, "error", dst=0, imm=expected)

    def master_CAS(self, expected_slot, desired_slot):
        e, b = self.emit, self.branch
        e(0x79, dst=3, src=10, off=-240)  # original OWN map-value pointer
        e(0x79, dst=0, src=10, off=expected_slot)
        e(0x79, dst=1, src=10, off=desired_slot)
        e(0xDB, dst=3, src=1, off=0, imm=0xF1)
        e(0x79, dst=2, src=10, off=expected_slot)
        b(0x5D, "error", dst=0, src=2)  # no retry or adoption of another generation

    def begin_destroy(self):
        e, b = self.emit, self.branch
        e(0x7B, dst=10, src=0, off=-240)
        e(0x79, dst=1, src=0, off=0)
        e(0x7B, dst=10, src=1, off=-216)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=3)
        b(0x15, "exit", dst=2, imm=3)  # retired, no currently owned live generation
        e(0x57, dst=1, imm=15)
        b(0x55, "error", dst=1, imm=9 if self.rw else 1)
        self.history()
        self.flags(7 if self.rw else 3, 15 if self.rw else 11)
        e(0x79, dst=1, src=10, off=-216)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-200)
        self.master_CAS(-216, -200)

    def finish_destroy(self):
        e, b = self.emit, self.branch
        e(0x85, imm=1)  # original key/map already selected by the shared generator
        b(0x15, "error", dst=0, imm=0)
        e(0x7B, dst=10, src=0, off=-240)
        e(0x79, dst=1, src=9, off=16)  # ORIGINAL free-entry generation, not current lookup
        e(0x7B, dst=10, src=1, off=-216)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=15)
        b(0x55, "error", dst=2, imm=10 if self.rw else 2)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=10, src=1, off=-200)
        self.master_CAS(-216, -200)
        self.history()
        self.flags(15 if self.rw else 11, 31 if self.rw else 27)

    def extra_destroy_count(self, offset):
        if self.rw:
            self.emit(0x62, dst=10, off=-192, imm=0)
            self.map(self.os_state)
            self.address(2, -192)
            self.emit(0x85, imm=1)
            self.branch(0x15, "error", dst=0, imm=0)
            self.emit(0xB7, dst=1, imm=1)
            self.emit(0xDB, dst=0, src=1, off=offset)


class _OS(_Lifecycle, _ErrorProgram):
    def link_value(self, value):
        e, b = self.emit, self.branch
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
        e(0x7B, dst=9, src=1, off=16)
        self.map(self.rw_threads)
        self.address(2, -8)
        e(0x85, imm=1)
        b(0x15, "ordinary-OS", dst=0, imm=0)
        e(0x79, dst=1, src=0, off=8)
        b(0x55, "error", dst=1, imm=1)
        for offset in (16, 24):
            e(0x79, dst=1, src=0, off=offset)
            b(0x55, "error", dst=1, imm=0)
        e(0x79, dst=1, src=9, off=16)
        e(0x47, dst=1, imm=8)  # original public RW-create frame, never inferred later
        e(0x7B, dst=9, src=1, off=16)
        self.label("ordinary-OS")
        e(0x79, dst=1, src=9, off=16)
        e(0x7B, dst=10, src=1, off=value)
        self.map(self.history_fd)
        self.address(2, -208)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        self.flags(0, 1)  # reserve write-once row even if later publication fails
        e(0x7B, dst=3, src=8, off=0)
        e(0x79, dst=1, src=9, off=16)
        e(0x7B, dst=3, src=1, off=8)

    def publish(self, value):
        e, b = self.emit, self.branch
        self.map(self.objects_fd)
        self.address(2, -16)
        e(0x85, imm=1)
        b(0x55, "reuse-retired", dst=0, imm=0)
        self.map(self.objects_fd)
        self.address(2, -16)
        self.address(3, value)
        e(0xB7, dst=4, imm=1)  # NOEXIST only, never unconditional replacement
        e(0x85, imm=2)
        b(0x55, "error", dst=0, imm=0)
        b(0x05, "published")
        self.label("reuse-retired")
        e(0x7B, dst=10, src=0, off=-240)
        e(0x79, dst=1, src=0, off=0)
        e(0x7B, dst=10, src=1, off=-216)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=3)
        b(0x55, "error", dst=2, imm=3)
        self.history()
        e(0x79, dst=1, src=0, off=16)
        e(0x79, dst=2, src=10, off=-216)
        e(0x57, dst=2, imm=8)
        b(0x15, "prior-ordinary", dst=2, imm=0)
        b(0x55, "error", dst=1, imm=31)
        b(0x05, "prior-complete")
        self.label("prior-ordinary")
        b(0x55, "error", dst=1, imm=27)
        self.label("prior-complete")
        self.master_CAS(-216, value)
        self.label("published")
        e(0x79, dst=1, src=9, off=16)
        e(0x7B, dst=10, src=1, off=-216)
        self.history()
        self.flags(1, 3)

    after_publish = _OSProgram.after_publish


class _RW(_Lifecycle, _Program):
    def link_value(self, value):
        e, b = self.emit, self.branch
        e(0x79, dst=1, src=9, off=16)
        b(0x5D, "error", dst=1, src=8)
        e(0x79, dst=1, src=9, off=24)
        b(0x15, "error", dst=1, imm=0)
        e(0x7B, dst=10, src=1, off=-216)
        e(0xBF, dst=2, src=1)
        e(0x57, dst=2, imm=15)
        b(0x55, "error", dst=2, imm=9)
        self.map(self.objects_fd)
        self.address(2, -16)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        e(0x79, dst=1, src=0, off=0)
        e(0x79, dst=2, src=10, off=-216)
        b(0x5D, "error", dst=1, src=2)
        self.history()
        self.flags(3, 7)

    def publish(self, value):
        pass  # the SAME original successful OS publication, not a second object

    def after_publish(self):
        pass


def retirement_program(link, error_fd, kind, objects_fd):
    p = _RW() if error_fd is None else _OS(error_fd, kind, objects_fd)
    p.counter, p.objects_fd, p.history_fd, p.rw_threads, p.os_state = link
    p.kind, p.rw = kind, error_fd is None
    return p
