"""Prospective import generation -> SAME original native window, no FD export.

Reuse typed import lifecycle/CAS, never join an FD number after the event.
Private original arg-copy and worker must survive entry/return unchanged.
Only native ordinal, worker and import lifecycle flags enter the safe lane.
"""

import struct

from gpu_platform_agent import rm_dispatch_completion as completion
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_resource_program import _Resource
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _Program

LIMIT, RECORD_BYTES = 1024, 32
MODE = "rm-native-import-generations"


def validate(binding, owned):
    check(type(binding) is tuple and len(binding) == 5 and type(binding[0]) is windows.Scope)
    fds = (*owned, *binding[1:])
    check(all(type(fd) is int and 0 <= fd < 2**31 for fd in fds))
    check(len(set(fds)) == len(fds))


class _BoundImportProgram(_Resource):
    NATIVE_CAPACITY = windows.LIMIT

    def __init__(self, binding):
        # These lifecycle bases have no initializer. Pin the original bytecode
        # store also when the explicit diagnostic mixin follows them in MRO.
        _Program.__init__(self)
        self.scope, self.native_state, self.native_rows, self.native_active, self.bindings = binding

    def constant(self, register, value):
        for op, word in ((0x18, value & 0xFFFFFFFF), (0, value >> 32)):
            self.emit(op, dst=register if op else 0, imm=word - (2**32 if word & 2**31 else 0))

    def callback_init(self):
        self.emit(0x7A, dst=10, off=-312, imm=0)

    def native_guard(self, op, reason, *, dst=0, src=0, imm=0):
        # Default emits exactly the old rejection. Only the closed page
        # diagnostic overrides this hook; no failure is converted to success.
        self.branch(op, "error", dst=dst, src=src, imm=imm)

    def guard(self, destination):
        e, b = self.emit, self.branch
        e(0x79, dst=4, src=10, off=-304)
        for offset, value in [
            (0, self.scope.epoch),
            *[
                (64 + 8 * i, w)
                for i, (w,) in enumerate(struct.iter_unpack("<Q", completion._stamp(self.scope)))
            ],
        ]:
            e(0x79, dst=1, src=4, off=offset)
            self.constant(2, value)
            if destination == "error":
                self.native_guard(
                    0x5D,
                    "native_epoch_mismatch" if offset == 0 else "native_scope_mismatch",
                    dst=1,
                    src=2,
                )
            else:
                b(0x5D, destination, dst=1, src=2)
        e(0x79, dst=1, src=4, off=8)
        if destination == "error":
            self.native_guard(0x55, "native_not_armed", dst=1, imm=1)
        else:
            b(0x55, destination, dst=1, imm=1)

    def admit(self):
        e, b = self.emit, self.branch
        self.map(self.native_state)
        self.address(2, -4)
        e(0x85, imm=1)
        b(0x15, "exit", dst=0, imm=0)
        e(0x7B, dst=10, src=0, off=-304)
        self.guard("exit")
        e(0xB7, dst=1, imm=1)
        e(0xDB, dst=4, src=1, off=32)  # SAME native seal admission counter
        e(0x7A, dst=10, off=-312, imm=1)
        self.guard("error")

    def invocation(self, *, entry, memory_class=0x71):
        e, f = self.emit, self.native_guard
        self.guard("error")
        e(0x85, imm=14)
        e(0x7B, dst=10, src=0, off=-280)
        if not entry:
            e(0x79, dst=1, src=9, off=88)
            f(0x5D, "native_return_worker_changed", dst=0, src=1)
        self.map(self.native_active)
        self.address(2, -280)
        e(0x85, imm=1)
        f(0x15, "native_active_missing", dst=0, imm=0)
        for off, saved in ((0, 72), (8, 80)):
            e(0x79, dst=1, src=0, off=off)
            f(0x15, "native_ordinal_zero" if off == 0 else "native_generation_zero", dst=1, imm=0)
            if entry:
                e(0x7B, dst=10, src=1, off=-128 + saved)
            else:
                e(0x79, dst=2, src=9, off=saved)
                f(
                    0x5D,
                    "native_ordinal_changed" if off == 0 else "native_generation_changed",
                    dst=1,
                    src=2,
                )
        e(0x79, dst=1, src=0, off=0)
        e(0x07, dst=1, imm=-1)
        f(0x35, "native_ordinal_out_of_range", dst=1, imm=self.NATIVE_CAPACITY)
        e(0x63, dst=10, src=1, off=-284)
        self.map(self.native_rows)
        self.address(2, -284)
        e(0x85, imm=1)
        f(0x15, "native_row_missing", dst=0, imm=0)
        checks = ((112, 1), (24, 0)) + (() if memory_class is None else ((60, memory_class),))
        for offset, value in checks:
            e(0x61 if offset == 60 else 0x79, dst=1, src=0, off=offset)
            f(
                0x55,
                {
                    112: "native_row_not_entered",
                    24: "native_row_returned",
                    60: "native_class_mismatch",
                }[offset],
                dst=1,
                imm=value,
            )
        e(0x79, dst=1, src=0, off=8)
        e(0x79, dst=2, src=10, off=-280)
        f(0x5D, "native_row_worker_mismatch", dst=1, src=2)
        if entry:
            e(0x7B, dst=10, src=2, off=-40)
        self.guard("error")

    def entry_frame(self, frame):
        super().entry_frame(frame)
        if self.kind == "create-entry":
            self.invocation(entry=True)
        else:
            for off in (72, 80, 88):
                self.emit(0x7A, dst=10, off=frame + off, imm=0)

    def bridge(self, expected, desired, *, create=False):
        e, b = self.emit, self.branch
        e(0x79, dst=1, src=9, off=16 if create else 48)
        e(0x77, dst=1, imm=4)
        e(0x63, dst=10, src=1, off=-284)
        self.map(self.bindings)
        self.address(2, -284)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        self.flags_bridge(expected, desired)

    def flags_bridge(self, expected, desired):
        e, b = self.emit, self.branch
        e(0xBF, dst=3, src=0)
        e(0xB7, imm=expected)
        e(0xB7, dst=1, imm=desired)
        e(0xDB, dst=3, src=1, off=16, imm=0xF1)
        b(0x55, "error", dst=0, imm=expected)

    def link_value(self, value):
        self.invocation(entry=False)
        super().link_value(value)
        self.bridge(0, 1, create=True)
        for source, destination in ((72, 0), (88, 8)):
            self.emit(0x79, dst=1, src=9, off=source)
            self.emit(0x7B, dst=3, src=1, off=destination)

    def after_publish(self):
        self.bridge(1, 3, create=True)

    def begin_destroy(self):
        super().begin_destroy()
        # Original stamp saved by begin_destroy; frame is not yet allocated.
        e = self.emit
        e(0x79, dst=1, src=10, off=-200)
        e(0x77, dst=1, imm=4)
        e(0x63, dst=10, src=1, off=-284)
        self.map(self.bindings)
        self.address(2, -284)
        e(0x85, imm=1)
        self.branch(0x15, "error", dst=0, imm=0)
        self.flags_bridge(3, 11)

    def finish_destroy(self):
        super().finish_destroy()
        self.bridge(11, 27)

    def before_exit(self):
        e, b = self.emit, self.branch
        e(0x79, dst=1, src=10, off=-312)
        b(0x15, "done", dst=1, imm=0)
        e(0x79, dst=2, src=10, off=-304)
        e(0xB7, dst=1, imm=-1)
        e(0xDB, dst=2, src=1, off=32)
        self.label("done")

    def finish(self):
        self.label("error")
        self.increment(48)
        self.label("exit")
        self.before_exit()
        e = self.emit
        e(0xB7, imm=0)
        e(0x95)
        for index, name, op, dst, src, imm in self.branches:
            self.code[index] = struct.pack(
                "=BBhi", op, dst | src << 4, self.labels[name] - index - 1, imm
            )
        check(len(self.code) < 512)
        return b"".join(self.code)
