"""Real original S1/SQLite/threads; fake kernel/native scalar producer only."""

# ruff: noqa: F811
import json
import threading

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_history_actor_port as actor_port
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_observation import OriginalGSPObservationPublisher
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence import gsp_observation
from gpu_platform_evidence.runtime_target_driver import V2
from test_gsp_reply_recognition import Scenario
from test_joint_history_transport import coverage as joint_coverage
from test_runtime_gsp_observation import box_for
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
from test_runtime_rm_history_capture import (  # noqa: F401
    start,
    test_commit_uncertainty_never_reinstalls_rearms_reseals_or_resamples,
    test_missing_permission_cannot_prevent_owned_observer_FD_cleanup,
    test_native_failure_and_bad_semantics_preserve_Raw_or_intent_then_Gap_cleanup,
    test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox,
    test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup,
    test_stale_CAS_cannot_consume_Read_seal_or_close_live_history,
)

pytestmark = pytest.mark.parametrize("installed", [False, V2], indirect=True)


def coverage():
    return joint_coverage(m.contract.RECOGNITION_MODE)


@pytest.fixture
def sensor(installed, monkeypatch):
    capture, setup, counters = installed
    setup[2].allocate()
    events, control = [], dict(fault=None, after_read=lambda: None)
    append = capture.authority.journal.append

    def committed(kind, *args):
        if s.threaded:
            assert threading.get_native_id() != s.actor.thread.native_id
        result = append(kind, *args)
        control["entry"] = s.recorder._entry(s.MODE)
        return result

    monkeypatch.setattr(capture.authority.journal, "append", committed)

    class Trace:
        def __init__(self, current, scope):
            self.current, self.scope = current, scope
            self.tid = threading.get_native_id()
            self.baseline_coverage = coverage()
            self.close_result = None
            self.arm_attempted = self.seal_attempted = self.sample_attempted = False
            self.scenario = Scenario()
            self.vm = self.scenario.vm
            self.vm.scope = scope
            self.vm.write(self.vm.STATE, windows.initial_state(scope))
            self.vm.put(self.vm.STATE + 8, 1)
            self.vm.group = scope.group_id
            events.append(("construct", self.tid))

        def call(self, name, authorize=True):
            assert self.tid == threading.get_native_id()
            if authorize:
                self.current()
            events.append((name, self.tid))
            if control["fault"] == name:
                raise OSError("TEST native failure")

        def __enter__(self):
            entry = control["entry"]
            assert "begin" in entry and "ready" not in entry
            self.call("install")
            return self

        def arm(self):
            assert not self.arm_attempted
            self.arm_attempted = True
            entry = control["entry"]
            assert "ready" in entry and "read" not in entry
            self.call("arm")

        def seal(self):
            assert self.arm_attempted and not self.seal_attempted
            self.seal_attempted = True
            entry = control["entry"]
            assert "read" in entry and "raw" not in entry
            self.call("seal")
            self.scenario.run()
            if control["fault"] == "hole":
                self.vm.put(self.vm.RECORDS, 0)

        def sample(self):
            assert self.seal_attempted and not self.sample_attempted
            self.sample_attempted = True
            self.call("sample")
            result = self.vm.recognized_projection(), coverage()
            control["after_read"]()
            return result

        def final_links(self):
            self.call("links", False)
            return coverage()

        def close(self):
            assert self.close_result is None
            self.close_result = False
            self.call("close", False)
            self.close_result = True

    monkeypatch.setattr(m, "_RecognitionTrace", Trace)
    monkeypatch.setattr(actor_port, "_RecognitionTrace", Trace)
    monkeypatch.setattr(m, "_context", lambda boot, current, **_: (current, 1, 1))
    monkeypatch.setattr(m, "_compiled_profile", lambda current: current())
    monkeypatch.setattr(actor_port, "_compiled_profile", lambda current: current())
    s = m.OriginalRMHistoryCapture(capture, profile=m.RECOGNITION_PROFILE)
    capture.rm_history = capture.rm_history_pin = s
    return s, events, control, capture


def test_original_Raw_before_recognition_same_retry_and_real_outbox_no_shadow_state(
    sensor, monkeypatch, tmp_path
):
    s = start(sensor)
    decode = m.recognition.decode
    seen = []

    def checked(*args, **kwargs):
        raw = s.recorder._entry(s.MODE)["raw"]
        assert raw["current_after_read"] and len(raw["frames"]) == 4
        seen.append(raw)
        return decode(*args, **kwargs)

    monkeypatch.setattr(m.recognition, "decode", checked)
    value = s.recorder.capture.retain_rm_history(expected_head=s.recorder.journal.state()["head"])
    assert value["mode"] == s.MODE == m.contract.RECOGNITION_MODE == m.recognition.MODE
    assert tuple(len(bytes.fromhex(f)) for f in value["frames"]) == (208, 32768, 36864, 8256)
    assert len(s.last_recognition.matched_pairs) == 12 and not s.last_recognition.unresolved
    assert s.last_diagnostic is s.last_recognition.native
    assert s.last_rpc_lifetimes.observed_rpc_lifetimes_closed
    assert not any(
        getattr(s.last_recognition, f.name)
        for f in s.last_recognition.__dataclass_fields__.values()
        if not f.init
    )
    before = list(sensor[1])
    assert s.retain(expected_head="0" * 64) == value and sensor[1] == before
    assert len(seen) == 2 and seen[0] == seen[1]
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Planned" and entry["cleanup"]["resources_closed"]
    if s.threaded:
        assert {tid for _, tid in sensor[1]} == {s.actor.thread.native_id}
    box = box_for((s.recorder,), tmp_path)
    try:
        publisher = OriginalGSPObservationPublisher(s.recorder, box)
        result = publisher.copy()
        assert result["retained"] == 25 and not result["physical_authority"]
        rows = [json.loads(raw) for (raw,) in box.c.execute("SELECT raw FROM batches ORDER BY seq")]
        assert gsp_observation.prefix(rows, box.registered)["raw"] == value
        before = list(sensor[1])
        assert publisher.copy() == result and sensor[1] == before
    finally:
        box.close()


@pytest.mark.parametrize("fault", ["decoder-exception", "recognition-hole"])
def test_recognition_failure_never_removes_original_Raw_or_resamples(sensor, monkeypatch, fault):
    s = start(sensor)
    decode = m.recognition.decode

    def checked(projection, *args, **kwargs):
        assert "raw" in s.recorder._entry(s.MODE)
        if fault == "decoder-exception":
            raise OSError("TEST private recognition interpretation failure")
        # Corrupt only the TEST copied projection AFTER original raw commit.
        damaged = bytearray(projection["frames"][3])
        damaged[64 + 56] = 0
        projection["frames"] = (*projection["frames"][:3], bytes(damaged))
        return decode(projection, *args, **kwargs)

    monkeypatch.setattr(m.recognition, "decode", checked)
    with pytest.raises(GSPRawRejected, match="^OriginalGSPRawRejected$"):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert "raw" in entry and entry["end"]["reason"] == "Gap"
    assert entry["cleanup"]["resources_closed"] and s.last_recognition is None
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert sensor[1] == before and [e for e, _ in before].count("sample") == 1


@pytest.mark.parametrize(
    "field,value", [("profile", m.JOINT_PROFILE), ("MODE", m.contract.JOINT_MODE)]
)
def test_original_profile_and_mode_cannot_be_relabelled_after_start(sensor, field, value):
    s = start(sensor)
    setattr(s, field, value)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    s.profile = s.profile_pin
    s.MODE = m.PROFILES[s.profile]
    s.close(reason="Gap", expected_head=s.recorder.journal.state()["head"])
