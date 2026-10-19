"""Same original LOCAL S1/actor; synthetic kernel bytes, not live product proof."""

# ruff: noqa: F401, F811
import struct

import pytest
from gpu_platform_agent import rm_history_actor_port as actor
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_target_driver import V2
from test_joint_history_transport import coverage
from test_rm_large_task_lineage import material as large_material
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
from test_runtime_joint_history_capture import sensor as original_sensor
from test_runtime_rm_history_capture import (
    start,
    test_commit_uncertainty_never_reinstalls_rearms_reseals_or_resamples,
    test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox,
    test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup,
    test_stale_CAS_cannot_consume_Read_seal_or_close_live_history,
)

pytestmark = pytest.mark.parametrize("installed", [False, V2], indirect=True)


def material(scope=None, *, errors=False):
    raw = large_material(scope, count=4)
    frames = list(raw["frames"])
    tables = []
    for index, count in ((3, 10), (4, 13)):
        table = bytearray(3072)
        if errors:
            header = bytearray(frames[index][:64])
            struct.pack_into("<Q", header, 48, count)
            frames[index] = bytes(header) * 2
            struct.pack_into("<3Q", table, 20 * 24, count, 0, 0)
        tables.append(bytes(table))
    return dict(raw, mode=m.contract.PAGE_GUARD_MODE, frames=(*frames, *tables))


@pytest.fixture
def sensor(installed, monkeypatch):
    old, events, control, capture = original_sensor.__wrapped__(installed, monkeypatch)
    base = actor._JointTrace
    mode = m.contract.PAGE_GUARD_MODE

    class Trace(base):
        def __init__(self, current, scope):
            super().__init__(current, scope)
            self.scope = scope
            self.baseline_coverage = coverage(mode)

        def seal(self):
            assert self.arm_attempted and not self.seal_attempted
            self.seal_attempted = True
            assert "read" in control["entry"] and "raw" not in control["entry"]
            self.call("seal")
            self.raw = material(self.scope, errors=control.get("page_errors", False))

        def sample(self):
            assert self.seal_attempted and not self.sample_attempted
            self.sample_attempted = True
            self.call("sample")
            control["after_read"]()
            return self.raw, coverage(mode)

        def final_links(self):
            self.call("links", False)
            return coverage(mode)

    monkeypatch.setattr(m, "_PageGuardS1Capture", Trace)
    monkeypatch.setattr(actor, "_PageGuardS1Capture", Trace)
    s = m.OriginalRMHistoryCapture(capture, profile=m.PAGE_GUARD_PROFILE)
    capture.rm_history = capture.rm_history_pin = s
    append = capture.authority.journal.append

    def committed(kind, *args):
        value = append(kind, *args)
        control["entry"] = s.recorder._entry(s.MODE)
        return value

    monkeypatch.setattr(capture.authority.journal, "append", committed)
    return s, events, control, capture


def test_complete_Raw_and_both_tables_before_diagnosis_same_retry_no_new_user_view(
    sensor, monkeypatch
):
    s = start(sensor)
    original = m.page_guards.diagnose_native
    calls = []

    def decode(*a, **kw):
        assert "raw" in s.recorder._entry(s.MODE)
        calls.append(1)
        return original(*a, **kw)

    monkeypatch.setattr(m.page_guards, "diagnose_native", decode)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    assert len(raw["frames"]) == 22
    assert s.last_page_guards["resources"][0]["errors_accounted"] == 0
    assert s.last_user_task_view is s.last_task_file_custody is None
    before = list(sensor[1])
    assert s.retain(expected_head="0" * 64) == raw and sensor[1] == before and len(calls) == 2
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


def test_missing_native_active_report_survives_same_original_Raw_then_sticky_Gap(
    sensor, monkeypatch
):
    s = start(sensor)
    sensor[2]["page_errors"] = True
    original = m.page_guards.diagnose_native

    def decode(*a, **kw):
        assert "raw" in s.recorder._entry(s.MODE)
        return original(*a, **kw)

    monkeypatch.setattr(m.page_guards, "diagnose_native", decode)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert len(entry["raw"]["frames"]) == 22
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    assert [r["sites"] for r in s.last_page_guards["resources"]] == [
        [dict(phase="create-entry", reason="native_active_missing", count=10)],
        [dict(phase="create-entry", reason="native_active_missing", count=13)],
    ]
    assert s.last_user_task_view is None
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head="0" * 64)
    assert sensor[1] == before and s.recorder._entry(s.MODE) == entry
