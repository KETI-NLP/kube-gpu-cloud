"""Trusted-operator, unattached VMA bytecode qualification; never an observer.

Build explicit six/ten/fourteen-program VMA/JOINT/context plans locally.
The fixed packet creates private,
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
from gpu_platform_agent import rm_mapping_context_program as context
from gpu_platform_agent import rm_unix_file_program as files
from gpu_platform_agent import rm_vma_callback_program as callbacks
from gpu_platform_agent import rm_vma_dup_program as dup
from gpu_platform_agent import rm_vma_free_program as free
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
JOINT_PROFILE = "unattached-production-vma-joint-verifier/v1"
CONTEXT_PROFILE = "unattached-production-vma-context-verifier/v1"
MAP_SHAPES = (
    (2, 4, windows.STATE_BYTES, 1, 0),
    (2, 4, windows.RECORD_BYTES, _ClientContextNative.CAPACITY, 0),
    (1, 8, _ClientContextNative.ACTIVE_RECORD_BYTES, _ClientContextNative.CAPACITY, 0),
    *files.SHAPES,
    _ClientContextNative.MAP_SHAPES[2],
    *mmap.SHAPES,
    *callbacks.SHAPES,
)
JOINT_MAP_SHAPES = (
    *MAP_SHAPES[:7],
    mmap.SHAPES[0],
    dup.SHARED_MAPPING_SHAPE,
    *mmap.SHAPES[2:],
    *callbacks.JOINT_SHAPES,
    dup.SHAPES[0],
    dup.SHAPES[2],
    free.SHAPES[0],
    free.SHAPES[2],
)
CONTEXT_MAP_SHAPES = (
    *JOINT_MAP_SHAPES[:7],
    (1, 8, 56, 64, 0),
    *JOINT_MAP_SHAPES[8:],
    *context.SHAPES,
    *_ClientContextNative.MAP_SHAPES[:2],
    *((1, 8, 8, 1024, 0),) * 3,
)


def check(value):
    if not value:
        raise ValueError("VMAVerifierProbeRejected")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def _spec(profile):
    check(type(profile) is str and profile in {PROFILE, JOINT_PROFILE, CONTEXT_PROFILE})
    if profile == CONTEXT_PROFILE:
        return CONTEXT_MAP_SHAPES, ("mmap", "close", "open", "dup", "free", "setter", "resolver")
    return (
        (JOINT_MAP_SHAPES, ("mmap", "close", "open", "dup", "free"))
        if profile == JOINT_PROFILE
        else (MAP_SHAPES, ("mmap", "close", "open"))
    )


def plan(*, joint=False, mapping_context=False):
    """No kernel IO. Fixed synthetic labels; real production instruction builders."""
    check(type(joint) is type(mapping_context) is bool and (not mapping_context or joint))
    profile = CONTEXT_PROFILE if mapping_context else JOINT_PROFILE if joint else PROFILE
    shapes, events = _spec(profile)
    labels = tuple(f"00000000-0000-0000-0000-{i:012d}" for i in range(1, 7))
    scope = windows.Scope(
        labels[0], labels[1], labels[2], labels[3], labels[4], labels[5], 1, 1, 1, 1
    )
    symbolic = tuple(range(100, 100 + len(shapes)))
    native, private, bindings = symbolic[:3], symbolic[3:6], symbolic[6]
    mt, objects, mc, mr, ct, cc, cr = symbolic[7:14]
    programs = []
    for event in events:
        for returning in (True, False):
            common = scope, native, private, bindings
            if event == "mmap":
                options = dict(context_objects=symbolic[19]) if mapping_context else {}
                raw = mmap.instructions(mt, objects, mc, mr, *common, returning, **options)
            elif event in {"setter", "resolver"}:
                raw = context.instructions(
                    symbolic[18],
                    symbolic[19],
                    symbolic[20],
                    symbolic[21],
                    scope,
                    native,
                    tuple(symbolic[24:27]),
                    private,
                    (symbolic[22], symbolic[23], bindings),
                    event,
                    returning,
                )
            elif event == "dup":
                raw = dup.instructions(symbolic[14], cc, symbolic[15], objects, *common, returning)
            elif event == "free":
                raw = free.instructions(
                    symbolic[16], cc, symbolic[17], objects, scope, native, bindings, returning
                )
            else:
                options = dict(joint=True, duplicate_rows=symbolic[15]) if joint else {}
                raw = callbacks.instructions(
                    ct, cc, cr, objects, *common, event, returning, **options
                )
            programs.append(
                dict(
                    name=event + (":return" if returning else ":entry"),
                    instructions=raw.hex(),
                    sha256=hashlib.sha256(raw).hexdigest(),
                )
            )
    return dict(
        profile=profile,
        synthetic_scope=True,
        maps=[
            dict(symbol=fd, shape=list(shape)) for fd, shape in zip(symbolic, shapes, strict=True)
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
    check(type(value) is dict and set(value) == {"profile", "synthetic_scope", "maps", "programs"})
    profile = value["profile"]
    shapes, events = _spec(profile)
    check(value["synthetic_scope"] is True)
    check(type(value["maps"]) is type(value["programs"]) is list)
    check(len(value["maps"]) == len(shapes) and len(value["programs"]) == len(events) * 2)
    check(all(type(row) is dict and set(row) == {"symbol", "shape"} for row in value["maps"]))
    check(
        all(
            type(row["symbol"]) is int
            and type(row["shape"]) is list
            and len(row["shape"]) == 5
            and all(type(v) is int for v in row["shape"])
            for row in value["maps"]
        )
    )
    check(
        all(
            type(row) is dict
            and set(row) == {"name", "instructions", "sha256"}
            and all(type(v) is str for v in row.values())
            for row in value["programs"]
        )
    )
    check(
        tuple(p["name"] for p in value["programs"])
        == tuple(e + ":" + k for e in events for k in ("return", "entry"))
    )
    # Validate ALL instruction hashes and relocations BEFORE any map creation.
    symbolic = {row["symbol"]: row["symbol"] for row in value["maps"]}
    check(tuple(symbolic) == tuple(range(100, 100 + len(shapes))))
    check(tuple(tuple(row["shape"]) for row in value["maps"]) == shapes)
    raws = []
    for p in value["programs"]:
        raw = bytes.fromhex(p["instructions"])
        check(hashlib.sha256(raw).hexdigest() == p["sha256"])
        check(relocate(raw, symbolic) == raw)
        raws.append(raw)
    # No mutable caller plan is consumed after kernel IO starts. The approved
    # local snapshot drives every effect/report; observed mutation denies it.
    frozen = canonical(value)
    maps = tuple((row["symbol"], tuple(row["shape"])) for row in value["maps"])
    programs = tuple(zip((p["name"] for p in value["programs"]), raws, strict=True))
    backend = _Verifier(current)
    rows, owned = [], {}
    failure = None
    try:
        try:
            for symbol, shape in maps:
                check(canonical(value) == frozen)
                owned[symbol] = backend.map(shape)
        except OSError as error:
            failure = dict(stage="map-create-or-info", errno=error.errno)
        if failure is None:
            for name, raw in programs:
                check(canonical(value) == frozen)
                relocated = relocate(raw, owned)
                try:
                    backend.load(relocated)
                except OSError as error:
                    rows.append(dict(name=name, accepted=False, errno=error.errno))
                    failure = dict(stage="program-load", errno=error.errno)
                    break  # No blind retry; preserve exact failed program's identity.
                rows.append(dict(name=name, accepted=True, errno=0))
        check(current() is None)
        check(canonical(value) == frozen)
    finally:
        backend.close()  # No current permission requirement for own cleanup.
    return dict(
        profile=profile,
        plan_sha256=hashlib.sha256(frozen).hexdigest(),
        synthetic_scope=True,
        maps_qualified=len(owned),
        failure=failure,
        programs=rows,
        verifier_accepted=len(rows) == len(programs) and all(r["accepted"] for r in rows),
        owned_FDs_closed=backend.close_ok is True,
        attached_hooks=0,
        VMA_samples=0,
        GPU_calls=0,
        physical_or_accounting_authority=False,
    )


def packet(boot_id, *, joint=False, mapping_context=False):
    """Freeze the exact code/plan for review BEFORE transmission; no remote IO."""
    from uuid import UUID

    check(type(joint) is type(mapping_context) is bool and (not mapping_context or joint))
    check(type(boot_id) is str and str(UUID(boot_id)) == boot_id)
    value = plan(joint=joint, mapping_context=mapping_context)
    imports = "import ctypes as c,hashlib,json,os,platform,stat,struct,threading\nfrom pathlib import Path\n"
    constants = dict(
        PROFILE=PROFILE,
        JOINT_PROFILE=JOINT_PROFILE,
        CONTEXT_PROFILE=CONTEXT_PROFILE,
        MAP_SHAPES=MAP_SHAPES,
        JOINT_MAP_SHAPES=JOINT_MAP_SHAPES,
        CONTEXT_MAP_SHAPES=CONTEXT_MAP_SHAPES,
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
            _spec,
            relocate,
            _Verifier,
            qualify,
            _compiled_profile,
            _loaded_profile,
        )
    )
    code += "\nPLAN=" + repr(value) + "\nBOOT=" + repr(boot_id) + "\n"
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
        plan_sha256=hashlib.sha256(canonical(value)).hexdigest(),
    )
