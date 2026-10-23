"""Trusted operator's owned CPU VMA exercise under an existing observer.

No source/key/capture/arm/seal/sign/COMMIT, new hook, GPU engine or authority.
The original observer must separately prove post-arm task/file birth and Raw.
Explicit clone=True qualifies a single-threaded owned fork alias, NOT a fork
of the original observer actor or a replacement for its source/S1 custody.
"""

from gpu_platform_agent.runtime_rm_cleanup_probe import _context, check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile, _loaded_profile
from gpu_platform_agent.runtime_rm_user_mapping import OwnRMUserMapping


def probe(*, boot_id, gpu_uuid, current, clone=False):
    check(type(clone) is bool)
    if clone:
        from gpu_platform_agent.runtime_rm_vma_clone import preflight

        preflight()  # Reject incompatible callers BEFORE any GPU mapping effects.
    original, _, _ = _context(boot_id, current, driver=True, thread_bound=True)
    _compiled_profile(original)

    def fresh():
        original()
        _loaded_profile(original)

    fresh()
    owned = OwnRMUserMapping(gpu_uuid, fresh)
    alias = None
    with owned:
        fresh()
        if clone:
            from gpu_platform_agent.runtime_rm_vma_clone import OwnedVMAClone

            alias = OwnedVMAClone(owned)
            with alias:
                fresh()
                owned.close()
                alias.parent_closed()
                fresh()
    fresh()
    result = owned.report()
    if alias is not None:
        result["clone"] = alias.report()
    return result
