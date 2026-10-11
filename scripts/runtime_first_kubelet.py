"""Trusted live installer sequence for ONE checked first whole frontend.

Caller keeps the original ExitStack/view/credentials/manager/primary alive.
No PID discovery, credential issuance, auto retry/restart, release/accounting or
new authority. Existing transition journal and manager own the actual effects.
This driver is not a standalone process that can adopt previous metadata.
"""

import json
import os
import threading
from dataclasses import asdict

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_gpu_host_runtime import BOOTSTRAP_STARTUP_PROFILE
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_kubelet_command import (
    ACTIVATE_CHECKED,
    WHOLE_BOUND_PROFILE,
    check_first_inputs,
    inputs,
    run,
)
from gpu_platform_agent.runtime_kubelet_frontend import primary_pin
from gpu_platform_agent.runtime_kubelet_manager import OriginalKubeletManager
from gpu_platform_agent.runtime_kubelet_route import save_at
from gpu_platform_agent.runtime_kubelet_transition import (
    OriginalKubeletRouteHandoff,
    check_ready,
    observe,
    restore,
)
from gpu_platform_agent.runtime_member_resolution import resolve_startup
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened, path_parts
from gpu_platform_evidence import canonical


def check(value):
    if not value:
        raise ValueError("OriginalFirstKubeletRejected")


class OriginalFirstKubelet:
    """Borrow originals, resolve actual member once, never promote a snapshot.

    Exceptions after an attempted effect are uncertain. The trusted caller must
    retain its SAME live frame and use explicit original restore/observation,
    never exit the owning stack or retry from a transcript.
    """

    def __init__(
        self,
        value,
        custody,
        *,
        kubelet,
        primary,
        route_directory,
        activation_file,
        publication_path,
        child_inputs_file,
    ):
        check(type(custody) is _Custody and type(kubelet) is KernelProcessHandle)
        value = json.loads(canonical(value))
        check(value["profile"] == WHOLE_BOUND_PROFILE and "resource_publication" not in value)
        custody.current()
        check(custody.actor == identity(value["actor"]))
        check(kubelet.inspect() == identity(value["kubelet"]["identity"]))
        origin = primary_pin(primary)
        check(origin[-1] == identity(value["primary"]["identity"]))
        parent = DirectoryPin(**value["listener"]["parent_pin"])
        directory = value["listener"]["path"].rsplit("/", 1)[0]
        paths = tuple(map(str, (activation_file, publication_path, child_inputs_file)))
        check(len(set(paths + (value["listener"]["path"],))) == 4)
        path_parts(str(route_directory))
        with opened(directory, directory=True) as fd:
            parent.matches(fd)
            for path in paths:
                path_parts(path)
                check(path.rsplit("/", 1)[0] == directory)
                try:
                    os.stat(path.rsplit("/", 1)[1], dir_fd=fd, follow_symlinks=False)
                except FileNotFoundError:
                    pass
                else:
                    check(False)
        check(len(paths[1].encode()) <= 107 and len(value["listener"]["path"].encode()) <= 107)
        value = resolve_startup(value, custody, ACTIVATE_CHECKED)
        value, startup, _, _ = inputs(value)
        check(startup["profile"] == BOOTSTRAP_STARTUP_PROFILE)
        check_first_inputs(value, custody, primary=primary, kubelet_handle=kubelet)
        self.value, self.custody, self.kubelet, self.primary = value, custody, kubelet, primary
        self.origin, self.parent, self.directory = origin, parent, directory
        self.route_directory = str(route_directory)
        self.activation_file, self.publication_path, self.child_inputs_file = paths
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.old_fd, self.old_pin = kubelet.fd, file_identity(os.fstat(kubelet.fd))
        self.record = canonical(value)
        self.activation_attempted = self.start_attempted = False
        self.restoration_checked = False
        self.manager = self.fresh = None
        self.closed = False
        self.policy = self._policy()

    def _policy(self):
        return (
            self.record,
            self.custody,
            self.kubelet,
            self.primary,
            self.origin,
            self.parent,
            self.directory,
            self.route_directory,
            self.activation_file,
            self.publication_path,
            self.child_inputs_file,
            self.pid,
            self.tid,
            self.old_fd,
            self.old_pin,
        )

    def _owner(self):
        check(not self.closed and self.pid == os.getpid() and self.tid == threading.get_native_id())
        check(self._policy() == self.policy and canonical(self.value) == self.record)

    def _activation_owner(self):
        self._owner()
        check(
            self.kubelet.fd == self.old_fd and file_identity(os.fstat(self.old_fd)) == self.old_pin
        )

    def activate(self):
        self._activation_owner()
        check(not self.activation_attempted)
        self.custody.current()
        check(self.custody.actor == identity(self.value["actor"]))
        check(self.kubelet.inspect() == identity(self.value["kubelet"]["identity"]))
        check(primary_pin(self.primary) == self.origin)
        with opened(self.directory, directory=True) as fd:
            self.parent.matches(fd)
            # Reuse the existing exclusive/fsynced dirfd writer. Never reopen
            # an absolute path through a potentially replaced parent.
            save_at(fd, self.activation_file.rsplit("/", 1)[1], self.record)
        check(self.custody.retain(self.activation_file, 2 * 1024**2) == self.record)
        self.custody.current()
        self.restoration_checked = False
        self.activation_attempted = True  # Before checked route publish/signal.
        return run(
            ACTIVATE_CHECKED,
            self.activation_file,
            route_directory=self.route_directory,
            kubelet_fd=self.old_fd,
            kubelet_identity=self.value["kubelet"]["identity"],
        )

    def observe_activation(self):
        self._activation_owner()
        check(self.activation_attempted)
        # Same original pidfd, journal observation only. No new Ready/native/GPU inference.
        return observe(self.route_directory, "activate", self.old_fd)

    def start(self, fresh):
        self._activation_owner()
        check(self.activation_attempted and not self.start_attempted)
        check(type(fresh) is KernelProcessHandle)
        self.custody.current()
        check(primary_pin(self.primary) == self.origin)
        value = json.loads(self.record)
        value["kubelet"]["identity"] = asdict(fresh.inspect())
        value = inputs(value)[0]
        _, startup, _, _ = inputs(value)
        # Existing checked/exited history + original fresh FD + exact endpoint;
        # full actor/primary bind BEFORE opening the manager publication socket.
        handoff = OriginalKubeletRouteHandoff(self.route_directory, value, startup, fresh.fd)
        try:
            handoff.bind(self.custody, fresh, self.primary)
            handoff.current()
        finally:
            handoff.close()
        self.start_attempted = True
        self.fresh = fresh  # Borrow only; parent keeps it alive through restore.
        self.manager = OriginalKubeletManager(
            value,
            self.custody,
            kubelet=fresh,
            primary=self.primary,
            publication_path=self.publication_path,
            child_inputs_file=self.child_inputs_file,
            route_directory=self.route_directory,
        )
        return self.manager.start()  # FD metadata copies, NOT native Ready/GPU authority.

    def stop_frontend(self):
        self._owner()
        check(self.manager is not None)
        assert self.manager is not None
        return self.manager.stop()  # Same original child, one TERM, no bootstrap prerequisite.

    def observe_frontend(self, *, milliseconds=0):
        self._owner()
        check(self.manager is not None)
        assert self.manager is not None
        return self.manager.observe(milliseconds=milliseconds)

    def restore(self, current_kubelet):
        self._owner()
        check(self.activation_attempted)
        check(type(current_kubelet) is KernelProcessHandle)
        check(self.manager is None or self.manager.observe())
        self.restoration_checked = False
        # Deliberately no new-admission/creator/Ready test: existing minimal rollback.
        return restore(self.route_directory, current_kubelet)

    def restored_ready(self, bootstrap, fresh):
        self._owner()
        check(self.activation_attempted)
        check(type(fresh) is KernelProcessHandle)
        result = check_ready(self.route_directory, "restore", bootstrap, fresh)
        self.restoration_checked = True
        return result

    def close(self):
        self._owner()
        check(not self.activation_attempted or self.restoration_checked)
        if self.manager is not None:
            self.manager.close()  # Refuses live/uncertain original producer.
        self.closed = True
        # Borrowed actor/view/credentials/primary/kubelet(s) belong to caller.
        # Preserve activation/child inputs and transition journal, never unlink.
