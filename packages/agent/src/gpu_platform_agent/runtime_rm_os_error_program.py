"""Closed opt-in OS guard provenance. Counter sites, never kernel pointers.

Every diagnostic edge still reaches the ORIGINAL error increment and exit.
Only the public NV_STATUS guard may retain a zero-extended status bitwise OR.
Failure to count a diagnostic lookup is caught by snapshot/error-total equality.
"""

import struct

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _Program

KINDS = ("create-entry", "create-return", "destroy-entry", "destroy-return")
REASONS = (
    "depth_limit",
    "nested_create",
    "nested_tracked_free",
    "null_argument",
    "unexpected_free_phase",
    "thread_insert",
    "zero_return_depth",
    "allocation_status_nonzero",
    "output_read",
    "null_created_object",
    "capture_limit",
    "object_insert",
    "object_delete",
    "thread_delete",
    "unclassified_guard",
    "reserved",
)
ENTRIES, VALUE_BYTES = 64, 24


class _ErrorProgram(_Program):
    INSTRUCTION_LIMIT = 512
    SITE_REASONS: tuple[str, ...] = REASONS

    def __init__(self, fd, kind, objects_fd):
        super().__init__()
        self.configure_errors(fd, kind, objects_fd)

    def configure_errors(self, fd, kind, objects_fd):
        check(type(fd) is int and 0 <= fd < 2**31 and kind in KINDS)
        check(type(objects_fd) is int and 0 <= objects_fd < 2**31 and objects_fd != fd)
        self.fd, self.kind, self.objects_fd, self.sites = fd, kind, objects_fd, {}

    def branch(self, op, name, dst=0, src=0, imm=0):
        if name == "error":
            return self.failure(op, "unclassified_guard", dst=dst, src=src, imm=imm)
        return super().branch(op, name, dst=dst, src=src, imm=imm)

    def failure(self, op, reason, *, dst=0, src=0, imm=0, status=False, helper_errno=False):
        check(
            reason in self.SITE_REASONS
            and reason not in {"reserved", "native_reserved"}
            and type(status) is type(helper_errno) is bool
        )
        check(not (status and helper_errno))
        check(
            not status
            or self.kind == "create-return"
            and reason == "allocation_status_nonzero"
            and dst == 1
        )
        check(
            not helper_errno
            or self.kind == "create-return"
            and reason == "object_insert"
            and dst == 0
        )
        slot = KINDS.index(self.kind) * len(self.SITE_REASONS) + self.SITE_REASONS.index(reason)
        spec = status, helper_errno
        check(slot not in self.sites or self.sites[slot] == spec)
        self.sites[slot] = spec
        super().branch(op, "failure-" + str(slot), dst=dst, src=src, imm=imm)

    def linked_lookup(self, slot):
        pass

    def linked_count(self):
        pass

    def before_exit(self):
        pass

    def finish(self):
        for slot, (status, helper_errno) in sorted(self.sites.items()):
            self.label("failure-" + str(slot))
            if status:
                self.emit(0x7B, dst=10, src=1, off=-160)  # Public u32 NV_STATUS only.
            if helper_errno:
                self.emit(0x7B, dst=10, src=0, off=-160)  # Public BPF helper result, NOT pointer.
                self.emit(0xB7, dst=8, imm=0)
                self.map(self.objects_fd)
                self.address(2, -16)  # Original output key already stored by original program.
                self.emit(0x85, imm=1)
                super().branch(0x15, "prior-done-" + str(slot), dst=0, imm=0)
                self.emit(
                    0x79, dst=1, src=0, off=0
                )  # OUR OWN map phase, never private kernel fields.
                super().branch(0x15, "prior-one-" + str(slot), dst=1, imm=1)
                super().branch(0x15, "prior-two-" + str(slot), dst=1, imm=2)
                self.emit(0xB7, dst=8, imm=8)  # Unexpected own phase, no raw value exported.
                super().branch(0x05, "prior-done-" + str(slot))
                self.label("prior-one-" + str(slot))
                self.emit(0xB7, dst=8, imm=2)
                super().branch(0x05, "prior-done-" + str(slot))
                self.label("prior-two-" + str(slot))
                self.emit(0xB7, dst=8, imm=4)
                self.label("prior-done-" + str(slot))
                self.linked_lookup(slot)
            self.emit(0x62, dst=10, off=-168, imm=slot)
            self.map(self.fd)
            self.address(2, -168)
            self.emit(0x85, imm=1)
            super().branch(0x15, "error", dst=0, imm=0)
            self.emit(0xB7, dst=1, imm=1)
            self.emit(0xDB, dst=0, src=1, off=0)  # Atomic same-site count.
            if status or helper_errno:
                self.emit(0x79, dst=2, src=10, off=-160)
                if helper_errno:
                    self.emit(0x87, dst=2)  # -(-errno) -> bounded positive public errno.
                self.emit(
                    0xDB, dst=0, src=2, off=8, imm=0x40
                )  # Atomic bitwise OR, not last-writer.
            if helper_errno:
                self.emit(0xDB, dst=0, src=8, off=16, imm=0x40)
                self.linked_count()
            super().branch(0x05, "error")
        self.label("error")
        self.increment(48)  # Original guard remains a rejection.
        self.label("exit")
        self.before_exit()
        self.emit(0xB7, imm=0)
        self.emit(0x95)
        for index, name, op, dst, src, imm in self.branches:
            self.code[index] = struct.pack(
                "=BBhi", op, dst | src << 4, self.labels[name] - index - 1, imm
            )
        check(len(self.code) < self.INSTRUCTION_LIMIT)
        return b"".join(self.code)
