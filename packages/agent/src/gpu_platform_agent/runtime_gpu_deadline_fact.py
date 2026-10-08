"""Original armed root-PID1 deadline -> existing independent release raw."""

from gpu_platform_agent.runtime_gpu_release_fact import _OriginalGPUReleaseFactIssuer


class GPUDeadlineFactError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUDeadlineFactRejected")


class OriginalGPUDeadlineFactIssuer(_OriginalGPUReleaseFactIssuer):
    """Closed deadline producer; not a fence, driver witness or accountant."""

    def _native(self):
        return self._armed_native()
