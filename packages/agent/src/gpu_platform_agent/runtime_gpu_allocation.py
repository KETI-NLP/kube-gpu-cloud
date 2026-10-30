"""Real grant transaction -> original Open -> existing publication/accounting.

Explicit ORIGINAL kernel custody only. No DeviceAllow adoption, synthetic Open,
default-positive provider, separate journal/key/allocator DB or physical return.
"""

import os
import threading
from datetime import datetime

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_allocation as contract
from gpu_platform_evidence.node_observation import public_key
from gpu_platform_evidence.runtime_allocation import INTENT, intent, intent_sha256

from gpu_platform_agent.cgroup_devices import ProgramPin
from gpu_platform_agent.runtime_allocation_publish import RuntimeAllocationPublisher
from gpu_platform_agent.runtime_gpu_kernel_custody import OriginalGPUKernelCustody
from gpu_platform_agent.runtime_gpu_node import GPUNode
from gpu_platform_agent.scoped_runc import opened
from gpu_platform_agent.scoped_runtime_guard import aware, validate_current
from gpu_platform_agent.strict_json import decode_json


class GPUAllocationError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUAllocationRejected")


def check(value):
    if not value:
        raise GPUAllocationError()


class OriginalGPUAllocationIssuer:
    """One original node/member; allocation bit only, never other provider bits.

    Keep original custody/creator/claim index over metadata restarts. Whole-owner
    recovery must reconstruct the same retained boundary and original grant,
    not clear reservations or re-run allocate after an uncertain kernel effect.
    """

    def __init__(self, node, custody):
        try:
            check(type(node) is GPUNode and type(custody) is OriginalGPUKernelCustody)
            self.node, self.custody = node, custody
            self.authority, self.target = node.handler.authority, node.handler.native.target
            self.device, self.creation_lease = node.device, custody.lease
            self.pid = os.getpid()
            check(self.target.allocation_binding_profile == INTENT)
            self.creation_lease._target(self.target)
            check(self.authority.device_gate is self.device)
            check(self.authority.gpu_allocation_issuer is None)
            reader = self.authority.allocation_head_reader
            check(reader is not None and reader.target_sha256 == self.target.sha256)
            self.reader, self.registration, self.session = (
                reader,
                digest(reader.box.registered),
                reader.session_id,
            )
            self.claim = (
                self.creation_lease,
                self.target.sha256,
                str(self.authority.journal.directory),
                public_key(self.authority.journal.key),
            )
            self.pin = (
                node,
                custody,
                self.authority,
                self.target.sha256,
                self.device,
                self.creation_lease,
                self.pid,
                self.reader,
                self.registration,
                self.session,
                self.claim,
            )
            self.attempted = False
            self.thread = None
            self.claim_release_thread = None
            self.driver_lifecycle = None  # Deny-only original capture, never cleared/re-adopted.
            self.operating_policy = self._operating_policy_pin = None
            with self.creation_lease.owner.metadata, self.authority.lease(self.target, "state"):
                check(self.authority.gpu_allocation_issuer is None)
                self.authority.gpu_allocation_issuer = self
        except Exception:
            raise GPUAllocationError() from None

    def _binding(self):
        check(os.getpid() == self.pid)
        check(
            self.pin
            == (
                self.node,
                self.custody,
                self.authority,
                self.target.sha256,
                self.device,
                self.creation_lease,
                self.pid,
                self.reader,
                self.registration,
                self.session,
                self.claim,
            )
        )
        check(
            self.authority.gpu_allocation_issuer is self
            and self.authority.device_gate is self.device
        )
        self.node._binding(self.target.sha256, self.node.custody_sha256)
        self.creation_lease._target(self.target)
        check(self.authority.allocation_head_reader is self.reader)
        check(
            digest(self.reader.box.registered) == self.registration
            and self.reader.session_id == self.session
        )

    def _claimed(self, *, first=False):
        owner = self.creation_lease.owner
        owner._current()
        devices = self.node.handler.native.gpu_spec.devices
        if first:
            check(
                all(g not in owner.gpu_claims or owner.gpu_claims[g] == self.claim for g in devices)
            )
            for g in devices:
                owner.gpu_claims[g] = self.claim
        if self.claim_release_thread == threading.get_ident():
            # Only repair of this original, durable intent under SAME locks.
            # Missing index entries are NOT a physical-return proof. Native and
            # central checks must still run before repairing an interrupted CAS.
            check(self.authority.journal.state().get("gpu_claim_release_intent") is not None)
            check(
                all(g not in owner.gpu_claims or owner.gpu_claims[g] == self.claim for g in devices)
            )
        else:
            check(all(owner.gpu_claims.get(g) == self.claim for g in devices))

    def release_claim(self, settlement_id):
        from gpu_platform_agent.runtime_gpu_claim_release import release

        return release(self, settlement_id)

    def select_operational_release(self, source, *, session_id):
        """Prospective selection only; not operational return or settlement."""
        from gpu_platform_agent.runtime_gpu_operating_policy import select

        try:
            return select(self, source, session_id=session_id)
        except Exception:
            raise GPUAllocationError() from None

    def _operating_current(self):
        from gpu_platform_agent.runtime_gpu_operating_policy import current

        current(self)

    def _before_effect(self):
        check(self.attempted and self.thread == threading.get_ident())
        self._binding()
        self._claimed()
        self._operating_current()
        capture = self._observation_capture()
        if capture is not None:
            capture._ready()
        self.custody.inspect(self.node, before_grant=True)
        from gpu_platform_agent.runtime_native_fd_custody import publisher_for

        publication = publisher_for(self)
        if publication is not None:
            publication[0].before_effect(publication[1], self.node)

    def _commit_open(self):
        check(self.attempted and self.thread == threading.get_ident())
        check(self.authority.journal.state().get("gpu_allocation_open") is None)
        self._binding()
        self._claimed()
        self._operating_current()
        capture = self._observation_capture()
        if capture is not None:
            capture._ready()
        boundary = self.custody.inspect(self.node, before_grant=True)
        self._device_live()
        current = self.authority.current_reader(self.target, "device-allow")
        validate_current(current, self.target, launch=False, now=aware(self.node.handler.clock()))
        self._binding()
        self.custody._original()
        self._device_live()
        now = aware(self.node.handler.clock())
        check(
            self.target.binding.issued_at
            <= now
            < min(
                self.target.start_before,
                self.target.binding.expires_at,
                self.target.binding.deadline,
            )
        )
        stable = (
            decode_json(self.creation_lease.target.allocation_json, "original GPU plan")
            if (hasattr(self.creation_lease.target, "allocation_json"))
            else None
        )
        # Final target itself does not carry planned resource values. The
        # original immutable native GPU plan is already retained by bootstrap.
        raw_plan = self.node.handler.native.gpu_spec
        program = raw_plan.program
        check(program is not None)
        resources = program.draft.spec.resources
        planned = intent(
            {
                "rank": self.target.rank,
                "allocation_id": self.target.allocation_id,
                "generation": self.target.generation,
                "group_id": self.target.group_id,
                "attempt_id": str(self.target.binding.attempt_id),
                "node_uid": self.target.scope.node_uid,
                "boot_id": self.target.boot_id,
                "pod_uid": self.target.pod_uid,
                "container_id": self.target.container_id,
                "device_uuids": list(raw_plan.devices),
                "gpu": len(raw_plan.devices),
                "cpu": resources.cpu_millicores_per_node,
                "memory": resources.memory_bytes_per_node,
            }
        )
        if stable is not None:
            check({k: v for k, v in planned.items() if k != "container_id"} == stable)
        check(intent_sha256(planned) == self.target.allocation_sha256)
        stamp = now.isoformat()
        value = {
            "schema": "allocation-authority-snapshot-v1",
            "session_id": self.session,
            "sequence": 1,
            "previous_hash": "0" * 64,
            "observed_at": stamp,
            "allocation": planned | {"started_at": stamp, "ended_at": None},
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }
        owned = self.authority.journal.state()["operations"]["device-allow"]
        payload = {
            "profile": contract.PROFILE,
            "target_sha256": self.target.sha256,
            "plan_sha256": self.device.plan_sha256,
            "intent_sha256": self.target.allocation_sha256,
            "boundary": boundary,
            "cgroup": owned["cgroup"],
            "program": owned["program"],
            "registered": self.reader.box.registered,
            "snapshot": value,
        }
        self.authority.journal.append(
            "GPUAllocationOpen",
            contract.record_id(self.authority.journal.binding, payload),
            payload,
        )

    def allocate(self):
        check(os.getpid() == self.pid)
        try:
            # Original creator -> original runtime journal; no new GPU lock.
            with (
                self.creation_lease(self.target),
                self.authority.lease(self.target, "device-allow") as lease,
            ):
                self._binding()
                state = self.authority.journal.state()
                if state.get("gpu_allocation_open") is not None:
                    return RuntimeAllocationPublisher(self.authority, self.target).recover()
                self._operating_current()
                check(not self.attempted and "device-allow" not in state["operations"])
                check(state.get("gpu_allocation_attempt") is None)
                check(
                    not state.get("allocation_snapshots")
                    and self.reader.box.status()["retained"] == 0
                )
                validate_current(
                    lease.current(), self.target, launch=False, now=aware(self.node.handler.clock())
                )
                capture = self._observation_capture()
                if capture is not None:
                    capture._ready()
                from gpu_platform_agent.runtime_native_fd_custody import publisher_for

                publication = publisher_for(self)
                if publication is not None:
                    # Before claim/attempt/device effects; uncertain ACK never
                    # retries native publication or grants from metadata alone.
                    publication[0].retain(publication[1], self.node)
                self._claimed(first=True)
                self.attempted = True  # uncertainty never clears this/claim
                self.thread = threading.get_ident()
                try:
                    self._before_effect()
                    attempt = {
                        "target_sha256": self.target.sha256,
                        "intent_sha256": self.target.allocation_sha256,
                        "creator_sha256": self.creation_lease.owner.creator_identity.sha256,
                        "device_uuids": list(self.node.handler.native.gpu_spec.devices),
                    }
                    self.authority.journal.append(
                        "GPUAllocationAttempt",
                        contract.attempt_id(self.authority.journal.binding, attempt),
                        attempt,
                    )
                    self.device.install(allocation_issuer=self)
                    return RuntimeAllocationPublisher(self.authority, self.target).recover()
                finally:
                    self.thread = None
        except Exception:
            raise GPUAllocationError() from None

    def current(self):
        """Only actual retained Open + same live kernel/creator can supply this bit."""
        try:
            return self._current()
        except Exception:
            raise GPUAllocationError() from None

    def observe(self):
        """Fresh original live-allocation continuation, never a new grant/Close.

        Only this retained issuer can obtain the timestamp and immutable Open.
        No caller raw, ACK, receipt, source bit or absence becomes authority.
        Pending publication is copied unchanged before making another fact;
        replay at the same source timestamp preserves the original sequence.
        """
        try:
            check(os.getpid() == self.pid)  # Reject a fork before touching inherited locks.
            # Same creator metadata -> original journal lock order as allocate.
            # Observation has no native effect and must not consume/recreate a
            # creation lease on outbox or transport response loss.
            with (
                self.creation_lease.owner.metadata,
                self.authority.lease(self.target, "state") as lease,
            ):
                self._binding()
                self.creation_lease.current()
                publisher = RuntimeAllocationPublisher(self.authority, self.target)
                opened = self.authority.journal.state().get("gpu_allocation_open")
                check(opened is not None)
                rows, retained = publisher._prefix()
                if not rows or retained < len(rows):
                    return publisher._recover()  # Only immutable raw, no clock/current promotion.
                before = aware(self.node.handler.clock())
                # Genuine issuer.current + fresh permissions after slow I/O.
                current = lease.current()
                now = aware(self.node.handler.clock())
                check(now >= before)
                validate_current(current, self.target, launch=False, now=now)
                check(current.scope == self.target.scope and current.allocation_current)
                self._binding()
                self.creation_lease.current()
                previous = rows[-1]["snapshot"]
                check(previous["allocation"] == opened["snapshot"]["allocation"])
                observed = datetime.fromisoformat(previous["observed_at"])
                check(now >= observed)
                if now == observed:
                    return publisher._status()
                value = previous | {
                    "sequence": previous["sequence"] + 1,
                    "previous_hash": digest(previous),
                    "observed_at": now.isoformat(),
                }
                # Existing publication rechecks original current again before
                # committing; original Open/resources/flags remain unchanged.
                return publisher.retain(value)
        except Exception:
            raise GPUAllocationError() from None

    def _current(self):
        self._binding()
        state = self.authority.journal.state()
        raw = state.get("gpu_allocation_open")
        if (
            raw is None
            or state.get("gpu_allocation_close") is not None
            or "device-deny" in state["operations"]
        ):
            return False
        self._operating_current()
        self._claimed()
        check(raw["boundary"] == self.custody.inspect(self.node))
        self._device_live()
        owned = self.authority.journal.state()["operations"]["device-allow"]
        check(raw["program"] == owned["program"] and raw["cgroup"] == owned["cgroup"])
        check(self.target.matches_allocation(raw["snapshot"]["allocation"]))
        return True

    def close_allocation(self):
        """End this ORIGINAL allocator lease after concrete native readback.

        No implicit stop/deny, supplied raw/time, driver-return assertion or
        claim/credit release. Original claim remains held for independent return
        review. A retained Close is replayed verbatim after lost response.
        """
        return self._close(retired=False)

    def close_retired_allocation(self):
        """Explicit original pidfd-exit recovery; never live-read failure fallback."""
        return self._close(retired=True)

    def close_operational_allocation(self):
        """Explicit full original member end; not a failed physical fallback.

        The operating workflow stops the original anchor as well as workload.
        Same retained pidfd/cgroup/grant end is positive evidence, not absence.
        Claim reservations remain held until independent central settlement.
        """
        return self._close(retired=True, operating=True)

    def _observation_capture(self):
        from gpu_platform_evidence.runtime_target_driver import PROFILES

        from gpu_platform_agent.runtime_target_driver import OriginalTargetDriverLifecycle

        capture = self.driver_lifecycle
        check(self.creation_lease.owner.gpu_driver_captures.get(self.target.sha256) is capture)
        if capture is None:
            check(self.authority.journal.state().get("gpu_driver_capture_start") is None)
            check(
                not any(
                    row.get("profile") in PROFILES
                    for row in self.authority.journal.state().get("gpu_driver_observations", [])
                )
            )
        else:
            check(type(capture) is OriginalTargetDriverLifecycle and capture.issuer is self)
            check(not capture.closed and not capture.failed)
        return capture

    def _close(self, *, retired, operating=False):
        try:
            check(os.getpid() == self.pid)
            with (
                self.creation_lease.owner.metadata,
                self.authority.lease(self.target, "state") as lease,
            ):
                self._binding()
                publisher = RuntimeAllocationPublisher(self.authority, self.target)
                state = self.authority.journal.state()
                if state.get("gpu_allocation_close") is not None:
                    return publisher._recover()
                check(type(operating) is bool)
                check((state.get("gpu_operating_policy") is not None) == operating)
                check(not operating or retired)
                opened = state.get("gpu_allocation_open")
                check(opened is not None)
                rows, retained = publisher._prefix()
                if not rows or retained < len(rows):
                    return publisher._recover()  # Restore pending Open, not a guessed end.
                self.creation_lease.current()
                self._claimed()
                contract.close_prerequisites(state["operations"], retired=retired)
                capture = self._observation_capture()
                before = aware(self.node.handler.clock())
                validate_current(lease.current(), self.target, launch=False, now=before)
                if operating:
                    check(
                        capture is None and self.creation_lease.owner.gpu_driver_inventory is None
                    )
                    inspect = self.custody.inspect_operating_retired_end
                    check(
                        inspect.__func__ is OriginalGPUKernelCustody.inspect_operating_retired_end
                    )
                else:
                    inspect = (
                        self.custody.inspect_retired_end if retired else self.custody.inspect_end
                    )
                proof = inspect(self.node)
                current = lease.current()  # Permissions again after whole-host reads.
                now = aware(self.node.handler.clock())
                check(now >= before)
                validate_current(current, self.target, launch=False, now=now)
                self._binding()
                self.creation_lease.current()
                self._claimed()
                # Do not let slow permission I/O carry a cached census positive.
                proof = inspect(self.node)
                if capture is not None:
                    from gpu_platform_evidence.runtime_target_driver import objects_drained

                    observation = capture.retain_ended(retired=retired)
                    check(self._observation_capture() is capture)
                    if not objects_drained(observation):
                        # Keep original Open/time/claim/actor. A later completed
                        # sample must PRECEDE a fresh immutable Close timestamp.
                        return publisher._status() | {"driver_observation_pending": True}
                driver, witness = (
                    (None, None) if operating else self._preclose_driver_witness(opened)
                )
                if witness is not None:
                    proof = inspect(self.node)  # Whole-host end after driver session cleanup.
                current = lease.current()
                now = aware(self.node.handler.clock())
                check(now >= before)
                validate_current(current, self.target, launch=False, now=now)
                self._binding()
                self._claimed()
                check(self._observation_capture() is capture)
                check(self.creation_lease.owner.gpu_driver_inventory is driver)
                previous = rows[-1]["snapshot"]
                check(previous["allocation"] == opened["snapshot"]["allocation"])
                check(now >= datetime.fromisoformat(previous["observed_at"]))
                value = previous | {
                    "sequence": previous["sequence"] + 1,
                    "previous_hash": digest(previous),
                    "observed_at": now.isoformat(),
                    "allocation": previous["allocation"] | {"ended_at": now.isoformat()},
                }
                payload = {
                    "profile": contract.RETIRED_PROFILE if retired else contract.CLOSE_PROFILE,
                    "target_sha256": self.target.sha256,
                    "open_sha256": digest(opened),
                    "proof": proof,
                    "registered": self.reader.box.registered,
                    "snapshot": value,
                }
                if operating:
                    from gpu_platform_evidence.runtime_gpu_operating_close import PROFILE

                    payload["profile"] = PROFILE
                    payload["operating_policy_sha256"] = digest(state["gpu_operating_policy"])
                if witness is not None:
                    payload["driver_witness"] = witness
                self.authority.journal.append(
                    "GPUAllocationClose",
                    contract.close_record_id(self.authority.journal.binding, payload),
                    payload,
                )
                return publisher._recover()
        except Exception:
            raise GPUAllocationError() from None

    def _preclose_driver_witness(self, opened):
        from gpu_platform_evidence import runtime_gpu_driver as driver_contract

        from gpu_platform_agent.runtime_gpu_driver import OriginalGPUDriverInventory

        owner = self.creation_lease.owner
        driver = owner.gpu_driver_inventory
        if driver is None:
            return None, None  # Logical end only; cannot enable a fresh physical fact.
        check(type(driver) is OriginalGPUDriverInventory and driver.owner is owner)
        if driver.is_rm:
            return driver, None  # Explicit diagnostic profile, not an ALL fallback.
        check(driver.mapping == self.node.handler.native.gpu_spec.mapping)
        for name in ("current", "quiescent", "inventory", "_local", "_call", "_processes"):
            check(getattr(driver, name).__func__ is getattr(OriginalGPUDriverInventory, name))
        driver.current()
        witness = dict(
            profile=driver_contract.PRECLOSE,
            inventory=driver.quiescent(),
            infrastructure=driver.infrastructure.declaration(),
        )
        driver_contract.preclose_witness(witness, self.authority.journal.binding, opened)
        driver.current()
        check(owner.gpu_driver_inventory is driver)
        return driver, witness

    def _device_live(self):
        # No DeviceInstaller.inspect/current recursion: this reader owns the
        # allocation bit, while permission is independently masked centrally.
        owned = self.authority.journal.state()["operations"].get("device-allow", {})
        check(owned.get("exit_code") == 0)
        check(owned["plan_sha256"] == self.device.plan_sha256)
        check(owned["policy_sha256"] == self.device.policy_sha256)
        self.device._owned()
        with opened(self.device.path, directory=True) as fd:
            check(self.device._group(fd) == owned["cgroup"])
            self.device.kernel.current(fd, ProgramPin(**owned["program"]))
        self.device._owned()
