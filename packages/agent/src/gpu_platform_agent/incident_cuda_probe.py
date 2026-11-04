"""Fixed own-context CUDA child. No kernel, caller program, reset or old handle."""

import ctypes as c
import hashlib
import os
import re
import signal
import sys
import threading
import time
from uuid import UUID

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_driver as contract
from gpu_platform_evidence.node_observation import require

from gpu_platform_agent import incident_maintenance as host
from gpu_platform_agent.runtime_gpu_driver import _library_sha256


def signatures():
    H, U, J, D, S, P = c.c_void_p, c.c_uint, c.c_int, c.c_uint64, c.c_size_t, c.POINTER
    return {
        "cuInit": (U,),
        "cuDriverGetVersion": (P(J),),
        "cuDeviceGetCount": (P(J),),
        "cuDeviceGet": (P(J), J),
        "cuDeviceGetUuid_v2": (P(c.c_ubyte * 16), J),
        "cuDeviceGetPCIBusId": (c.c_char_p, J, J),
        "cuCtxCreate_v2": (P(H), U, J),
        "cuMemAlloc_v2": (P(D), S),
        "cuMemsetD8_v2": (D, c.c_ubyte, S),
        "cuCtxSynchronize": (),
        "cuMemcpyDtoH_v2": (H, D, S),
        "cuMemFree_v2": (D,),
        "cuCtxDestroy_v2": (H,),
    }


def pci(value):
    match = re.fullmatch(r"([0-9a-fA-F]{4,8}):([0-9a-fA-F]{2}):([0-9a-fA-F]{2})\.([0-7])", value)
    require(match is not None)
    assert match is not None
    return tuple(int(part, 16) for part in match.groups())


def exercise(library, binding, current):
    """Only our newly created contexts/memory. Errors never retry a destructor."""
    require(c.sizeof(c.c_void_p) == c.sizeof(c.c_size_t) == 8)
    owner = os.getpid(), threading.get_native_id()
    functions = {}
    for name, args in signatures().items():
        function = getattr(library, name)
        function.argtypes, function.restype = list(args), c.c_int
        functions[name] = function

    def call(name, *args, cleanup=False, rows=None):
        require(owner == (os.getpid(), threading.get_native_id()))
        if not cleanup:
            current()
        status = functions[name](*args)
        require(type(status) is int)
        if rows is not None:
            rows.append(dict(operation=name, status=status))
        require(status == 0)

    call("cuInit", 0)
    version, count = c.c_int(), c.c_int()
    call("cuDriverGetVersion", c.byref(version))
    call("cuDeviceGetCount", c.byref(count))
    require(0 < count.value <= 64)
    found = {}
    for ordinal in range(count.value):
        device, uid, bus = c.c_int(), (c.c_ubyte * 16)(), c.create_string_buffer(64)
        call("cuDeviceGet", c.byref(device), ordinal)
        call("cuDeviceGetUuid_v2", c.byref(uid), device)
        call("cuDeviceGetPCIBusId", bus, len(bus), device)
        name = "GPU-" + str(UUID(bytes=bytes(uid)))
        require(name not in found)
        found[name] = device, bus.value.decode("ascii")
    devices = []
    for expected in binding["devices"]:
        require(expected["uuid"] in found)
        device, bus_id = found[expected["uuid"]]
        require(pci(bus_id) == pci(expected["pci"]))
        context, memory = c.c_void_p(), c.c_uint64()
        context_owned = memory_owned = False
        rows: list[dict] = []
        failure, cleanup_failed = None, False
        output = c.create_string_buffer(contract.SIZE)
        try:
            call("cuCtxCreate_v2", c.byref(context), 4, device, rows=rows)
            context_owned = True  # Retain BEFORE another current check can fail.
            require(bool(context.value))
            call("cuMemAlloc_v2", c.byref(memory), contract.SIZE, rows=rows)
            memory_owned = True
            require(bool(memory.value))
            call("cuMemsetD8_v2", memory, 0xA5, contract.SIZE, rows=rows)
            call("cuCtxSynchronize", rows=rows)
            call("cuMemcpyDtoH_v2", c.byref(output), memory, contract.SIZE, rows=rows)
            require(output.raw == b"\xa5" * contract.SIZE)
        except BaseException as error:
            failure = error
        finally:
            # Revoked sampling/deadline cannot prohibit disposal of our own
            # resource. Consume BEFORE uncertain cleanup; never retry on error.
            if memory_owned:
                memory_owned = False
                try:
                    call("cuMemFree_v2", memory, cleanup=True, rows=rows)
                except BaseException:
                    cleanup_failed = True
            if context_owned:
                context_owned = False
                try:
                    call("cuCtxDestroy_v2", context, cleanup=True, rows=rows)
                except BaseException:
                    cleanup_failed = True
        require(failure is None and not cleanup_failed)
        current()
        devices.append(
            dict(
                device=expected,
                bytes=contract.SIZE,
                pattern_sha256=hashlib.sha256(output.raw).hexdigest(),
                calls=rows,
            )
        )
    return dict(
        cuda_driver_api_version=version.value,
        devices=devices,
        host_before_sha256=binding["after_sha256"],
        host_after_sha256=binding["after_sha256"],
    )


def worker(fd, binding, maintenance_scope, expected_host):
    contract.scope(binding)
    require(os.getuid() == os.getgid() == 0)
    require(digest(expected_host) == binding["after_sha256"])
    require(host.host_snapshot(maintenance_scope) == expected_host)
    os.lseek(fd, 0, os.SEEK_SET)
    require(_library_sha256(fd) == binding["library_sha256"])
    owner, deadline = (os.getpid(), threading.get_native_id()), time.monotonic() + 40

    def current():
        require(owner == (os.getpid(), threading.get_native_id()) and time.monotonic() < deadline)
        require(
            host._read("/proc/sys/kernel/random/boot_id", 64).decode().strip() == binding["boot_id"]
        )

    current()
    library = c.CDLL(f"/proc/self/fd/{fd}", mode=os.RTLD_NOW | os.RTLD_LOCAL)
    require(type(library) is c.CDLL)
    value = exercise(library, binding, current)
    require(host.host_snapshot(maintenance_scope) == expected_host)
    os.lseek(fd, 0, os.SEEK_SET)
    require(_library_sha256(fd) == binding["library_sha256"])
    current()
    return contract.result(value, binding)


def arm_parent_death(parent_pid):
    """Only this diagnostic child dies with its original parent; no host setting."""
    require(type(parent_pid) is int and parent_pid > 1 and os.getppid() == parent_pid)
    libc = c.CDLL(None, use_errno=True)
    function = libc.prctl
    function.restype = c.c_int
    function.argtypes = [c.c_int, c.c_ulong, c.c_ulong, c.c_ulong, c.c_ulong]
    require(function(1, signal.SIGKILL, 0, 0, 0) == 0)  # PR_SET_PDEATHSIG
    require(os.getppid() == parent_pid)  # Parent may have died before arming.


def main():
    require(len(sys.argv) == 2 and sys.argv[1].isascii() and sys.argv[1].isdigit())
    raw = sys.stdin.buffer.read(contract.MAX_BYTES + 1)
    require(len(raw) <= contract.MAX_BYTES)
    from gpu_platform_agent.strict_json import decode_json

    body = decode_json(raw, "driver probe child")
    arm_parent_death(body["parent_pid"])
    value = worker(int(sys.argv[1]), body["binding"], body["maintenance_scope"], body["host"])
    sys.stdout.buffer.write(canonical(value))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # No raw CUDA, environment, credentials or traceback on the wire.
        sys.stderr.write("IncidentDriverProbeFailed\n")
        raise SystemExit(1) from None
