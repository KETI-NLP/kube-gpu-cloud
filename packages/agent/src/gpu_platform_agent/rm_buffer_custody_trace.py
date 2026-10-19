"""Three fixed public hook pairs, one original native seal and private maps."""

import struct

from gpu_platform_agent import rm_buffer_custody_program as program
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace

SHAPES = ((2, 4, 8, 1, 0), (1, 8, 8, 1024, 0), (2, 4, 4, 1025, 0), (2, 4, 8, 256, 0))


class _BufferTrace(_UVMTrace):
    THREAD_VALUE_BYTES = 48
    SHAPES: tuple[tuple[int, ...], ...] = SHAPES
    PROGRAM = program
    SYMBOLS = {
        "birth": b"dma_buf_export\0",
        "get": b"dma_buf_get\0",
        "release": b"nv_dma_buf_release\0",
    }

    def __init__(self, native, imported, event, ops, birth=None):
        check(event in self.SYMBOLS and (birth is None) == (event == "birth"))
        self.native, self.imported, self.event, self.ops, self.birth = (
            native,
            imported,
            event,
            ops,
            birth,
        )
        self.shared = self.shared_pin = None
        self.KERNEL_MODULE = "nvidia" if event == "release" else ""
        self.symbol = self.SYMBOLS[event]
        super().__init__(native.current, thread_bound=True)
        self.pin = (
            native,
            imported,
            event,
            ops,
            birth,
            self.owner,
            self.cpus,
            self.KERNEL_MODULE,
            self.symbol,
        )

    def kinds(self):
        return (
            ("destroy-return", "destroy-entry")
            if self.event in {"release", "file-release"}
            else ("create-return", "create-entry")
        )

    def function(self, kind):
        check(kind in self.kinds())
        return self.symbol

    def _fresh(self):
        super()._fresh()
        check(
            self.pin
            == (
                self.native,
                self.imported,
                self.event,
                self.ops,
                self.birth,
                self.owner,
                self.cpus,
                self.KERNEL_MODULE,
                self.symbol,
            )
        )
        self.native._fresh()
        check(self.native.owner == self.owner and self.native.cpus == self.cpus)
        self.imported._fresh()
        check(self.imported.native is self.native and not self.imported.closed)
        if self.shared is not None:
            check(
                tuple(
                    self.native._identity(fd, shape)
                    for fd, shape in zip(self.shared, self.SHAPES, strict=True)
                )
                == self.shared_pin
            )
        if self.birth is not None:
            check(
                not self.birth.closed
                and self.birth.native is self.native
                and (self.shared is None or self.shared == self.birth.shared)
            )

    def extra_maps(self):
        if self.birth is None:
            self.shared = tuple(
                self._keep(self._bpf(0, struct.pack("=5I", *s))) for s in self.SHAPES
            )
        else:
            self.birth._fresh()
            self.shared = self.birth.shared
        self.shared_pin = tuple(
            self.native._identity(fd, shape)
            for fd, shape in zip(self.shared, self.SHAPES, strict=True)
        )

    def instructions(self, kind):
        check(kind in self.kinds() and self.shared is not None)
        return self.PROGRAM.instructions(
            self.map_fd,
            self.threads_fd,
            self.native.scope,
            (self.native.map_fd, self.native.records_fd, self.native.active_fd),
            self.shared,
            self.imported.threads_fd,
            self.owner[0] << 32 | self.owner[1],
            self.ops,
            self.event,
            kind.split("-")[-1],
        )
