"""Official ORIGINAL Owned inspection/check/cleanup, never startup or adoption.

Private operator declaration + original readonly S1/signatures + approved
current actor. Existing joint recovery/central/native journals own all effects.
No daemon/source/creator, input repair, Unknown retry, new journal or accountant.
"""

import fcntl
import hashlib
import json
import os
import select
import signal
import socket
import threading
from contextlib import ExitStack
from datetime import UTC, datetime
from threading import Event, RLock
from typing import TYPE_CHECKING

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.authority_relay import AuthorityRemote, _read
from gpu_platform_agent.cgroup_device_link import BpfCgroupDeviceLink
from gpu_platform_agent.cgroup_device_link_pin import OriginalLinkPinPort
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity, bounded_read
from gpu_platform_agent.runtime_gpu_host_plan import (
    GPUHostRecoveryPlan,
    check,
    from_record,
    identity,
)
from gpu_platform_agent.runtime_gpu_host_references import (
    close_original_inventory,
    verify_inventory,
)
from gpu_platform_agent.runtime_gpu_host_runtime import _configured, _startup_inputs
from gpu_platform_agent.runtime_host_owned import restore_owned_host
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote, permission_origin
from gpu_platform_agent.runtime_sandbox_host_reference import verify_reference
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

if TYPE_CHECKING:
    from gpu_platform_agent.runtime_orphan_owned_guard import OriginalOrphanOwnedGuard

PROFILE = "gpu-platform-original-host-owned-command/v1"
COMMANDS = frozenset(
    {
        "--inspect-owned",
        "--check-owned",
        "--cleanup-owned",
        "--detach-owned-root",
        "--stop-owned-parent",
        "--invoke-owned-cri",
        "--serve-owned-native-cri",
        "--serve-owned-kubelet",
    }
)


def now():
    return datetime.now(UTC)


class _Custody:
    """Deny-only input/credential/actor guard in the existing checked clock.

    This supplies no current permission/native/source facts. Every existing
    central/native check still runs; metadata replacement interrupts progress.
    """

    def __init__(self, stack):
        self.stack, self.files, self.actor, self.handle = stack, [], None, None
        self.pid = os.getpid()
        self.actor_pin = None
        self.self_placement = self.self_pin = None
        self.self_lock = RLock()
        self.orphan_guard: OriginalOrphanOwnedGuard | None = None
        self.orphan_pin: OriginalOrphanOwnedGuard | None = None

    def bind_orphan(self, guard):
        from gpu_platform_agent.runtime_orphan_owned_guard import OriginalOrphanOwnedGuard

        check(type(guard) is OriginalOrphanOwnedGuard)
        check(self.pid == os.getpid() and self.orphan_guard is self.orphan_pin is None)
        self.orphan_guard = self.orphan_pin = guard
        self.current()

    def retain(self, path, limit, *, private=True):
        path_parts(path)
        fd = self.stack.enter_context(opened(path, directory=False))
        pin = file_identity(os.fstat(fd))
        raw = _read(path, limit, private=private)
        self.files.append((path, fd, pin, limit, private, hashlib.sha256(raw).hexdigest()))
        self.current()
        return raw

    def approve(self, actor):
        check(self.actor is None and self.self_placement is None)
        check(type(actor) is ShimIdentity and actor.pid == self.pid)
        check(ShimIdentity.inspect_kernel(self.pid) == actor)
        self.actor = actor
        self.handle = KernelProcessHandle(actor)
        self.actor_pin = (
            actor,
            self.handle,
            getattr(self.handle, "fd", None),
            getattr(self.handle, "fd_identity", None),
        )
        self.stack.callback(self.handle.close)
        self.current()

    def _files_current(self):
        check(os.getpid() == self.pid)
        for path, fd, pin, limit, private, expected in self.files:
            check(file_identity(os.fstat(fd)) == pin)
            with opened(path, directory=False) as current:
                check(file_identity(os.fstat(current)) == pin)
                raw = _read(path, limit, private=private)
                check(hashlib.sha256(raw).hexdigest() == expected)
                check(file_identity(os.fstat(current)) == pin)
            check(file_identity(os.fstat(fd)) == pin)

    def _original_self_fd(self):
        """Same still-held PID object, without accepting its changed cgroup."""
        check(type(self.handle) is KernelProcessHandle and self.actor_pin is not None)
        assert self.actor_pin is not None
        actor, handle, fd, pin = self.actor_pin
        check(self.actor is actor and self.handle is handle)
        check(handle.original == actor and handle.owner_pid == self.pid)
        check(type(fd) is int and fd > 2 and handle.fd == fd and handle.fd_identity == pin)
        check(os.readlink(f"/proc/self/fd/{fd}") == "anon_inode:[pidfd]")
        info = os.fstat(fd)
        check((info.st_dev, info.st_ino, info.st_mode) == pin)
        rows = bounded_read(f"/proc/self/fdinfo/{fd}").splitlines()
        pids = [row.split(b":", 1)[1].strip() for row in rows if row.startswith(b"Pid:")]
        check(pids == [str(actor.pid).encode()])
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        check(not poll.poll(0))
        return fd

    def place_self(self, host):
        """One same-process Known SELF handoff, NEVER Unknown adoption.

        Called ONLY after the original installer returned creator Known. This
        is metadata custody, not current permission or a new execution grant.
        Borrow the original actor pidfd, never pidfd_open/discover a new owner.
        The original actor declaration/file and S1 history remain unchanged.
        """
        from gpu_platform_agent.runtime_gpu_host_install import OriginalGPUHostInstaller

        check(self.pid == os.getpid())  # Before a possibly inherited mutex.
        with self.self_lock:
            check(self.self_placement is None and self.self_pin is None)
            check(type(host) is OriginalGPUHostInstaller)
            self._files_current()
            fd = self._original_self_fd()
            host._current()
            check(host.plan.controller == self.actor)
            parent = host.inspect_known("parent")["original_unit"]
            creator = host.inspect_known("creator")["original_unit"]
            after = identity(creator["controller"])
            # Existing response contract checks ALL incarnation fields and
            # permits only the original plan's exact SELF cgroup transition.
            from gpu_platform_agent.runtime_gpu_host_plan import response

            response(host.plan.record(), "creator", creator)
            held = KernelProcessHandle(after, kernel_fd=fd)
            try:
                check(host.inspect_known("parent")["original_unit"] == parent)
                check(host.inspect_known("creator")["original_unit"] == creator)
                self._files_current()
                self._original_self_fd()
                held.inspect()
                placement = host, held, digest(parent), digest(creator), host.plan.sha256
                self.self_placement = self.self_pin = placement
                self.stack.callback(held.close)  # SAME uncertain stack retains it.
                self.current()
            except BaseException:
                # A published binding is deny-only even after response loss;
                # never clear it to authorize a second transition or replay.
                if self.self_placement is None:
                    held.close()
                raise

    def current(self):
        self._files_current()
        check(self.orphan_guard is self.orphan_pin)
        if self.orphan_guard is not None:
            from gpu_platform_agent.runtime_orphan_owned_guard import OriginalOrphanOwnedGuard

            check(type(self.orphan_guard) is OriginalOrphanOwnedGuard)
            self.orphan_guard.current()
            self._files_current()  # Receipt/declaration changes during the query still deny.
        if self.self_placement is not None:
            check(self.pid == os.getpid())
            # Immutable one-time binding: do NOT hold custody mutex across
            # host/manager reads. Bootstrap callbacks may already own host.lock.
            placement = self.self_placement
            check(placement is self.self_pin)
            host, held, parent, creator, plan = placement
            from gpu_platform_agent.runtime_gpu_host_install import OriginalGPUHostInstaller

            check(type(host) is OriginalGPUHostInstaller and type(held) is KernelProcessHandle)
            self._original_self_fd()
            host._current()
            check(host.plan.sha256 == plan and host.plan.controller == self.actor)
            check(digest(host.inspect_known("parent")["original_unit"]) == parent)
            check(digest(host.inspect_known("creator")["original_unit"]) == creator)
            check(
                held.inspect()
                == identity(
                    host.journal.host_read()["operations"]["creator"]["response"]["controller"]
                )
            )
            self._files_current()
            check(self.self_placement is self.self_pin is placement)
            return
        if self.actor is not None:
            check(self.handle is not None and self.handle.inspect() == self.actor)
            check(ShimIdentity.inspect_kernel(self.pid) == self.actor)

    def clock(self):
        self.current()
        return now()


def inputs(value, *, root_cleanup=False):
    check(type(root_cleanup) is bool)
    value = json.loads(canonical(value))
    shape(
        value,
        "profile startup actor expected_snapshot_sha256 permissions"
        + (" cri_execution_sha256" if "cri_execution_sha256" in value else "")
        + (" cri_rpc" if "cri_rpc" in value else "")
        + (" native_cri" if "native_cri" in value else "")
        + (" owned_frontend" if "owned_frontend" in value else "")
        + (" orphan_keeper" if "orphan_keeper" in value else ""),
    )
    if "orphan_keeper" in value:
        from gpu_platform_agent.runtime_orphan_owned_guard import options

        options(value["orphan_keeper"])
    if "cri_execution_sha256" in value:
        sha(value["cri_execution_sha256"])
    if "owned_frontend" in value:
        from gpu_platform_agent.runtime_kubelet_recovery import recovery_inputs

        check("cri_execution_sha256" in value)
        recovery_inputs(value["owned_frontend"])
    if "cri_rpc" in value:
        from gpu_platform_agent.runtime_host_cri_custody import decoded
        from gpu_platform_agent.runtime_host_owned_cri import rpc_inputs
        from gpu_platform_agent.runtime_kubelet_owned import METHODS, READS

        check("cri_execution_sha256" in value)
        shape(value["cri_rpc"], "method request_base64 transport")
        check(value["cri_rpc"]["method"] in METHODS + READS)
        decoded(value["cri_rpc"]["request_base64"])
        rpc_inputs(value["cri_rpc"]["transport"])
    if "native_cri" in value:
        from gpu_platform_agent.runtime_cri_peer import _caller_policy
        from gpu_platform_agent.runtime_cri_transport import SocketPin

        n = value["native_cri"]
        shape(
            n,
            "container_id original_shim original_shim_fd caller_executable_sha256 argv_prefix listener_fd path parent_pin socket_pin workers",
        )
        sha(n["container_id"])
        identity(n["original_shim"])
        _caller_policy(n["caller_executable_sha256"], tuple(n["argv_prefix"]))
        check(type(n["argv_prefix"]) is list)
        check(all(type(n[k]) is int and n[k] > 2 for k in ("original_shim_fd", "listener_fd")))
        check(n["original_shim_fd"] != n["listener_fd"])
        path_parts(n["path"])
        shape(n["parent_pin"], "device inode owner mode")
        shape(n["socket_pin"], "device inode owner group mode")
        DirectoryPin(**n["parent_pin"])
        SocketPin(**n["socket_pin"]).validate()
        check(type(n["workers"]) is int and 1 <= n["workers"] <= 32)
    check(value["profile"] == PROFILE)
    value["startup"] = _startup_inputs(value["startup"])[0]
    if value["actor"] == "current-self":
        # Explicit post-parent cleanup SELF, never adopt the old creator/root.
        # Other command decoders retain the original orphan-only restriction.
        check("orphan_keeper" in value or root_cleanup)
    else:
        identity(value["actor"])
    sha(value["expected_snapshot_sha256"])
    p = value["permissions"]
    shape(p, "origin kind token_file ca_file ca_sha256 connect_address")
    permission_origin(p["origin"])
    check(p["origin"] == p["origin"].rstrip("/"))
    check(p["kind"] in {"allocation", "release"})
    path_parts(p["token_file"])
    check((p["ca_file"] is None) == (p["ca_sha256"] is None))
    if p["ca_file"] is not None:
        path_parts(p["ca_file"])
        sha(p["ca_sha256"])
    if p["origin"].startswith("https://"):
        check(p["ca_file"] is not None)
    else:
        check(p["ca_file"] is p["connect_address"] is None)
    if p["connect_address"] is not None:
        from gpu_platform_agent.pinned_https import literal_address

        literal_address(p["connect_address"])
    return value


def _originals(journal, value, *, original_native=None, cleanup_only=False, allow_open=False):
    before = journal.host_read()
    record = before["operations"].get("creator", {}).get("plan")
    check(record is not None)
    plan = from_record(record)
    if original_native is not None:
        from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

        check(type(original_native) is OriginalNativeCustodian)
        check(original_native.cleanup_snapshot() == before)
    inventory = (
        None
        if cleanup_only and "gpu_references" not in before["operations"]
        else verify_inventory(journal, plan)
    )
    check(inventory is None or ((allow_open or inventory["closed"]) and inventory["members"]))
    cpu = (
        None
        if cleanup_only and "sandbox_reference" not in before["operations"]
        else verify_reference(journal, plan)
    )
    check(cpu is not None or inventory is not None)
    origins = []
    for ref, field in [
        *([] if cpu is None else [(cpu, "sandbox_permissions")]),
        *[(r, "gpu_permissions") for r in ([] if inventory is None else inventory["members"])],
    ]:
        body = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])[0]
        p = body[field]
        origins.append((p["origin"], p["transport_kind"]))
    check(
        all(
            origin == (value["permissions"]["origin"], value["permissions"]["kind"])
            for origin in origins
        )
    )
    check(journal.host_read() == before)
    return plan, inventory, cpu, before


def _link_port(inventory):
    """Only the ORIGINAL signed root destination; no scan/capture/mount/pin."""
    root = inventory["root"]
    body, key, native, _ = bootstrap.load(root["directory"], root["bootstrap_sha256"])
    from gpu_platform_evidence import runtime_dispatch

    from gpu_platform_agent.boundary_journal import SignedDispatchJournal

    with SignedDispatchJournal(
        root["directory"], root["binding"], key, contract=runtime_dispatch, create=False
    ) as journal:
        boundary = journal.state().get("gpu_kernel_boundary")
        check(boundary is not None)
        from gpu_platform_evidence.runtime_gpu_boundary import PIN_PROFILE

        if boundary["attempt"]["profile"] != PIN_PROFILE:
            return None  # Existing legacy graph contract; never convert a link.
        destination = boundary["attempt"]["pin_destination"]
        return OriginalLinkPinPort(
            BpfCgroupDeviceLink(BpfDeviceKernel()),
            destination["directory"],
            DirectoryPin(**destination["directory_pin"]),
            digest(root["binding"]),
        )


def _serve_owned_frontend(stack, custody, journal, plan, recovery, value, summary):
    from gpu_platform_agent.runtime_kubelet_command import (
        _retain_uncertain_originals,
        _uncertain_originals,
    )
    from gpu_platform_agent.runtime_kubelet_recovery import (
        OriginalOwnedCRIPort,
        OriginalOwnedKubeletFrontend,
        inherited_values,
    )

    options = value["owned_frontend"]
    resources = inherited_values(stack, options)
    port = OriginalOwnedCRIPort(
        journal,
        plan,
        **recovery,
        execution_sha256=value["cri_execution_sha256"],
        rpc=options["rpc"],
        expected_snapshot_sha256=value["expected_snapshot_sha256"],
    )
    stack.callback(port.close)
    owner = OriginalOwnedKubeletFrontend(port, creator=custody.handle, **resources)
    stop = Event()
    errors: list[bool] = []
    thread = None
    previous = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT)}

    def stopped(_signal, _frame):
        stop.set()

    def serve():
        try:
            while not stop.is_set():
                assert owner.ingress is not None
                owner.ingress.handle_whole_once()
        except Exception:
            if not stop.is_set():
                errors.append(True)  # No private wire/credential in public error.
                stop.set()

    try:
        for s in previous:
            signal.signal(s, stopped)
        custody.current()
        owner.start()  # Sealed unprivileged metadata helper ONLY; no native startup.
        thread = threading.Thread(target=serve, name="original-owned-kubelet", daemon=True)
        thread.start()
        while not stop.wait(0.1):
            custody.current()
            owner.current()
        check(not errors)
    finally:
        stop.set()
        try:
            if owner.child is not None:
                if owner.child.poll() is None:
                    owner.stop()  # Only own metadata pidfd; never kubelet/native daemon.
                if thread is not None:
                    thread.join(timeout=30)  # Observation, never cancels accepted effects.
                    check(not thread.is_alive())
            owner.close()  # Also release own metadata channels if spawn never occurred.
        except BaseException:
            # Existing deny-only uncertain custody list: preserve all originals
            # behind in-flight IO. No retry/service adoption on observation loss.
            retained = (owner, port, thread, custody, stack.pop_all())
            _uncertain_originals.append(retained)
            _retain_uncertain_originals(retained)
        finally:
            for s, old in previous.items():
                signal.signal(s, old)
    custody.current()
    port.current()  # Fresh signed joint/central review after accepted drain.
    summary["current_owned_verified"] = True
    summary["owned_frontend"] = dict(
        original_fds_preserved=True,
        metadata_child_stopped=True,
        native_startup=False,
        creation_replay=False,
        whole_unary=True,
        evented_PLEG_supported=False,
    )
    return summary


def execute(command, path, *, original_native=None):
    check(command in COMMANDS)
    with ExitStack() as stack:
        custody = _Custody(stack)
        if original_native is None:
            value = inputs(
                decode_json(custody.retain(path, 2 * 1024**2), PROFILE),
                root_cleanup=command
                in {"--detach-owned-root", "--stop-owned-parent", "--cleanup-owned"},
            )
        else:
            from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

            check(type(original_native) is OriginalNativeCustodian)
            check(command == "--cleanup-owned" and path is None)
            value = original_native.owned_declaration()
        check((command == "--invoke-owned-cri") == ("cri_rpc" in value))
        check((command == "--serve-owned-native-cri") == ("native_cri" in value))
        check((command == "--serve-owned-kubelet") == ("owned_frontend" in value))
        check(
            "orphan_keeper" not in value
            or (command == "--cleanup-owned" and original_native is None)
        )
        control_command = command in {"--detach-owned-root", "--stop-owned-parent"}
        if control_command:
            check(
                set(value)
                == {"profile", "startup", "actor", "expected_snapshot_sha256", "permissions"}
            )
        actor = (
            ShimIdentity.inspect_kernel(os.getpid())
            if value["actor"] == "current-self"
            else identity(value["actor"])
        )
        inspect = command == "--inspect-owned"
        if not inspect:
            custody.approve(actor)  # Before S1, native or credentials I/O.
        orphan = None
        if "orphan_keeper" in value:
            from gpu_platform_agent.runtime_orphan_owned_guard import OriginalOrphanOwnedGuard

            orphan = OriginalOrphanOwnedGuard(custody, value["orphan_keeper"])
        journal, _, _, _ = _configured(value["startup"], readonly=True)
        stack.callback(journal.close)
        plan, inventory, cpu, snapshot = _originals(
            journal,
            value,
            original_native=original_native,
            cleanup_only=command == "--cleanup-owned" or control_command,
            allow_open=inspect or command == "--cleanup-owned",
        )
        if orphan is not None:
            orphan.bind_original(journal, inventory)
            # Explicit retirement requires the complete ORIGINAL joint graph.
            # Default CPU/GPU-only cleanup remains unchanged and keeps its pair.
            check(not orphan.retire_metadata or (inventory is not None and cpu is not None))
            custody.bind_orphan(orphan)
        custody.current()
        summary = dict(
            profile=PROFILE,
            command=command,
            snapshot_sha256=digest(snapshot),
            original_gpu_members=0 if inventory is None else len(inventory["members"]),
            sandbox_reference_sha256=None if cpu is None else digest(cpu),
            inventory_sha256=None if inventory is None else digest(inventory),
            inventory_closed=None if inventory is None else inventory["closed"],
            current_owned_verified=False,
            original_app_cleanup_recorded=False,
            execution_enabled=False,
            physical_release_verified=False,
            settlement_authorized=False,
            parent_stopped=False,
            root_detached=False,
        )
        if orphan is not None:
            summary["orphan_keeper"] = orphan.summary()
        if inspect:
            return summary
        GPUHostRecoveryPlan(plan, actor)
        if (
            command == "--cleanup-owned"
            and inventory is not None
            and (not inventory["closed"] or digest(snapshot) != value["expected_snapshot_sha256"])
        ):
            # Root approval + complete signed references/origins precede this
            # deny-only metadata CAS. Native effects still require the original
            # closed graph, current central/native rights, locks and leases.
            custody.current()
            snapshot, result = close_original_inventory(
                journal, plan, snapshot, value["expected_snapshot_sha256"], current=custody.current
            )
            custody.current()
            inventory = verify_inventory(journal, plan)
            check(journal.host_read() == snapshot and inventory["closed"])
            summary.update(
                snapshot_sha256=digest(snapshot),
                inventory_sha256=digest(inventory),
                inventory_closed=True,
                inventory_cutoff=dict(
                    status=result,
                    previous_snapshot_sha256=value["expected_snapshot_sha256"],
                ),
            )
        else:
            if not control_command:
                check(digest(snapshot) == value["expected_snapshot_sha256"])
        root_known = False
        if command == "--detach-owned-root":
            from gpu_platform_agent.runtime_root_owned_command import approval

            check(inventory is not None and inventory["closed"])
            root_known = approval(journal, snapshot, value["expected_snapshot_sha256"]) is not None
        elif command == "--stop-owned-parent":
            from gpu_platform_agent.runtime_owned_control_approval import approved

            check(inventory is not None and inventory["closed"])
            root_known = (
                approved(
                    journal, snapshot, value["expected_snapshot_sha256"], operation="parent_stop"
                )
                is not None
            )
        link = None if inventory is None or root_known else _link_port(inventory)
        if control_command and not root_known:
            check(link is not None)
        initial_cleanup = False
        if (
            command == "--cleanup-owned"
            and inventory is not None
            and cpu is not None
            and orphan is None
            and original_native is None
        ):
            from gpu_platform_agent.runtime_initial_joint_cleanup import needs_initial_cleanup

            initial_cleanup = needs_initial_cleanup(inventory)
            if initial_cleanup:
                check(
                    set(value)
                    == {"profile", "startup", "actor", "expected_snapshot_sha256", "permissions"}
                )
        if command == "--cleanup-owned" and value["actor"] == "current-self" and orphan is None:
            check(initial_cleanup)  # No SELF relaxation for ordinary native/CPU/GPU cleanup.
        p = value["permissions"]
        token = custody.retain(p["token_file"], 16384).decode().strip()
        check(token and not any(c.isspace() for c in token))
        if p["ca_file"] is not None:
            ca = custody.retain(p["ca_file"], 1048576, private=False)
            check(hashlib.sha256(ca).hexdigest() == p["ca_sha256"])
        remote = RuntimePermissionRemote(
            AuthorityRemote(
                p["kind"],
                p["origin"],
                token,
                ca_file=p["ca_file"],
                ca_sha256=p["ca_sha256"],
                connect_address=p["connect_address"],
            ),
            clock=custody.clock,
        )
        custody.current()
        recovery = dict(
            actor=actor,
            permission_remotes={
                r["binding"]["target_sha256"]: remote
                for r in ([] if inventory is None else inventory["members"])
            },
            sandbox_permission_remote=remote,
            clock=custody.clock,
            link_pin_port=link,
        )
        if command == "--detach-owned-root":
            from gpu_platform_agent.runtime_root_owned_command import execute as detach_root

            result = detach_root(
                journal,
                plan,
                inventory,
                snapshot,
                actor=actor,
                remote=remote,
                custody=custody,
                link_pin_port=link,
            )
            summary.update(
                current_owned_verified=True,
                root_detached=True,
                snapshot_sha256=result["snapshot_sha256"],
                root_cleanup=result,
            )
            return summary
        if command == "--stop-owned-parent":
            from gpu_platform_agent.runtime_parent_owned_command import execute as stop_parent

            result = stop_parent(
                journal,
                plan,
                inventory,
                cpu,
                snapshot,
                actor=actor,
                remote=remote,
                custody=custody,
                link_pin_port=link,
                manager_policy=value["startup"]["manager"],
            )
            summary.update(
                current_owned_verified=True,
                parent_stopped=result["parent_stop_job_done"],
                snapshot_sha256=result["snapshot_sha256"],
                parent_cleanup=result,
            )
            return summary
        if initial_cleanup:
            from gpu_platform_agent.runtime_initial_joint_cleanup import restore_initial_sandbox

            with restore_initial_sandbox(journal, plan, **recovery) as owner:
                custody.current()
                result = owner.cleanup()
                custody.current()
                owner._permissions()
                check(journal.host_read() == snapshot)
                summary.update(
                    current_owned_verified=True,
                    original_app_cleanup_recorded=result["original_app_cleanup_recorded"],
                    cleanup=result,
                    cleanup_scope=result["cleanup_scope"],
                )
            return summary
        if inventory is None:
            from gpu_platform_agent.runtime_host_owned import _sandbox_permissions, cleanup_sandbox
            from gpu_platform_agent.runtime_sandbox_host_recovery import restore_owned_sandbox

            check(command == "--cleanup-owned")
            with restore_owned_sandbox(
                journal, plan, actor, permission_remote=remote, clock=custody.clock
            ) as sandbox:
                custody.current()
                result = (
                    cleanup_sandbox(sandbox)
                    if original_native is None
                    else original_native.cleanup_sandbox_owned(sandbox)
                )
                summary["current_owned_verified"] = True
                summary["original_app_cleanup_recorded"] = result["original_app_cleanup_recorded"]
                summary["cleanup"] = result
                summary["cleanup_scope"] = "OriginalCPUOnly"
                custody.current()
                check(journal.host_read() == snapshot)
                _sandbox_permissions(sandbox)
            return summary
        if cpu is None:
            from gpu_platform_agent.runtime_gpu_app_cleanup import cleanup_apps
            from gpu_platform_agent.runtime_gpu_owned_graph import restore_owned_graph

            check(command == "--cleanup-owned")
            with restore_owned_graph(
                journal,
                plan,
                **{k: v for k, v in recovery.items() if k != "sandbox_permission_remote"},
            ) as graph:
                custody.current()
                result = (
                    cleanup_apps(graph)
                    if original_native is None
                    else original_native.cleanup_gpu_owned(graph)
                )
                summary["current_owned_verified"] = True
                summary["original_app_cleanup_recorded"] = result["original_app_cleanup_recorded"]
                summary["cleanup"] = result
                summary["cleanup_scope"] = "OriginalGPUOnly"
                custody.current()
                check(journal.host_read() == snapshot)
                graph._permissions("state")
            return summary
        if command == "--serve-owned-kubelet":
            return _serve_owned_frontend(stack, custody, journal, plan, recovery, value, summary)
        if command == "--serve-owned-native-cri":
            from gpu_platform_agent.runtime_cri_peer import ProcessHandle
            from gpu_platform_agent.runtime_cri_transport import SocketPin
            from gpu_platform_agent.runtime_host_owned_cri_worker import (
                JointOwnedCRIOwner,
                JointOwnedCRIShimAuthorizer,
            )

            n = value["native_cri"]
            held = ProcessHandle(identity(n["original_shim"]), kernel_fd=n["original_shim_fd"])
            stack.callback(held.close)  # Only duplicate, never manager fd/target process.
            flags = fcntl.fcntl(n["listener_fd"], fcntl.F_GETFL)
            check(flags & os.O_NONBLOCK)
            fd = os.dup(n["listener_fd"])
            try:
                listener = socket.socket(fileno=fd)
            except BaseException:
                os.close(fd)
                raise
            stack.callback(listener.close)
            check(fcntl.fcntl(fd, fcntl.F_GETFL) == flags)
            # Reconstruct Python's timeout metadata for the ALREADY
            # nonblocking inherited socket. Otherwise dup() copies its
            # default timeout=None and changes the SHARED OFD to blocking.
            listener.setblocking(False)
            check(fcntl.fcntl(fd, fcntl.F_GETFL) == flags)
            auth = JointOwnedCRIShimAuthorizer(
                journal,
                plan,
                **recovery,
                expected_snapshot_sha256=value["expected_snapshot_sha256"],
                container_id=n["container_id"],
                original_handle=held,
                caller_executable_sha256=n["caller_executable_sha256"],
                argv_prefix=tuple(n["argv_prefix"]),
            )
            stack.callback(auth.close)
            service = JointOwnedCRIOwner(
                listener,
                n["path"],
                DirectoryPin(**n["parent_pin"]),
                SocketPin(**n["socket_pin"]),
                authorizer=auth,
                workers=n["workers"],
            )
            stack.callback(service.close)  # Drain service before closing authorizer.
            stop = Event()
            previous = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT)}

            def stopped(_signal, _frame):
                stop.set()  # Stops accepts, NEVER native cancel/kill/return.

            try:
                for s in previous:
                    signal.signal(s, stopped)
                custody.current()
                service.run(stop)
                custody.current()
                # No idle cached positive grant in the final metadata summary.
                # run() has drained accepted requests; fresh original custody
                # can now acquire the same native journals without an ACK race.
                with restore_owned_host(journal, plan, **recovery) as final_owner:
                    final_owner.current()
                    final_owner._permissions()
            finally:
                for s, old in previous.items():
                    signal.signal(s, old)
            check(journal.host_read() == snapshot)
            summary["current_owned_verified"] = True
            summary["native_cri_worker"] = dict(
                completed=service.completed,
                rejected=service.rejected,
                original_fds_preserved=True,
                new_admission_enabled=False,
            )
            return summary
        if command == "--invoke-owned-cri":
            from gpu_platform_agent.runtime_host_cri_custody import decoded
            from gpu_platform_agent.runtime_host_owned_cri import invoke
            from gpu_platform_agent.runtime_kubelet_owned import METHODS

            declaration = value["cri_rpc"]
            raw = decoded(declaration["request_base64"])
            reply = invoke(
                journal,
                plan,
                **recovery,
                expected_snapshot_sha256=value["expected_snapshot_sha256"],
                execution_sha256=value["cri_execution_sha256"],
                rpc=declaration["transport"],
                method=declaration["method"],
                raw=raw,
            )
            custody.current()
            check(journal.host_read() == snapshot)
            summary["current_owned_verified"] = True
            summary["scoped_cri"] = dict(
                method=declaration["method"],
                request_sha256=hashlib.sha256(raw).hexdigest(),
                response_sha256=hashlib.sha256(reply).hexdigest(),
                response_bytes=len(reply),
                acknowledgment_only=declaration["method"] in METHODS,
                physical_release_verified=False,
                settlement_authorized=False,
            )
            return summary
        with restore_owned_host(journal, plan, **recovery) as owner:
            custody.current()
            summary["current_owned_verified"] = True
            if "cri_execution_sha256" in value:
                view = owner.cri_view(value["cri_execution_sha256"])
                summary["original_cri_view"] = dict(
                    execution_sha256=value["cri_execution_sha256"],
                    request_sha256=[
                        hashlib.sha256(raw).hexdigest()
                        for raw in (view.sandbox_raw, view.create_raw, view.start_raw)
                    ],
                    signed_original_members_verified=True,
                    execution_enabled=False,
                    physical_release_verified=False,
                    settlement_authorized=False,
                )
            if command == "--cleanup-owned":
                result = (
                    owner.cleanup()
                    if original_native is None
                    else original_native.cleanup_owned(owner)
                )
                summary["original_app_cleanup_recorded"] = result["original_app_cleanup_recorded"]
                summary["cleanup"] = result
                if orphan is not None and orphan.retire_metadata:
                    summary["orphan_metadata_retirement"] = orphan.retire(owner)
                    summary["orphan_keeper"] = orphan.summary()
            custody.current()
        check(journal.host_read() == snapshot)
        return summary


def run(command, path):
    try:
        result = execute(command, path)
        print(canonical(result).decode(), flush=True)
        return (
            2
            if (command == "--cleanup-owned" and not result["original_app_cleanup_recorded"])
            or (command == "--stop-owned-parent" and not result["parent_stopped"])
            else 0
        )
    except Exception:
        os.write(2, b"RuntimeHostOwnedCommandRejected\n")
        return 1
