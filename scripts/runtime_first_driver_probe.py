"""Read-only pinned NVML ALL ABI preflight, never quiescence or GPU authority.

Run before issuing a central group. Reuse the existing exact ABI and library
hash checks; no fallback to partial compute/graphics/MPS lists or driver reset.
Existing original inventory/permission/kernel/source gates still own execution.
"""

import ctypes
import json
import os
import threading

from gpu_platform_agent.runtime_gpu_driver import _Detail, _library_sha256, _Process
from gpu_platform_agent.scoped_runc import opened
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_gpu_driver import physical_declaration as declaration

PROFILE = "gpu-platform-first-nvml-all-readability/v1"
NVML_CALLS = frozenset(
    {
        "nvmlInit_v2",
        "nvmlShutdown",
        "nvmlSystemGetDriverVersion",
        "nvmlDeviceGetCount_v2",
        "nvmlDeviceGetHandleByIndex_v2",
        "nvmlDeviceGetRunningProcessDetailList",
    }
)


def check(value):
    if not value:
        raise ValueError("FirstDriverALLReadabilityRejected")


class NVMLCallRejected(ValueError):
    """Closed API name/numeric status only, never library or remote error text.

    A mode-3 invalid-argument is not a no-permission response or an empty ALL
    inventory. No retry, alternate mode, readiness or authority is implied.
    """

    def __init__(self, operation, status):
        check(type(operation) is str and operation in NVML_CALLS)
        check(type(status) is int and 0 < status < 2**32)
        self.operation, self.status = operation, status
        super().__init__(f"FirstDriverALLReadabilityRejected:{operation}:{status}")


def nvml_ok(operation, status):
    check(type(operation) is str and operation in NVML_CALLS)
    check(type(status) is int and 0 <= status < 2**32)
    if status:
        raise NVMLCallRejected(operation, status)


def probe_execution(execution, expected_scope, current):
    """Trusted prepared installation, not incoming tenant-selected providers.

    Compatibility of opt-in capture is checked before reserve/S1/bootstrap.
    Existing ALL preflight is still mandatory; neither report is a grant.
    The original native capture repeats its own exact checks AFTER reserve.
    """
    execution = json.loads(canonical(execution))
    check(type(execution) is dict)
    declared = execution["driver"]
    declaration(declared)
    check(declared["scope"] == expected_scope and callable(current))
    capture = None
    diagnostic = None
    from gpu_platform_agent.runtime_gsp_origin import opt_in

    if opt_in(execution):
        from gpu_platform_agent.gsp_origin_trace import preflight as gsp_preflight

        diagnostic = gsp_preflight(boot_id=expected_scope["boot_id"], current=current)
    if "target_driver_observation" in execution:
        from gpu_platform_agent.runtime_target_driver_preflight import preflight

        capture = preflight(
            boot_id=expected_scope["boot_id"],
            profile=execution["target_driver_observation"],
            current=current,
        )
    result = probe(declared, expected_scope, current)
    if capture is not None:
        check(current() is None)
        result["target_driver_preflight"] = capture
    if diagnostic is not None:
        check(current() is None)
        result["gsp_origin_preflight"] = diagnostic
    return result


def probe(value, expected_scope, current):
    value = json.loads(canonical(value))
    declaration(value)
    check(value["scope"] == expected_scope and callable(current))
    check(os.getuid() == os.getgid() == 0)
    check(ctypes.sizeof(_Detail) == 24 and ctypes.sizeof(_Process) == 32)
    pid, thread = os.getpid(), threading.get_native_id()

    def original():
        check(os.getpid() == pid and threading.get_native_id() == thread)
        check(current() is None)

    original()
    U, H, P = ctypes.c_uint, ctypes.c_void_p, ctypes.POINTER
    with opened(value["library"], directory=False) as fd:
        check(_library_sha256(fd) == value["library_sha256"])
        library = ctypes.CDLL(f"/proc/self/fd/{fd}", mode=os.RTLD_LOCAL | os.RTLD_NOW)
        signatures = [
            ("nvmlInit_v2", ()),
            ("nvmlShutdown", ()),
            ("nvmlSystemGetDriverVersion", (ctypes.c_char_p, U)),
            ("nvmlDeviceGetCount_v2", (P(U),)),
            ("nvmlDeviceGetHandleByIndex_v2", (U, P(H))),
            ("nvmlDeviceGetRunningProcessDetailList", (H, P(_Detail))),
        ]
        functions = {}
        for name, arguments in signatures:
            fn = getattr(library, name)
            fn.argtypes, fn.restype = arguments, U
            functions[name] = fn
        original()
        # Capture cleanup before init; loss of the original check cannot skip
        # cleanup of this SAME metadata session or authorize reconnect/retry.
        shutdown = functions["nvmlShutdown"]
        try:
            nvml_ok("nvmlInit_v2", functions["nvmlInit_v2"]())
            original()
            version = ctypes.create_string_buffer(96)
            nvml_ok(
                "nvmlSystemGetDriverVersion", functions["nvmlSystemGetDriverVersion"](version, 96)
            )
            check(version.value.decode("ascii") == value["driver_version"])
            count = U()
            nvml_ok(
                "nvmlDeviceGetCount_v2", functions["nvmlDeviceGetCount_v2"](ctypes.byref(count))
            )
            check(0 < count.value <= 64)
            for index in range(count.value):
                original()
                handle = H()
                nvml_ok(
                    "nvmlDeviceGetHandleByIndex_v2",
                    functions["nvmlDeviceGetHandleByIndex_v2"](index, ctypes.byref(handle)),
                )
                check(handle.value)
                array = (_Process * 4096)()
                body = _Detail(ctypes.sizeof(_Detail) | (1 << 24), 3, 4096, array)
                nvml_ok(
                    "nvmlDeviceGetRunningProcessDetailList",
                    functions["nvmlDeviceGetRunningProcessDetailList"](handle, ctypes.byref(body)),
                )
                check(
                    body.version == ctypes.sizeof(_Detail) | (1 << 24)
                    and body.mode == 3
                    and body.count <= 4096
                )
                check(ctypes.addressof(body.processes.contents) == ctypes.addressof(array))
                original()
            after = U()
            nvml_ok(
                "nvmlDeviceGetCount_v2", functions["nvmlDeviceGetCount_v2"](ctypes.byref(after))
            )
            check(after.value == count.value)
        finally:
            nvml_ok("nvmlShutdown", shutdown())
        original()
    original()
    return dict(
        profile=PROFILE,
        scope=value["scope"],
        library_sha256=value["library_sha256"],
        driver_version=value["driver_version"],
        ALL_mode=3,
        device_count=count.value,
        metadata_session_closed=True,
        quiescence_verified=False,
        physical_or_execution_or_accounting_authority=False,
    )
