"""Official inherited kubelet startup, not discovery/adoption/primary install.

One private approved original startup/Pod/member wire + actor and inherited
kubelet/listener descriptors. Reuse original host/execution/ingress/Owned paths.
"""

import json
import os
import signal
import socket
import threading
from contextlib import ExitStack

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_gpu_host_environment import PROFILE as HOST_PROFILE
from gpu_platform_agent.runtime_gpu_host_environment import enter
from gpu_platform_agent.runtime_gpu_host_environment import inputs as host_inputs
from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
from gpu_platform_agent.runtime_gpu_host_plan import check, identity
from gpu_platform_agent.runtime_gpu_host_runtime import (
    BOOTSTRAP_STARTUP_PROFILE,
    EXECUTION_STARTUP_PROFILE,
    OriginalGPUHostRuntime,
    _configured,
    _startup_inputs,
)
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_kubelet_frontend import OriginalKubeletFrontend
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin, path_parts
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-original-kubelet-startup/v1"
COMMANDS = frozenset({"--inspect-kubelet", "--serve-kubelet"})
# Deny-only retention if original metadata/service drain cannot be confirmed.
# Never reused for startup, retry, native cleanup or accounting. Keep custody
# alive rather than closing S1/manager/host behind an uncertain in-flight IO.
_uncertain_originals = []


def inputs(value):
    value = json.loads(canonical(value))
    shape(value, "profile startup actor kubelet listener frontend")
    check(value["profile"] == PROFILE)
    raw = value["startup"]
    if raw.get("profile") == HOST_PROFILE:
        startup, options, view = host_inputs(raw)
    else:
        startup, options = _startup_inputs(raw)
        view = None
    check(startup.get("profile") in {EXECUTION_STARTUP_PROFILE, BOOTSTRAP_STARTUP_PROFILE})
    check(startup["execution"] is not None)
    actor = identity(value["actor"])
    p = value["kubelet"]
    shape(p, "fd identity")
    kubelet = identity(p["identity"])
    check(kubelet.pid != actor.pid and kubelet.boot_id == actor.boot_id)
    check((kubelet.uid, kubelet.gid) == (actor.uid, actor.gid))
    listener = value["listener"]
    shape(listener, "fd descriptor_pin path parent_pin socket_pin")
    check(all(type(d) is int and d > 2 for d in (p["fd"], listener["fd"])))
    check(p["fd"] != listener["fd"])
    pin = listener["descriptor_pin"]
    shape(pin, "device inode mode")
    check(all(type(v) is int and v >= 0 for v in pin.values()) and pin["inode"] > 0)
    path_parts(listener["path"])
    check(len(listener["path"].encode()) <= 107)
    shape(listener["parent_pin"], "device inode owner mode")
    shape(listener["socket_pin"], "device inode owner group mode")
    check(
        all(
            type(v) is int and v >= 0
            for name in ("parent_pin", "socket_pin")
            for v in listener[name].values()
        )
    )
    frontend = value["frontend"]
    shape(frontend, "binary binary_sha256 timeout")
    path_parts(frontend["binary"])
    sha(frontend["binary_sha256"])
    check(type(frontend["timeout"]) in {int, float} and 0 < frontend["timeout"] <= 30)
    return value, startup, options, view


def run(command, path):
    runtime = execution = owner = thread = view = None
    previous = {}
    errors = []
    stop = threading.Event()
    try:
        check(command in COMMANDS)
        with ExitStack() as stack:
            custody = _Custody(stack)
            raw = decode_json(custody.retain(path, 2 * 1024**2), PROFILE)
            value, startup, options, policy = inputs(raw)
            if command == "--inspect-kubelet":
                print(
                    canonical(
                        dict(
                            profile=PROFILE,
                            configuration_sha256=digest(value),
                            original_execution_declared=True,
                            inherited_descriptors_validated=False,
                            execution_authority_verified=False,
                            physical_release_verified=False,
                            settlement_authorized=False,
                        )
                    ).decode(),
                    flush=True,
                )
                return 0
            # Approved host entry reuses subject/scope/access check BEFORE
            # namespace effects. No discovery or new view/credential provider.
            if policy is not None:
                view = enter(startup, policy, admission=True)
                stack.callback(view.__exit__, None, None, None)
            custody.approve(identity(value["actor"]))
            p, bound_listener = value["kubelet"], value["listener"]
            kubelet = stack.enter_context(
                KernelProcessHandle(identity(p["identity"]), kernel_fd=p["fd"])
            )
            info = os.fstat(bound_listener["fd"])
            check(
                dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode)
                == bound_listener["descriptor_pin"]
            )
            listener = stack.enter_context(socket.socket(fileno=os.dup(bound_listener["fd"])))
            parent = DirectoryPin(**bound_listener["parent_pin"])
            socket_pin = DaemonGRPCSocketPin(**bound_listener["socket_pin"])
            socket_pin.validate()
            check(
                listener.family == socket.AF_UNIX
                and listener.getsockname() == bound_listener["path"]
            )
            check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
            check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
            # All predictable descriptor errors BEFORE FIRST writable S1.
            from gpu_platform_agent.scoped_runc import opened, sealed_binary

            with opened(bound_listener["path"].rsplit("/", 1)[0], directory=True) as fd:
                parent.matches(fd)
                socket_pin.matches(fd, bound_listener["path"].rsplit("/", 1)[1])
            with sealed_binary(value["frontend"]["binary"], value["frontend"]["binary_sha256"]):
                pass
            custody.current()
            journal, manager, host, daemon = _configured(startup, readonly=False)
            for obj in (journal, manager, host):
                stack.callback(obj.close)
            for sig in (signal.SIGINT, signal.SIGTERM):
                previous[sig] = signal.signal(sig, lambda *_: stop.set())
            runtime = OriginalGPUHostRuntime(host, **options)
            try:
                execution = OriginalGPUHostExecution(runtime, startup["execution"])
                runtime.start(**daemon)
                custody.current()
                if view is not None:
                    view.current()
                execution.prepare()  # NEVER eagerly Run/Create/Start on behalf of kubelet.
                owner = OriginalKubeletFrontend(
                    execution,
                    creator=runtime.owner.creator,
                    kubelet=kubelet,
                    listener=listener,
                    path=bound_listener["path"],
                    parent_pin=parent,
                    socket_pin=socket_pin,
                    **value["frontend"],
                )
                ingress = owner.start()
                custody.current()

                def serve():
                    try:
                        while not stop.is_set():
                            owner.current()
                            ingress.handle_once()  # One request; no source/permission/RPC retry.
                    except Exception:
                        if not stop.is_set():
                            errors.append("RuntimeOriginalKubeletFrontendUnavailable")
                            stop.set()

                thread = threading.Thread(
                    target=serve, name="original-kubelet-ingress", daemon=True
                )
                thread.start()
                print(
                    canonical(
                        dict(
                            profile=PROFILE,
                            frontend_connected=True,
                            prepared_original_execution=True,
                            execution_authority_verified=False,
                            physical_release_verified=False,
                            settlement_authorized=False,
                        )
                    ).decode(),
                    flush=True,
                )
                while not stop.wait(0.2):
                    custody.current()
                    owner.current()
                    if view is not None:
                        view.current()
                check(not errors)
                return 0
            finally:
                stop.set()
                try:
                    if owner is not None:
                        if owner.child is not None:
                            owner.stop()  # ONLY own metadata helper; original pidfd, no SIGKILL.
                        owner.close()  # Wait original ingress lock; no forced disposal during native IO.
                        if thread is not None:
                            thread.join(timeout=10)
                            check(not thread.is_alive())
                    execution = runtime.execution  # Retain even rejected partial constructors.
                    if execution is not None:
                        execution.close()  # Existing service drain, not native cleanup.
                    if runtime.process is not None and runtime.process.child is not None:
                        runtime.stop()
                        runtime.close()
                except Exception:
                    _uncertain_originals.append((runtime, owner, thread, custody, stack.pop_all()))
                    raise
    except Exception:
        os.write(2, b"RuntimeOriginalKubeletStartupRejected\n")
        return 1
    finally:
        for sig, old in previous.items():
            signal.signal(sig, old)
