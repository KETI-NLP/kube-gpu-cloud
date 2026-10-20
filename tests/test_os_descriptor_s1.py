"""LOCAL original S1; fresh TEST virtual request, not live backing identity."""

# ruff: noqa: F401,F811
import pytest
import test_task_page_s1 as prior
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_target_driver import V2
from test_rm_os_descriptor_routes import material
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
from test_runtime_rm_history_capture import start
from test_task_page_s1 import (
    test_commit_uncertainty_never_reinstalls_rearms_reseals_or_resamples,
    test_complete_Raw_and_both_tables_before_diagnosis_same_retry_no_new_user_view,
    test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox,
    test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup,
    test_stale_CAS_cannot_consume_Read_seal_or_close_live_history,
    test_task_identity_is_not_native_invocation_or_full_user_authority,
    test_unobserved_task_Raw_stays_same_original_Gap_not_a_new_genesis,
)

pytestmark = pytest.mark.parametrize("installed", [False, V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch):
    monkeypatch.setattr(prior, "material", material)
    return prior.sensor.__wrapped__(installed, monkeypatch)


def test_fixed_decoder_never_reopens_or_rewrites_an_original_closed_Gap(sensor, monkeypatch):
    s = start(sensor)
    decode = m.task_pages.decode

    def old_completeness(*args, **kw):
        raise DiagnosticError("rm-native-resource-chain")

    monkeypatch.setattr(m.task_pages, "decode", old_completeness)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    monkeypatch.setattr(m.task_pages, "decode", decode)
    frames = tuple(bytes.fromhex(f) for f in entry["raw"]["frames"])
    # A pure corrected replay is not permission to rewrite this closed S1.
    assert decode(
        dict(mode=s.MODE, frames=frames, status=entry["raw"]["status"]),
        s.scope,
        current=lambda: s.scope,
    ).lineage.files.buffers.graph.os_descriptors
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert sensor[1] == before and s.recorder._entry(s.MODE) == entry
