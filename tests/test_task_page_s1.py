"""Original LOCAL S1/task-page union with TEST native bytes, not GPU proof."""

# ruff: noqa: F401,F811
import pytest
from gpu_platform_agent import rm_history_actor_port as actor
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_target_driver import V2
from test_page_guard_s1 import sensor as page_sensor
from test_page_guard_s1 import (
    test_complete_Raw_and_both_tables_before_diagnosis_same_retry_no_new_user_view,
)
from test_rm_task_page_origins import material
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
from test_runtime_rm_history_capture import (
    start,
    test_commit_uncertainty_never_reinstalls_rearms_reseals_or_resamples,
    test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox,
    test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup,
    test_stale_CAS_cannot_consume_Read_seal_or_close_live_history,
)

pytestmark = pytest.mark.parametrize("installed", [False, V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch):
    old, events, control, capture = page_sensor.__wrapped__(installed, monkeypatch)
    base = actor._PageGuardS1Capture

    class Trace(base):
        def seal(self):
            super().seal()
            self.raw = material(self.scope)
            if control["fault"] == "bad-task":
                fs = list(self.raw["frames"])
                fs[8] = fs[8][:4] + (1281 << 12 | 27).to_bytes(4, "little") + fs[8][8:]
                self.raw = dict(self.raw, frames=tuple(fs))

    monkeypatch.setattr(m, "_TaskPageOriginCapture", Trace)
    monkeypatch.setattr(actor, "_TaskPageOriginCapture", Trace)
    s = m.OriginalRMHistoryCapture(capture, profile=m.TASK_PAGE_PROFILE)
    capture.rm_history = capture.rm_history_pin = s
    append = capture.authority.journal.append

    def committed(kind, *args):
        value = append(kind, *args)
        control["entry"] = s.recorder._entry(s.MODE)
        return value

    monkeypatch.setattr(capture.authority.journal, "append", committed)
    return s, events, control, capture


def test_task_identity_is_not_native_invocation_or_full_user_authority(sensor):
    s = start(sensor)
    s.retain(expected_head=s.recorder.journal.state()["head"])
    result = s.last_task_pages
    page = result.lineage.files.buffers.graph.resources[0]
    assert page.task_generation == (s.scope.capture_epoch, 2) and page.invocation is None
    assert "native-invocation-not-observed" in page.unresolved
    assert (
        not result.user_process_bound
        and not result.physical_authority
        and not result.accounting_eligible
    )
    assert s.last_user_task_view is s.last_task_file_custody is None
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


def test_unobserved_task_Raw_stays_same_original_Gap_not_a_new_genesis(sensor):
    s = start(sensor)
    sensor[2]["fault"] = "bad-task"
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert (
        len(entry["raw"]["frames"]) == 22
        and entry["end"]["reason"] == "Gap"
        and entry["cleanup"]["resources_closed"]
    )
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head="0" * 64)
    assert sensor[1] == before and s.recorder._entry(s.MODE) == entry
