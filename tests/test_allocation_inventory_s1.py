"""Original S1/actor/SQLite, CPU native producer; NOT actual cluster authority."""

# ruff: noqa: F811
import json

import pytest
from gpu_platform_agent import rm_history_actor_port as actor
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_observation import OriginalGSPObservationPublisher
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence import gsp_observation
from gpu_platform_evidence.runtime_target_driver import V2
from test_joint_history_transport import coverage
from test_rm_allocation_inventory import VM, memory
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
from test_runtime_joint_history_capture import sensor as original_sensor
from test_runtime_rm_history_capture import (  # noqa: F401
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
            self.vm = VM(scope)
            self.baseline_coverage = coverage(m.contract.ALLOCATION_INVENTORY_MODE)

        def seal(self):
            assert self.arm_attempted and not self.seal_attempted
            self.seal_attempted = True
            assert "read" in control["entry"] and "raw" not in control["entry"]
            self.call("seal")
            self.vm.parents()
            self.vm.pair(memory(), command=0x27)
            self.vm.close_root()
            assert self.vm.seal() == 1
            if control["fault"] == "hole":
                self.vm.put(self.vm.DESCRIPTORS + 2 * 64 + 56, 1)

        def sample(self):
            assert self.seal_attempted and not self.sample_attempted
            self.sample_attempted = True
            self.call("sample")
            value = self.vm.projection(), coverage(m.contract.ALLOCATION_INVENTORY_MODE)
            control["after_read"]()
            return value

        def final_links(self):
            self.call("links", False)
            return coverage(m.contract.ALLOCATION_INVENTORY_MODE)

    monkeypatch.setattr(m, "_AllocationTrace", Trace)
    monkeypatch.setattr(actor, "_AllocationTrace", Trace)
    s = m.OriginalRMHistoryCapture(capture, profile=m.ALLOCATION_INVENTORY_PROFILE)
    capture.rm_history = capture.rm_history_pin = s
    append = capture.authority.journal.append

    def committed(kind, *args):
        value = append(kind, *args)
        control["entry"] = s.recorder._entry(s.MODE)
        return value

    monkeypatch.setattr(capture.authority.journal, "append", committed)
    return s, events, control, capture


def test_original_Raw_commit_before_descriptor_decode_exact_retry_and_existing_ACK(
    sensor, monkeypatch, tmp_path
):
    s = start(sensor)
    decode = m.allocation_inventory.decode
    checked = []

    def after_commit(*args, **kwargs):
        assert "raw" in s.recorder._entry(s.MODE)
        checked.append(s.recorder.journal.state()["head"])
        return decode(*args, **kwargs)

    monkeypatch.setattr(m.allocation_inventory, "decode", after_commit)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    assert len(s.last_allocation_inventory.descriptors) == 1
    d = s.last_allocation_inventory.descriptors[0]
    assert d.reference_generation is not None and d.after.limit == 16383
    obligations = s.last_allocation_inventory.backing_obligations
    assert len(obligations) == 1 and obligations[0].descriptor_invocation == d.invocation
    assert obligations[0].observed_references_at(8) == ()
    assert "external-backing-identity-unresolved" in obligations[0].unresolved
    assert not s.last_allocation_inventory.physical_authority
    before = list(sensor[1])
    assert s.retain(expected_head="0" * 64) == raw and sensor[1] == before
    assert checked[0] == checked[1]
    assert s.last_allocation_inventory.backing_obligations == obligations
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
    box = box_for((s.recorder,), tmp_path)
    try:
        pub = OriginalGSPObservationPublisher(s.recorder, box)
        copied = pub.copy()
        rows = [json.loads(r) for (r,) in box.c.execute("SELECT raw FROM batches ORDER BY seq")]
        assert gsp_observation.prefix(rows, box.registered)["raw"] == raw
        assert pub.copy() == copied and not copied["physical_authority"]
    finally:
        box.close()


@pytest.mark.parametrize("fault", ["hole", "sample"])
def test_descriptor_failure_never_reinstalls_or_resamples_and_preserves_Raw_or_intent(
    sensor, fault
):
    s = start(sensor)
    sensor[2]["fault"] = fault
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert "raw" in entry if fault == "hole" else "read" in entry
    assert ("raw" in entry) == (fault == "hole")
    assert entry["end"]["reason"] == ("Gap" if fault == "hole" else "ReadFailed")
    assert entry["cleanup"]["resources_closed"]
