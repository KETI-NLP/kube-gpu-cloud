"""Original local S1/actor/SQLite, CPU import callbacks; NOT live GPU proof."""

# ruff: noqa: F811
import pytest
from gpu_platform_agent import rm_history_actor_port as actor
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_target_driver import V2
from test_joint_history_transport import coverage
from test_runtime_gsp_raw import (  # noqa: F401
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
from test_runtime_rm_history_capture import (  # noqa: F401
    assert_same_retained_retry,
    start,
    test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox,
    test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup,
    test_stale_CAS_cannot_consume_Read_seal_or_close_live_history,
)
from test_task_lineage_program import material as lineage_material

pytestmark = pytest.mark.parametrize("installed", [False, V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch, request):
    old, events, control, capture = original_sensor.__wrapped__(installed, monkeypatch)
    base = actor._JointTrace
    large = getattr(request, "param", False)
    mode = m.contract.TASK_LINEAGE_LARGE_MODE if large else m.contract.TASK_LINEAGE_MODE
    material = lineage_material
    if large:
        from test_rm_large_task_lineage import material as large_material

        def material(scope):
            return large_material(scope, count=4)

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
            self.raw = material(self.scope)
            if control["fault"] == "hole":
                frames = list(self.raw["frames"])
                broken = bytearray(frames[19])
                broken[48] = 1
                frames[19] = bytes(broken)
                self.raw["frames"] = tuple(frames)

        def sample(self):
            assert self.seal_attempted and not self.sample_attempted
            self.sample_attempted = True
            self.call("sample")
            control["after_read"]()
            return self.raw, coverage(mode)

        def final_links(self):
            self.call("links", False)
            return coverage(mode)

    name = "_LargeTaskLineageCapture" if large else "_TaskLineageCapture"
    monkeypatch.setattr(m, name, Trace)
    monkeypatch.setattr(actor, name, Trace)
    profile = m.TASK_LINEAGE_LARGE_PROFILE if large else m.TASK_LINEAGE_PROFILE
    s = m.OriginalRMHistoryCapture(capture, profile=profile)
    capture.rm_history = capture.rm_history_pin = s
    append = capture.authority.journal.append

    def committed(kind, *args):
        value = append(kind, *args)
        control["entry"] = s.recorder._entry(s.MODE)
        return value

    monkeypatch.setattr(capture.authority.journal, "append", committed)
    return s, events, control, capture


def test_original_import_binding_decode_only_after_S1_COMMIT_and_identical_retry(
    sensor, monkeypatch
):
    s = start(sensor)
    original = m.task_lineage.decode
    checked = []

    def decode(*args, **kw):
        assert "raw" in s.recorder._entry(s.MODE)
        checked.append(True)
        return original(*args, **kw)

    monkeypatch.setattr(m.task_lineage, "decode", decode)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    observed = s.last_task_file_custody
    assert observed.imports[0].same_creator_task
    assert observed.births[0].task_generation == observed.imports[0].task_generation
    observed = observed.tasks
    assert len(observed.tasks) == 2 and len(observed.invocations) == 4
    assert all(i.task_generation == observed.tasks[1].generation for i in observed.invocations)
    assert not observed.user_process_bound and not s.last_task_file_custody.delegation_closed
    assert_same_retained_retry(sensor, raw)
    assert checked == [True]
    assert s.last_task_generations == observed
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


@pytest.mark.parametrize("fault", ["hole", "sample"])
def test_partial_safe_binding_Raw_or_failed_read_intent_retained_and_never_resampled(sensor, fault):
    s = start(sensor)
    sensor[2]["fault"] = fault
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert ("raw" in entry) == (fault == "hole")
    assert entry["end"]["reason"] == ("Gap" if fault == "hole" else "ReadFailed")
    assert entry["cleanup"]["resources_closed"]
