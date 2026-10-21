"""Original root/no-regrant fence: live+armed OR positive end, NOT GPU return."""

from gpu_platform_evidence import runtime_gpu_allocation as allocation

from gpu_platform_agent.runtime_gpu_kernel_custody import OriginalGPUKernelCustody
from gpu_platform_agent.runtime_gpu_release_fact import _OriginalGPUReleaseFactIssuer, check


class GPUFenceFactError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUFenceFactRejected")


class OriginalGPULaunchFenceFactIssuer(_OriginalGPUReleaseFactIssuer):
    """Same retained claim and original member, not a missing-path fallback.

    Root/member device deny blocks new opens, not queued contexts/DMA.
    Current full-host protected-FD census and original trusted Closed/claim
    prevent regrant of this allocation. Only the live path requires an armed
    root PID1 deadline; the retired path requires positive original kernel end.
    Actual independent installation/driver return still require pilot review.
    """

    def _native(self):
        state = self.authority.journal.state()
        profile = state["gpu_allocation_close"]["profile"]
        check(profile in {allocation.CLOSE_PROFILE, allocation.RETIRED_PROFILE})
        retired = profile == allocation.RETIRED_PROFILE
        # Explicit immutable Close profile only; a failed live read never
        # switches to end mode. Never label an exited anchor/timer as armed.
        if retired:
            self._installed_native()
            armed = None
        else:
            armed = self._armed_native()
        custody = self.issuer.custody
        check(type(custody) is OriginalGPUKernelCustody and custody.lease is self.creation_lease)
        name = "inspect_retired_end" if retired else "inspect_end"
        inspect = getattr(custody, name)
        check(inspect.__func__ is getattr(OriginalGPUKernelCustody, name))
        self.issuer._binding()
        self.issuer._claimed()
        proof = inspect(self.node)
        if retired:
            self._installed_native()  # Original installation again after slow census.
        self.issuer._binding()
        self.issuer._claimed()
        check(self.issuer.current() is False)
        return {"readback": armed, "fence": proof}
