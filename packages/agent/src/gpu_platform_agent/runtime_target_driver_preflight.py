"""Read-only compatibility BEFORE reserve; never capture/readiness or authority.

Reuse the exact profile checks performed again by the original capture. No
thread, GPU FD, trace/BPF object, S1, claim, grant or replacement owner is made.
Successful metadata checks do NOT prove hooks can attach or ALL can be read.
"""

from pathlib import Path

from gpu_platform_evidence.runtime_target_driver import PROFILES, V6

from gpu_platform_agent.runtime_rm_cleanup_probe import _context, check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile, _loaded_profile


def preflight(*, boot_id, profile, current):
    check(type(profile) is str and profile in PROFILES and callable(current))
    original, _, _ = _context(boot_id, current, driver=True)
    compiled = _compiled_profile(original)
    if profile == V6:
        # Refuse an unavailable public ABI/original ops BEFORE reserve/S1.
        # Capture repeats the checks; this never creates a hook or readiness.
        from gpu_platform_agent.runtime_rm_export_private import _ops

        exported, _, _ = _ops(original)
        check(exported == compiled)
    original()
    check(Path("/sys/module/nvidia_uvm/version").read_text().strip() == "580.178.04")
    _loaded_profile(original)
    original()
    return dict(
        profile="gpu-platform-target-driver-compatibility/v1",
        observation_profile=profile,
        boot_id=boot_id,
        compiled_profile=compiled,
        UVM_driver_version="580.178.04",
        readonly=True,
        capture_ready=False,
        ALL_readability_verified=False,
        allocation_authority_verified=False,
        physical_release_verified=False,
        settlement_authorized=False,
        execution_enabled=False,
    )
