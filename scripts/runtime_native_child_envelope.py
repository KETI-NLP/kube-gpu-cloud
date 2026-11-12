"""Reduce ONLY the new SSH native child to the existing native capability set.

No incoming mask/profile, preexec_fn, host policy change or execution authority.
Runs before the child reads private bootstrap bytes. Importing has no effects.
"""

import ctypes
import errno
import os
from pathlib import Path


def check(value):
    if not value:
        raise ValueError("OriginalNativeChildEnvelopeRejected")


def required():
    from gpu_platform_agent.runtime_daemon_process import NATIVE_IMAGES, execution_capabilities
    from gpu_platform_agent.runtime_gpu_current import GPU_ADMISSION_CAPS

    return GPU_ADMISSION_CAPS | execution_capabilities(NATIVE_IMAGES)


def observed():
    from gpu_platform_agent.runtime_kubelet_frontend import envelope

    return envelope(os.getpid())


class Header(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("pid", ctypes.c_int)]


class Data(ctypes.Structure):
    _fields_ = [
        ("effective", ctypes.c_uint32),
        ("permitted", ctypes.c_uint32),
        ("inheritable", ctypes.c_uint32),
    ]


def library():
    lib = ctypes.CDLL(None, use_errno=True)
    lib.prctl.argtypes = [ctypes.c_int, *([ctypes.c_ulong] * 4)]
    lib.prctl.restype = ctypes.c_int
    lib.capset.argtypes = [ctypes.POINTER(Header), ctypes.POINTER(Data)]
    lib.capset.restype = ctypes.c_int
    return lib


def prepare():
    """Fail before native input on absent capabilities; never try to acquire them."""
    check(os.getresuid() == os.getresgid() == (0, 0, 0))
    check(len(list(Path("/proc/self/task").iterdir())) == 1)
    mask = required()  # Same installed product contract, not a second policy.
    check(type(mask) is int and 0 < mask < 1 << 64 and mask & (1 << 8))
    before = observed()
    check(all(before[k] & mask == mask for k in (b"CapEff", b"CapPrm", b"CapBnd")))
    lib = library()
    # Discover supported bits before making irreversible changes to this child.
    present = []
    for bit in range(64):
        result = lib.prctl(23, bit, 0, 0, 0)  # PR_CAPBSET_READ
        if result < 0:
            check(ctypes.get_errno() == errno.EINVAL and bit > mask.bit_length() - 1)
            break
        check(result in (0, 1) and bool(result) == bool(before[b"CapBnd"] & (1 << bit)))
        if result:
            present.append(bit)
    check(len(list(Path("/proc/self/task").iterdir())) == 1)
    check(lib.prctl(38, 1, 0, 0, 0) == 0)  # PR_SET_NO_NEW_PRIVS
    check(lib.prctl(47, 4, 0, 0, 0) == 0)  # PR_CAP_AMBIENT_CLEAR_ALL
    for bit in present:
        if not mask & (1 << bit):
            check(lib.prctl(24, bit, 0, 0, 0) == 0)  # PR_CAPBSET_DROP, child only
    header, data = Header(0x20080522, 0), (Data * 2)()
    for index in range(2):
        data[index].effective = data[index].permitted = (mask >> (index * 32)) & 0xFFFFFFFF
    check(lib.capset(ctypes.byref(header), data) == 0)
    check(
        observed()
        == {
            b"CapEff": mask,
            b"CapPrm": mask,
            b"CapBnd": mask,
            b"CapInh": 0,
            b"CapAmb": 0,
            b"NoNewPrivs": 1,
        }
    )
    check(os.getresuid() == os.getresgid() == (0, 0, 0))
    check(len(list(Path("/proc/self/task").iterdir())) == 1)
