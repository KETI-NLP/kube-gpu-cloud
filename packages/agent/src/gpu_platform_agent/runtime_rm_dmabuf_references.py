"""Own Linux DMA-BUF exporter reference, no importer or physical authority.

580.178.04 kernel nv-ioctl.h/nv.c: raw GPU ioctl217, not RMAPI ctrl20803a01.
One own16KiB memory0x1003, default coherent mapping, mmap disabled, no reuse.
Only a successful exact original ioctl output FD can become owned. Ambiguous
output is not discovered/adopted/retried and can never produce a clean report.
"""

import ctypes as c
import fcntl
import os
from pathlib import Path

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_client_probe import BAD
from gpu_platform_agent.runtime_rm_export_references import _OwnReferenceFDs

U, Q = c.c_uint32, c.c_uint64
BYTES = 16384


class Export(c.Structure):
    _fields_ = [
        ("fd", c.c_int32),
        ("root", U),
        ("total", U),
        ("count", U),
        ("index", U),
        ("size", Q),
        ("mapping", c.c_uint8),
        ("allow_mmap", c.c_uint8),
        ("handles", U * 128),
        ("offsets", Q * 128),
        ("sizes", Q * 128),
        ("status", U),
    ]


def abi():
    check(c.sizeof(Export) == 2608)
    check(
        [getattr(Export, n).offset for n in ["size", "handles", "offsets", "sizes", "status"]]
        == [24, 36, 552, 1576, 2600]
    )
    return dict(Export=2608, ioctl=217, bytes=BYTES, allow_mmap=False)


def _identity(fd):
    # Original own FD only; metadata/counts are NOT a resource/fence authority.
    info = os.fstat(fd)
    check(info.st_size == BYTES)
    with Path(f"/proc/self/fdinfo/{fd}").open() as stream:
        raw = stream.read(4097)
    check(len(raw) <= 4096)
    rows = [line.split(":", 1) for line in raw.splitlines()]
    check(all(len(r) == 2 for r in rows))
    keys = [r[0] for r in rows]
    check(len(keys) == len(set(keys)))
    data = {k: v.strip() for k, v in rows}
    check(data.get("size") == str(BYTES) and data.get("exp_name") == "nv_dmabuf")
    check(data.get("ino") == str(info.st_ino))
    check(fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC)
    return info.st_dev, info.st_ino, info.st_size


class OwnDMABufReferences(_OwnReferenceFDs):
    def __init__(self, source, destination, gpu_fd):
        abi()
        super().__init__(source, destination, gpu_fd)
        self.exported = self.ambiguous_output = False
        self.verified = False
        self.identity = None

    def __enter__(self):
        self._bound()
        check(not self.started and not self.closed)
        self.started = True
        try:
            check(
                self.current() is None
                and self.source.root == self.source_root
                and self.destination.root == self.destination_root
            )
            check(os.sysconf("SC_PAGE_SIZE") > 0 and BYTES % os.sysconf("SC_PAGE_SIZE") == 0)
            value = Export(-1, self.source_root, 1, 1, 0, BYTES, 0, 0, status=BAD)
            value.handles[0], value.sizes[0] = 0x1003, BYTES
            before = bytes(value)
            # The syscall may create an FD before a copyout/response failure.
            # Mark uncertainty BEFORE IO; never find/retry/adopt an unknown FD.
            self.ambiguous_output = True
            result = fcntl.ioctl(
                self.gpu_fd, (3 << 30) | (2608 << 16) | (ord("F") << 8) | 217, value
            )
            check(result == 0 and value.status == 0)
            fd = value.fd
            value.fd, value.status = -1, BAD
            check(bytes(value) == before)
            check(type(fd) is int and 0 <= fd < 2**31 and fd not in {self.control_fd, self.gpu_fd})
            self.original = fd  # Exact successful original output, before further checks.
            self.ambiguous_output = False
            self.exported = True
            check(self.current() is None)
            self._bound()
            self.identity = _identity(fd)
            self._duplicate_original()
            check(_identity(self.duplicate) == self.identity)
            self._bound()
            check(self.current() is None)
            self.verified = True
            return self
        except BaseException:
            self.close()
            raise

    def report(self):
        self._owned()
        check(
            self.closed
            and self.original is self.duplicate is None
            and self.exported
            and self.dup_completed
            and self.verified
            and self.identity is not None
            and not self.ambiguous_output
            and not self.cleanup_failed
        )
        return dict(
            profile="own-linux-DMA-BUF-export-references/v1",
            ABI=abi(),
            exported=True,
            Linux_DMA_BUF=True,
            own_duplicate_syscall_completed=True,
            same_original_exporter_size_inode=True,
            owned_reference_FDs_closed=True,
            imported_or_peer_mapping_tested=False,
            whole_return_or_accounting_or_execution_authority=False,
        )
