"""Real original S1/SQLite/threads; fake kernel/native scalar producer only."""

# ruff: noqa: F811
import json
import struct
import threading

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_history_actor_port as actor_port
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_observation import OriginalGSPObservationPublisher
from gpu_platform_evidence import gsp_observation
from gpu_platform_evidence.runtime_target_driver import V2
from test_gsp_queue_incarnation import Scenario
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
    return joint_coverage(m.contract.QUEUE_INCARNATION_MODE)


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
            if control["fault"] == "transition":
                self.vm.trigger_transition = True
            if control.get("observed_birth"):
                self.vm.birth()
            self.scenario.run()
            if control["fault"] == "hole":
                self.vm.put(self.vm.RECORDS, 0)

        def sample(self):
            assert self.seal_attempted and not self.sample_attempted
            self.sample_attempted = True
            self.call("sample")
            result = self.vm.queue_projection(), coverage()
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

    monkeypatch.setattr(m, "_IncarnationTrace", Trace)
    monkeypatch.setattr(actor_port, "_IncarnationTrace", Trace)
    monkeypatch.setattr(m, "_context", lambda boot, current, **_: (current, 1, 1))
    monkeypatch.setattr(m, "_compiled_profile", lambda current: current())
    monkeypatch.setattr(actor_port, "_compiled_profile", lambda current: current())
    s = m.OriginalRMHistoryCapture(capture, profile=m.QUEUE_INCARNATION_PROFILE)
    capture.rm_history = capture.rm_history_pin = s
    return s, events, control, capture


def test_original_S1_queue_ids_Raw_commit_before_interpretation_and_retry_no_resample(
    sensor, monkeypatch, tmp_path
):
    s = start(sensor)
    decode = m.incarnation.decode
    seen = []

    def checked(*args, **kwargs):
        raw = s.recorder._entry(s.MODE)["raw"]
        assert raw["mode"] == m.contract.QUEUE_INCARNATION_MODE and len(raw["frames"]) == 9
        seen.append(raw)
        return decode(*args, **kwargs)

    monkeypatch.setattr(m.incarnation, "decode", checked)
    value = s.retain(expected_head=s.recorder.journal.state()["head"])
    assert s.last_incarnation is not None and len(s.last_incarnation.unresolved) == 36
    assert s.last_incarnation.qualified_recognition is None
    assert len(s.last_queues.bindings) == 24 and not s.last_queues.lifetimes.unresolved
    assert (
        s.last_recognition is s.last_queues.recognition
        and s.last_rpc_lifetimes is s.last_queues.lifetimes
    )
    before = list(sensor[1])
    assert s.retain(expected_head="0" * 64) == value and sensor[1] == before and len(seen) == 2
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
    box = box_for((s.recorder,), tmp_path)
    try:
        publisher = OriginalGSPObservationPublisher(s.recorder, box)
        assert publisher.copy()["retained"] == 28
        rows = [json.loads(raw) for (raw,) in box.c.execute("SELECT raw FROM batches ORDER BY seq")]
        assert gsp_observation.prefix(rows, box.registered)["raw"] == value
        assert s.recorder._entry(s.MODE)["cleanup"]["resources_closed"]
    finally:
        box.close()


def test_global_transition_Raw_commit_then_Gap_never_quiet_retry(sensor):
    from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected

    s = start(sensor)
    sensor[2]["fault"] = "transition"
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["raw"]["mode"] == m.contract.QUEUE_INCARNATION_MODE
    assert struct.unpack_from("<Q", bytes.fromhex(entry["raw"]["frames"][6]), 24)[0] > 0
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    assert s.last_queues is None and s.closed and s.close_result


def test_positive_storage_birth_is_decoded_only_after_original_Raw_commit_without_authority(sensor):
    sensor[2]["observed_birth"] = True
    s = start(sensor)
    value = s.retain(expected_head=s.recorder.journal.state()["head"])
    assert s.recorder._entry(s.MODE)["raw"] == value
    result = s.last_incarnation
    assert not result.unresolved and len(result.events) == 3
    assert len(result.qualified_recognition.matched_pairs) == 12
    assert not result.physical_authority and not result.accounting_eligible
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
