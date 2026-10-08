"""Original live root/member deny + no regrant + armed deadline, NOT GPU return."""

from gpu_platform_evidence import runtime_gpu_allocation as allocation

from gpu_platform_agent.runtime_gpu_kernel_custody import OriginalGPUKernelCustody
from gpu_platform_agent.runtime_gpu_release_fact import _OriginalGPUReleaseFactIssuer, check


class GPUFenceFactError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUFenceFactRejected")


class OriginalGPULaunchFenceFactIssuer(_OriginalGPUReleaseFactIssuer):
    """Same retained claim and original live member, not a missing-path fallback.

    Root/member device deny blocks new opens, not queued contexts/DMA.
    Current full-host protected-FD census and original trusted Closed/claim
    prevent regrant of this allocation; the root PID1 deadline remains armed.
    Actual independent installation/driver return still require pilot review.
    """

    def _native(self):
        armed = self._armed_native()
        state = self.authority.journal.state()
        check(state["gpu_allocation_close"]["profile"] == allocation.CLOSE_PROFILE)
        custody = self.issuer.custody
        check(type(custody) is OriginalGPUKernelCustody and custody.lease is self.creation_lease)
        check(custody.inspect_end.__func__ is OriginalGPUKernelCustody.inspect_end)
        self.issuer._binding()
        self.issuer._claimed()
        proof = custody.inspect_end(self.node)
        self.issuer._binding()
        self.issuer._claimed()
        check(self.issuer.current() is False)
        return {"readback": armed, "fence": proof}
