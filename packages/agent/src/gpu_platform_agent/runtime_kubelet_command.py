"""Official inherited kubelet startup, not discovery/adoption/primary install.

One private approved original startup/Pod/member wire + actor and inherited
kubelet/listener descriptors. Reuse original host/execution/ingress/Owned paths.
"""

import hashlib
import json
import os
import signal
import socket
import stat
import threading
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from typing import NoReturn

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_daemon_process import runtime_handler_config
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
    _validate_launch_envelope,
)
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_kubelet_frontend import (
    OriginalKubeletFrontend,
    primary_pin,
    primary_socket_pins,
)
from gpu_platform_agent.runtime_kubelet_preface import connection_pin
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts, sealed_binary
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-original-kubelet-startup/v1"
BOUND_PROFILE = "gpu-platform-original-kubelet-startup/v2"
WHOLE_PROFILE = "gpu-platform-original-kubelet-startup/v3"
WHOLE_BOUND_PROFILE = "gpu-platform-original-kubelet-startup/v4"
COMMANDS = frozenset({"--inspect-kubelet", "--check-kubelet", "--serve-kubelet"})
ACTIVATE_CHECKED = "activate-checked"  # Internal same-process transition entry, not a check alias.
# Deny-only retention if original metadata/service drain cannot be confirmed.
# Never reused for startup, retry, native cleanup or accounting. Keep custody
# alive rather than closing S1/manager/host behind an uncertain in-flight IO.
_uncertain_originals: list[tuple[object, object, object, _Custody, ExitStack]] = []


def _retain_uncertain_originals(
    retained: tuple[object, object, object, _Custody, ExitStack],
) -> NoReturn:
    """Keep this SAME process alive behind unresolved original drain.

    An ExitStack in a module list does not survive a caller's SystemExit. Hold
    the original tuple in this frame as well, even if that list is changed.
    No timeout, signal retry, new admission, cleanup or recovery is performed.
    SIGINT/TERM cannot discard the retained originals. Process/host loss or
    SIGKILL is still possible and never proves native/GPU return.
    """
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: None)
    try:
        os.write(2, b"RuntimeOriginalKubeletUncertainRetained\n")
    except OSError:
        pass  # An unavailable diagnostic sink must not end original custody.
    wait = threading.Event()
    while True:
        try:
            wait.wait()  # No deadline, release predicate or automatic retry.
        except InterruptedError:
            continue
        # Keep a strong local reference independently of the diagnostic list.
        # A spurious wakeup must not discard it or interpret it as completion.
        _ = retained


def inputs(value):
    value = json.loads(canonical(value))
    whole = value.get("profile") in {WHOLE_PROFILE, WHOLE_BOUND_PROFILE}
    shape(
        value,
        "profile startup actor kubelet listener frontend"
        + (" primary" if whole else "")
        + (" resource_publication" if "resource_publication" in value else ""),
    )
    check(value["profile"] in {PROFILE, BOUND_PROFILE, WHOLE_PROFILE, WHOLE_BOUND_PROFILE})
    provision = value["profile"] in {BOUND_PROFILE, WHOLE_BOUND_PROFILE}
    raw = value["startup"]
    if raw.get("profile") == HOST_PROFILE:
        startup, options, view = host_inputs(raw)
    else:
        startup, options = _startup_inputs(raw)
        view = None
    check(startup.get("profile") in {EXECUTION_STARTUP_PROFILE, BOOTSTRAP_STARTUP_PROFILE})
    check(startup["execution"] is not None)
    actor = identity(value["actor"])
    if "resource_publication" in value:
        publication = value["resource_publication"]
        shape(
            publication,
            "fd manager_fd manager_identity"
            + (" route_listener" if "route_listener" in publication else ""),
        )
        manager = identity(publication["manager_identity"])
        check(value["profile"] == WHOLE_BOUND_PROFILE)
        check(manager.pid != actor.pid and manager.boot_id == actor.boot_id)
        check((manager.uid, manager.gid) == (actor.uid, actor.gid))
        check(all(type(publication[n]) is int and publication[n] > 2 for n in ("fd", "manager_fd")))
        check(publication["fd"] != publication["manager_fd"])
        if "route_listener" in publication:
            route_listener = publication["route_listener"]
            connection = route_listener.get("startup_connection")
            shape(
                route_listener,
                "fd descriptor_pin socket_pin"
                + (" startup_connection" if connection is not None else ""),
            )
            check(type(route_listener["fd"]) is int and route_listener["fd"] > 2)
            check(route_listener["fd"] not in {publication["fd"], publication["manager_fd"]})
            if connection is not None:
                shape(connection, "fd descriptor_pin")
                shape(connection["descriptor_pin"], "device inode mode")
                check(type(connection["fd"]) is int and connection["fd"] > 2)
                check(
                    connection["fd"]
                    not in {publication["fd"], publication["manager_fd"], route_listener["fd"]}
                )
    if whole:
        p = value["primary"]
        shape(p, "fd peer_fd identity descriptor_pin")
        peer = identity(p["identity"])
        check(peer.boot_id == actor.boot_id and (peer.uid, peer.gid) == (actor.uid, actor.gid))
        shape(p["descriptor_pin"], "device inode mode")
        check(all(type(v) is int and v >= 0 for v in p["descriptor_pin"].values()))
        check(p["descriptor_pin"]["inode"] > 0 and stat.S_ISSOCK(p["descriptor_pin"]["mode"]))
        check(all(type(v) is int and v > 2 for v in (p["fd"], p["peer_fd"])))
    p = value["kubelet"]
    shape(p, "identity" if provision else "fd identity")
    kubelet = identity(p["identity"])
    check(kubelet.pid != actor.pid and kubelet.boot_id == actor.boot_id)
    check((kubelet.uid, kubelet.gid) == (actor.uid, actor.gid))
    listener = value["listener"]
    shape(
        listener, "path parent_pin" if provision else "fd descriptor_pin path parent_pin socket_pin"
    )
    if not provision:
        check(all(type(d) is int and d > 2 for d in (p["fd"], listener["fd"])))
        check(p["fd"] != listener["fd"])
        pin = listener["descriptor_pin"]
        shape(pin, "device inode mode")
        check(all(type(v) is int and v >= 0 for v in pin.values()) and pin["inode"] > 0)
    path_parts(listener["path"])
    check(len(listener["path"].encode()) <= 107)
    shape(listener["parent_pin"], "device inode owner mode")
    if not provision:
        shape(listener["socket_pin"], "device inode owner group mode")
    check(
        all(
            type(v) is int and v >= 0
            for name in (("parent_pin",) if provision else ("parent_pin", "socket_pin"))
            for v in listener[name].values()
        )
    )
    frontend = value["frontend"]
    if whole:
        primary = value["primary"]
        descriptors = {primary["fd"], primary["peer_fd"]}
        check(len(descriptors) == 2)
        if not provision:
            check(len(descriptors | {p["fd"], listener["fd"]}) == 4)
        check(identity(primary["identity"]).pid != kubelet.pid)
    shape(frontend, "binary binary_sha256 timeout")
    path_parts(frontend["binary"])
    sha(frontend["binary_sha256"])
    check(type(frontend["timeout"]) in {int, float} and 0 < frontend["timeout"] <= 30)
    if provision:
        parent = listener["parent_pin"]
        check(parent["inode"] > 0 and parent["owner"] == actor.uid and parent["mode"] == 0o40700)
        # A new ingress is never the original native daemon RPC endpoint.
        check(listener["path"] != startup["execution"]["rpc"]["path"])
    return value, startup, options, view


@contextmanager
def _first_resources(value, custody, primary, kubelet_handle=None):
    """Read-only SAME first-start checks, with no listener/S1 or readiness lease.

    Both preflight and atomic provisioning use this frame. Own only duplicates;
    never connect a primary, change its flags or close a borrowed descriptor.
    """
    value, startup, _, _ = inputs(value)
    check(value["profile"] in {BOUND_PROFILE, WHOLE_BOUND_PROFILE})
    check(type(custody) is _Custody)
    custody.current()
    check(custody.actor == identity(value["actor"]))
    pin = None if primary is None else primary_pin(primary)
    if value["profile"] == WHOLE_BOUND_PROFILE:
        check(pin is not None and pin[-1] == identity(value["primary"]["identity"]))
        assert pin is not None
        check(dict(device=pin[1], inode=pin[2], mode=pin[3]) == value["primary"]["descriptor_pin"])
    else:
        check(primary is None)
    parent = DirectoryPin(**value["listener"]["parent_pin"])
    path = value["listener"]["path"]
    directory = path.rsplit("/", 1)[0]
    with ExitStack() as stack:
        fd = stack.enter_context(opened(directory, directory=True))
        parent.matches(fd)
        declared = identity(value["kubelet"]["identity"])
        if kubelet_handle is not None:
            check(type(kubelet_handle) is KernelProcessHandle)
            check(kubelet_handle.inspect() == declared)
        held = stack.enter_context(
            KernelProcessHandle(
                declared, **({"kernel_fd": kubelet_handle.fd} if kubelet_handle is not None else {})
            )
        )
        with sealed_binary(value["frontend"]["binary"], value["frontend"]["binary_sha256"]):
            pass
        from gpu_platform_agent.runtime_observation_lifetime import retain_installation

        observation = retain_installation(stack, startup["execution"], custody)

        def current():
            custody.current()
            check(custody.actor == identity(value["actor"]))
            check(held.inspect() == declared)
            if kubelet_handle is not None:
                check(kubelet_handle.inspect() == held.inspect())
            check(pin == (None if primary is None else primary_pin(primary)))
            if observation is not None:
                observation.current()
            parent.matches(fd)
            with opened(directory, directory=True) as fresh:
                parent.matches(fresh)
            # The same deny-only native/CNI check as writable S1 startup.
            # Checked activation must reject predictable missing capabilities
            # BEFORE publishing the route or signaling the original kubelet.
            _validate_launch_envelope(startup)

        current()
        runtime_class = startup["execution"]["binding"].get("runtime_class")
        if runtime_class is not None:
            daemon = startup["daemon"]
            raw = custody.retain(daemon["config"], 1048576)
            check(hashlib.sha256(raw).hexdigest() == daemon["config_sha256"])
            runtime_handler_config(raw, daemon["prefix"], runtime_class["handler"])
            current()
        yield value, parent, fd, held, pin, current


def check_first_inputs(value, custody, *, primary=None, kubelet_handle=None, route_listener=None):
    """Check first-start inputs before creating or borrowing the listener."""
    with _first_resources(value, custody, primary, kubelet_handle) as (
        value,
        _,
        fd,
        _,
        _,
        current,
    ):
        leaf = value["listener"]["path"].rsplit("/", 1)[1]
        original_path = primary[0].getpeername() if primary is not None else None
        original_pins = primary_socket_pins(original_path) if original_path is not None else None
        for _ in range(2):
            current()
            if original_path is not None:
                check(primary_socket_pins(original_path) == original_pins)
            if route_listener is not None:
                route_listener.current(value["listener"])
                continue
            try:
                os.stat(leaf, dir_fd=fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                check(False)  # Includes dangling symlinks; never unlink/adopt.


class OriginalRouteListener:
    """Bind before kubelet is signalled and retain the exact socket through startup."""

    def __init__(self, stack, declared, *, inherited=None, before_bind=None):
        self.path = declared["path"]
        self.directory, self.leaf = self.path.rsplit("/", 1)
        self.parent = DirectoryPin(**declared["parent_pin"])
        self.directory_fd = stack.enter_context(opened(self.directory, directory=True))
        self.parent.matches(self.directory_fd)
        if inherited is None:
            self.socket = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_STREAM))
            if before_bind is not None:
                before_bind()
            self.socket.bind(self.path)
            before = os.stat(self.leaf, dir_fd=self.directory_fd, follow_symlinks=False)
            check(
                stat.S_ISSOCK(before.st_mode)
                and (before.st_uid, before.st_gid) == (os.getuid(), os.getgid())
            )
            os.chmod(self.leaf, 0o600, dir_fd=self.directory_fd, follow_symlinks=False)
            after = os.stat(self.leaf, dir_fd=self.directory_fd, follow_symlinks=False)
            check((before.st_dev, before.st_ino) == (after.st_dev, after.st_ino))
            self.socket_pin = DaemonGRPCSocketPin.capture(self.path, self.parent)
            self.socket.listen(8)  # The replacement's first connection can queue here.
            self.socket.setblocking(False)
            info = os.fstat(self.socket.fileno())
            self.descriptor_pin = dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode)
        else:
            self.socket = stack.enter_context(socket.socket(fileno=os.dup(inherited["fd"])))
            self.socket_pin = DaemonGRPCSocketPin(**inherited["socket_pin"])
            self.descriptor_pin = dict(inherited["descriptor_pin"])
        self.current(declared)

    def current(self, declared):
        check(
            self.path == declared["path"] and self.parent == DirectoryPin(**declared["parent_pin"])
        )
        self.parent.matches(self.directory_fd)
        with opened(self.directory, directory=True) as directory:
            self.parent.matches(directory)
            self.socket_pin.matches(directory, self.leaf)
        fd = self.socket.fileno()
        info = os.fstat(fd)
        check(dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode) == self.descriptor_pin)
        check(self.socket.family == socket.AF_UNIX and self.socket.getsockname() == self.path)
        check(self.socket.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
        check(self.socket.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
        check(not os.get_blocking(fd))

    def inherited(self, declared):
        self.current(declared)
        return dict(
            fd=self.socket.fileno(),
            socket_pin=asdict(self.socket_pin),
            descriptor_pin=dict(self.descriptor_pin),
        )


@contextmanager
def _primary_channel(raw):
    """Own the duplicate BEFORE socket construction can fail or be interrupted."""
    fd, channel, pin = os.dup(raw["fd"]), None, None
    try:
        info = os.fstat(fd)
        pin = info.st_dev, info.st_ino, info.st_mode
        check(dict(device=pin[0], inode=pin[1], mode=pin[2]) == raw["descriptor_pin"])
        check(stat.S_ISSOCK(pin[2]))
        channel = socket.socket(fileno=fd)
        yield channel
    finally:
        if channel is not None:
            channel.detach()  # Never let socket destruction close a substituted FD.
        try:
            info = os.fstat(fd)
        except OSError:
            pass
        else:
            if pin is not None and (info.st_dev, info.st_ino, info.st_mode) == pin:
                os.close(fd)  # Own duplicate only; a foreign replacement stays open.


class OriginalKubeletResources:
    """First private listener + held EXACT declared kernel incarnation only.

    No process discovery, new source/current authority, restart or inode adoption.
    Preserve the socket leaf on every outcome, including normal close: only the
    original held v1/v3 descriptors may be handed over while still alive. A new
    v2/v4 attempt at any existing inode rejects rather than unlink/rebind it.
    v4 only borrows the already connected primary and its original peer pidfd;
    it never connects, discovers a peer, changes flags or closes either original.
    """

    def __init__(self, value, custody, *, primary=None, kubelet_handle=None, route_listener=None):
        self.stack, self.listener, self.kubelet = ExitStack(), None, None
        self.primary, self.primary_pin = primary, None
        self.pid, self.closed = os.getpid(), False
        try:
            value, self.parent, self.directory_fd, self.kubelet, self.primary_pin, first_current = (
                self.stack.enter_context(_first_resources(value, custody, primary, kubelet_handle))
            )
            self.value, self.custody = value, custody
            self.path = value["listener"]["path"]
            directory, self.leaf = self.path.rsplit("/", 1)
            custody.current()
            self.parent.matches(self.directory_fd)
            with opened(directory, directory=True) as current:
                self.parent.matches(current)
            first_current()
            ingress = OriginalRouteListener(
                self.stack, value["listener"], inherited=route_listener, before_bind=first_current
            )
            self.listener = ingress.socket
            # An inherited fd already has O_NONBLOCK but Python defaults to blocking mode.
            self.listener.setblocking(False)
            self.socket_pin = ingress.socket_pin
            self.descriptor_pin = ingress.descriptor_pin
            self.recorded = canonical(value)
            self.pin = (
                self.stack,
                self.custody,
                self.parent,
                self.path,
                self.leaf,
                self.directory_fd,
                self.kubelet,
                self.listener,
                self.socket_pin,
                canonical(self.descriptor_pin),
                self.pid,
                self.recorded,
                self.primary,
                self.primary_pin,
            )
            self.current()
        except BaseException:
            self.close()  # Own new descriptors only; never touch the original PID/path.
            raise

    def current(self):
        check(
            not self.closed and self.pid == os.getpid() and canonical(self.value) == self.recorded
        )
        check(
            type(self.custody) is _Custody
            and type(self.kubelet) is KernelProcessHandle
            and type(self.listener) is socket.socket
        )
        assert self.kubelet is not None and self.listener is not None
        check(
            self.pin
            == (
                self.stack,
                self.custody,
                self.parent,
                self.path,
                self.leaf,
                self.directory_fd,
                self.kubelet,
                self.listener,
                self.socket_pin,
                canonical(self.descriptor_pin),
                self.pid,
                self.recorded,
                self.primary,
                self.primary_pin,
            )
        )
        self.custody.current()
        check(self.custody.actor == identity(self.value["actor"]))
        check(self.kubelet.inspect() == identity(self.value["kubelet"]["identity"]))
        check(self.primary_pin == (None if self.primary is None else primary_pin(self.primary)))
        self.parent.matches(self.directory_fd)
        with opened(self.path.rsplit("/", 1)[0], directory=True) as fd:
            self.parent.matches(fd)
            self.socket_pin.matches(fd, self.leaf)
        info = os.fstat(self.listener.fileno())
        check(dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode) == self.descriptor_pin)
        check(
            self.listener.getsockname() == self.path
            and not self.listener.getblocking()
            and not os.get_blocking(self.listener.fileno())
        )
        check(self.listener.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
        check(self.listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)

    def inherited(self):
        self.current()
        assert self.kubelet is not None and self.listener is not None
        value = json.loads(self.recorded)
        value.pop("resource_publication", None)  # First-start hook, not an inherited recovery mode.
        value["profile"] = WHOLE_PROFILE if self.primary is not None else PROFILE
        if self.primary is not None:
            value["primary"].update(fd=self.primary[0].fileno(), peer_fd=self.primary[1].fd)
        value["kubelet"]["fd"] = self.kubelet.fd
        value["listener"].update(
            fd=self.listener.fileno(),
            descriptor_pin=dict(self.descriptor_pin),
            socket_pin=asdict(self.socket_pin),
        )
        return inputs(value)[0]

    def close(self):
        self.closed = True
        self.stack.close()

    def __enter__(self):
        self.current()
        return self

    def __exit__(self, *_):
        self.close()


def run(
    command,
    path,
    *,
    route_directory=None,
    kubelet_fd=None,
    kubelet_identity=None,
    original_kubelet=None,
    prepared_images=None,
    prebound_listener=None,
    startup_rejected=None,
    startup_failed=None,
):
    runtime = execution = owner = thread = view = None
    previous = {}
    errors = []
    stop = threading.Event()
    manager_lifetime = None
    held_manager = None
    native_publisher = None
    publication_attempted = False
    post_publication_failure_reported = False
    stage = "validate-startup"

    def before_publication():
        nonlocal publication_attempted
        publication_attempted = True

    def manager_current():
        if manager_lifetime is not None:
            manager_lifetime.current()
            check(not stop.is_set())
        elif native_publisher is not None:
            native_publisher.manager_current()

    def report_failure(error):
        nonlocal post_publication_failure_reported
        if (
            startup_failed is not None
            and publication_attempted
            and not post_publication_failure_reported
        ):
            post_publication_failure_reported = True
            try:
                startup_failed(stage, error)
            except Exception:
                pass  # Diagnostics cannot replace the original startup failure.

    try:
        check(command in COMMANDS or command == ACTIVATE_CHECKED)
        if prepared_images is not None:
            from gpu_platform_agent.runtime_kubelet_images import PreparedExecutionImages

            check(command == "--serve-kubelet" and type(prepared_images) is PreparedExecutionImages)
            prepared_images.current()
        handoff_args = (route_directory, kubelet_fd, kubelet_identity)
        check(all(v is None for v in handoff_args) or all(v is not None for v in handoff_args))
        check(command != ACTIVATE_CHECKED or route_directory is not None)
        check(
            original_kubelet is None
            or (
                command == "--serve-kubelet"
                and route_directory is None
                and type(original_kubelet) is KernelProcessHandle
            )
        )
        with ExitStack() as stack:
            custody = _Custody(stack)
            raw = decode_json(custody.retain(path, 2 * 1024**2), PROFILE)
            from gpu_platform_agent.runtime_member_resolution import resolve_startup

            raw = resolve_startup(raw, custody, command)
            value, startup, options, policy = inputs(raw)
            declared_profile = value["profile"]
            check(
                prebound_listener is None
                or (
                    command == ACTIVATE_CHECKED and type(prebound_listener) is OriginalRouteListener
                )
            )
            check(original_kubelet is None or declared_profile == WHOLE_BOUND_PROFILE)
            handoff = fresh = None
            if route_directory is not None:
                from gpu_platform_agent.runtime_kubelet_transition import (
                    OriginalKubeletRouteHandoff,
                )

                check(command in {"--serve-kubelet", ACTIVATE_CHECKED})
                check(identity(kubelet_identity) == identity(value["kubelet"]["identity"]))
                if command == "--serve-kubelet":
                    handoff = OriginalKubeletRouteHandoff(
                        route_directory, value, startup, kubelet_fd
                    )
                    stack.callback(handoff.close)
            if command == "--inspect-kubelet":
                print(
                    canonical(
                        dict(
                            profile=value["profile"],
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
            if command in {"--check-kubelet", ACTIVATE_CHECKED}:
                # Pre-activation only; do not treat a post-transition handoff
                # or an inherited listener as a first-start readiness lease.
                check(value["profile"] == WHOLE_BOUND_PROFILE)
                check(startup["profile"] == BOOTSTRAP_STARTUP_PROFILE)
            # Approved host entry reuses subject/scope/access check BEFORE
            # namespace effects. No discovery or new view/credential provider.
            if policy is not None:
                view = enter(
                    startup,
                    policy,
                    admission=True,
                    **({"transport_handoff": handoff} if handoff is not None else {}),
                )
                stack.callback(view.__exit__, None, None, None)
            custody.approve(identity(value["actor"]))
            primary = None
            if value["profile"] in {WHOLE_PROFILE, WHOLE_BOUND_PROFILE}:
                raw_primary = value["primary"]
                handle = stack.enter_context(
                    KernelProcessHandle(
                        identity(raw_primary["identity"]), kernel_fd=raw_primary["peer_fd"]
                    )
                )
                channel = stack.enter_context(_primary_channel(raw_primary))
                primary = channel, handle
                pin = primary_pin(primary)
                check(
                    dict(device=pin[1], inode=pin[2], mode=pin[3]) == raw_primary["descriptor_pin"]
                )
            if command in {"--check-kubelet", ACTIVATE_CHECKED}:
                from gpu_platform_agent.runtime_gpu_host_bootstrap import OriginalGPUNodeBootstrap

                if command == ACTIVATE_CHECKED:
                    fresh = stack.enter_context(
                        KernelProcessHandle(
                            identity(value["kubelet"]["identity"]), kernel_fd=kubelet_fd
                        )
                    )  # Duplicate the original held PID object; no PID reopen.
                bootstrap = OriginalGPUNodeBootstrap(
                    startup["journal"]["host_bootstrap"], startup["bootstrap_credentials"]
                )  # Normal current Ready=True; no transport-only exception.
                check_first_inputs(
                    value,
                    custody,
                    primary=primary,
                    kubelet_handle=fresh,
                    route_listener=prebound_listener,
                )
                bootstrap.current()
                custody.current()
                if view is not None:
                    view.current()
                if command == ACTIVATE_CHECKED:
                    from gpu_platform_agent import runtime_kubelet_route as route
                    from gpu_platform_agent.runtime_kubelet_transition import activate, locked

                    with locked(route_directory) as (_, plan):
                        check(plan["host"] == str(route.HOST))
                        check(plan["endpoint"] == "unix://" + value["listener"]["path"])
                    # The preflight is a snapshot, never a lease. Original
                    # activation still performs its current authority/process/
                    # defaults checks around publish and durable signal intent.
                    check_first_inputs(
                        value,
                        custody,
                        primary=primary,
                        kubelet_handle=fresh,
                        route_listener=prebound_listener,
                    )
                    custody.current()
                    if view is not None:
                        view.current()
                    result = activate(
                        route_directory,
                        bootstrap,
                        fresh,
                        **(
                            {"check_listener": lambda: prebound_listener.current(value["listener"])}
                            if prebound_listener is not None
                            else {}
                        ),
                    )
                    print(canonical(result).decode(), flush=True)
                    return 0
                print(
                    canonical(
                        dict(
                            profile=declared_profile,
                            configuration_sha256=digest(value),
                            first_start_inputs_checked=True,
                            current_bootstrap_checked=True,
                            listener_created=False,
                            readiness_lease=False,
                            execution_authority_verified=False,
                            physical_release_verified=False,
                            settlement_authorized=False,
                        )
                    ).decode(),
                    flush=True,
                )
                return 0
            if handoff is not None:
                fresh = stack.enter_context(
                    KernelProcessHandle(
                        identity(value["kubelet"]["identity"]), kernel_fd=handoff.fd
                    )
                )
                handoff.bind(custody, fresh, primary)
            resources = None
            publication = value.get("resource_publication")
            route_listener = publication.get("route_listener") if publication is not None else None
            if route_listener is not None:
                check(handoff is not None and fresh is not None)
                assert fresh is not None
                check(
                    route_listener["fd"]
                    not in (
                        value["primary"]["fd"],
                        value["primary"]["peer_fd"],
                        kubelet_fd,
                        fresh.fd,
                    )
                )
            if value["profile"] == BOUND_PROFILE:
                resources = stack.enter_context(OriginalKubeletResources(value, custody))
                value = resources.inherited()
            elif value["profile"] == WHOLE_BOUND_PROFILE:
                resources = stack.enter_context(
                    OriginalKubeletResources(
                        value,
                        custody,
                        primary=primary,
                        **(
                            {"route_listener": route_listener} if route_listener is not None else {}
                        ),
                        **(
                            {"kubelet_handle": fresh}
                            if handoff is not None
                            else {"kubelet_handle": original_kubelet}
                            if original_kubelet is not None
                            else {}
                        ),
                    )
                )
                value = resources.inherited()
            p, bound_listener = value["kubelet"], value["listener"]
            kubelet = stack.enter_context(
                KernelProcessHandle(identity(p["identity"]), kernel_fd=p["fd"])
            )
            startup_connection = None
            if route_listener is not None and "startup_connection" in route_listener:
                accepted = route_listener["startup_connection"]
                check(
                    accepted["fd"]
                    not in {
                        p["fd"],
                        kubelet_fd,
                        value["primary"]["fd"],
                        value["primary"]["peer_fd"],
                    }
                )
                startup_connection = stack.enter_context(
                    socket.socket(fileno=os.dup(accepted["fd"]))
                )
                check(startup_connection.getsockname() == bound_listener["path"])
                check(connection_pin(startup_connection, kubelet) == accepted["descriptor_pin"])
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
            with opened(bound_listener["path"].rsplit("/", 1)[0], directory=True) as fd:
                parent.matches(fd)
                socket_pin.matches(fd, bound_listener["path"].rsplit("/", 1)[1])
            with sealed_binary(value["frontend"]["binary"], value["frontend"]["binary_sha256"]):
                pass
            custody.current()
            if resources is not None:
                resources.current()
            if handoff is not None:
                handoff.current()
            if publication is not None:
                # SAME original manager, before first writable S1/native startup.
                # ACK means retained metadata copies only, never readiness/grant.
                from gpu_platform_agent.runtime_kubelet_fd_custody import (
                    publication_channel,
                    publish_resources,
                )
                from gpu_platform_agent.runtime_kubelet_manager import OriginalManagerLifetime

                check(resources is not None)
                from gpu_platform_agent.runtime_native_fd_custody import OriginalNativePublisher

                channel = stack.enter_context(publication_channel(publication["fd"]))
                held_manager = stack.enter_context(
                    KernelProcessHandle(
                        identity(publication["manager_identity"]),
                        kernel_fd=publication["manager_fd"],
                    )
                )
                stage = "publish-frontend-descriptors"
                publish_resources(
                    resources,
                    custody,
                    channel,
                    held_manager,
                    **({"before_send": before_publication} if startup_rejected is not None else {}),
                )
                stage = "supervise-original-manager"
                native_publisher = OriginalNativePublisher(custody, channel, held_manager)
            manager_current()
            stage = "configure-native-host"
            journal, manager, host, daemon = _configured(
                startup,
                readonly=False,
                **({"transport_handoff": handoff} if handoff is not None else {}),
            )
            for obj in (journal, manager, host):
                stack.callback(obj.close)
            for sig in (signal.SIGINT, signal.SIGTERM):
                previous[sig] = signal.signal(sig, lambda *_: stop.set())
            runtime = OriginalGPUHostRuntime(
                host,
                **options,
                **({} if native_publisher is None else {"native_publisher": native_publisher}),
            )
            try:
                manager_current()
                stage = "create-native-execution"
                execution = OriginalGPUHostExecution(
                    runtime,
                    startup["execution"],
                    **({} if prepared_images is None else {"prepared_images": prepared_images}),
                )
                manager_current()
                stage = "start-native-host"
                runtime.start(self_custody=custody, **daemon)
                # Parent and creator placement require the original installer
                # to be single-threaded. During placement the native publisher
                # checks the same held manager synchronously before effects.
                if held_manager is not None:
                    stage = "supervise-original-manager"
                    manager_lifetime = stack.enter_context(
                        OriginalManagerLifetime(held_manager, stop)
                    )
                custody.current()
                if handoff is not None:
                    handoff.current()
                if view is not None:
                    view.current()
                manager_current()
                stage = "prepare-native-execution"
                execution.prepare()  # NEVER eagerly Run/Create/Start on behalf of kubelet.
                if handoff is not None:
                    handoff.current()
                assert runtime.owner is not None
                stage = "start-cri-frontend"
                owner = OriginalKubeletFrontend(
                    execution,
                    creator=runtime.owner.creator,
                    kubelet=kubelet,
                    listener=listener,
                    path=bound_listener["path"],
                    parent_pin=parent,
                    socket_pin=socket_pin,
                    **value["frontend"],
                    **({} if primary is None else {"primary": primary}),
                    **(
                        {}
                        if startup_connection is None
                        else {"startup_connection": startup_connection}
                    ),
                )
                manager_current()
                ingress = owner.start()
                custody.current()
                if handoff is not None:
                    handoff.current()

                def serve():
                    try:
                        while not stop.is_set():
                            manager_current()
                            if handoff is not None:
                                handoff.current()
                            owner.current()
                            if primary is None:
                                ingress.handle_once()
                            else:
                                ingress.handle_whole_once()  # Same owner; never fallback/retry.
                    except Exception:
                        if not stop.is_set():
                            errors.append("RuntimeOriginalKubeletFrontendUnavailable")
                            stop.set()

                thread = threading.Thread(
                    target=serve, name="original-kubelet-ingress", daemon=True
                )
                thread.start()
                stage = "serve-cri-frontend"
                print(
                    canonical(
                        dict(
                            profile=declared_profile,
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
                    manager_current()
                    custody.current()
                    if handoff is not None:
                        handoff.current()
                    if resources is not None:
                        resources.current()
                    owner.current()
                    if view is not None:
                        view.current()
                check(not errors)
                if manager_lifetime is not None:
                    manager_lifetime.current()  # Owner loss is not a successful normal shutdown.
                return 0
            except Exception as error:
                report_failure(error)
                raise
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
                except BaseException:
                    retained = (runtime, owner, thread, custody, stack.pop_all())
                    _uncertain_originals.append(retained)
                    _retain_uncertain_originals(retained)
    except Exception as error:
        report_failure(error)
        if startup_rejected is not None and not publication_attempted:
            try:
                startup_rejected(error)
            except Exception:
                pass  # A lost diagnostic is still a startup failure.
        os.write(2, b"RuntimeOriginalKubeletStartupRejected\n")
        return 1
    finally:
        for sig, old in previous.items():
            signal.signal(sig, old)
