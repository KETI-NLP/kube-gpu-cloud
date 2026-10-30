"""Closed original GPU release-fact journal/outbox transport for deadline/fence.

Not a deadline installer, allocation/fence/driver witness or accountant. A
trusted deployment lends the original node and DIFFERENT registered release
source. No generic provider, caller fact/time/path or positive default exists.
"""

import os

from gpu_platform_evidence import canonical, digest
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


class GPUReleaseFactError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUReleaseFactRejected")


def check(value):
    if not value:
        raise GPUReleaseFactError()


def _mode(issuer):
    from gpu_platform_evidence import (
        runtime_gpu_deadline_fact as deadline,
    )
    from gpu_platform_evidence import (
        runtime_gpu_fence_fact as fence,
    )
    from gpu_platform_evidence import runtime_gpu_operational_fact as operating
    from gpu_platform_evidence import runtime_gpu_physical_fact as physical

    from gpu_platform_agent.runtime_gpu_deadline_fact import (
        GPUDeadlineFactError,
        OriginalGPUDeadlineFactIssuer,
    )
    from gpu_platform_agent.runtime_gpu_fence_fact import (
        GPUFenceFactError,
        OriginalGPULaunchFenceFactIssuer,
    )
    from gpu_platform_agent.runtime_gpu_operational_fact import (
        GPUOperationalFactError,
        OriginalGPUOperationalReleaseFactIssuer,
    )
    from gpu_platform_agent.runtime_gpu_physical_fact import (
        GPUPhysicalFactError,
        OriginalGPUPhysicalReleaseFactIssuer,
    )

    modes = {
        OriginalGPUOperationalReleaseFactIssuer: (
            operating,
            "GPUOperationalReleaseFact",
            "gpu_operational_fact_issuer",
            "gpu_operational_facts",
            "operational_release",
            GPUOperationalFactError,
        ),
        OriginalGPUDeadlineFactIssuer: (
            deadline,
            "GPUDeadlineFact",
            "gpu_deadline_fact_issuer",
            "gpu_deadline_facts",
            "independent_deadline",
            GPUDeadlineFactError,
        ),
        OriginalGPULaunchFenceFactIssuer: (
            fence,
            "GPULaunchFenceFact",
            "gpu_fence_fact_issuer",
            "gpu_fence_facts",
            "launch_fence",
            GPUFenceFactError,
        ),
        OriginalGPUPhysicalReleaseFactIssuer: (
            physical,
            "GPUPhysicalReleaseFact",
            "gpu_physical_fact_issuer",
            "gpu_physical_facts",
            "physical_release",
            GPUPhysicalFactError,
        ),
    }
    check(type(issuer) in modes)
    return modes[type(issuer)]


class _OriginalGPUReleaseFactIssuer:
    """Journal BEFORE original outbox, under the SAME creator/runtime lease.

    Independent registered source/key/principal and original installation are
    required. Live deadline/fence facts also require an armed root OS timer;
    a retired fence requires positive original end, not a fabricated live timer.
    Cryptographic replay is NOT installation provenance. Fresh facts require
    the original kernel/manager/current permissions;
    recover/flush copy already committed raw without regrant or fresh facts.
    """

    def __init__(self, node, source, *, session_id, bootstrap_sha256):
        self.mode = _mode(self)
        self.contract, self.kind, self.slot, self.rows_key, self.capability, self.error = self.mode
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
            check(r["capabilities"] == [self.capability])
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
                self.contract.source_policy(
                    self.policy,
                    self.authority.journal.binding,
                    self.authority.journal.state().get("gpu_allocation_open"),
                )
                self._prefix()
                check(getattr(self.authority, self.slot) is None)
                setattr(self.authority, self.slot, self)
                self.bound = True
        except Exception:
            raise self.error() from None

    def __repr__(self):
        return type(self).__name__ + "()"

    def _binding(self):
        check(self.pid == os.getpid())
        if self.bound:
            check(getattr(self.authority, self.slot) is self)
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
        check(self.mode == _mode(self))
        check(
            (self.contract, self.kind, self.slot, self.rows_key, self.capability, self.error)
            == self.mode
        )
        check(canonical(self.policy) == self.policy_raw)
        check(digest(self.descriptor) == self.policy["native_installation_sha256"])
        self.source.current()
        check(self.source.box.registered == self.policy["registered"])
        check(
            public_key(self.authority.journal.key)
            != self.policy["registered"]["registration"]["public_key"]
        )
        self.issuer._binding()
        self.issuer._claimed()

    def _rows(self):
        return self.authority.journal.state().get(self.rows_key, [])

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
        raise GPUReleaseFactError()  # Closed concrete classes only, never a positive default.

    def _installed_native(self):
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
        self.issuer.custody._original()
        # Publication after Open/Close is NOT a new admission. Do not reuse
        # gate.inspect's start_before/expires_at launch window here.
        check(gate.original_kernel_custody is held)
        check(gate.target_sha256 == self.target.sha256 and gate.plan_sha256 == reader.plan.sha256)
        return current, reader, manager, held

    def _armed_native(self):
        current, reader, manager, held = self._installed_native()
        state = self.authority.journal.state()
        check(held.inspect(self.target).record() == state["deadline_kernel"])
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

    def _same(self, first, second):
        if self.capability == "operational_release":
            return first == second
        if self.capability == "independent_deadline":
            return first == second
        if self.capability == "physical_release":

            def stable(value):
                return value | {
                    "end": {
                        k: v
                        for k, v in value["end"].items()
                        if k not in {"census_sha256", "tasks_examined", "fds_examined"}
                    }
                }

            return stable(first) == stable(second)
        return first["readback"] == second["readback"] and {
            k: v
            for k, v in first["fence"].items()
            if k not in {"census_sha256", "tasks_examined", "fds_examined"}
        } == {
            k: v
            for k, v in second["fence"].items()
            if k not in {"census_sha256", "tasks_examined", "fds_examined"}
        }

    def _evidence(self, readback, now, state):
        if self.capability == "operational_release":
            return self.contract.evidence(
                state["gpu_allocation_close"], readback["receipts"], now.isoformat()
            )
        if self.capability == "physical_release":
            return {
                "released_at": state["gpu_allocation_close"]["snapshot"]["allocation"]["ended_at"],
                "checked_at": now.isoformat(),
                "allocation_absent": True,
                "process_absent": True,
                "all_allocations_enumerated": True,
                "witness_accepted": True,
            }
        if self.capability == "independent_deadline":
            return {
                "deadline_at": self.target.binding.deadline.isoformat(),
                "verified_at": now.isoformat(),
                "deadline_verified": True,
            }
        return {
            "fence_id": self.contract.fence_id(
                self.authority.journal.binding,
                state["gpu_allocation_open"],
                state["gpu_allocation_close"],
                state["deadline_kernel"],
                readback["fence"],
            ),
            "fenced_at": now.isoformat(),
            "effective_until": self.target.binding.deadline.isoformat(),
            "future_launch_fenced": True,
        }

    def _status(self):
        return {
            "contract": self.contract.PROFILE,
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
                check(now >= before and self._same(first, second))
                self._permission(lease, now)
                _registered(self.source.remote, self.policy["registered"])
                self._binding()
                check(aware(self.node.handler.clock()) >= now)
                # Recheck after remote I/O as well; never sign a stale OS boolean.
                last = self._native()
                check(self._same(last, second))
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
                    "capability": self.capability,
                    "allocation": closed["snapshot"]["allocation"],
                    "evidence": self._evidence(last, now, state),
                    "accounting_eligible": False,
                    "release_verified": False,
                    "settlement_authorized": False,
                    "execution_enabled": False,
                }
                payload = {
                    "profile": self.contract.PROFILE,
                    "source": self.policy,
                    "fact": raw,
                    "kernel_sha256": digest(state["deadline_kernel"]),
                }
                if self.capability in {"physical_release", "operational_release"}:
                    payload.update(last)
                    if self.capability == "operational_release":
                        payload["operating_policy_sha256"] = digest(state["gpu_operating_policy"])
                else:
                    payload["readback"] = (
                        last if self.capability == "independent_deadline" else last["readback"]
                    )
                if self.capability == "launch_fence":
                    payload["fence"] = last["fence"]
                self.contract.validate(
                    payload,
                    self.authority.journal.binding,
                    state["operations"],
                    state["gpu_allocation_open"],
                    closed,
                    state["deadline_kernel"],
                    rows[-1] if rows else None,
                    **(
                        {"operating_policy": state["gpu_operating_policy"]}
                        if self.capability == "operational_release"
                        else {}
                    ),
                )
                self.authority.journal.append(
                    self.kind,
                    self.contract.record_id(self.authority.journal.binding, payload),
                    payload,
                )
                return self._recover()
        except Exception:
            raise self.error() from None

    def recover(self):
        try:
            check(self.pid == os.getpid())
            with self.creation_lease.owner.metadata, self.authority.lease(self.target, "state"):
                return self._recover()
        except Exception:
            raise self.error() from None

    def flush(self):
        try:
            check(self.pid == os.getpid())
            with self.creation_lease.owner.metadata, self.authority.lease(self.target, "state"):
                self._recover()
                result = self.source.flush()
                self._prefix()
                return self._status() | {"delivered": result["delivered"]}
        except Exception:
            raise self.error() from None
