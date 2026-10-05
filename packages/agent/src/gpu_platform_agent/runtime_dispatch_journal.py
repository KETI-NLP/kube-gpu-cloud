"""Existing signed journal custody for guarded native calls; no currentness source.

The injected privileged current_reader must obtain actual permission/ownership,
allocation/source head and independent OS deadline under this custody. A test
reader or journal key cannot supply real allocation/release/settlement authority.
"""

import os
import threading
from contextlib import contextmanager
from dataclasses import replace

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_dispatch as contract
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineGate


class RuntimeDispatchError(ValueError):
    def __init__(self):
        super().__init__("RuntimeDispatchCustodyRejected")


def check(value):
    if not value:
        raise RuntimeDispatchError()


def binding(target, custody_sha256):
    check(type(target) is guard.RuntimeTarget)
    sha(custody_sha256)
    value = {
        "profile": contract.PROFILE,
        "target_sha256": target.sha256,
        "custody_sha256": custody_sha256,
        "cluster_uid": target.scope.cluster_uid,
        "node_uid": target.scope.node_uid,
        "boot_id": target.scope.boot_id,
    }
    contract.scope(value)
    return value


class RuntimeDispatchAuthority:
    """Serializes effects, durable history and cooperating privileged readers.

    One owner process holds the existing flock for its lifetime; an RLock guards
    the same SQLite connection through native effect/result and current reads.
    Competing/fork-inherited owners cannot silently acquire another lease.
    current_reader must share this custody with fence/revocation writers.
    """

    def __init__(
        self,
        directory,
        target,
        custody_sha256,
        key,
        *,
        current_reader,
        allocation_head_reader=None,
        native_deadline_gate=None,
        create=False,
    ):
        check(callable(current_reader))
        check(
            native_deadline_gate is None
            or (
                type(native_deadline_gate) is RuntimeDeadlineGate
                and native_deadline_gate.target_sha256 == target.sha256
            )
        )
        check(
            allocation_head_reader is None
            or (
                type(allocation_head_reader) is RuntimeAllocationHeadReader
                and allocation_head_reader.target_sha256 == target.sha256
            )
        )
        self.mutex, self.owner_pid = threading.RLock(), os.getpid()
        self.closed = False
        self.current_reader = current_reader
        self.allocation_head_reader = allocation_head_reader
        self.native_deadline_gate = native_deadline_gate
        self.device_gate = None
        self.journal = SignedDispatchJournal(
            directory,
            binding(target, custody_sha256),
            key,
            contract=contract,
            create=create,
            threadsafe=True,
        )

    def close(self):
        with self.mutex:
            if not self.closed:
                self.journal.close()
                self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def check_transport(self, custody_sha256):
        with self.mutex:
            check(not self.closed and os.getpid() == self.owner_pid)
            check(custody_sha256 == self.journal.binding["custody_sha256"])

    @contextmanager
    def lease(self, target, operation):
        with self.mutex:
            check(not self.closed and os.getpid() == self.owner_pid)
            check(type(target) is guard.RuntimeTarget)
            check(target.sha256 == self.journal.binding["target_sha256"])
            check(type(operation) is str and operation in contract.OPERATIONS | {"state"})
            self.journal.state()  # retained history checked even for a fresh State
            lease = _Lease(self, target, operation)
            try:
                yield lease
            finally:
                lease.active = False


class _Lease:
    def __init__(self, authority, target, operation):
        self.authority, self.target, self.operation = authority, target, operation
        self.active, self.thread = True, threading.get_ident()

    def check(self):
        check(self.active and threading.get_ident() == self.thread)
        check(not self.authority.closed and os.getpid() == self.authority.owner_pid)

    def current(self):
        self.check()
        return self.authority.current_reader(self.target, self.operation)

    def current_launch(self):
        self.check()
        deadline = self.authority.native_deadline_gate
        if deadline is not None:
            deadline.inspect(self.target)
        if self.authority.journal.state()["operations"].keys() & contract.DEVICE_OPERATIONS:
            from gpu_platform_agent.runtime_device_install import RuntimeDeviceInstaller

            gate = self.authority.device_gate
            check(type(gate) is RuntimeDeviceInstaller and gate.authority is self.authority)
            gate.inspect(self.target)
        # Source age is evaluated AFTER native I/O as well, so its result is
        # not carried stale across a slow OS readback.
        reader = self.authority.allocation_head_reader
        rows = self.authority.journal.state().get("allocation_snapshots", [])
        check(not rows or reader is not None)
        if reader is not None:
            head = reader.inspect(self.target)
            if rows:
                last = rows[-1]
                check(head.registration_sha256 == digest(last["registered"]))
                check(head.session_id == last["snapshot"]["session_id"])
                check(head.sequence == last["snapshot"]["sequence"])
                check(head.snapshot_sha256 == digest(last["snapshot"]))
        # Permission/ownership/allocation/deadline/fence must be read AFTER
        # potentially slow native/central I/O, not carried as a stale result.
        current = self.current()
        # Source currentness is not actual allocation, OS deadline or a fence.
        return replace(current, source_current=True) if reader is not None else current

    def lookup(self):
        self.check()
        old = self.authority.journal.state()["operations"].get(self.operation)
        return (
            None
            if old is None
            else guard.PriorOutcome(
                "Unresolved" if old["exit_code"] is None else "Known", old["exit_code"]
            )
        )

    def intent(self):
        self.check()
        journal = self.authority.journal
        check(self.operation in contract.NATIVE_OPERATIONS and self.lookup() is None)
        operations = journal.state()["operations"]
        if self.operation == "terminate":
            check(not operations.keys() & {"kill", "delete"})
        if self.operation in guard.LAUNCH:
            # Local dispatch sequencing is not a physical fence/release fact.
            check(not (operations.keys() & guard.RECOVERY))
            if self.operation == "start":
                check(operations.get("create", {}).get("exit_code") == 0)
        journal.append(
            "Dispatch",
            contract.operation_id(journal.binding, self.operation),
            {"operation": self.operation, "target_sha256": self.target.sha256},
        )

    def finish(self, code):
        self.check()
        journal = self.authority.journal
        check(self.operation in contract.NATIVE_OPERATIONS)
        check(type(code) is int and 0 <= code <= 255)
        old = self.lookup()
        check(old is not None)
        if old.state == "Known":
            check(old.exit_code == code)
            return
        journal.append(
            "Receipt",
            contract.operation_id(journal.binding, self.operation),
            {"operation": self.operation, "exit_code": code},
        )
