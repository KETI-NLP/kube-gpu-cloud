"""Same original local S1/actor/CAS tests, explicit large profile, TEST native IO."""

# ruff: noqa: F401
import pytest
from gpu_platform_evidence.runtime_target_driver import V2
from test_task_lineage_s1 import (
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    native_os,
    native_setup,
    prepared,
    sensor,
    setup,
    target,
    test_original_import_binding_decode_only_after_S1_COMMIT_and_identical_retry,
    test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox,
    test_partial_safe_binding_Raw_or_failed_read_intent_retained_and_never_resampled,
    test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup,
    test_stale_CAS_cannot_consume_Read_seal_or_close_live_history,
)

pytestmark = [
    pytest.mark.parametrize("installed", [False, V2], indirect=True),
    pytest.mark.parametrize("sensor", [True], indirect=True),
]
