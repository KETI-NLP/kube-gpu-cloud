"""Original typed resource generations, compact parent/phase CAS only.

Same native admission and original private generation/backing checks. No late
join, pointer/FD export, truncation or completeness/accounting authority.
"""

from gpu_platform_agent.rm_import_invocation_program import _BoundImportProgram
from gpu_platform_agent.rm_import_invocation_program import validate as import_validate
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_resource_program import _Resource

MODE = "rm-native-resource-chains"
LIMIT, RECORD_BYTES = 1024, 8
KINDS = ("system-pages", "contiguous-pages", "import", "SGT", "DMA")


def validate(binding, owned):
    check(type(binding) is tuple and len(binding) in {6, 7, 8})
    import_validate(binding[:5], owned)
    check(type(binding[5]) is int and binding[5] in range(1, 6))
    check(len(binding) == 6 or type(binding[6]) is int and binding[6] == 4)
    check(len(binding) != 8 or type(binding[7]) is int and binding[7] == 1024)


class _GraphResource(_BoundImportProgram):
    def __init__(self, binding):
        super().__init__(binding[:5])
        self.graph_kind = binding[5]
        self.word_bytes = 4 if len(binding) >= 7 else 8
        self.NATIVE_CAPACITY = binding[7] if len(binding) == 8 else 256

    def entry_frame(self, frame):
        _Resource.entry_frame(self, frame)
        if self.kind == "create-entry" and self.graph_kind in {1, 2, 3}:
            self.invocation(entry=True, memory_class=0x71 if self.graph_kind == 3 else None)
        else:
            for off in (72, 80, 88):
                self.emit(0x7A, dst=10, off=frame + off, imm=0)
            if self.kind == "destroy-entry":
                self.emit(0x79, dst=1, src=10, off=-320)
                self.emit(0x7B, dst=10, src=1, off=frame + 72)

    def row(self, *, create=False, entry=False):
        e = self.emit
        e(0x79, dst=1, src=10 if entry else 9, off=-200 if entry else 16 if create else 48)
        e(0x77, dst=1, imm=4)
        e(0x63, dst=10, src=1, off=-284)
        self.map(self.bindings)
        self.address(2, -284)
        e(0x85, imm=1)
        self.branch(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=3, src=0)

    def prefix(self):
        e = self.emit
        if self.graph_kind in {1, 2, 3}:
            e(0x79, dst=2, src=9, off=72)  # original native ordinal
            e(0x67, dst=2, imm=12)
        else:
            e(0x79, dst=2, src=9, off=56)  # original live backing stamp at ENTRY
            e(0x77, dst=2, imm=4)
            e(0x67, dst=2, imm=12)
            e(0x79, dst=1, src=9, off=64)  # private typed parent kind
            e(0x67, dst=1, imm=8)
            e(0x4F, dst=2, src=1)

    def cas(self):
        # R0 exact expected original word, R1 desired; no lookup adoption/retry.
        self.emit(0x7B, dst=10, src=0, off=-328)
        self.emit(0xC3 if self.word_bytes == 4 else 0xDB, dst=3, src=1, off=0, imm=0xF1)
        self.emit(0x79, dst=2, src=10, off=-328)
        self.branch(0x5D, "error", dst=0, src=2)

    def create_phase(self, expected, desired):
        self.row(create=True)
        self.prefix()
        e = self.emit
        if expected == 0:
            e(0xB7, imm=0)
        else:
            e(0xBF, src=2)
            e(0x47, imm=expected)
        e(0xBF, dst=1, src=2)
        e(0x47, dst=1, imm=desired)
        self.cas()

    def link_value(self, value):
        if self.graph_kind in {1, 2, 3}:
            self.invocation(entry=False, memory_class=0x71 if self.graph_kind == 3 else None)
        else:
            self.guard("error")
        _Resource.link_value(self, value)  # SAME original parent/stamp RETURN check
        self.create_phase(0, 1)

    def after_publish(self):
        self.create_phase(1, 3)

    def begin_destroy(self):
        _Resource.begin_destroy(self)
        self.row(entry=True)
        e, b = self.emit, self.branch
        e(0x61 if self.word_bytes == 4 else 0x79, dst=0, src=3, off=0)
        e(0xBF, dst=1, src=0)
        e(0x57, dst=1, imm=255)
        b(0x55, "error", dst=1, imm=3)
        e(0xBF, dst=1, src=0)
        e(0x57, dst=1, imm=-256)
        e(0x47, dst=1, imm=11)
        e(0x7B, dst=10, src=1, off=-320)
        self.cas()

    def finish_destroy(self):
        _Resource.finish_destroy(self)
        self.row()
        e = self.emit
        e(0x79, src=9, off=72)  # SAME original destroy-entry compact word
        e(0xBF, dst=1, src=0)
        e(0x57, dst=1, imm=255)
        self.branch(0x55, "error", dst=1, imm=11)
        e(0xBF, dst=1, src=0)
        e(0x57, dst=1, imm=-256)
        e(0x47, dst=1, imm=27)
        self.cas()
