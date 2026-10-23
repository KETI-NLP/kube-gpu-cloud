"""Trusted operator's owned CPU VMA exercise under an existing observer.

No source/key/capture/arm/seal/sign/COMMIT, new hook, GPU engine or authority.
The original observer must separately prove post-arm task/file birth and Raw.
"""

from gpu_platform_agent.runtime_rm_cleanup_probe import _context
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile, _loaded_profile
from gpu_platform_agent.runtime_rm_user_mapping import OwnRMUserMapping


def probe(*, boot_id, gpu_uuid, current):
    original, _, _ = _context(boot_id, current, driver=True, thread_bound=True)
    _compiled_profile(original)

    def fresh():
        original()
        _loaded_profile(original)

    fresh()
    owned = OwnRMUserMapping(gpu_uuid, fresh)
    with owned:
        fresh()
    fresh()
    return owned.report()
