"""Trusted-operator, unattached VMA bytecode qualification; never an observer.

Build the SIX production programs locally. The fixed packet creates private,
zero-initialized maps and loads programs, but NEVER attaches, arms, updates,
pins, samples a VMA, opens a GPU, or enrolls a source. Synthetic scope labels
are deliberately NOT original execution/custody evidence. No public API/CLI
accepts this packet. Transport/current target checks belong to the operator.
"""

import ctypes as c
import hashlib
import inspect
import json
import os
import platform
import struct
import threading

from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_unix_file_program as files
from gpu_platform_agent import rm_vma_callback_program as callbacks
from gpu_platform_agent import rm_vma_mmap_program as mmap
from gpu_platform_agent.rm_client_context_capture import _ClientContextNative
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import (
    BUILD_ID,
    KERNEL,
    MODULE_SHA256,
    OBJECT_BYTES,
    SRCVERSION,
    _compiled_profile,
    _loaded_profile,
)

PROFILE = "unattached-production-vma-verifier/v1"
MAP_SHAPES = (
    (2, 4, windows.STATE_BYTES, 1, 0),
    (2, 4, windows.RECORD_BYTES, _ClientContextNative.CAPACITY, 0),
    (1, 8, _ClientContextNative.ACTIVE_RECORD_BYTES, _ClientContextNative.CAPACITY, 0),
    *files.SHAPES,
    _ClientContextNative.MAP_SHAPES[2],
    *mmap.SHAPES,
    *callbacks.SHAPES,
)


def check(value):
    if not value:
        raise ValueError("VMAVerifierProbeRejected")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def plan():
    """No kernel IO. Fixed synthetic labels; real production instruction builders."""
    scope = windows.Scope(*(f"00000000-0000-0000-0000-{i:012d}" for i in range(1, 7)), 1, 1, 1, 1)
    symbolic = tuple(range(100, 100 + len(MAP_SHAPES)))
    native, private, bindings = symbolic[:3], symbolic[3:6], symbolic[6]
    mt, objects, mc, mr, ct, cc, cr = symbolic[7:]
    programs = []
    for event in ("mmap", "close", "open"):
        for returning in (True, False):
            common = scope, native, private, bindings
            raw = (
                mmap.instructions(mt, objects, mc, mr, *common, returning)
                if event == "mmap"
                else callbacks.instructions(ct, cc, cr, objects, *common, event, returning)
            )
            programs.append(
                dict(
                    name=event + (":return" if returning else ":entry"),
                    instructions=raw.hex(),
                    sha256=hashlib.sha256(raw).hexdigest(),
                )
            )
    return dict(
        profile=PROFILE,
        synthetic_scope=True,
        maps=[
            dict(symbol=fd, shape=list(shape))
            for fd, shape in zip(symbolic, MAP_SHAPES, strict=True)
        ],
        programs=programs,
    )


def relocate(raw, owned):
    """Relocate ONLY canonical pseudo-map-FD pairs; leave all constants intact."""
    check(type(raw) is bytes and 0 < len(raw) < 8192 and len(raw) % 8 == 0)
    check(
        type(owned) is dict
        and all(type(k) is type(v) is int and 0 <= v < 2**31 for k, v in owned.items())
    )
    check(len(set(owned.values())) == len(owned))
    result = bytearray(raw)
    index = 0
    while index < len(raw):
        op, registers, offset, value = struct.unpack_from("=BBhi", raw, index)
        if op == 0x18:
            check(index + 16 <= len(raw))
            second = struct.unpack_from("=BBhi", raw, index + 8)
            check(second[:3] == (0, 0, 0))
            if registers >> 4:
                check(registers == 0x11 and offset == 0 and second[3] == 0 and value in owned)
                struct.pack_into("=i", result, index + 4, owned[value])
            index += 16
        else:
            check(op != 0)  # No orphan second half of an immediate.
            index += 8
    return bytes(result)


class _Verifier:
    """Only create, info and unattached load. No perf/link/update/pin UAPI."""

    def __init__(self, current):
        check(platform.system() == "Linux" and platform.machine() == "aarch64")
        self.current = current
        self.owner = os.getpid(), threading.get_native_id()
        self.libc = c.CDLL(None, use_errno=True)
        self.libc.syscall.restype = c.c_long
        self.fds = []
        self.closed = False
        self.close_ok = None

    def syscall(self, command, raw):
        check(not self.closed and self.owner == (os.getpid(), threading.get_native_id()))
        check(type(command) is int and command in {0, 5, 15})
        check(self.current() is None)
        data = c.create_string_buffer(raw, len(raw))
        c.set_errno(0)
        result = self.libc.syscall(
            c.c_long(280), c.c_int(command), c.byref(data), c.c_uint(len(raw))
        )
        error = c.get_errno()
        if result >= 0 and command in {0, 5}:
            self.fds.append(result)  # Own cleanup BEFORE any subsequent check.
        if result < 0:
            raise OSError(error, "VMAVerifierKernelRejected")  # No verifier text/address export.
        check(self.current() is None)
        return result

    def map(self, shape):
        fd = self.syscall(0, struct.pack("=5I", *shape))
        data = c.create_string_buffer(88)
        self.syscall(15, struct.pack("=IIQ", fd, 88, c.addressof(data)))
        kind, identity, key, value, capacity, flags = struct.unpack_from("=6I", data.raw)
        check(identity > 0 and (kind, key, value, capacity, flags) == tuple(shape))
        return fd

    def load(self, raw):
        program, license = c.create_string_buffer(raw), c.create_string_buffer(b"GPL\0")
        self.syscall(
            5,
            struct.pack(
                "=IIQQIIQII16s",
                2,
                len(raw) // 8,
                c.addressof(program),
                c.addressof(license),
                0,
                0,
                0,
                0,
                0,
                b"gp_vma_verify",
            ),
        )

    def close(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))
        if self.closed:
            check(self.close_ok is True)
            return
        self.closed, self.close_ok = True, False  # Consume BEFORE closing numeric FDs.
        failed = False
        for fd in reversed(self.fds):
            try:
                os.close(fd)
            except OSError:
                failed = True
        check(not failed)
        self.close_ok = True


def qualify(value, current):
    """Private trusted packet only; load denial is evidence, never retry/attach."""
    check(value["profile"] == PROFILE and value["synthetic_scope"] is True)
    check(len(value["maps"]) == 14 and len(value["programs"]) == 6)
    check(
        tuple(p["name"] for p in value["programs"])
        == tuple(e + ":" + k for e in ("mmap", "close", "open") for k in ("return", "entry"))
    )
    # Validate ALL instruction hashes and relocations BEFORE any map creation.
    symbolic = {row["symbol"]: row["symbol"] for row in value["maps"]}
    check(tuple(symbolic) == tuple(range(100, 114)))
    check(tuple(tuple(row["shape"]) for row in value["maps"]) == MAP_SHAPES)
    raws = []
    for p in value["programs"]:
        raw = bytes.fromhex(p["instructions"])
        check(hashlib.sha256(raw).hexdigest() == p["sha256"])
        check(relocate(raw, symbolic) == raw)
        raws.append(raw)
    backend = _Verifier(current)
    rows, owned = [], {}
    failure = None
    try:
        try:
            for row in value["maps"]:
                owned[row["symbol"]] = backend.map(row["shape"])
        except OSError as error:
            failure = dict(stage="map-create-or-info", errno=error.errno)
        if failure is None:
            for p, raw in zip(value["programs"], raws, strict=True):
                relocated = relocate(raw, owned)
                try:
                    backend.load(relocated)
                except OSError as error:
                    rows.append(dict(name=p["name"], accepted=False, errno=error.errno))
                    failure = dict(stage="program-load", errno=error.errno)
                    break  # No blind retry; preserve exact failed program's identity.
                rows.append(dict(name=p["name"], accepted=True, errno=0))
        check(current() is None)
    finally:
        backend.close()  # No current permission requirement for own cleanup.
    return dict(
        profile=PROFILE,
        plan_sha256=hashlib.sha256(canonical(value)).hexdigest(),
        synthetic_scope=True,
        maps_qualified=len(owned),
        failure=failure,
        programs=rows,
        verifier_accepted=len(rows) == 6 and all(r["accepted"] for r in rows),
        owned_FDs_closed=backend.close_ok is True,
        attached_hooks=0,
        VMA_samples=0,
        GPU_calls=0,
        physical_or_accounting_authority=False,
    )


def packet(boot_id):
    """Freeze the exact code/plan for review BEFORE transmission; no remote IO."""
    from uuid import UUID

    check(type(boot_id) is str and str(UUID(boot_id)) == boot_id)
    imports = "import ctypes as c,hashlib,json,os,platform,stat,struct,threading\nfrom pathlib import Path\n"
    constants = dict(
        PROFILE=PROFILE,
        MAP_SHAPES=MAP_SHAPES,
        KERNEL=KERNEL,
        MODULE_SHA256=MODULE_SHA256,
        BUILD_ID=BUILD_ID,
        SRCVERSION=SRCVERSION,
        OBJECT_BYTES=OBJECT_BYTES,
    )
    code = imports + "\n".join(k + "=" + repr(v) for k, v in constants.items()) + "\n"
    code += "\n".join(
        inspect.getsource(v)
        for v in (
            check,
            canonical,
            relocate,
            _Verifier,
            qualify,
            _compiled_profile,
            _loaded_profile,
        )
    )
    code += "\nPLAN=" + repr(plan()) + "\nBOOT=" + repr(boot_id) + "\n"
    code += """
def main():
    def current():
        check(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0)
        check(platform.machine()=='aarch64' and os.uname().release==KERNEL)
        check(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==BOOT)
        check(Path('/sys/module/nvidia/version').read_text().strip()=='580.178.04')
        check(os.stat('/proc/self/ns/pid').st_ino==os.stat('/proc/1/ns/pid').st_ino)
    _compiled_profile(current)
    result=qualify(PLAN,current)
    _loaded_profile(current)
    current()
    print(json.dumps(result,sort_keys=True),flush=True)
"""
    compile(code, "<fixed-unattached-vma-verifier>", "exec")
    return dict(
        code=code,
        sha256=hashlib.sha256(code.encode()).hexdigest(),
        bytes=len(code.encode()),
        plan_sha256=hashlib.sha256(canonical(plan())).hexdigest(),
    )
