"""Trusted live installer sequence for ONE checked first whole frontend.

Caller keeps the original ExitStack/view/credentials/manager/primary alive.
No PID discovery, credential issuance, auto retry/restart, release/accounting or
new authority. Existing transition journal and manager own the actual effects.
This driver is not a standalone process that can adopt previous metadata.
"""

import json
import os
import threading
import time
from contextlib import ExitStack
from dataclasses import asdict

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_gpu_host_runtime import BOOTSTRAP_STARTUP_PROFILE
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_kubelet_command import (
    ACTIVATE_CHECKED,
    WHOLE_BOUND_PROFILE,
    OriginalRouteListener,
    check_first_inputs,
    inputs,
    run,
)
from gpu_platform_agent.runtime_kubelet_frontend import primary_pin
from gpu_platform_agent.runtime_kubelet_manager import (
    OriginalInstallerInputLifetime,
    OriginalKubeletManager,
)
from gpu_platform_agent.runtime_kubelet_preface import accept_startup_connection
from gpu_platform_agent.runtime_kubelet_route import retire, save_at
from gpu_platform_agent.runtime_kubelet_transition import (
    OriginalKubeletRouteHandoff,
    check_ready,
    observe,
    restore,
)
from gpu_platform_agent.runtime_member_resolution import resolve_startup
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened, path_parts
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import uuid
from gpu_platform_evidence.runtime_member_resolution import selector


def check(value):
    if not value:
        raise ValueError("OriginalFirstKubeletRejected")


def submitted_members(group, pods, boot_ids):
    """Translate observed Submitted ranks/Pods to existing member selectors.

    No GET, discovery, binding/boot inference, effect or cached authority. Boot
    IDs are independent caller inputs. The original driver still resolves each
    selector through current central authorization and the full live graph.
    A Pod can be Pending: Ready/native/GPU success is deliberately not inferred.
    """
    group, pods, boot_ids = json.loads(canonical((group, pods, boot_ids)))
    check(group["state"] == "Submitted" and group["lws_uid"])
    uuid(group["lws_uid"])
    binding = group["binding"]
    runtime = WorkloadBinding.model_validate(binding["user_runtime"])
    check(runtime.model_dump(mode="json") == binding["user_runtime"])
    check(len(runtime.nodes) == len(binding["ranks"]) == 2)
    check(str(runtime.attempt_id) == group["attempt_id"])
    check(str(runtime.cluster_uid) == binding["cluster_uid"])
    check(runtime.namespace.name == binding["namespace"])
    check(str(runtime.namespace.uid) == binding["namespace_uid"])
    check(type(pods) is list and type(boot_ids) is dict)
    check(set(boot_ids) == {str(node.uid) for node in runtime.nodes})
    members = [
        pod
        for pod in pods
        if pod.get("metadata", {}).get("labels", {}).get("gpu-platform.dev/group-attempt")
        == group["id"]
    ]
    check(len(members) == 2)
    check(len({pod["metadata"]["uid"] for pod in members}) == 2)
    check(len({pod["metadata"]["name"] for pod in members}) == 2)
    result = []
    for node, rank in zip(runtime.nodes, binding["ranks"], strict=True):
        check(
            (node.name, str(node.uid), node.architecture)
            == (rank["node_name"], rank["node_uid"], rank["architecture"])
        )
        candidates = [pod for pod in members if pod["spec"].get("nodeName") == node.name]
        check(len(candidates) == 1)
        pod = candidates[0]
        meta = pod["metadata"]
        check(pod["apiVersion"] == "v1" and pod["kind"] == "Pod")
        check(meta["namespace"] == runtime.namespace.name and not meta.get("deletionTimestamp"))
        check(meta["labels"]["gpu-platform.dev/role"] == ("leader" if node.rank == 0 else "worker"))
        check(pod.get("status", {}).get("phase") in {"Pending", "Running"})
        member = {
            "pod_name": meta["name"],
            "member_selector": selector(
                dict(
                    group_id=group["id"],
                    cluster_uid=str(runtime.cluster_uid),
                    node_uid=str(node.uid),
                    boot_id=boot_ids[str(node.uid)],
                    pod_uid=meta["uid"],
                    rank=node.rank,
                )
            ),
        }
        result.append(member)
    return result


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
        original_s1=None,
        input_lifetime=None,
        image_child=None,
    ):
        check(input_lifetime is None or type(input_lifetime) is OriginalInstallerInputLifetime)
        if input_lifetime is not None:
            input_lifetime.current()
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
        self.listener_stack = ExitStack()
        self.route_listener = None
        self.closed = False
        self.original_s1 = original_s1
        self.input_lifetime = input_lifetime
        self.image_child = image_child
        if image_child is not None:
            from gpu_platform_agent.runtime_kubelet_images import PreparedKubeletChild

            check(type(image_child) is PreparedKubeletChild)
            image_child.current()
            check(image_child.state == "ready" and image_child.parent_identity == custody.actor)
        self.original_s1_pin = None
        if original_s1 is not None:
            from gpu_platform_agent.runtime_native_fd_custody import original_s1_pin

            self.original_s1_pin = original_s1_pin(original_s1, startup)
            check(original_s1.host_read()["operations"] == {})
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
            self.original_s1,
            self.original_s1_pin,
            self.input_lifetime,
            self.image_child,
            self.listener_stack,
        )

    def _owner(self):
        check(not self.closed and self.pid == os.getpid() and self.tid == threading.get_native_id())
        check(self._policy() == self.policy and canonical(self.value) == self.record)

    def _activation_owner(self):
        self._owner()
        check(
            self.kubelet.fd == self.old_fd and file_identity(os.fstat(self.old_fd)) == self.old_pin
        )

    def _input_current(self):
        self._owner()
        if self.input_lifetime is not None:
            self.input_lifetime.current()  # Deny-only; NOT a cleanup/restore prerequisite.

    def activate(self):
        self._activation_owner()
        self._input_current()
        if self.original_s1 is not None:
            self.original_s1.require_host_launch_allowed()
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
        self.route_listener = OriginalRouteListener(self.listener_stack, self.value["listener"])
        self.restoration_checked = False
        self.activation_attempted = True  # Before checked route publish/signal.
        return run(
            ACTIVATE_CHECKED,
            self.activation_file,
            route_directory=self.route_directory,
            kubelet_fd=self.old_fd,
            kubelet_identity=self.value["kubelet"]["identity"],
            prebound_listener=self.route_listener,
        )

    def observe_activation(self):
        self._activation_owner()
        check(self.activation_attempted)
        # Same original pidfd, journal observation only. No new Ready/native/GPU inference.
        return observe(self.route_directory, "activate", self.old_fd)

    def start(self, fresh):
        self._activation_owner()
        self._input_current()
        if self.original_s1 is not None:
            self.original_s1.require_host_launch_allowed()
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
        self.fresh = fresh  # Borrow only; parent keeps it alive through restore.
        self.start_attempted = True  # The first transport write can fail after sending bytes.
        startup_connection = None
        if self.route_listener is not None and self.image_child is not None:
            self.route_listener.current(value["listener"])
            startup_connection = accept_startup_connection(self.route_listener.socket, fresh)
            if startup_connection is not None:
                self.listener_stack.enter_context(startup_connection)
        self.manager = OriginalKubeletManager(
            value,
            self.custody,
            kubelet=fresh,
            primary=self.primary,
            publication_path=self.publication_path,
            child_inputs_file=self.child_inputs_file,
            route_directory=self.route_directory,
            route_listener=self.route_listener,
            **({} if startup_connection is None else {"startup_connection": startup_connection}),
            **({} if self.original_s1 is None else {"original_s1": self.original_s1}),
            **({} if self.input_lifetime is None else {"input_lifetime": self.input_lifetime}),
            **({} if self.image_child is None else {"image_child": self.image_child}),
        )
        return self.manager.start()  # FD metadata copies, NOT native Ready/GPU authority.

    def stop_frontend(self):
        self._owner()
        if self.activation_attempted and self.manager is None:
            check(not self.start_attempted or self.fresh is not None)
            return True  # No manager was constructed to launch the frontend.
        check(self.manager is not None)
        assert self.manager is not None
        return self.manager.stop()  # Same original child, one TERM, no bootstrap prerequisite.

    def observe_frontend(self, *, milliseconds=0):
        self._owner()
        check(self.manager is not None)
        assert self.manager is not None
        return self.manager.observe(milliseconds=milliseconds)

    def cleanup_original(self):
        self._owner()  # No Ready/new admission gate on original cleanup.
        check(self.manager is not None)
        assert self.manager is not None
        return self.manager.cleanup_original()

    def recover_original_raw(
        self, *, capability="allocation", flush=False, committed_prefix_only=False
    ):
        self._owner()
        from gpu_platform_agent.runtime_allocation_raw import recovery_options

        options = recovery_options(
            capability=capability, flush=flush, committed_prefix_only=committed_prefix_only
        )
        check(self.manager is not None)
        assert self.manager is not None
        return self.manager.recover_original_raw(**options)

    def retire_stopped_route(self):
        """Let the next kubelet boot use baseline even if no replacement stays alive."""
        self._activation_owner()
        check(self.activation_attempted)
        check(self.observe_activation()["original_process_exited"] is True)
        check(self.manager is None or self.manager.observe())
        self.restoration_checked = False
        return retire(self.route_directory)

    def restore(self, current_kubelet):
        self._owner()
        check(self.activation_attempted)
        check(type(current_kubelet) is KernelProcessHandle)
        check(self.manager is None or self.manager.observe())
        self.restoration_checked = False
        # Deliberately no new-admission/creator/Ready test: existing minimal rollback.
        result = restore(self.route_directory, current_kubelet)
        if not result.get("signal_intent_durable"):
            return result
        deadline = time.monotonic() + 5
        while not result["original_process_exited"]:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("WaitingForRestoredKubeletExit")
            time.sleep(min(0.05, remaining))
            # Record exit from the SAME pidfd before asking for the replacement.
            # An asynchronous exit does not require a second restore signal.
            result = observe(self.route_directory, "restore", current_kubelet.fd)
        return result

    def retire_unstarted_route(self):
        """Remove the exact route before any frontend metadata was acknowledged."""
        self._activation_owner()
        check(self.activation_attempted)
        check(self.observe_activation()["original_process_exited"] is True)
        if self.manager is not None:
            check(self.start_attempted and type(self.manager) is OriginalKubeletManager)
            self.manager.require_exit_before_publication()
        else:
            check(not self.start_attempted or self.fresh is not None)
        return retire(self.route_directory)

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
        self.listener_stack.close()
        self.closed = True
        # Borrowed actor/view/credentials/primary/kubelet(s) belong to caller.
        # Preserve activation/child inputs and transition journal, never unlink.
