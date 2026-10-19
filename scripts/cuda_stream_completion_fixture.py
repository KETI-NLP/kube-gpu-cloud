"""Opt-in, own 16KiB CUDA stream qualification; NEVER release authority.

The live runner must pin the approved host/library/GPU and hold the original
child pidfd BEFORE calling run in that child. Importing this module loads no
CUDA library and does not touch a device. Tests use explicit synthetic ports.
No CLI defaults, discovery/adoption, accounting, source signing or fallback.
"""

import ctypes as c
import hashlib
import os
import threading
from uuid import UUID

BYTES = 16384
NOT_READY = 600
HOST_FN = c.CFUNCTYPE(None, c.c_void_p)
# On an uncertain native cleanup, never garbage-collect a callback that CUDA
# might still call. The dedicated qualification child must terminate normally;
# no automatic kill, retry, handle adoption or claim of physical release.
_UNCERTAIN_CALLBACKS = []


def check(value):
    if not value:
        raise ValueError("CUDAStreamFixtureRejected")


def signatures():
    H, U, J, D, S = c.c_void_p, c.c_uint, c.c_int, c.c_uint64, c.c_size_t
    return {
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


class _Calls:
    def __init__(self, library, current):
        self.owner = os.getpid(), threading.get_native_id()
        self.current = current
        self.rows = []
        self.functions = {}
        check(c.sizeof(c.c_void_p) == c.sizeof(c.c_size_t) == 8)
        for name, args in signatures().items():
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


def run(library, *, gpu_uuid, current, checkpoint):
    """One NEW diagnostic experiment, not recovery of an older observation.

    A bounded host function holds ONLY our stream's following memset/events.
    It calls no CUDA API and waits on no GPU work. The caller acknowledges the
    pending checkpoint before we release it. Destroying the first pending event
    must return 0 while the SECOND recorded event still returns NOT_READY.
    No destroyed handle is queried/retried. All cleanup is original-owner only,
    independent of revoked sampling permission; errors remain explicit.
    """
    check(type(gpu_uuid) is str and gpu_uuid.startswith("GPU-"))
    check(str(UUID(gpu_uuid[4:])) == gpu_uuid[4:])
    check(callable(current) and callable(checkpoint))
    calls = _Calls(library, current)
    resources = {"context": None, "stream": None, "first": None, "last": None, "memory": None}
    entered, release, departed, expired = (threading.Event() for _ in range(4))
    cleanup_errors, phases = [], []
    failure = None
    callback = None
    launched = False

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
        create("context", "cuCtxCreate_v2", 4, device)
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

        callback = HOST_FN(host_function)
        calls.invoke("cuLaunchHostFunc", resources["stream"], callback, None)
        launched = True
        calls.invoke("cuMemsetD8Async", resources["memory"], 0xA5, BYTES, resources["stream"])
        for key in ("first", "last"):
            calls.invoke("cuEventRecord", resources[key], resources["stream"])
        check(entered.wait(10) and not departed.is_set())
        calls.invoke("cuEventQuery", resources["first"], expected=NOT_READY)
        consume("first", "cuEventDestroy_v2")
        calls.invoke("cuEventQuery", resources["last"], expected=NOT_READY)
        emit("pending", pending_event_destroy_status=0, following_recorded_event_status=NOT_READY)
        check(not expired.is_set() and not departed.is_set())
        calls.invoke("cuEventQuery", resources["last"], expected=NOT_READY)
        release.set()
        calls.invoke("cuEventSynchronize", resources["last"])
        calls.invoke("cuEventQuery", resources["last"])
        check(departed.is_set() and not expired.is_set())
        returned = (c.c_ubyte * BYTES)()
        calls.invoke("cuMemcpyDtoH_v2", c.cast(returned, c.c_void_p), resources["memory"], BYTES)
        check(bytes(returned) == bytes([0xA5]) * BYTES)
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
        for key, name in (
            ("memory", "cuMemFree_v2"),
            ("last", "cuEventDestroy_v2"),
            ("first", "cuEventDestroy_v2"),
            ("stream", "cuStreamDestroy_v2"),
            ("context", "cuCtxDestroy_v2"),
        ):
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
    return {
        "profile": "own-cuda-stream-qualification/v1",
        "success": failure is None and not cleanup_errors,
        "error": failure,
        "cleanup_errors": cleanup_errors,
        "phases": phases,
        "calls": calls.rows,
        "callback_expired": expired.is_set(),
        "physical_or_execution_or_accounting_authority": False,
        "whole_factory_live_source_S1_or_settlement_accepted": False,
    }
