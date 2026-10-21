"""Opt-in, own 16KiB CUDA stream qualification; NEVER release authority.

The live runner must pin the approved host/library/GPU and hold the original
child pidfd BEFORE calling run in that child. Importing this module loads no
CUDA library and does not touch a device. Tests use explicit synthetic ports.
No CLI defaults, discovery/adoption, accounting, source signing or fallback.
"""

import ctypes as c
import hashlib
import os
import struct
import threading
from typing import Any
from uuid import UUID

BYTES = 16384
NOT_READY = 600
HOST_FN = c.CFUNCTYPE(None, c.c_void_p)
# On an uncertain native cleanup, never garbage-collect a callback that CUDA
# might still call. The dedicated qualification child must terminate normally;
# no automatic kill, retry, handle adoption or claim of physical release.
_UNCERTAIN_CALLBACKS = []

# Fixed, bounded PTX; no incoming program, compiler, path or kernel parameters.
# One thread writes one uint32 in the existing 16KiB allocation. PTX 8.0's
# virtual sm_80 target is JIT input, NOT a claim about the host's architecture.
KERNEL_PTX = b""".version 8.0
.target sm_80
.address_size 64
.visible .entry gp_vector(.param .u64 output) {
    .reg .pred p;
    .reg .b32 r<5>;
    .reg .b64 d<3>;
    ld.param.u64 d0, [output];
    mov.u32 r0, %ctaid.x;
    mov.u32 r1, %ntid.x;
    mov.u32 r2, %tid.x;
    mad.lo.u32 r3, r0, r1, r2;
    setp.ge.u32 p, r3, 4096;
    @p bra done;
    mul.wide.u32 d1, r3, 4;
    add.u64 d2, d0, d1;
    mad.lo.u32 r4, r3, 3, 7;
    st.global.u32 [d2], r4;
done:
    ret;
}
"""

# The same 4096 outputs, but finite data-dependent device work with NO CPU
# callback in front of it. A pending event proves submitted work is incomplete,
# NOT that a particular SM has started or that the driver physically returned it.
QUEUED_ITERATIONS = 1 << 22
QUEUED_PTX = b""".version 8.0
.target sm_80
.address_size 64
.visible .entry gp_vector(.param .u64 output) {
    .reg .pred p;
    .reg .b32 r<7>;
    .reg .b64 d<3>;
    ld.param.u64 d0, [output];
    mov.u32 r0, %ctaid.x;
    mov.u32 r1, %ntid.x;
    mov.u32 r2, %tid.x;
    mad.lo.u32 r3, r0, r1, r2;
    setp.ge.u32 p, r3, 4096;
    @p bra done;
    mul.wide.u32 d1, r3, 4;
    add.u64 d2, d0, d1;
    add.u32 r4, r3, 7;
    mov.u32 r6, 4194304;
again:
    mad.lo.u32 r4, r4, 1664525, 1013904223;
    sub.u32 r6, r6, 1;
    setp.ne.u32 p, r6, 0;
    @p bra again;
    st.global.u32 [d2], r4;
done:
    ret;
}
"""


def _queued_expected():
    # Compose affine transforms modulo 2^32, rather than execute 2^22 CPU steps.
    multiplier, increment, a, b, steps = 1664525, 1013904223, 1, 0, QUEUED_ITERATIONS
    mask = (1 << 32) - 1
    while steps:
        if steps & 1:
            a, b = multiplier * a & mask, (multiplier * b + increment) & mask
        increment = (multiplier + 1) * increment & mask
        multiplier = multiplier * multiplier & mask
        steps >>= 1
    return struct.pack("<4096I", *((a * (i + 7) + b) & mask for i in range(4096)))


def check(value):
    if not value:
        raise ValueError("CUDAStreamFixtureRejected")


def signatures(*, kernel=False, queued=False):
    check(type(kernel) is type(queued) is bool and (not queued or kernel))
    H, U, J, D, S = c.c_void_p, c.c_uint, c.c_int, c.c_uint64, c.c_size_t
    result = {
        "cuInit": (U,),
        "cuDeviceGetCount": (c.POINTER(J),),
        "cuDeviceGet": (c.POINTER(J), J),
        "cuDeviceGetUuid_v2": (c.POINTER(c.c_ubyte * 16), J),
        "cuCtxCreate_v2": (c.POINTER(H), U, J),
        "cuStreamCreate": (c.POINTER(H), U),
        "cuEventCreate": (c.POINTER(H), U),
        "cuMemAlloc_v2": (c.POINTER(D), S),
        "cuLaunchHostFunc": (H, HOST_FN, H),
        "cuMemsetD8Async": (D, c.c_ubyte, S, H),
        "cuEventRecord": (H, H),
        "cuEventQuery": (H,),
        "cuEventSynchronize": (H,),
        "cuMemcpyDtoH_v2": (H, D, S),
        "cuStreamSynchronize": (H,),
        "cuMemFree_v2": (D,),
        "cuEventDestroy_v2": (H,),
        "cuStreamDestroy_v2": (H,),
        "cuCtxDestroy_v2": (H,),
    }
    if kernel:
        result.update(
            cuModuleLoadData=(c.POINTER(H), H),
            cuModuleGetFunction=(c.POINTER(H), H, c.c_char_p),
            cuLaunchKernel=(H, U, U, U, U, U, U, U, H, c.POINTER(H), c.POINTER(H)),
            cuModuleUnload=(H,),
        )
    if queued:
        result["cuDeviceGetAttribute"] = (c.POINTER(J), J, J)
    return result


class _Calls:
    def __init__(self, library, current, *, kernel=False, queued=False):
        self.owner = os.getpid(), threading.get_native_id()
        self.current = current
        self.rows = []
        self.functions = {}
        check(c.sizeof(c.c_void_p) == c.sizeof(c.c_size_t) == 8)
        for name, args in signatures(kernel=kernel, queued=queued).items():
            function = getattr(library, name)
            function.argtypes, function.restype = list(args), c.c_int
            self.functions[name] = function

    def owned(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))

    def invoke(self, name, *args, expected=0, cleanup=False):
        self.owned()  # BEFORE inherited CUDA handles, even for cleanup.
        check(type(expected) is int)
        check(expected == 0 or name == "cuEventQuery" and expected == NOT_READY)
        if not cleanup:
            check(self.current() is None)
        result = self.functions[name](*args)
        check(type(result) is int)
        self.rows.append({"operation": name, "status": result, "cleanup": cleanup})
        check(result == expected)
        return result


def run(library, *, gpu_uuid, current, checkpoint, kernel=False, queued=False):
    """One NEW diagnostic experiment, not recovery of an older observation.

    A bounded host function holds ONLY our stream's following memset/events.
    It calls no CUDA API and waits on no GPU work. The caller acknowledges the
    pending checkpoint before we release it. Destroying the first pending event
    must return 0 while the SECOND recorded event still returns NOT_READY.
    No destroyed handle is queried/retried. All cleanup is original-owner only,
    independent of revoked sampling permission; errors remain explicit.

    Explicit kernel=True, queued=True omits that host function and submits a
    fixed finite device loop. NOT_READY means submitted work is incomplete,
    not verified device start, continued execution at exit, or physical return.
    No caller shader, work count, deadline, grid or physical authority is added.
    """
    check(type(kernel) is type(queued) is bool and (not queued or kernel))
    check(type(gpu_uuid) is str and gpu_uuid.startswith("GPU-"))
    check(str(UUID(gpu_uuid[4:])) == gpu_uuid[4:])
    check(callable(current) and callable(checkpoint))
    calls = _Calls(library, current, kernel=kernel, queued=queued)
    resources: dict[str, Any] = {
        "context": None,
        "stream": None,
        "first": None,
        "last": None,
        "memory": None,
    }
    if kernel:
        resources.update(module=None, function=None)
    entered, release, departed, expired = (threading.Event() for _ in range(4))
    cleanup_errors, phases = [], []
    failure = None
    callback = None
    launched = False
    watchdog = None

    def emit(phase, **fields):
        calls.owned()
        check(current() is None)
        row = {"phase": phase, **fields}
        phases.append(row)
        check(checkpoint(dict(row)) is None)
        calls.owned()
        check(current() is None)

    def create(key, name, *args, pointer=c.c_void_p):
        value = pointer()
        calls.invoke(name, c.byref(value), *args)
        # Retain BEFORE another current() / checkpoint can fail.
        resources[key] = value
        check(value.value)

    def consume(key, name):
        calls.owned()
        value = resources[key]
        check(value is not None)
        resources[key] = None  # Consume BEFORE an uncertain effect. Never retry.
        calls.invoke(name, value, cleanup=True)

    try:
        calls.invoke("cuInit", 0)
        count, device = c.c_int(), c.c_int()
        calls.invoke("cuDeviceGetCount", c.byref(count))
        check(count.value == 1)
        calls.invoke("cuDeviceGet", c.byref(device), 0)
        uuid = (c.c_ubyte * 16)()
        calls.invoke("cuDeviceGetUuid_v2", c.byref(uuid), device)
        check("GPU-" + str(UUID(bytes=bytes(uuid))) == gpu_uuid)
        if queued:
            watchdog = c.c_int(-1)
            calls.invoke("cuDeviceGetAttribute", c.byref(watchdog), 17, device)
            check(watchdog.value in (0, 1))  # Readback is information, not authority.
        create("context", "cuCtxCreate_v2", 4, device)
        if kernel:
            ptx = QUEUED_PTX if queued else KERNEL_PTX
            create("module", "cuModuleLoadData", c.cast(c.c_char_p(ptx), c.c_void_p))
            create("function", "cuModuleGetFunction", resources["module"], b"gp_vector")
        create("stream", "cuStreamCreate", 1)  # Nonblocking; no default stream.
        create("first", "cuEventCreate", 2)  # Disable timing; never IPC.
        create("last", "cuEventCreate", 2)
        create("memory", "cuMemAlloc_v2", BYTES, pointer=c.c_uint64)
        emit("allocated", requested_bytes=BYTES)

        def host_function(_):
            # CUDA invokes this on its own thread: no CUDA or current callback.
            entered.set()
            if not release.wait(45):
                expired.set()  # Fixture failure, never successful completion.
            departed.set()

        if not queued:
            callback = HOST_FN(host_function)
            calls.invoke("cuLaunchHostFunc", resources["stream"], callback, None)
            launched = True
        if kernel:
            parameters = (c.c_void_p * 1)(c.addressof(resources["memory"]))
            calls.invoke(
                "cuLaunchKernel",
                resources["function"],
                16,
                1,
                1,
                256,
                1,
                1,
                0,
                resources["stream"],
                parameters,
                None,
            )
        else:
            calls.invoke("cuMemsetD8Async", resources["memory"], 0xA5, BYTES, resources["stream"])
        for key in ("first", "last"):
            calls.invoke("cuEventRecord", resources[key], resources["stream"])
        if not queued:
            check(entered.wait(10) and not departed.is_set())
        calls.invoke("cuEventQuery", resources["first"], expected=NOT_READY)
        consume("first", "cuEventDestroy_v2")
        calls.invoke("cuEventQuery", resources["last"], expected=NOT_READY)
        emit("pending", pending_event_destroy_status=0, following_recorded_event_status=NOT_READY)
        check(not expired.is_set() and not departed.is_set())
        if not queued:
            # The CPU gate holds this state. Finite queued work can legitimately
            # finish while the original parent acknowledges its pending sample.
            calls.invoke("cuEventQuery", resources["last"], expected=NOT_READY)
        release.set()
        calls.invoke("cuEventSynchronize", resources["last"])
        calls.invoke("cuEventQuery", resources["last"])
        check((queued or departed.is_set()) and not expired.is_set())
        returned = (c.c_ubyte * BYTES)()
        calls.invoke("cuMemcpyDtoH_v2", c.cast(returned, c.c_void_p), resources["memory"], BYTES)
        expected = (
            (
                _queued_expected()
                if queued
                else struct.pack("<4096I", *(3 * i + 7 for i in range(4096)))
            )
            if kernel
            else bytes([0xA5]) * BYTES
        )
        check(bytes(returned) == expected)
        emit("complete", event_status=0, data_sha256=hashlib.sha256(bytes(returned)).hexdigest())
    except BaseException as error:
        failure = type(error).__name__  # No handles, addresses or arbitrary caller data.
    finally:
        release.set()  # ONLY our CPU gate, including permission loss / EOF.
        if resources["stream"] is not None:
            try:
                calls.invoke("cuStreamSynchronize", resources["stream"], cleanup=True)
            except BaseException as error:
                cleanup_errors.append({"resource": "stream-sync", "error": type(error).__name__})
        order: tuple[tuple[str, str], ...] = (
            ("memory", "cuMemFree_v2"),
            ("last", "cuEventDestroy_v2"),
            ("first", "cuEventDestroy_v2"),
            ("stream", "cuStreamDestroy_v2"),
        )
        if kernel:
            # A function is module-owned; never free it as a separate handle.
            resources["function"] = None
            order += (("module", "cuModuleUnload"),)
        order += (("context", "cuCtxDestroy_v2"),)
        for key, name in order:
            if resources[key] is not None:
                try:
                    consume(key, name)
                except BaseException as error:
                    cleanup_errors.append({"resource": key, "error": type(error).__name__})
        if callback is not None and launched and (cleanup_errors or not departed.is_set()):
            _UNCERTAIN_CALLBACKS.append(callback)
    if failure is None and not cleanup_errors:
        try:
            emit("closed", explicit_cleanup_status=0, original_process_still_alive=True)
        except BaseException as error:
            failure = type(error).__name__
    result: dict[str, Any] = {
        "profile": "own-cuda-queued-kernel-qualification/v1"
        if queued
        else "own-cuda-kernel-qualification/v1"
        if kernel
        else "own-cuda-stream-qualification/v1",
        "success": failure is None and not cleanup_errors,
        "error": failure,
        "cleanup_errors": cleanup_errors,
        "phases": phases,
        "calls": calls.rows,
        "callback_expired": expired.is_set(),
        "physical_or_execution_or_accounting_authority": False,
        "whole_factory_live_source_S1_or_settlement_accepted": False,
    }
    if kernel:
        result["kernel"] = {
            "PTX_sha256": hashlib.sha256(QUEUED_PTX if queued else KERNEL_PTX).hexdigest(),
            "output_elements": 4096,
            "requested_bytes": BYTES,
            "grid": [16, 1, 1],
            "block": [256, 1, 1],
        }
        if queued:
            result["kernel"].update(
                CPU_host_gate=False,
                loop_iterations=QUEUED_ITERATIONS,
                device_execution_start_verified=False,
                kernel_exec_timeout=watchdog.value if watchdog is not None else None,
            )
    return result
