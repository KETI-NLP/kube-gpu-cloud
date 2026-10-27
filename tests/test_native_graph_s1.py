"""Original local S1/actor/SQLite, CPU import callbacks; NOT live GPU proof."""

# ruff: noqa: F811
import pytest
from gpu_platform_agent import rm_history_actor_port as actor
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_target_driver import V2
from test_joint_history_transport import coverage
from test_rm_native_graph import scenario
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

pytestmark = pytest.mark.parametrize("installed", [False, V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch):
    old, events, control, capture = original_sensor.__wrapped__(installed, monkeypatch)
    base = actor._JointTrace

    class Trace(base):
        def __init__(self, current, scope):
            super().__init__(current, scope)
            self.scope = scope
            self.baseline_coverage = coverage(m.contract.NATIVE_GRAPH_MODE)

        def seal(self):
            assert self.arm_attempted and not self.seal_attempted
            self.seal_attempted = True
            assert "read" in control["entry"] and "raw" not in control["entry"]
            self.call("seal")
            self.traces, self.raw = scenario(self.scope)
            if control["fault"] == "hole":
                frames = list(self.raw["frames"])
                broken = bytearray(frames[8])
                broken[8] = 11
                frames[8] = bytes(broken)
                self.raw["frames"] = tuple(frames)

        def sample(self):
            assert self.seal_attempted and not self.sample_attempted
            self.sample_attempted = True
            self.call("sample")
            control["after_read"]()
            return self.raw, coverage(m.contract.NATIVE_GRAPH_MODE)

        def final_links(self):
            self.call("links", False)
            return coverage(m.contract.NATIVE_GRAPH_MODE)

    monkeypatch.setattr(m, "_NativeGraphCapture", Trace)
    monkeypatch.setattr(actor, "_NativeGraphCapture", Trace)
    s = m.OriginalRMHistoryCapture(capture, profile=m.NATIVE_GRAPH_PROFILE)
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
    original = m.native_graph.decode
    checked = []

    def decode(*args, **kw):
        assert "raw" in s.recorder._entry(s.MODE)
        checked.append(True)
        return original(*args, **kw)

    monkeypatch.setattr(m.native_graph, "decode", decode)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    observed = s.last_native_graph
    assert len(observed.resources) == 5 and all(
        r.native_release_observed for r in observed.resources
    )
    assert not observed.backing_identity_verified and not observed.process_birth_verified
    assert_same_retained_retry(sensor, raw)
    assert checked == [True]
    assert s.last_native_graph == observed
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
