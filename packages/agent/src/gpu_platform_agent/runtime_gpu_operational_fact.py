"""Original operating return producer; never an ALL-driver/physical alias.

Uses existing original source/journal/outbox and current root/creator custody.
This closes the full original member lifetime, including its anchor, before
publishing. No reset, global memory census, reservation or Credit deletion.
"""

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_operating_close as close
from gpu_platform_evidence.operational_release import CAPABILITY

from gpu_platform_agent.runtime_gpu_kernel_custody import OriginalGPUKernelCustody
from gpu_platform_agent.runtime_gpu_release_fact import _OriginalGPUReleaseFactIssuer, check


class GPUOperationalFactError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUOperationalFactRejected")


class OriginalGPUOperationalReleaseFactIssuer(_OriginalGPUReleaseFactIssuer):
    def retain_review(self):
        """Retain original signed bodies after ordinary allocation/release ACK.

        Does not observe a new fact, replay a native effect, settle, or CAS claims.
        Missing pin/head/raw/current is an error, not automatic repair/adoption.
        """
        from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions

        try:
            with self.creation_lease.owner.metadata, self.authority.lease(self.target, "state"):
                central = self.authority.current_reader
                check(type(central) is CentralRuntimePermissions)

                def current():
                    check(self.authority.current_reader is central)
                    self._native()
                    central.check_gpu_binding()

                current()
                return central.remote.retain_operating(
                    central.ref,
                    self.authority.journal.bundle(),
                    "return",
                    phase="Owned",
                    current=current,
                )
        except Exception:
            raise GPUOperationalFactError() from None

    def _binding(self):
        super()._binding()
        policy = self.authority.journal.state().get("gpu_operating_policy")
        check(policy is not None and self.capability == CAPABILITY)
        check(self.policy["registered"] == policy["release_source"])
        check(self.policy["session_id"] == policy["release_session_id"])
        check(digest(self.source._value) == policy["release_source_policy_sha256"])

    def _native(self):
        self._binding()
        self._installed_native()  # Original installation, not an armed live-anchor claim.
        self.creation_lease.current()
        check(self.creation_lease.owner.gpu_driver_inventory is None)
        check(self.issuer.driver_lifecycle is None)
        state = self.authority.journal.state()
        closed = state["gpu_allocation_close"]
        check(closed["profile"] == close.PROFILE)
        custody = self.issuer.custody
        check(type(custody) is OriginalGPUKernelCustody and custody.lease is self.creation_lease)
        inspect = custody.inspect_operating_retired_end
        check(inspect.__func__ is OriginalGPUKernelCustody.inspect_operating_retired_end)
        proof = inspect(self.node)
        self._installed_native()
        self._binding()
        self.issuer._claimed()
        close.end(
            proof,
            self.authority.journal.binding,
            state["operations"],
            state["gpu_allocation_open"],
            state["deadline_kernel"],
        )
        return {
            "end": proof,
            "receipts": close.receipts(
                self.authority.journal.binding,
                state["gpu_operating_policy"],
                state["operations"],
                state["gpu_allocation_open"],
                closed,
                proof,
            ),
        }
