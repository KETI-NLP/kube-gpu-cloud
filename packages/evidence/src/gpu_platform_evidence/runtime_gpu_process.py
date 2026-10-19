"""Original GPU Create init incarnation, NOT GPU/FD ownership or release."""

from gpu_platform_evidence.runtime_sandbox_process import _snapshot

PROFILE = "original-gpu-native-process/v1"


def snapshot(value):
    _snapshot(value, PROFILE, root=False)
