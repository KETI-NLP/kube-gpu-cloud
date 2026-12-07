"""Trusted installer parent for ONE original first frontend producer.

No PID1 FDstore, arbitrary process runner, auto restart or native authority.
Original independent kubelet/primary handles and approved private custody stay
in the parent. Existing signed Owned recovery consumes retained copies only.
"""

import fcntl
import json
import os
import select
import signal
import socket
import stat
import subprocess
import sys
import threading
from contextlib import ExitStack
from dataclasses import asdict

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import shape

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_failure_diagnostic import failure_diagnostic
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_kubelet_command import (
    HOST_PROFILE,
    WHOLE_BOUND_PROFILE,
    OriginalRouteListener,
    check_first_inputs,
    inputs,
)
from gpu_platform_agent.runtime_kubelet_fd_custody import (
    STARTUP_WIRE_TIMEOUT,
    OriginalFrontendCustodian,
    check,
)
from gpu_platform_agent.runtime_kubelet_frontend import envelope, primary_pin
from gpu_platform_agent.runtime_kubelet_route import save_at
from gpu_platform_agent.runtime_member_resolution import resolve_startup
from gpu_platform_agent.runtime_observation_lifetime import retain_installation
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened, path_parts

_BOOTSTRAP = """import ctypes,os,sys
lib=ctypes.CDLL(None,use_errno=True)
if lib.prctl(38,1,0,0,0)!=0: raise RuntimeError('OriginalFrontendManagerRejected')
if os.read(0,1)!=b'1': raise RuntimeError('OriginalFrontendManagerRejected')
os.close(0)
from gpu_platform_agent.runtime_kubelet_manager import serve_original_child
raise SystemExit(serve_original_child(*sys.argv[1:]))
"""


class OriginalManagerLifetime:
    """Deny-only supervision of an already-held original process pidfd.

    Stop only the existing service Event, never signal/discover another PID,
    cancel a native operation, release custody or manufacture a return fact.
    A blocked service retains this watcher in its existing ExitStack.
    """

    def __init__(self, manager, stop):
        check(type(manager) is KernelProcessHandle and type(stop) is threading.Event)
        self.manager, self.stop = manager, stop
        self.original = manager.inspect()
        self.pid = os.getpid()
        check(self.original.pid != self.pid)
        self.fd = self.thread = None
        self.closed = self.failed = self.owner_exited = False
        self.finished = threading.Event()
        self.lock = threading.RLock()
        try:
            self.fd = os.dup(manager.fd)
            os.set_inheritable(self.fd, False)
            self.fd_pin = file_identity(os.fstat(self.fd))
            check(self.fd_pin == file_identity(os.fstat(manager.fd)))
            check(os.readlink(f"/proc/self/fd/{self.fd}") == "anon_inode:[pidfd]")
            check(manager.inspect() == self.original)
            self.thread = threading.Thread(
                target=self._watch, name="original-manager-lifetime", daemon=True
            )
            self.policy = self._policy()
            self.thread.start()
            self.current()
        except BaseException:
            try:
                self.close()
            except BaseException:
                pass  # Preserve the original interruption; never publish this failed watcher.
            raise

    def _policy(self):
        return (
            self.manager,
            self.original,
            self.fd,
            self.fd_pin,
            self.stop,
            self.finished,
            self.thread,
            self.pid,
            self.lock,
        )

    def _owned(self):
        check(os.getpid() == self.pid and not self.closed and self.policy == self._policy())
        check(self.fd is not None and file_identity(os.fstat(self.fd)) == self.fd_pin)

    def _watch(self):
        try:
            self._owned()
            assert self.fd is not None
            poll = select.poll()
            poll.register(self.fd, select.POLLIN)
            while not self.finished.is_set():
                self._owned()
                events = poll.poll(100)  # Empty poll is NOT owner death or release.
                self._owned()
                if self.finished.is_set():
                    return
                if events:
                    check(
                        len(events) == 1
                        and events[0][0] == self.fd
                        and events[0][1] & (select.POLLIN | select.POLLHUP)
                        and not events[0][1] & ~(select.POLLIN | select.POLLHUP)
                    )
                    self.owner_exited = True  # Kernel process exit only, not GPU return.
                    self.stop.set()
                    return
        except BaseException:
            self.failed = True
            self.stop.set()  # Failed supervision denies service; no inferred death fact.

    def current(self):
        with self.lock:
            self._owned()
            check(not self.failed and not self.owner_exited and not self.finished.is_set())
            check(self.thread is not None and self.thread.is_alive())
            check(self.manager.inspect() == self.original)
            self._owned()
            check(not self.failed and not self.owner_exited)

    def close(self):
        check(os.getpid() == self.pid)
        with self.lock:
            if self.closed:
                return
            if hasattr(self, "policy"):
                check(self.policy == self._policy())
            self.finished.set()
            if self.thread is not None and self.thread.ident is not None:
                self.thread.join(timeout=2)
                check(not self.thread.is_alive())  # Never close/reuse a polled FD early.
            if self.fd is not None:
                if hasattr(self, "fd_pin"):
                    check(file_identity(os.fstat(self.fd)) == self.fd_pin)
                os.close(self.fd)
                self.fd = None
            self.closed = True  # Only our duplicate; no live-manager/creation prerequisite.

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def serve_original_child(
    path, control_path, control_pin, kubelet_fd, route_directory, *, prepared_images=None
):
    """Product entry only; fixed argv/data, never a caller selected callable."""
    from gpu_platform_agent.runtime_kubelet_command import run
    from gpu_platform_agent.runtime_kubelet_fd_custody import (
        authenticated,
        publish_startup_rejection,
    )
    from gpu_platform_agent.strict_json import decode_json

    with ExitStack() as stack:
        custody = _Custody(stack)
        value = inputs(decode_json(custody.retain(path, 2 * 1024**2), WHOLE_BOUND_PROFILE))[0]
        custody.approve(identity(value["actor"]))
        publication = value["resource_publication"]
        manager = stack.enter_context(
            KernelProcessHandle(
                identity(publication["manager_identity"]), kernel_fd=publication["manager_fd"]
            )
        )
        kubelet = stack.enter_context(
            KernelProcessHandle(identity(value["kubelet"]["identity"]), kernel_fd=int(kubelet_fd))
        )
        channel = stack.enter_context(socket.socket(fileno=os.dup(publication["fd"])))
        parent = DirectoryPin(**value["listener"]["parent_pin"])
        leaf = DaemonGRPCSocketPin(**decode_json(control_pin.encode(), "control socket pin"))

        def current():
            custody.current()
            manager.inspect()
            kubelet.inspect()
            with opened(control_path.rsplit("/", 1)[0], directory=True) as fd:
                parent.matches(fd)
                leaf.matches(fd, control_path.rsplit("/", 1)[1])

        current()
        channel.settimeout(5)  # Own exclusively inherited unconnected endpoint.
        channel.connect(control_path)

        def startup_rejected(error):
            publish_startup_rejection(channel, manager, error)

        def startup_failed(stage, error):
            directory, leaf = path.rsplit("/", 1)
            with opened(directory, directory=True) as fd:
                parent.matches(fd)
                save_at(
                    fd,
                    leaf + ".startup-failure.json",
                    dict(
                        stage=stage,
                        diagnostic=failure_diagnostic(error),
                        authority=False,
                    ),
                )

        try:
            authenticated(channel, manager)
            current()
        except Exception as error:
            try:
                startup_rejected(error)
            except Exception:
                pass
            raise

        if route_directory:
            return run(
                "--serve-kubelet",
                path,
                route_directory=route_directory,
                kubelet_fd=kubelet.fd,
                kubelet_identity=value["kubelet"]["identity"],
                startup_rejected=startup_rejected,
                startup_failed=startup_failed,
                **({} if prepared_images is None else {"prepared_images": prepared_images}),
            )
        return run(
            "--serve-kubelet",
            path,
            original_kubelet=kubelet,
            startup_rejected=startup_rejected,
            startup_failed=startup_failed,
            **({} if prepared_images is None else {"prepared_images": prepared_images}),
        )


class OriginalInstallerInputLifetime:
    """Deny-only HUP monitor on the SAME borrowed control input.

    Never read packets, change OFD flags, infer owner/GPU exit or discard
    custody. May request only the bound original manager's existing TERM.
    The thread shares this frame, not a separate host/process fault domain.
    """

    def __init__(self, fd):
        check(type(fd) is int and fd >= 0)
        self.pid, self.borrowed = os.getpid(), fd
        self.lock, self.finished = threading.RLock(), threading.Event()
        self.fd = self.thread = self.manager = None
        self.original_manager = None
        self.preparation = self.original_preparation = None
        self.closed = self.failed = self.input_lost = False
        try:
            before = os.fstat(fd)
            check(stat.S_ISFIFO(before.st_mode) or stat.S_ISSOCK(before.st_mode))
            self.flags = fcntl.fcntl(fd, fcntl.F_GETFL)
            check(self.flags & os.O_ACCMODE != os.O_WRONLY)
            self.fd = os.dup(fd)
            os.set_inheritable(self.fd, False)
            self.fd_pin = self._identity(before)
            check(self._identity(os.fstat(self.fd)) == self.fd_pin)
            self.thread = threading.Thread(
                target=self._watch, name="original-installer-input", daemon=True
            )
            self.policy = self._policy()
            self.thread.start()
            self.current()
        except BaseException:
            try:
                self.close()
            except BaseException:
                pass
            raise

    @staticmethod
    def _identity(info):
        return info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode

    def _policy(self):
        return (
            self.pid,
            self.borrowed,
            self.fd,
            self.fd_pin,
            self.flags,
            self.lock,
            self.finished,
            self.thread,
        )

    def _owned(self):
        check(self.pid == os.getpid() and not self.closed and self.policy == self._policy())
        check(self.manager is self.original_manager)
        check(self.preparation is self.original_preparation)
        check(self.fd is not None and self._identity(os.fstat(self.fd)) == self.fd_pin)
        assert self.fd is not None
        check(self._identity(os.fstat(self.borrowed)) == self.fd_pin)
        check(fcntl.fcntl(self.fd, fcntl.F_GETFL) == self.flags)
        check(fcntl.fcntl(self.borrowed, fcntl.F_GETFL) == self.flags)

    def _lost(self, *, failed):
        with self.lock:
            if self.finished.is_set():
                return
            self.failed = self.failed or failed
            self.input_lost = self.input_lost or not failed
            check(self.manager is self.original_manager)
            check(self.preparation is self.original_preparation)
            manager = self.manager if self.manager is not None else self.preparation
        # Never hold input.lock while waiting for the independent stop lock.
        if manager is not None:
            try:
                manager.request_stop()
            except BaseException:
                self.failed = True  # Unknown TERM is retained by manager; no second request here.

    def _poll(self, milliseconds):
        self._owned()
        assert self.fd is not None
        poll = select.poll()
        mask = select.POLLHUP | select.POLLRDHUP | select.POLLERR | select.POLLNVAL
        poll.register(self.fd, mask)  # NOT POLLIN: buffered packets are not consumed/spun on.
        events = poll.poll(milliseconds)
        self._owned()
        if events:
            check(len(events) == 1 and events[0][0] == self.fd)
            flags = events[0][1]
            check(
                flags & (select.POLLHUP | select.POLLRDHUP)
                and not flags & ~(select.POLLHUP | select.POLLRDHUP)
            )
            self._lost(failed=False)

    def _watch(self):
        try:
            while not self.finished.is_set():
                self._poll(100)
                if self.input_lost:
                    return
        except BaseException:
            try:
                self._lost(failed=True)
            except BaseException:
                self.failed = True  # No retry/error text/second signal after uncertain stop.

    def current(self):
        self._owned()
        self._poll(0)  # Deny known HUP even before the watcher gets scheduled.
        with self.lock:
            self._owned()
            check(not self.failed and not self.input_lost and not self.finished.is_set())
            check(self.thread is not None and self.thread.is_alive())

    def bind(self, manager):
        self.current()
        check(type(manager) is OriginalKubeletManager)
        check(manager.pid == self.pid and not manager.closed and not manager.attempted)
        check(manager.input_lifetime is self)
        check(self.preparation is None or manager.image_child is self.preparation)
        with self.lock:
            check(
                self.manager is self.original_manager is None
                and not self.failed
                and not self.input_lost
            )
            self.manager = self.original_manager = manager  # Once, before spawn.
        self.current()

    def bind_preparation(self, preparation):
        from gpu_platform_agent.runtime_kubelet_images import PreparedKubeletChild

        self.current()
        check(type(preparation) is PreparedKubeletChild)
        check(preparation.pid == self.pid and not preparation.closed and preparation.state == "new")
        with self.lock:
            self._owned()
            check(self.manager is None and self.preparation is None)
            self.preparation = self.original_preparation = preparation
        self.current()

    def close(self):
        check(self.pid == os.getpid())
        with self.lock:
            if self.closed:
                return
            if hasattr(self, "policy"):
                check(self.policy == self._policy())
            self.finished.set()
            thread = self.thread
        if thread is not None and thread.ident is not None:
            thread.join(timeout=2)  # No input.lock inversion with the finishing watcher.
            check(not thread.is_alive())
        with self.lock:
            if self.closed:
                return
            if self.fd is not None:
                if hasattr(self, "fd_pin"):
                    check(self._identity(os.fstat(self.fd)) == self.fd_pin)
                os.close(self.fd)  # Only own duplicate; borrowed FD/flags/packets stay untouched.
                self.fd = None
            self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


class OriginalKubeletManager:
    """Already approved installer SELF; first attempt never becomes a restart.

    start() returns retained metadata, NOT native readiness. Parent-created
    gated child is independently pinned before it connects. Child receives
    only fixed original inputs, then uses the official first serve/current/S1
    path. Parent retains copies even after publication ACK loss/producer death.
    """

    def __init__(
        self,
        value,
        custody,
        *,
        kubelet,
        primary,
        publication_path,
        child_inputs_file,
        route_directory=None,
        original_s1=None,
        input_lifetime=None,
        image_child=None,
        route_listener=None,
        startup_connection=None,
    ):
        check(input_lifetime is None or type(input_lifetime) is OriginalInstallerInputLifetime)
        if input_lifetime is not None:
            input_lifetime.current()
        check(type(custody) is _Custody and type(kubelet) is KernelProcessHandle)
        # The trusted parent has ALREADY entered its approved host view and
        # approved its full SELF identity. Resolve a current member through the
        # SAME official prelude; never ask callers to invent binding/attempt/
        # generation/times. Validate original custody before sending credentials.
        value = json.loads(canonical(value))
        shape(value, "profile startup actor kubelet listener frontend primary")
        check(value["profile"] == WHOLE_BOUND_PROFILE)
        custody.current()
        check(custody.actor == identity(value["actor"]))
        check(kubelet.inspect() == identity(value["kubelet"]["identity"]))
        original_primary = primary_pin(primary)
        check(original_primary[-1] == identity(value["primary"]["identity"]))
        value = resolve_startup(value, custody, "--serve-kubelet")
        custody.current()
        check(primary_pin(primary) == original_primary)
        value = inputs(value)[0]
        check(value["profile"] == WHOLE_BOUND_PROFILE and "resource_publication" not in value)
        check(custody.actor == identity(value["actor"]))
        check(kubelet.inspect() == identity(value["kubelet"]["identity"]))
        check(primary_pin(primary)[-1] == identity(value["primary"]["identity"]))
        check(
            route_listener is None
            or (route_directory is not None and type(route_listener) is OriginalRouteListener)
        )
        check_first_inputs(
            value, custody, primary=primary, kubelet_handle=kubelet, route_listener=route_listener
        )
        self.route_listener = route_listener
        self.startup_connection = startup_connection
        self.startup_connection_pin = None
        if startup_connection is not None:
            from gpu_platform_agent.runtime_kubelet_preface import connection_pin

            check(route_listener is not None and image_child is not None)
            check(startup_connection.getsockname() == route_listener.path)
            self.startup_connection_pin = connection_pin(startup_connection, kubelet)
        self.directory = value["listener"]["path"].rsplit("/", 1)[0]
        self.parent = DirectoryPin(**value["listener"]["parent_pin"])
        for path in (publication_path, child_inputs_file):
            path_parts(path)
            check(path.rsplit("/", 1)[0] == self.directory)
        check(len(publication_path.encode()) <= 107)
        check(len({publication_path, child_inputs_file, value["listener"]["path"]}) == 3)
        if route_directory is not None:
            path_parts(str(route_directory))
        self.route_directory = None if route_directory is None else str(route_directory)
        self.value, self.custody, self.kubelet, self.primary = value, custody, kubelet, primary
        self.publication_path, self.child_inputs_file = publication_path, child_inputs_file
        self.pid, self.lock, self.stack = os.getpid(), threading.RLock(), ExitStack()
        self.input_lifetime = input_lifetime
        self.stop_lock, self.stop_requested = threading.RLock(), threading.Event()
        self.stop_policy = self.pid, self.stop_lock, self.stop_requested
        self.record = canonical(value)
        self.image_child = image_child
        if image_child is not None:
            from gpu_platform_agent.runtime_kubelet_images import PreparedKubeletChild

            check(type(image_child) is PreparedKubeletChild)
            image_child.current()
            check(image_child.state == "ready" and image_child.parent_identity == custody.actor)
        self.attempted = self.closed = self.stop_attempted = False
        self.child = self.raw_pidfd = self.publisher = self.receiver = self.control = None
        self.control_pin = None
        self.native_receiver = None
        self.original_s1 = original_s1
        self.original_s1_pin = None
        if original_s1 is not None:
            from gpu_platform_agent.runtime_native_fd_custody import original_s1_pin

            self.original_s1_pin = original_s1_pin(original_s1, inputs(value)[1])
            check(original_s1.host_read()["operations"] == {})
        self.origin = primary_pin(primary)
        self.observation = None
        try:
            startup = inputs(value)[1]
            self.observation = retain_installation(self.stack, startup["execution"], custody)
            self.policy = self._policy()
            self.current()
            if self.input_lifetime is not None:
                self.input_lifetime.bind(self)
        except Exception:
            self.stack.close()  # No child/effect yet; owned duplicates only.
            raise

    def _policy(self):
        return (
            self.record,
            self.custody,
            self.kubelet,
            self.primary,
            self.origin,
            self.parent,
            self.directory,
            self.publication_path,
            self.child_inputs_file,
            self.route_directory,
            self.pid,
            self.lock,
            self.stack,
            self.observation,
            self.original_s1,
            self.original_s1_pin,
            self.input_lifetime,
            self.stop_policy,
            self.image_child,
            self.route_listener,
            self.startup_connection,
            canonical(self.startup_connection_pin),
        )

    @property
    def resources(self):
        return None if self.receiver is None else self.receiver.resources

    def current(self):
        check(not self.closed and self.pid == os.getpid())
        check(self.policy == self._policy() and canonical(self.value) == self.record)
        self._stop_owned()
        if self.input_lifetime is not None:
            self.input_lifetime.current()
        self.custody.current()
        if self.original_s1 is not None:
            from gpu_platform_agent.runtime_native_fd_custody import original_s1_pin

            check(original_s1_pin(self.original_s1, inputs(self.value)[1]) == self.original_s1_pin)
            if not self.attempted:
                check(self.original_s1.host_read()["operations"] == {})
        check(self.kubelet.inspect() == identity(self.value["kubelet"]["identity"]))
        check(primary_pin(self.primary) == self.origin)
        if self.route_listener is not None:
            self.route_listener.current(self.value["listener"])
        if self.observation is not None:
            self.observation.current()
        with opened(self.directory, directory=True) as fd:
            self.parent.matches(fd)
            if self.control_pin is not None:
                self.control_pin.matches(fd, self.publication_path.rsplit("/", 1)[1])
        if self.resources is not None:
            self.resources.current()  # Never require live producer after publication.

    def _private_inputs(self, value):
        raw = canonical(value)
        with opened(self.directory, directory=True) as directory:
            self.parent.matches(directory)
            fd = os.open(
                self.child_inputs_file.rsplit("/", 1)[1],
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                0o600,
                dir_fd=directory,
            )
            try:
                data = memoryview(raw)
                while data:
                    count = os.write(fd, data)
                    check(count > 0)
                    data = data[count:]
                os.fsync(fd)
                pin = file_identity(os.fstat(fd))
                self.parent.matches(directory)
                check(file_identity(os.stat(self.child_inputs_file, follow_symlinks=False)) == pin)
                os.fsync(directory)
            finally:
                os.close(fd)
        check(self.custody.retain(self.child_inputs_file, 2 * 1024**2) == raw)

    def start(self):
        check(self.pid == os.getpid())
        try:
            return self._start()
        finally:
            # EOF is a deny-only pre-entry gate on EVERY failure, including
            # pidfd/identity/private-input failure before publication. Never
            # leave an untracked newly spawned installer waiting for permission.
            if self.child is not None and self.child.stdin is not None:
                self.child.stdin.close()

    def _start(self):
        check(self.pid == os.getpid())  # Before inherited lock.
        with self.lock:
            self.current()
            check(not self.stop_requested.is_set())
            check(not self.attempted)
            self.attempted = True  # BEFORE first metadata bind/spawn; no retries.
            self.control = self.stack.enter_context(
                socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
            )
            self.control.bind(self.publication_path)  # Existing inode rejects, never unlink.
            os.chmod(self.publication_path, 0o600, follow_symlinks=False)
            self.control_pin = DaemonGRPCSocketPin.capture(self.publication_path, self.parent)
            self.control.listen(1)
            self.control.settimeout(STARTUP_WIRE_TIMEOUT)
            from gpu_platform_agent.runtime_native_fd_keeper import (
                OriginalNativeFDKeeper,
                keeper_paths,
            )

            # Keeper initialization can take several seconds. Complete it before the
            # child starts the bounded descriptor exchange and waits for its ACK.
            keeper = OriginalNativeFDKeeper(keeper_paths(self.publication_path)[0])
            self.stack.callback(keeper.close)
            self.bounding = envelope(self.pid)
            check(self.bounding[b"CapInh"] == self.bounding[b"CapAmb"] == 0)
            with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as endpoint:
                self.current()
                check(not self.stop_requested.is_set())
                route_listener = (
                    None
                    if self.route_listener is None
                    else self.route_listener.inherited(self.value["listener"])
                )
                self.child = (
                    self.image_child.child
                    if self.image_child is not None
                    else subprocess.Popen(
                        [
                            sys.executable,
                            "-I",
                            "-B",
                            "-c",
                            _BOOTSTRAP,
                            self.child_inputs_file,
                            self.publication_path,
                            canonical(asdict(self.control_pin)).decode(),
                            str(self.kubelet.fd),
                            self.route_directory or "",
                        ],
                        stdin=subprocess.PIPE,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        env={"LANG": "C", "GOMAXPROCS": "2"},
                        pass_fds=(
                            endpoint.fileno(),
                            self.custody.handle.fd,
                            self.kubelet.fd,
                            self.primary[0].fileno(),
                            self.primary[1].fd,
                        )
                        + (() if route_listener is None else (route_listener["fd"],))
                        + (
                            ()
                            if self.observation is None
                            else (self.observation.listener.fileno(),)
                        ),
                        close_fds=True,
                    )
                )
                self.spawned_child = self.child
                # Explicit own Popen child only; never identify the first client.
                with self.stop_lock:
                    self.raw_pidfd = (
                        os.pidfd_open(self.child.pid, 0)
                        if self.image_child is None
                        else self.image_child.duplicate_handle()
                    )
                    info = os.fstat(self.raw_pidfd)
                    self.child_pin = self.child, self.raw_pidfd, file_identity(info)
                self.current()  # Input loss while Popen/pidfd was pending never opens the gate.
                check(not self.stop_requested.is_set())
                original = ShimIdentity.inspect_kernel(self.child.pid)
                manager = self.custody.actor
                check(original.parent_pid == self.pid)
                check(
                    all(
                        getattr(original, k) == getattr(manager, k)
                        for k in (
                            "boot_id",
                            "uid",
                            "gid",
                            "executable_sha256",
                            "cgroup",
                            "namespaces",
                        )
                    )
                )
                self.publisher = self.stack.enter_context(
                    KernelProcessHandle(original, kernel_fd=self.raw_pidfd)
                )
                self.receiver = OriginalFrontendCustodian(
                    self.custody,
                    self.publisher,
                    kubelet=self.kubelet,
                    primary=self.primary,
                    path=self.value["listener"]["path"],
                    parent_pin=self.parent,
                )
                value = json.loads(self.record)
                value["actor"] = asdict(
                    original
                )  # FIRST child declaration only, not signed history.
                relocated = None
                if self.image_child is not None:
                    self.image_child.current()
                    check(self.image_child.child is self.child)
                    descriptors = dict(
                        publication=endpoint.fileno(),
                        manager=self.custody.handle.fd,
                        kubelet=self.kubelet.fd,
                        primary=self.primary[0].fileno(),
                        primary_peer=self.primary[1].fd,
                    )
                    if self.observation is not None:
                        descriptors["observation"] = self.observation.listener.fileno()
                    if route_listener is not None:
                        descriptors["route_listener"] = route_listener["fd"]
                    if self.startup_connection is not None:
                        from gpu_platform_agent.runtime_kubelet_preface import connection_pin

                        check(
                            connection_pin(self.startup_connection, self.kubelet)
                            == self.startup_connection_pin
                        )
                        descriptors["startup_connection"] = self.startup_connection.fileno()
                    relocated = self.image_child.stage(descriptors)
                    value["primary"]["fd"] = relocated["primary"]
                    value["primary"]["peer_fd"] = relocated["primary_peer"]
                value["resource_publication"] = dict(
                    fd=endpoint.fileno() if relocated is None else relocated["publication"],
                    manager_fd=self.custody.handle.fd
                    if relocated is None
                    else relocated["manager"],
                    manager_identity=asdict(manager),
                )
                if route_listener is not None:
                    if relocated is not None:
                        route_listener["fd"] = relocated["route_listener"]
                        if self.startup_connection is not None:
                            route_listener["startup_connection"] = dict(
                                fd=relocated["startup_connection"],
                                descriptor_pin=self.startup_connection_pin,
                            )
                    value["resource_publication"]["route_listener"] = route_listener
                if self.observation is not None:
                    # Relocate ONLY the descriptor number to our held duplicate.
                    # Same socket/declared identity/TLS/peer; no discovery or grant.
                    startup = value["startup"]
                    if startup["profile"] == HOST_PROFILE:
                        startup = startup["startup"]
                    fd = (
                        self.observation.listener.fileno()
                        if relocated is None
                        else relocated["observation"]
                    )
                    self.observation.relocate(startup["execution"], fd)
                self._private_inputs(inputs(value)[0])
                self.current()
                with self.stop_lock:
                    check(not self.stop_requested.is_set())
                    if self.image_child is None:
                        assert self.child.stdin is not None
                        self.child.stdin.write(b"1")
                        self.child.stdin.flush()
                        self.child.stdin.close()
                    else:
                        self.image_child.run(
                            self.child_inputs_file,
                            self.publication_path,
                            canonical(asdict(self.control_pin)).decode(),
                            self.route_directory,
                        )
            channel, _ = self.control.accept()
            with channel:
                self.publisher.inspect()
                fields = envelope(self.child.pid)
                check(fields[b"NoNewPrivs"] == 1)
                check(
                    all(
                        fields[k] == self.bounding[k]
                        for k in (
                            b"CapEff",
                            b"CapPrm",
                            b"CapInh",
                            b"CapBnd",
                            b"CapAmb",
                        )
                    )
                )
                self.current()
                from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

                # Pin original child BEFORE metadata ACK permits Known SELF
                # placement. Old-cgroup inspection after ACK races that move.
                self.native_receiver = OriginalNativeCustodian(
                    self.custody,
                    self.publisher,
                    inputs(self.value)[1],
                    channel,
                    keeper=keeper,
                    **({} if self.original_s1 is None else {"original_s1": self.original_s1}),
                )
                held = self.receiver.accept(channel)
                self.native_receiver.start()
            self.current()
            return held  # Metadata copies only; child may still fail before S1/native.

    def observe(self, *, milliseconds=0):
        check(self.pid == os.getpid() and not self.closed)
        check(type(milliseconds) is int and 0 <= milliseconds <= 5000)
        check(self.child is not None and self.child is self.spawned_child)
        assert self.child is not None
        if self.raw_pidfd is None:
            # Only our known Popen waitpid after denied bootstrap EOF, never
            # native/kernel incarnation adoption or a numeric PID signal.
            return self.child.poll() is not None
        assert self.raw_pidfd is not None
        check(
            (self.child, self.raw_pidfd, file_identity(os.fstat(self.raw_pidfd))) == self.child_pin
        )
        check(os.readlink(f"/proc/self/fd/{self.raw_pidfd}") == "anon_inode:[pidfd]")
        with open(f"/proc/self/fdinfo/{self.raw_pidfd}", "rb") as stream:
            rows = stream.read(65537).splitlines()
        pids = [row.split(b":", 1)[1].strip() for row in rows if row.startswith(b"Pid:")]
        check(pids in ([str(self.child.pid).encode()], [b"-1"]))
        poll = select.poll()
        poll.register(self.raw_pidfd, select.POLLIN)
        ready = poll.poll(milliseconds)
        check(file_identity(os.fstat(self.raw_pidfd)) == self.child_pin[2])
        check(
            not ready
            or (
                len(ready) == 1
                and ready[0][0] == self.raw_pidfd
                and ready[0][1] & select.POLLIN
                and not ready[0][1] & ~(select.POLLIN | select.POLLHUP)
            )
        )
        if ready:
            self.child.wait(timeout=1)
        return bool(ready)  # Same kernel exit only, NOT native/GPU return.

    def require_exit_before_publication(self):
        """Prove the exact child exited before the parent could ACK metadata."""
        self._stop_owned()
        with self.lock:
            check(self.attempted and self.original_s1 is not None)
            check(self.observe() and self.resources is None)
            # The child cannot open writable S1 until this parent ACKs the
            # metadata handoff. Recheck the retained journal independently.
            from gpu_platform_agent.runtime_native_fd_custody import original_s1_pin

            check(original_s1_pin(self.original_s1, inputs(self.value)[1]) == self.original_s1_pin)
            check(self.original_s1.host_read()["operations"] == {})

    def _stop_owned(self):
        check(self.pid == os.getpid())
        check(self.stop_policy == (self.pid, self.stop_lock, self.stop_requested))

    def request_stop(self):
        """Deny before spawn or TERM the same pinned child, no metadata IO lock.

        A pending spawn has no signal target yet; its existing stdin gate must
        remain closed. No PID lookup, forced IO cancellation or custody release.
        """
        self._stop_owned()
        self.stop_requested.set()  # Before waiting for pin publication/another stop.
        with self.stop_lock:
            self._stop_owned()
            if self.closed or self.child is None or self.raw_pidfd is None:
                return False
            if self.observe() or self.stop_attempted:
                return self.observe()
            self.stop_attempted = True  # Before syscall; unknown signal is not retried.
            check(self.raw_pidfd is not None)
            assert self.raw_pidfd is not None
            signal.pidfd_send_signal(self.raw_pidfd, signal.SIGTERM)
            return self.observe()

    def stop(self):
        self._stop_owned()
        check(not self.closed and self.child is not None)
        return self.request_stop()

    def close(self):
        check(self.pid == os.getpid())
        # Serialize with the EXISTING start/stop lock, including the interval
        # before Popen has published self.child. No credential/Ready gate is
        # added to cleanup; a live/uncertain child still keeps original custody.
        with self.lock, self.stop_lock:
            if self.closed:
                return
            check(self.child is None or self.observe())
            if self.native_receiver is not None:
                self.native_receiver.close()  # Reject discarding unretired originals after child loss.
            if self.child is not None and self.child.stdin is not None:
                self.child.stdin.close()
            if self.image_child is not None and self.child is not None:
                self.image_child.close()
            if self.resources is not None:
                self.resources.close()
            self.stack.close()
            if self.raw_pidfd is not None:
                os.close(self.raw_pidfd)
            self.closed = True  # Metadata leaves preserved, no borrowed FD close.

    def cleanup_original(self):
        """Known terminal child only; existing Owned command, never new startup."""
        from gpu_platform_agent.runtime_host_owned_command import execute

        check(self.pid == os.getpid())
        with self.lock:
            check(not self.closed and self.child is not None and self.observe())
            check(self.native_receiver is not None)
            return execute("--cleanup-owned", None, original_native=self.native_receiver)

    def recover_original_raw(
        self, *, capability="allocation", flush=False, committed_prefix_only=False
    ):
        check(self.pid == os.getpid())
        from gpu_platform_agent.runtime_allocation_raw import recovery_options

        options = recovery_options(
            capability=capability, flush=flush, committed_prefix_only=committed_prefix_only
        )
        with self.lock:
            check(not self.closed and self.child is not None and self.observe())
            check(self.native_receiver is not None)
            assert self.native_receiver is not None
            return self.native_receiver.recover_raw(**options)
