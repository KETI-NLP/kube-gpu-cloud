"""Scope-bound GPU slice naming only; never installation or allocation authority."""

from dataclasses import asdict

from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_lifecycle import NodeScope


def managed_parent(scope):
    if type(scope) is not NodeScope:
        raise ValueError("RuntimeGPUSliceRejected")
    token = digest({"profile": "runtime-gpu-managed-parent/v1", "scope": asdict(scope)})
    # systemd slice hyphens encode ancestry. One "system-" prefix places
    # this slice directly below system.slice (absolute cgroup level 2).
    return "/system.slice/system-gpugpu" + token + ".slice"
