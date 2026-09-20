"""Checkpoint compiler bindings only; no file/cluster operations."""

from gpu_platform_contracts.planning import DraftError
from gpu_platform_sdk.user_checkpoint import canonical, digest, validate_pair


def checkpoint_environment(spec, binding, rank):
    ref = next(r for r in spec.storage_refs if r.storage_id == spec.checkpoint.storage_id)
    env = [
        {"name": "GPU_PLATFORM_CHECKPOINT_PROFILE", "value": "user-checkpoint-v1"},
        {"name": "GPU_PLATFORM_CHECKPOINT_ROOT", "value": ref.mount_path},
        {"name": "GPU_PLATFORM_CHECKPOINT_STORAGE_ID", "value": str(ref.storage_id)},
    ]
    restore = binding.checkpoint_restore
    if restore:
        try:
            if set(restore) != {"manifests", "storage", "configuration_sha256", "revision_sha256"}:
                raise ValueError()
            manifests = validate_pair(restore["manifests"])
            storage = [
                r.model_dump(mode="json") for r in binding.storage if r.storage_id == ref.storage_id
            ]
            if (
                storage != restore["storage"]
                or manifests[rank]["storage_id"] != str(ref.storage_id)
                or manifests[rank]["attempt_id"] == str(binding.attempt_id)
            ):
                raise ValueError()
            env += [
                {
                    "name": "GPU_PLATFORM_RESTORE_MANIFEST",
                    "value": canonical(manifests[rank]).decode(),
                },
                {"name": "GPU_PLATFORM_RESTORE_SHA256", "value": digest(manifests[rank])},
            ]
        except (ValueError, KeyError, TypeError):
            raise DraftError("CheckpointRestoreMismatch", ("binding",)) from None
    return env
