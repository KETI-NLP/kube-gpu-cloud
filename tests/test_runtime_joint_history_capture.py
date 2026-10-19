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
from test_joint_history_transport import coverage
from test_rm_gsp_call_copies import VM as JointVM
from test_rm_gsp_call_copies import observed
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
            self.vm = JointVM()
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
            observed(self.vm)
            if control["fault"] == "hole":
                self.vm.put(self.vm.RECORDS, 0)

        def sample(self):
            assert self.seal_attempted and not self.sample_attempted
            self.sample_attempted = True
            self.call("sample")
            result = self.vm.projection(), coverage()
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

    monkeypatch.setattr(m, "_JointTrace", Trace)
    monkeypatch.setattr(actor_port, "_JointTrace", Trace)
    monkeypatch.setattr(m, "_context", lambda boot, current, **_: (current, 1, 1))
    monkeypatch.setattr(m, "_compiled_profile", lambda current: current())
    monkeypatch.setattr(actor_port, "_compiled_profile", lambda current: current())
    s = m.OriginalRMHistoryCapture(capture, profile=m.JOINT_PROFILE)
    capture.rm_history = capture.rm_history_pin = s
    return s, events, control, capture


def test_original_actor_S1_joint_Raw_committed_before_decode_and_same_retry_no_grants(
    sensor, monkeypatch, tmp_path
):
    s = start(sensor)
    original = m.joint.decode
    calls = []

    def decode(*args, **kwargs):
        assert "raw" in s.recorder._entry(s.MODE)
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(m.joint, "decode", decode)
    value = s.recorder.capture.retain_rm_history(expected_head=s.recorder.journal.state()["head"])
    assert value["mode"] == s.MODE == "rm-gsp-call-copies"
    assert tuple(len(bytes.fromhex(f)) for f in value["frames"]) == (208, 32768, 36864)
    assert len(s.last_diagnostic.calls) == len(s.last_diagnostic.copies) == 1
    assert s.last_diagnostic.copies[0].invocation == s.last_diagnostic.calls[0].token
    assert (
        not s.last_diagnostic.original_source_authenticated
        and not s.last_diagnostic.physical_authority
    )
    assert not s.last_diagnostic.queue_lifetime_proven and not s.last_diagnostic.accounting_eligible
    assert s.last_resource_inventory is not None
    inventory = s.last_resource_inventory.record()
    assert inventory["capture_epoch"] == s.scope.capture_epoch
    assert not inventory["backend_qualified"] and inventory["blockers"]
    assert "references" not in value and "backend_qualified" not in value
    before = list(sensor[1])
    assert s.retain(expected_head="0" * 64) == value and sensor[1] == before and len(calls) == 2
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Planned" and entry["cleanup"]["resources_closed"]
    if s.threaded:
        assert {tid for _, tid in sensor[1]} == {s.actor.thread.native_id}
    box = box_for((s.recorder,), tmp_path)
    try:
        publisher = OriginalGSPObservationPublisher(s.recorder, box)
        result = publisher.copy()
        assert result["retained"] == 23 and not result["physical_authority"]
        rows = [json.loads(raw) for (raw,) in box.c.execute("SELECT raw FROM batches ORDER BY seq")]
        assert gsp_observation.prefix(rows, box.registered)["raw"] == value
        before = list(sensor[1])
        assert publisher.copy() == result and sensor[1] == before
    finally:
        box.close()


def test_reference_inventory_only_after_original_Raw_COMMIT_and_retry_has_no_new_effects(
    sensor, monkeypatch
):
    s = start(sensor)
    original = m.ownership.replay
    calls = []

    def rebuild(*args):
        entry = s.recorder._entry(s.MODE)
        assert "raw" in entry and "read" in entry
        assert s.last_diagnostic is args[0]
        calls.append(s.recorder.journal.state()["head"])
        return original(*args)

    monkeypatch.setattr(m.ownership, "replay", rebuild)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    inventory = s.last_resource_inventory.record()
    before = list(sensor[1])
    assert s.retain(expected_head="0" * 64) == raw
    assert calls[0] == calls[1] and len(calls) == 2
    assert s.last_resource_inventory.record() == inventory and sensor[1] == before


def test_reference_inventory_failure_preserves_committed_Raw_and_closes_original_Gap(
    sensor, monkeypatch
):
    s = start(sensor)

    def fail(*args):
        assert "raw" in s.recorder._entry(s.MODE)
        raise ValueError("TEST inventory failure after Raw")

    monkeypatch.setattr(m.ownership, "replay", fail)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert "raw" in entry and entry["end"]["reason"] == "Gap"
    assert entry["cleanup"]["resources_closed"] and s.last_resource_inventory is None


@pytest.mark.parametrize("field,value", [("profile", m.PROFILE), ("MODE", "rm-dispatch-history")])
def test_live_profile_or_mode_cannot_change_after_original_selection(sensor, field, value):
    s = start(sensor)
    setattr(s, field, value)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    # Restore only the TEST corruption so fixture can clean its own live actor.
    s.profile = s.profile_pin
    s.MODE = m.PROFILES[s.profile]
    s.close(reason="Gap", expected_head=s.recorder.journal.state()["head"])


def test_same_original_S1_through_API_archive_head_ACK_does_not_settle(sensor, h, tmp_path):
    import hashlib
    from uuid import uuid4

    from conftest import query
    from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
    from test_observation_archive_outbox import ArchiveRemote
    from test_observation_ingest import admin

    s = start(sensor)
    box = box_for((s.recorder,), tmp_path)
    token = "TEST-joint-observer-token"
    value = dict(
        project_id=h.project,
        registration=box.registered,
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        reason="TEST same original joint S1",
    )
    response = h.client.post("/api/v1/observation-sources", json=value, headers=admin(h))
    assert response.status_code == 200, response.text
    h.db.archive_store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    observer = box.private_key, box.registered, token, value
    try:
        native_raw = s.retain(expected_head=s.recorder.journal.state()["head"])
        s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
        before = {
            t: query(h, f"SELECT * FROM control.{t}")
            for t in ("ledger", "credit_holds", "reservations", "quota_buckets")
        }
        count = OriginalGSPObservationPublisher(s.recorder, box).copy()["retained"]
        assert (
            box.flush(ArchiveRemote(h, observer), verify_archives=True)["acknowledged"]
            == count
            == 23
        )
        rows = [
            json.loads(bytes(row["raw"]))
            for row in query(h, "SELECT raw FROM control.observation_batches ORDER BY sequence")
        ]
        assert gsp_observation.prefix(rows, box.registered)["raw"] == native_raw
        assert before == {t: query(h, f"SELECT * FROM control.{t}") for t in before}
    finally:
        box.close()
