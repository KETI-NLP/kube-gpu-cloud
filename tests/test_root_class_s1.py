"""Same original LOCAL S1 with fresh TEST normalized root outputs."""

# ruff: noqa: F401,F811
import pytest
import test_os_descriptor_s1 as prior
import test_task_page_s1 as page
from gpu_platform_evidence.runtime_target_driver import V2
from test_os_descriptor_s1 import (
    test_commit_uncertainty_never_reinstalls_rearms_reseals_or_resamples,
    test_complete_Raw_and_both_tables_before_diagnosis_same_retry_no_new_user_view,
    test_fixed_decoder_never_reopens_or_rewrites_an_original_closed_Gap,
    test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox,
    test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup,
    test_stale_CAS_cannot_consume_Read_seal_or_close_live_history,
    test_task_identity_is_not_native_invocation_or_full_user_authority,
    test_unobserved_task_Raw_stays_same_original_Gap_not_a_new_genesis,
)
from test_rm_root_class_normalization import material
from test_runtime_gsp_raw import (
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
    setup,
    target,
)

pytestmark = pytest.mark.parametrize("installed", [False, V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch):
    monkeypatch.setattr(page, "material", material)
    return page.sensor.__wrapped__(installed, monkeypatch)
