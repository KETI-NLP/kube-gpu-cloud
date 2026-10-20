"""Modeled PID-policy Raw through original LOCAL S1, still no GPU authority."""

# ruff: noqa: F401,F811
import pytest
import test_policy_copy_s1 as prior
from test_policy_copy_s1 import (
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
    test_commit_uncertainty_never_reinstalls_rearms_reseals_or_resamples,
    test_committed_policy_copy_does_not_publish_user_view_or_authority,
    test_complete_Raw_and_both_tables_before_diagnosis_same_retry_no_new_user_view,
    test_fixed_decoder_cannot_reopen_original_closed_S1_Gap,
    test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox,
    test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup,
    test_stale_CAS_cannot_consume_Read_seal_or_close_live_history,
    test_task_identity_is_not_native_invocation_or_full_user_authority,
    test_unobserved_task_Raw_stays_same_original_Gap_not_a_new_genesis,
)
from test_rm_inherited_policy import pid_material
from test_runtime_rm_history_capture import start

pytestmark = prior.pytestmark


@pytest.fixture(autouse=True)
def copied_PID_request(monkeypatch):
    monkeypatch.setattr(prior, "material", pid_material)


def test_same_original_COMMIT_keeps_known_policy_and_native_retirement_separate(sensor):
    s = start(sensor)
    s.retain(expected_head=s.recorder.journal.state()["head"])
    value = s.last_policy_copy
    assert value.policy_history.changes[0].after.entries == ((False, 1),)
    assert value.allocations.references.references[0][6] == 8
    assert value.original.lineage.tasks.allocations.references.references[0][6] is None
    assert not value.policy_history.cached_client_process_identity_verified
    assert not value.physical_authority and not value.accounting_eligible
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
