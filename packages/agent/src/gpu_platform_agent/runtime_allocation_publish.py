"""Original allocation raw -> native journal -> existing signed outbox.

This is publication, NOT an allocation issuer, device grant, fence or accountant.
The trusted provider supplies the entire original snapshot (including Open time).
No clock, DeviceAllow receipt, native outcome or ACK is converted into a fact.
One existing runtime lease protects journal/outbox publication and recovery.
"""

import json
import os
from datetime import datetime

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_dispatch as contract
from gpu_platform_evidence.allocation_authority import snapshot
from gpu_platform_evidence.node_observation import public_key
from gpu_platform_evidence.runtime_allocation import INTENT

from gpu_platform_agent.allocation_outbox import decode
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget, aware, validate_current


class AllocationPublishError(ValueError):
    def __init__(self):
        super().__init__("RuntimeAllocationPublicationRejected")


def check(value):
    if not value:
        raise AllocationPublishError()


class RuntimeAllocationPublisher:
    """No new source/key/session/journal, implicit heartbeat or execution grant.

    retain() commits original raw in the signed native journal BEFORE signing
    it into the original source outbox. recover() copies only that retained raw;
    flush() uses existing lookup-before-retry/ACK/quarantine. None grants launch.
    New snapshots recheck current permission/ownership/allocation/boot and time.
    Recovery of immutable raw remains possible after admission expiry/revocation,
    without new observations or native effects; the central relay authenticates
    the original source on every request.
    """

    def __init__(self, authority, target):
        try:
            check(type(authority) is RuntimeDispatchAuthority and type(target) is RuntimeTarget)
            check(target.allocation_binding_profile == INTENT)
            reader = authority.allocation_head_reader
            check(type(reader) is RuntimeAllocationHeadReader)
            self.authority, self.target, self.reader = authority, target, reader
            self.box, self.remote = reader.box, reader.remote
            self.owner_pid = os.getpid()
            self.registration_sha256 = reader.registration_sha256
            self.session_id = reader.session_id
            self.source_key = self.box.private_key
            check(self.source_key is not None)
            with authority.lease(target, "state"):
                self._binding()
                self._prefix()
        except Exception:
            raise AllocationPublishError() from None

    def _binding(self):
        check(os.getpid() == self.owner_pid)
        check(self.authority.allocation_head_reader is self.reader)
        check(self.reader.box is self.box and self.reader.remote is self.remote)
        check(self.reader.owner_pid == self.owner_pid)
        check(self.reader.target_sha256 == self.target.sha256)
        check(self.reader.registration_sha256 == self.registration_sha256)
        check(self.reader.session_id == self.session_id)
        check(digest(self.box.registered) == self.registration_sha256)
        check(self.box.private_key == self.source_key)
        check(public_key(self.source_key) == self.box.registered["registration"]["public_key"])
        check(
            self.box.registered["registration"]["scope"]
            == {
                "cluster_uid": self.target.scope.cluster_uid,
                "node_uid": self.target.scope.node_uid,
                "boot_id": self.target.scope.boot_id,
            }
        )
        check(not self.box.status()["quarantined"])

    def _original(self, value):
        snapshot(value, self.box.registered)
        check(value["session_id"] == self.session_id)
        allocation = value["allocation"]
        check(self.target.matches_allocation(allocation))
        if allocation["ended_at"] is not None:
            closed = self.authority.journal.state().get("gpu_allocation_close")
            check(closed is not None and closed["snapshot"] == value)
        check(
            all(
                allocation[k] == v
                for k, v in {
                    "rank": self.target.rank,
                    "allocation_id": self.target.allocation_id,
                    "generation": self.target.generation,
                    "group_id": self.target.group_id,
                    "attempt_id": str(self.target.binding.attempt_id),
                    "pod_uid": self.target.pod_uid,
                    "container_id": self.target.container_id,
                }.items()
            )
        )

    def _prefix(self):
        self._binding()
        self.box.validate()
        rows = self.authority.journal.state().get("allocation_snapshots", [])
        for row in rows:
            check(row["registered"] == self.box.registered)
            self._original(row["snapshot"])
        local = self.box.c.execute(
            "SELECT session,seq,raw FROM snapshots ORDER BY session,seq"
        ).fetchall()
        check(len(local) <= len(rows))
        for (sid, seq, raw), row in zip(local, rows, strict=False):
            check(sid == self.session_id and seq == row["snapshot"]["sequence"])
            check(decode(raw) == row["snapshot"])
        return rows, len(local)

    def _recover(self):
        rows, retained = self._prefix()
        opened = self.authority.journal.state().get("gpu_allocation_open")
        if opened is not None and not rows:
            # Original allocator committed Open BEFORE publication. Re-copy
            # only this retained raw, even after lost response/expiry/revocation;
            # never retry its grant or create a timestamp from current clock.
            check(opened["registered"] == self.box.registered)
            value = opened["snapshot"]
            self._original(value)
            self.authority.journal.append(
                "AllocationSnapshot",
                contract.allocation_record_id(self.authority.journal.binding, value),
                {
                    "target_sha256": self.target.sha256,
                    "registered": self.box.registered,
                    "snapshot": value,
                },
            )
            rows, retained = self._prefix()
        closed = self.authority.journal.state().get("gpu_allocation_close")
        if closed is not None and len(rows) < closed["snapshot"]["sequence"]:
            value = closed["snapshot"]
            check(closed["registered"] == self.box.registered)
            self._original(value)
            self.authority.journal.append(
                "AllocationSnapshot",
                contract.allocation_record_id(self.authority.journal.binding, value),
                {
                    "target_sha256": self.target.sha256,
                    "registered": self.box.registered,
                    "snapshot": value,
                },
            )
            rows, retained = self._prefix()
        for row in rows[retained:]:
            self._binding()
            self.box.append(row["snapshot"])
        return self._status()

    def _status(self):
        return {
            "contract": "gpu-platform-runtime-allocation-publication/v1",
            "target_sha256": self.target.sha256,
            "journaled": len(self.authority.journal.state().get("allocation_snapshots", [])),
            **self.box.status(),
            "allocation_authority_verified": False,
            "physical_release_verified": False,
            "settlement_authorized": False,
        }

    def retain(self, value):
        """Caller supplies original issuer raw; duplicate retry preserves it."""
        try:
            # Bound size before detaching; no references to mutable caller JSON
            # may reach the durable record or subsequent signing transaction.
            encoded = canonical(value)
            check(len(encoded) <= 32768)
            value = json.loads(encoded)
            # Existing state/Owned authorization supports publication without
            # widening the central operation API or granting native admission.
            with self.authority.lease(self.target, "state") as lease:
                rows, _ = self._prefix()
                self._original(value)
                sequence = value["sequence"]
                if sequence <= len(rows):
                    check(value == rows[sequence - 1]["snapshot"])
                    return self._recover()
                if value["allocation"]["ended_at"] is not None:
                    return self._recover()  # Only the original issuer's committed Close.
                check(sequence == len(rows) + 1)
                before = aware(self.reader.clock())
                current = lease.current()
                now = aware(self.reader.clock())
                check(now >= before)
                validate_current(current, self.target, launch=False, now=now)
                check(current.scope == self.target.scope and current.allocation_current)
                if not rows:
                    check(self.target.binding.issued_at <= now < self.target.binding.expires_at)
                    check(now < self.target.start_before)
                check(
                    self.target.binding.issued_at
                    <= datetime.fromisoformat(value["allocation"]["started_at"])
                    <= datetime.fromisoformat(value["observed_at"])
                    <= now
                )
                self._binding()  # Recheck custody after privileged current I/O.
                self.authority.journal.append(
                    "AllocationSnapshot",
                    contract.allocation_record_id(self.authority.journal.binding, value),
                    {
                        "target_sha256": self.target.sha256,
                        "registered": self.box.registered,
                        "snapshot": value,
                    },
                )
                return self._recover()
        except Exception:
            raise AllocationPublishError() from None

    def recover(self):
        try:
            with self.authority.lease(self.target, "state"):
                return self._recover()
        except Exception:
            raise AllocationPublishError() from None

    def flush(self):
        try:
            with self.authority.lease(self.target, "state"):
                self._recover()
                result = self.box.flush(self.remote)
                self._prefix()  # Remote I/O cannot replace the original binding.
                return self._status() | {"delivered": result["delivered"]}
        except Exception:
            raise AllocationPublishError() from None
