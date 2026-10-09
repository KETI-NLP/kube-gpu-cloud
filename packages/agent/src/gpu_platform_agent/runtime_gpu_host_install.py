"""Original pre-CID parent/SELF placement; existing S1 journal, no GPU grant.

Only a newly launched single-threaded installer may become the creator here.
No existing creator/daemon/task is moved, discovered, killed, or restarted.
"""

import json
import os
import threading
import time
from dataclasses import asdict

from gpu_platform_evidence import canonical, digest

from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_host_plan import (
    GPUHostPlan,
    check,
    identity,
    response,
    validate,
)
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_agent.scoped_runc import opened
from gpu_platform_agent.systemd_deadline import BASE, DEST, IFACE, typed
from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager


class _Pending(Exception):
    pass


class OriginalGPUHostInstaller:
    def __init__(self, journal, manager, *, timeout=5, bootstrap=None):
        check(type(journal) is S1InstallJournal and not journal.read_only)
        check(type(manager) is PrivateSystemdManager and type(manager.plan) is GPUHostPlan)
        check(type(timeout) in {int, float} and 0 < timeout <= 5)
        from gpu_platform_agent.runtime_gpu_host_bootstrap import OriginalGPUNodeBootstrap

        if "host_bootstrap" in journal.header:
            check(type(bootstrap) is OriginalGPUNodeBootstrap)
            check(not getattr(bootstrap, "transport_entry_only", False))
            check(bootstrap.declared == journal.header["host_bootstrap"])
            check(manager.policy.manager_sha256 == bootstrap.declared["manager"]["manager_sha256"])
            check(manager.policy.library == bootstrap.declared["manager"]["library"])
            check(manager.policy.library_sha256 == bootstrap.declared["manager"]["library_sha256"])
        else:
            check(bootstrap is None)
        self.bootstrap = self.bootstrap_pin = bootstrap
        self.journal, self.manager, self.plan = journal, manager, manager.plan
        self.pid, self.timeout, self.lock = os.getpid(), timeout, threading.RLock()
        self.groups = {}
        self.closed = False
        self.namespace = os.stat("/proc/1/ns/cgroup").st_ino
        self.pin = (
            journal,
            manager,
            self.plan.sha256,
            digest(journal.header),
            self.pid,
            timeout,
            self.namespace,
        )
        self._current()
        if self.bootstrap is not None:
            self.bootstrap.current()
            self._current()
        with opened("/sys/fs/cgroup", directory=True) as fd:
            original = CgroupIdentity.read(fd)
        check(original.inode == 1)
        self.root = CgroupHandle("/", original)

    def _current(self):
        check(self.pid == os.getpid() and not self.closed and os.getuid() == os.getgid() == 0)
        check(
            self.pin
            == (
                self.journal,
                self.manager,
                self.plan.sha256,
                digest(self.journal.header),
                self.pid,
                self.timeout,
                self.namespace,
            )
        )
        check(self.manager.plan is self.plan)
        check(self.bootstrap is self.bootstrap_pin)
        if self.bootstrap is not None:
            check(self.bootstrap.declared == self.journal.header["host_bootstrap"])
        validate(self.plan.record(), self.journal.header)
        check(os.stat("/proc/thread-self/ns/cgroup").st_ino == self.namespace)
        check(
            self.plan.controller.pid == self.pid and self.manager.policy.original == self.plan.init
        )
        # Same authenticated stream, original PID1, view, birth, namespaces.
        self.manager._boot()
        history = self.journal.host_read()["operations"]
        check("creator_stop" not in history)
        check("node_parent_stop" not in history)
        check(not history.get("gpu_references", {}).get("response", {}).get("closed", False))
        if hasattr(self, "root"):
            self.root.inspect()

    def _single_new_installer(self):
        check(os.listdir("/proc/self/task") == [str(self.pid)])
        with open(f"/proc/self/task/{self.pid}/children", "rb") as stream:
            check(stream.read(65537) == b"")

    def _path(self, role):
        args = ["/usr/bin/busctl", "--address=" + self.plan.address, "--json=short", "--timeout=5s"]
        return args, typed(
            self.manager(
                [*args, "call", DEST, BASE, IFACE + "Manager", "GetUnit", "s", self.plan.unit(role)]
            ),
            "o",
        )[0]

    def _metadata(self, role, *, retained=None):
        self._current()
        args, path = self._path(role)

        def get(iface, prop, kind):
            return typed(
                self.manager([*args, "get-property", DEST, path, IFACE + iface, prop]), kind
            )

        check(get("Unit", "Id", "s") == self.plan.unit(role))
        check(get("Unit", "Description", "s") == self.plan.description(role))
        invocation = get("Unit", "InvocationID", "ay")
        state, sub = get("Unit", "ActiveState", "s"), get("Unit", "SubState", "s")
        if state in {"activating", "inactive"} or not any(invocation):
            raise _Pending()
        check(state == "active" and sub == ("active" if role == "parent" else "running"))
        check(
            get("Slice" if role == "parent" else "Scope", "ControlGroup", "s")
            == self.plan.group(role)
        )
        pin = bytes(invocation).hex()
        if retained is not None:
            check(pin == retained["invocation"])
        handle = self.groups.get(role)
        if handle is None:
            if retained is None:
                with opened("/sys/fs/cgroup" + self.plan.group(role), directory=True) as fd:
                    group = CgroupIdentity.read(fd)
            else:
                group = CgroupIdentity(**retained["cgroup_identity"])
            handle = CgroupHandle(self.plan.group(role), group)
            self.groups[role] = handle
        result = {
            "unit": self.plan.unit(role),
            "invocation": pin,
            "cgroup": self.plan.group(role),
            "cgroup_identity": asdict(handle.inspect()),
        }
        if role == "creator":
            result["controller"] = asdict(ShimIdentity.inspect_kernel(self.pid))
        result = json.loads(canonical(result))
        response(self.plan.record(), role, result)
        check(get("Unit", "InvocationID", "ay") == invocation)
        self.root.inspect()
        self._current()
        if retained is not None:
            check(result == retained)
        return result

    def _wait(self, role):
        end = time.monotonic() + self.timeout
        while True:
            try:
                return self._metadata(role)
            except _Pending:
                check(time.monotonic() < end)
                time.sleep(0.02)  # Read-only wait, never repeats creation.

    def install(self, role):
        check(self.pid == os.getpid())  # Before an inherited mutex.
        with self.lock:
            self._current()
            check(role in {"parent", "creator"})
            status = self.journal.host_status()["operations"]
            old = status.get(role)
            if old is not None:
                check(old["plan"] == self.plan.record())
                check(
                    old["response"] is not None
                )  # Unknown cannot adopt matching current metadata.
                result = self._metadata(role, retained=old["response"])
                return self._result(role, result, invoked=False)
            self._single_new_installer()
            check(ShimIdentity.inspect_kernel(self.pid) == self.plan.controller)
            if role == "creator":
                check(status.get("parent", {}).get("response") is not None)
                self._metadata("parent", retained=status["parent"]["response"])
            if self.bootstrap is not None:
                self.bootstrap.current()
                self._current()
                check(ShimIdentity.inspect_kernel(self.pid) == self.plan.controller)
            check(self.journal.begin_host_install(self.plan.record(), role) == "IntentDurable")
            self._current()  # Durable intent can never outrun fresh original peer checks.
            if self.bootstrap is not None:
                self.bootstrap.current()
                self._current()
            self.manager._start_gpu_host_unit(role)  # PID1 atomic new transient unit, mode=fail.
            result = self._wait(role)
            check(
                self.journal.record_host_response(self.plan.record(), role, result)
                == "ResponseDurable"
            )
            self._metadata(role, retained=result)
            return self._result(role, result, invoked=True)

    def inspect_known(self, role):
        """Worker readback of SAME startup handles; never create/adopt a unit."""
        check(self.pid == os.getpid())
        with self.lock:
            self._current()
            check(role in {"parent", "creator"} and role in self.groups)
            old = self.journal.host_read()["operations"].get(role)
            check(
                old is not None
                and old["plan"] == self.plan.record()
                and old["response"] is not None
            )
            result = self._metadata(role, retained=old["response"])
            return self._result(role, result, invoked=False)

    def _result(self, role, result, *, invoked):
        return {
            "operation": role,
            "plan_sha256": self.plan.sha256,
            "native_invoked": invoked,
            "original_unit": result,
            "allocation_authority_verified": False,
            "physical_release_verified": False,
            "settlement_authorized": False,
        }

    def creator_handle(self, *, kernel_handle=None):
        """Original SELF after durable placement; capture BEFORE starting daemon.

        Caller owns only this new handle. No discovery of a replacement owner.
        """
        check(self.pid == os.getpid())
        with self.lock:
            self._current()
            states = self.journal.host_status()["operations"]
            parent, creator = states.get("parent", {}), states.get("creator", {})
            check(parent.get("response") is not None and creator.get("response") is not None)
            self._metadata("parent", retained=parent["response"])
            current = self._metadata("creator", retained=creator["response"])
            declared = identity(current["controller"])
            if kernel_handle is not None:
                check(
                    type(kernel_handle) is KernelProcessHandle
                    and kernel_handle.inspect() == declared
                )
            return KernelProcessHandle(
                declared, **({"kernel_fd": kernel_handle.fd} if kernel_handle is not None else {})
            )

    def close(self):
        check(self.pid == os.getpid())
        with self.lock:
            self.closed = True
            for group in self.groups.values():
                group.close()
            self.root.close()
            # Borrowed journal/manager and OS units remain; no stop/detach/retry/release.
