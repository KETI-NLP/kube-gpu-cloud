"""Own DMA-BUF FD import, public OS_FILE_HANDLE4, NOT kernel-pointer5.

NVIDIA580 NV_OS_DESC_MEMORY_ALLOCATION_PARAMS40/class0071. Only the original
verified OwnDMABufReferences FD enters the own destination root. No new backing,
CPU/GPU VA/channel/mmap, peer device, arbitrary FD/handle or retry/adoption.
The containing original root owns cleanup even if allocation response is lost.
"""

import ctypes as c
import os
import threading

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_client_probe import BAD, Alloc, _ioctl
from gpu_platform_agent.runtime_rm_dmabuf_references import BYTES, OwnDMABufReferences, _identity

U, Q = c.c_uint32, c.c_uint64


class Parameters(c.Structure):
    _fields_ = [
        ("kind", U),
        ("flags", U),
        ("attr", U),
        ("attr2", U),
        ("descriptor", Q),
        ("limit", Q),
        ("descriptor_type", U),
        ("tag", U),
    ]


def abi():
    check(
        c.sizeof(Parameters) == 40
        and Parameters.descriptor.offset == 16
        and Parameters.descriptor_type.offset == 32
    )
    return dict(
        Parameters=40,
        klass=0x71,
        descriptor_type=4,
        bytes=BYTES,
        flags=0x8000,
        attr=0x2A000000,
        attr2=8,
    )


def _allocate_import(control_fd, root, fd, current):
    """Same closed public ABI for original local or received own FD. No retry."""
    abi()
    check(all(type(v) is int for v in (control_fd, root, fd)))
    check(0 <= control_fd < 2**31 and 0 <= fd < 2**31 and fd != control_fd)
    check(0 < root < 2**32 and current() is None)
    body = Parameters(6, 0x8000, 0x2A000000, 8, fd, BYTES - 1, 4, 0)
    before = bytes(body)
    value = Alloc(root, 0x1001, 0x1003, 0x71, c.addressof(body), c.sizeof(body), BAD)
    expected = bytes(value)[:-4]
    _ioctl(control_fd, 0x2B, value)
    check(bytes(value)[:-4] == expected and value.status == 0 and bytes(body) == before)
    check(current() is None)


class OwnDMABufImport:
    def __init__(self, reference):
        abi()
        check(type(reference) is OwnDMABufReferences)
        reference._bound()
        check(reference.verified and not reference.closed and reference.original is not None)
        self.reference, self.current, self.owner = reference, reference.current, reference.owner
        self.fd, self.identity = reference.original, reference.identity
        self.root, self.control_fd = reference.destination_root, reference.control_fd
        self.attempted = self.created = False

    def _fresh(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))
        r = self.reference
        r._bound()
        expected = self.owner, self.current, self.identity, self.control_fd
        check((r.owner, r.current, r.identity, r.control_fd) == expected and r.verified)
        check(self.current() is None)
        r._bound()
        check((r.owner, r.current, r.identity, r.control_fd) == expected and r.verified)

    def create_once(self):
        self._fresh()
        check(not self.attempted)
        self.attempted = True
        r = self.reference
        check(not r.closed and r.original == self.fd and r.destination.root == self.root)
        check(_identity(self.fd) == self.identity)
        # Consume before IO. The already-owned root is the cleanup container,
        # including success followed by lost/invalid response; never allocate again.
        _allocate_import(self.control_fd, self.root, self.fd, self._fresh)
        self._fresh()
        check(r.destination.root == self.root and not r.closed and r.original == self.fd)
        self.created = True

    def report(self):
        self._fresh()
        check(self.created and self.reference.destination.root == 0)
        return dict(
            profile="own-linux-DMA-BUF-FD-import/v1",
            ABI=abi(),
            original_FD_identity_checked=True,
            original_root_cleanup_consumed=True,
            whole_return_or_accounting_or_execution_authority=False,
        )
