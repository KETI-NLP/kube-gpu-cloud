"""Retained-original kernel end + comprehensive ALL driver release producer.

Read-only witness, not a GPU resetter, claim freer or new accountant. Unsupported
driver/readback/unknown process/partial inventory denies fresh publication.
"""

from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_gpu_allocation as allocation
from gpu_platform_evidence import runtime_gpu_driver as driver_contract

from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
from gpu_platform_agent.runtime_gpu_deadline_kernel import GPUDeadlineKernelCustody
from gpu_platform_agent.runtime_gpu_driver import OriginalGPUDriverInventory
from gpu_platform_agent.runtime_gpu_kernel_custody import OriginalGPUKernelCustody
from gpu_platform_agent.runtime_gpu_release_fact import _OriginalGPUReleaseFactIssuer, check
from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager


class GPUPhysicalFactError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUPhysicalFactRejected")


class OriginalGPUPhysicalReleaseFactIssuer(_OriginalGPUReleaseFactIssuer):
    def __init__(self, node, source, *, session_id, bootstrap_sha256):
        try:
            owner = node.handler.authority.gpu_allocation_issuer.creation_lease.owner
            self.driver = owner.gpu_driver_inventory
            check(type(self.driver) is OriginalGPUDriverInventory and self.driver.owner is owner)
            self.driver_pin = self.driver
            super().__init__(node, source, session_id=session_id, bootstrap_sha256=bootstrap_sha256)
        except Exception:
            raise GPUPhysicalFactError() from None

    def _binding(self):
        super()._binding()
        check(self.authority.journal.state().get("gpu_operating_policy") is None)
        check(self.driver is self.driver_pin is self.creation_lease.owner.gpu_driver_inventory)
        check(
            type(self.driver) is OriginalGPUDriverInventory
            and self.driver.owner is self.creation_lease.owner
        )
        # Recovery copies committed bytes even after the original read-only
        # driver handle is closed; no fresh OS proof is reconstructed here.

    def _target_observation(self):
        """Deny a contradictory/incomplete original capture; NOT authority."""
        from gpu_platform_evidence.runtime_target_driver import PROFILES, objects_drained

        from gpu_platform_agent.runtime_target_driver import OriginalTargetDriverLifecycle

        capture = self.issuer.driver_lifecycle
        check(
            self.creation_lease.owner.gpu_driver_captures.get(self.issuer.target.sha256) is capture
        )
        if capture is None:
            check(self.issuer.authority.journal.state().get("gpu_driver_capture_start") is None)
            check(
                not any(
                    r.get("profile") in PROFILES
                    for r in self.issuer.authority.journal.state().get(
                        "gpu_driver_observations", []
                    )
                )
            )
            return None  # Existing no-capture profile still requires ALL/end/fence.
        check(type(capture) is OriginalTargetDriverLifecycle and capture.issuer is self.issuer)
        check(capture.closed and not capture.failed)
        rows = capture.retained()
        check(rows and rows[-1]["capture_closed"] and objects_drained(rows[-1]))
        # Existing wire fixes released_at == ORIGINAL Close. A later complete
        # counter cannot backdate a return. Require the SAME completed counts
        # already retained before that Close, besides every existing ALL/end gate.
        expected = canonical(rows[-1] | {"capture_closed": False})
        terminal = canonical(rows[-1])
        before_end = closed = after_end = False
        for record in self.issuer.authority.journal.bundle()["records"]:
            body = record["body"]  # bundle() verifies the entire signed prefix.
            if body["kind"] == "GPUAllocationClose":
                closed = True
            elif body["kind"] == "GPUDriverObservation":
                raw = canonical(body["payload"])
                before_end |= not closed and raw == expected
                after_end |= closed and raw == terminal
        check(before_end and after_end)
        return canonical(rows[-1])

    def _native(self):
        self._binding()
        observation = self._target_observation()
        driver = self.driver
        for name in ("current", "quiescent", "inventory", "_local", "_call", "_processes"):
            check(getattr(driver, name).__func__ is getattr(OriginalGPUDriverInventory, name))
        driver.current()
        current = self.authority.gpu_installation_reader_pin
        check(
            type(current) is InstalledGPUCurrent
            and current is self.authority.gpu_installation_reader
        )
        current.check_binding()
        check(
            current.descriptor(self.node.handler.native, self.node.handler.installer.plan)
            == self.descriptor
        )
        reader = current.os_reader(self.node.handler.installer.plan)
        manager = current.manager
        check(
            type(manager) is PrivateSystemdManager
            and reader is self.node.device.reader
            and reader.run is manager
        )
        check(reader.plan.gpu_managed and not reader.plan.diagnostic)
        manager._current()
        original = manager.policy.original
        check(
            original.pid == 1
            and original.parent_pid == original.uid == original.gid == 0
            and original.boot_id == self.target.boot_id
        )
        state = self.authority.journal.state()
        # A later current inventory cannot date physical return at an older
        # logical Close. Require the same original witness retained IN Close.
        witness = state["gpu_allocation_close"].get("driver_witness")
        driver_contract.preclose_witness(
            witness, self.authority.journal.binding, state["gpu_allocation_open"]
        )
        held = self.authority.gpu_deadline_kernel_custody
        check(type(held) is GPUDeadlineKernelCustody and held.reader is reader)
        check(held.original.record() == state["deadline_kernel"])
        for group in (original.cgroup, current.installation.controller.cgroup):
            check(
                group != held.original.anchor.cgroup
                and not group.startswith(held.original.anchor.cgroup + "/")
            )
        custody = self.issuer.custody
        check(type(custody) is OriginalGPUKernelCustody and custody.lease is self.creation_lease)
        retired = state["gpu_allocation_close"]["profile"] == allocation.RETIRED_PROFILE
        name = "inspect_retired_end" if retired else "inspect_end"
        inspect = getattr(custody, name)
        check(inspect.__func__ is getattr(OriginalGPUKernelCustody, name))
        first = inspect(self.node)
        inventory = driver.quiescent()
        driver_contract.same_preclose_driver(
            witness, inventory, driver.infrastructure.declaration()
        )
        second = inspect(self.node)  # Root/claim/end after slow driver I/O.

        def stable(p):
            return {
                k: v
                for k, v in p.items()
                if k not in {"census_sha256", "tasks_examined", "fds_examined"}
            }

        check(canonical(stable(first)) == canonical(stable(second)))
        check(self.issuer.current() is False)
        driver.current()
        manager._current()
        current.check_binding()
        self._binding()
        check(self._target_observation() == observation)
        return {
            "end": second,
            "driver": inventory,
            "infrastructure": driver.infrastructure.declaration(),
        }
