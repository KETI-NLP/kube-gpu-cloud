"""Read-only pinned NVML ALL ABI preflight, never quiescence or GPU authority.

Run before issuing a central group. Reuse the existing exact ABI and library
hash checks; no fallback to partial compute/graphics/MPS lists or driver reset.
Existing original inventory/permission/kernel/source gates still own execution.
"""

import ctypes
import hashlib
import inspect
import json
import os
import socket
import subprocess
import sys
import threading
import time

from gpu_platform_agent.runtime_gpu_driver import _Detail, _library_sha256, _Process
from gpu_platform_agent.scoped_runc import opened
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_gpu_driver import physical_architecture
from gpu_platform_evidence.runtime_gpu_driver import physical_declaration as declaration

PROFILE = "gpu-platform-first-nvml-all-readability/v1"
OBSERVATION_PROFILE = "gpu-platform-first-observation-readability/v1"
OPERATING_PROFILE = "gpu-platform-first-operating-declaration/v1"
NVML_CALLS = frozenset(
    {
        "nvmlInit_v2",
        "nvmlShutdown",
        "nvmlSystemGetDriverVersion",
        "nvmlDeviceGetCount_v2",
        "nvmlDeviceGetHandleByIndex_v2",
        "nvmlDeviceGetArchitecture",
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


def _capture_preflight(execution, expected_scope, current):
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
    from gpu_platform_agent.runtime_rm_history_capture import (
        CLIENT_STORAGE_PROFILE,
        VMA_CONTEXT_PROFILE,
        VMA_CUSTODY_PROFILE,
        VMA_JOINT_PROFILE,
    )

    profile = execution.get("rm_history_observation")
    if profile in {
        VMA_CUSTODY_PROFILE,
        VMA_JOINT_PROFILE,
        VMA_CONTEXT_PROFILE,
        CLIENT_STORAGE_PROFILE,
    }:
        from gpu_platform_agent.runtime_rm_cleanup_probe import _context
        from gpu_platform_agent.runtime_rm_vma_layout import LAYOUT, public_layout

        check(capture is not None and diagnostic is not None)
        assert capture is not None
        original, _, _ = _context(expected_scope["boot_id"], current, driver=True)
        kwargs = (
            dict(joint=True)
            if profile in {VMA_JOINT_PROFILE, VMA_CONTEXT_PROFILE, CLIENT_STORAGE_PROFILE}
            else {}
        )
        check(public_layout(original, **kwargs) == LAYOUT)
        if profile in {VMA_CONTEXT_PROFILE, CLIENT_STORAGE_PROFILE}:
            from gpu_platform_agent.rm_vma_custody_capture import _context_abi

            _context_abi(original)
        original()
        # Readability only. The original capture repeats this before maps/hooks;
        # neither these public offsets nor this report authenticate a source.
        capture = capture | dict(rm_history_observation=profile, rm_vma_public_layout=list(LAYOUT))
    return capture, diagnostic


def probe_template(document, expected_scope, current):
    """Validate the WHOLE operator template before selecting an existing mode.

    v2 observation has no driver/release-source inputs or physical producer.
    v3 still requires its exact ALL query: never fallback after a failed query.
    Explicit v4 validates only its operating declaration, with no driver query,
    source opening or native effects. It is not a pinned policy/Begin/Ready,
    admission, current source/head proof or release authority.
    """
    from gpu_platform_agent.runtime_gpu_host_execution import (
        INFRASTRUCTURE_PROFILE,
        RELEASE_PROFILE,
    )
    from gpu_platform_agent.runtime_gpu_host_execution import (
        OPERATING_PROFILE as OPERATING_EXECUTION,
    )
    from gpu_platform_agent.runtime_member_compile import prepare_template
    from gpu_platform_agent.runtime_rm_history_capture import (
        CLIENT_STORAGE_PROFILE,
        ROOT_FREE_PROFILE,
        VMA_CONTEXT_PROFILE,
        VMA_CUSTODY_PROFILE,
        VMA_JOINT_PROFILE,
    )
    from gpu_platform_evidence import digest
    from gpu_platform_evidence.allocation_lifecycle import NodeScope

    check(callable(current) and current() is None)
    NodeScope(**expected_scope)
    document = prepare_template(document)  # Detached, full original policy checks; no IO.
    execution = document["execution"]
    check(execution["gpu"]["mapping"]["scope"] == expected_scope)
    # The independent resource plan deliberately has no future member/node
    # identity yet. Its original GPUMap carries the checked host scope here;
    # normal post-reservation member binding still supplies node/boot later.
    check(current() is None)
    if execution["bound_profile"] == OPERATING_EXECUTION:
        check(current() is None)
        return dict(
            profile=OPERATING_PROFILE,
            bound_profile=OPERATING_EXECUTION,
            scope=json.loads(canonical(expected_scope)),
            template_sha256=digest(document),
            operating_release_sha256=digest(execution["operating_release"]),
            driver_query_required=False,
            capture_started=False,
            source_authenticated=False,
            native_invoked=False,
            quiescence_verified=False,
            physical_or_execution_or_accounting_authority=False,
        )
    if execution["bound_profile"] == RELEASE_PROFILE:
        return probe_execution(execution, expected_scope, current)
    check(execution["bound_profile"] == INFRASTRUCTURE_PROFILE)
    # Existing v2 cannot carry driver/release_sources (the full compiler above
    # rejects them). Only the explicitly selected original observation is read.
    from gpu_platform_agent.runtime_gsp_origin import opt_in

    check(
        opt_in(execution)
        and execution.get("rm_history_observation")
        in {
            ROOT_FREE_PROFILE,
            VMA_CUSTODY_PROFILE,
            VMA_JOINT_PROFILE,
            VMA_CONTEXT_PROFILE,
            CLIENT_STORAGE_PROFILE,
        }
    )
    capture, diagnostic = _capture_preflight(execution, expected_scope, current)
    check(capture is not None and diagnostic is not None and current() is None)
    return dict(
        profile=OBSERVATION_PROFILE,
        bound_profile=INFRASTRUCTURE_PROFILE,
        scope=json.loads(canonical(expected_scope)),
        template_sha256=digest(document),
        target_driver_preflight=capture,
        gsp_origin_preflight=diagnostic,
        driver_query_required=False,
        capture_started=False,
        source_authenticated=False,
        native_invoked=False,
        quiescence_verified=False,
        physical_or_execution_or_accounting_authority=False,
    )


def probe_execution(execution, expected_scope, current):
    """Legacy v3 driver preflight: exact ALL is mandatory, never a fallback.

    No incoming tenant-selected providers. Capture compatibility precedes ALL;
    neither report is a grant. Native capture repeats exact checks after reserve.
    """
    execution = json.loads(canonical(execution))
    check(type(execution) is dict)
    declared = execution["driver"]
    declaration(declared)
    check(declared["scope"] == expected_scope and callable(current))
    capture, diagnostic = _capture_preflight(execution, expected_scope, current)
    source = globals().get("__committed_probe_code__")
    if source is None:
        source = inspect.getsource(sys.modules[__name__])
    result = probe_isolated(declared, expected_scope, current, source=source)
    if capture is not None:
        check(current() is None)
        result["target_driver_preflight"] = capture
    if diagnostic is not None:
        check(current() is None)
        result["gsp_origin_preflight"] = diagnostic
    return result


CHILD = r"""
import hashlib,json,socket,sys
s=socket.socket(fileno=int(sys.argv[1]));s.settimeout(30)
def send(v):
    raw=json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
    if len(raw)>65536 or s.send(raw)!=len(raw):raise ValueError('protocol')
def read():
    raw,_,flags,_=s.recvmsg(65536)
    if not raw or flags&socket.MSG_TRUNC:raise ValueError('protocol')
    value=json.loads(raw)
    if json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()!=raw:raise ValueError('protocol')
    return value
try:
    v=read()
    if set(v)!={'source','sha256','declaration','scope'} or hashlib.sha256(v['source'].encode()).hexdigest()!=v['sha256']:raise ValueError('protocol')
    namespace={'__name__':'isolated_first_driver_probe'}
    exec(compile(v['source'],'<committed-driver-probe>','exec'),namespace)
    sequence=0
    def current():
        global sequence
        sequence+=1
        if sequence>256:raise ValueError('protocol')
        send({'current':sequence})
        if read()!={'ack':sequence}:raise ValueError('protocol')
    try:
        result=namespace['probe'](v['declaration'],v['scope'],current)
    except BaseException as error:
        cls=namespace.get('NVMLCallRejected')
        if isinstance(cls,type) and isinstance(error,cls):
            send({'error':{'operation':error.operation,'status':error.status}})
        else:send({'error':None})
    else:send({'result':result})
finally:s.close()
"""


def probe_isolated(value, expected_scope, current, *, source):
    """Only metadata in a fresh exec; live caller retains all current checks.

    Source is the committed installer capsule, never a tenant provider. Child
    exit/FD cleanup is NOT GPU quiescence, allocation/fence or refund evidence.
    A failed or uncertain read is never retried in another child.
    """
    import os as process_os

    value = json.loads(canonical(value))
    declaration(value)
    check(value["scope"] == expected_scope and callable(current))
    check(os.getuid() == os.getgid() == 0 and type(source) is str)
    pid, tid = os.getpid(), threading.get_native_id()

    def original():
        check(os.getpid() == pid and threading.get_native_id() == tid)
        check(current() is None)
        check(os.getpid() == pid and threading.get_native_id() == tid)

    original()
    raw = canonical(
        dict(
            source=source,
            sha256=hashlib.sha256(source.encode()).hexdigest(),
            declaration=value,
            scope=expected_scope,
        )
    )
    check(len(raw) <= 65536)
    child = None
    parent, peer = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    deadline = time.monotonic() + 30
    try:
        original()
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-u", "-c", CHILD, str(peer.fileno())],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            pass_fds=(peer.fileno(),),
            env={
                k: v
                for k, v in process_os.environ.items()
                if k in {"PATH", "LANG", "LC_ALL", "LC_CTYPE", "TZ"}
            },
        )
        peer.close()
        parent.settimeout(max(0.001, deadline - time.monotonic()))
        check(parent.send(raw) == len(raw))
        sequence = 0
        while True:
            original()
            remaining = deadline - time.monotonic()
            check(remaining > 0)
            parent.settimeout(remaining)
            raw, _, flags, _ = parent.recvmsg(65536)
            check(raw and not flags & socket.MSG_TRUNC)
            reply = json.loads(raw)
            check(canonical(reply) == raw and type(reply) is dict)
            if set(reply) == {"current"}:
                sequence += 1
                check(
                    sequence <= 256
                    and type(reply["current"]) is int
                    and reply["current"] == sequence
                )
                original()
                ack = canonical(dict(ack=sequence))
                check(parent.send(ack) == len(ack))
                continue
            check(set(reply) in ({"result"}, {"error"}))
            # Result before exit is not success; require terminal EOF and reap.
            check(parent.recvmsg(65536)[0] == b"")
            check(child.wait(timeout=max(0.001, deadline - time.monotonic())) == 0)
            original()
            if "error" in reply:
                error = reply["error"]
                if type(error) is dict and set(error) == {"operation", "status"}:
                    raise NVMLCallRejected(error["operation"], error["status"])
                raise ValueError("FirstDriverALLReadabilityRejected")
            result = reply["result"]
            check(
                type(result) is dict
                and type(result.get("device_count")) is int
                and 0 < result["device_count"] <= 64
            )
            check(
                canonical(result)
                == canonical(
                    dict(
                        profile=PROFILE,
                        scope=value["scope"],
                        library_sha256=value["library_sha256"],
                        driver_version=value["driver_version"],
                        ALL_mode=3,
                        device_count=result["device_count"],
                        metadata_session_closed=True,
                        quiescence_verified=False,
                        physical_or_execution_or_accounting_authority=False,
                    )
                )
            )
            original()
            return result
    finally:
        parent.close()
        peer.close()
        if child is not None and process_os.getpid() == pid:
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()  # Only our original metadata Popen, never an incoming PID.
                child.wait(timeout=3)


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
            ("nvmlDeviceGetArchitecture", (H, P(U))),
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
                architecture = U(2**32 - 1)
                nvml_ok(
                    "nvmlDeviceGetArchitecture",
                    functions["nvmlDeviceGetArchitecture"](handle, ctypes.byref(architecture)),
                )
                physical_architecture(architecture.value)
                original()  # Revocation during the eligibility query cannot authorize ALL.
                array = (_Process * 4096)()
                for process in array:
                    process.used = process.protected = 2**64 - 1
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
                # Availability, not quiescence: written nonzero usage is readable.
                check(
                    all(p.used < 2**64 - 1 and p.protected < 2**64 - 1 for p in array[: body.count])
                )
                after_architecture = U(2**32 - 1)
                nvml_ok(
                    "nvmlDeviceGetArchitecture",
                    functions["nvmlDeviceGetArchitecture"](
                        handle, ctypes.byref(after_architecture)
                    ),
                )
                physical_architecture(after_architecture.value)
                check(after_architecture.value == architecture.value)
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
