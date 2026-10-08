"""Original root-PID1 armed GPU deadline -> existing independent release raw.

Not a deadline installer, allocation/fence/driver witness or accountant. A
trusted deployment lends the original node and DIFFERENT registered release
source. No generic provider, caller fact/time/path or positive default exists.
"""

import os

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_gpu_deadline_fact as contract
from gpu_platform_evidence.node_observation import public_key, sha, uuid

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.release_outbox import decode
from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineGate
from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
from gpu_platform_agent.runtime_gpu_deadline_kernel import GPUDeadlineKernelCustody
from gpu_platform_agent.runtime_gpu_node import GPUNode
from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource
from gpu_platform_agent.scoped_runtime_guard import aware, validate_current
from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager


class GPUDeadlineFactError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUDeadlineFactRejected")


def check(value):
    if not value:
        raise GPUDeadlineFactError()


class OriginalGPUDeadlineFactIssuer:
    """Journal BEFORE original outbox, under the SAME creator/runtime lease.

    Independent registered source/key/principal and independently armed root
    OS timer are required. Cryptographic replay is NOT installation provenance.
    Fresh facts require the live original kernel/manager/current permissions;
    recover/flush copy already committed raw without regrant or fresh facts.
    """

    def __init__(self, node, source, *, session_id, bootstrap_sha256):
        try:
            check(type(node) is GPUNode and type(source) is RuntimeReleaseSource)
            uuid(session_id)
            sha(bootstrap_sha256)
            self.pid, self.node, self.source = os.getpid(), node, source
            self.bound = False
            self.authority, self.target = node.handler.authority, node.handler.native.target
            self.issuer = self.authority.gpu_allocation_issuer
            check(type(self.issuer) is OriginalGPUAllocationIssuer)
            self.creation_lease = self.issuer.creation_lease
            source.current()
            r = source.box.registered["registration"]
            check(r["capabilities"] == ["independent_deadline"])
            check(public_key(self.authority.journal.key) != r["public_key"])
            body = bootstrap.receipt(str(self.authority.journal.directory), bootstrap_sha256)
            check(body["target_sha256"] == self.target.sha256)
            check(body["custody_sha256"] == node.custody_sha256)
            check(body["public_key"] == public_key(self.authority.journal.key))
            check("gpu_native_installation" in body and body.get("gpu_managed") is True)
            self.descriptor = body["gpu_native_installation"]
            self.policy = {
                "registered": decode(canonical(source.box.registered).decode()),
                "session_id": session_id,
                "bootstrap_sha256": bootstrap_sha256,
                "native_installation_sha256": digest(self.descriptor),
            }
            self.policy_raw = canonical(self.policy)
            self.pin = (
                node,
                source,
                self.authority,
                self.target.sha256,
                self.issuer,
                self.creation_lease,
                self.pid,
                source.box,
                source.remote,
            )
            with self.creation_lease.owner.metadata, self.authority.lease(self.target, "state"):
                self._binding()
                contract.source_policy(
                    self.policy,
                    self.authority.journal.binding,
                    self.authority.journal.state().get("gpu_allocation_open"),
                )
                self._prefix()
                check(self.authority.gpu_deadline_fact_issuer is None)
                self.authority.gpu_deadline_fact_issuer = self
                self.bound = True
        except Exception:
            raise GPUDeadlineFactError() from None

    def __repr__(self):
        return "OriginalGPUDeadlineFactIssuer()"

    def _binding(self):
        check(self.pid == os.getpid())
        if self.bound:
            check(self.authority.gpu_deadline_fact_issuer is self)
        check(
            self.pin
            == (
                self.node,
                self.source,
                self.authority,
                self.target.sha256,
                self.issuer,
                self.creation_lease,
                self.pid,
                self.source.box,
                self.source.remote,
            )
        )
        check(canonical(self.policy) == self.policy_raw)
        self.source.current()
        check(self.source.box.registered == self.policy["registered"])
        check(
            public_key(self.authority.journal.key)
            != self.policy["registered"]["registration"]["public_key"]
        )
        self.issuer._binding()
        self.issuer._claimed()

    def _rows(self):
        return self.authority.journal.state().get("gpu_deadline_facts", [])

    def _permission(self, lease, now):
        current = lease.current()
        validate_current(current, self.target, launch=False, now=now)
        check(current.scope == self.target.scope)

    def _prefix(self):
        self._binding()
        rows = self._rows()
        check(all(row["source"] == self.policy for row in rows))
        self.source.box.validate()
        local = self.source.box.c.execute(
            "SELECT session,seq,raw FROM facts ORDER BY session,seq"
        ).fetchall()
        check(len(local) <= len(rows))
        for (session, seq, encoded), row in zip(local, rows, strict=False):
            check(session == self.policy["session_id"] and seq == row["fact"]["sequence"])
            check(decode(encoded) == row["fact"])
        return rows, len(local)

    def _native(self):
        """No metadata-only provider or generic callback can enter here."""
        self._binding()
        current = self.authority.gpu_installation_reader_pin
        check(type(current) is InstalledGPUCurrent)
        check(self.authority.gpu_installation_reader is current)
        current.check_binding()
        check(
            current.descriptor(self.node.handler.native, self.node.handler.installer.plan)
            == self.descriptor
        )
        reader = current.os_reader(self.node.handler.installer.plan)
        check(reader.plan.gpu_managed and not reader.plan.diagnostic)
        manager = current.manager
        check(type(manager) is PrivateSystemdManager and reader is self.node.device.reader)
        check(reader.run is manager and reader.boot == manager._boot)
        manager._current()
        original = manager.policy.original
        check(original.pid == 1 and original.parent_pid == original.uid == original.gid == 0)
        check(original.boot_id == self.target.boot_id)
        gate, held = self.authority.native_deadline_gate, self.authority.gpu_deadline_kernel_custody
        check(type(gate) is RuntimeDeadlineGate and type(held) is GPUDeadlineKernelCustody)
        check(gate.reader is reader and gate.kernel_custody is held and held.reader is reader)
        state = self.authority.journal.state()
        check(held.original.record() == state["deadline_kernel"])
        group = held.original.anchor.cgroup
        check(group == reader.plan.anchor_group)
        for owner_group in (original.cgroup, current.installation.controller.cgroup):
            check(owner_group != group and not owner_group.startswith(group + "/"))
        check(held.inspect(self.target).record() == state["deadline_kernel"])
        self.issuer.custody._original()
        # Publication after Open/Close is NOT a new admission. Do not reuse
        # gate.inspect's start_before/expires_at launch window here.
        check(gate.original_kernel_custody is held)
        check(gate.target_sha256 == self.target.sha256 and gate.plan_sha256 == reader.plan.sha256)
        result = reader.inspect(
            held.original.service_invocation,
            held.original.timer_invocation,
            now=aware(self.node.handler.clock()),
        )
        check(held.inspect(self.target).record() == state["deadline_kernel"])
        manager._current()
        current.check_binding()
        self._binding()
        return result

    def _status(self):
        return {
            "contract": contract.PROFILE,
            "target_sha256": self.target.sha256,
            "journaled": len(self._rows()),
            **self.source.box.status(),
            "allocation_authority_verified": False,
            "independent_deadline_verified": False,
            "physical_release_verified": False,
            "settlement_authorized": False,
        }

    def _recover(self):
        rows, retained = self._prefix()
        for row in rows[retained:]:
            self._binding()
            self.source.box.append(row["fact"])
        self._prefix()
        return self._status()

    def observe(self):
        from gpu_platform_agent.runtime_allocation_source_install import _registered

        try:
            check(self.pid == os.getpid())
            with (
                self.creation_lease.owner.metadata,
                self.authority.lease(self.target, "state") as lease,
            ):
                rows, retained = self._prefix()
                if retained < len(rows):
                    return self._recover()  # Already committed raw, never invent missing evidence.
                state = self.authority.journal.state()
                closed = state.get("gpu_allocation_close")
                check(closed is not None)
                before = aware(self.node.handler.clock())
                if rows and before.isoformat() == rows[-1]["fact"]["observed_at"]:
                    return self._recover()
                _registered(self.source.remote, self.policy["registered"])
                self._binding()
                self._permission(lease, before)
                first = self._native()
                self._permission(lease, aware(self.node.handler.clock()))
                second = self._native()
                now = aware(self.node.handler.clock())
                check(now >= before and first == second)
                self._permission(lease, now)
                _registered(self.source.remote, self.policy["registered"])
                self._binding()
                check(aware(self.node.handler.clock()) >= now)
                # Recheck after remote I/O as well; never sign a stale OS boolean.
                check(self._native() == second)
                final = aware(self.node.handler.clock())
                check(final >= now)
                now = final
                self._permission(lease, now)
                self._binding()
                raw = {
                    "schema": "release-authority-fact-v1",
                    "session_id": self.policy["session_id"],
                    "sequence": len(rows) + 1,
                    "previous_hash": "0" * 64 if not rows else digest(rows[-1]["fact"]),
                    "observed_at": now.isoformat(),
                    "capability": "independent_deadline",
                    "allocation": closed["snapshot"]["allocation"],
                    "evidence": {
                        "deadline_at": self.target.binding.deadline.isoformat(),
                        "verified_at": now.isoformat(),
                        "deadline_verified": True,
                    },
                    "accounting_eligible": False,
                    "release_verified": False,
                    "settlement_authorized": False,
                    "execution_enabled": False,
                }
                payload = {
                    "profile": contract.PROFILE,
                    "source": self.policy,
                    "fact": raw,
                    "kernel_sha256": digest(state["deadline_kernel"]),
                    "readback": second,
                }
                contract.validate(
                    payload,
                    self.authority.journal.binding,
                    state["operations"],
                    state["gpu_allocation_open"],
                    closed,
                    state["deadline_kernel"],
                    rows[-1] if rows else None,
                )
                self.authority.journal.append(
                    "GPUDeadlineFact",
                    contract.record_id(self.authority.journal.binding, payload),
                    payload,
                )
                return self._recover()
        except Exception:
            raise GPUDeadlineFactError() from None

    def recover(self):
        try:
            check(self.pid == os.getpid())
            with self.creation_lease.owner.metadata, self.authority.lease(self.target, "state"):
                return self._recover()
        except Exception:
            raise GPUDeadlineFactError() from None

    def flush(self):
        try:
            check(self.pid == os.getpid())
            with self.creation_lease.owner.metadata, self.authority.lease(self.target, "state"):
                self._recover()
                result = self.source.flush()
                self._prefix()
                return self._status() | {"delivered": result["delivered"]}
        except Exception:
            raise GPUDeadlineFactError() from None
