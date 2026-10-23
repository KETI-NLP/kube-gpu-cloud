"""LOCAL original S1/COMMIT, synthetic joint VMA; never actual GPU evidence."""

# ruff: noqa: F401,F811
import pytest
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent import runtime_rm_user_tasks as selection
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_JOINT_MODE
from test_runtime_gpu_process_observation import invoke
from test_runtime_user_task_window import (
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    linked,
    native_os,
    native_setup,
    prepared,
    setup,
    target,
    window,
)

pytestmark = [
    pytest.mark.parametrize("window", [VMA_JOINT_MODE], indirect=True),
    pytest.mark.parametrize("installed", [False, True], indirect=True),
]


@pytest.mark.parametrize("lose_holder", [False, True])
def test_original_COMMIT_precedes_joint_user_view_and_holder_loss_keeps_Raw(
    window, monkeypatch, lose_holder
):
    original = history._VMACapture.boundary
    monkeypatch.setattr(
        history._VMACapture,
        "boundary",
        lambda self, **kw: original(self, **kw) | dict(native_calls=0, native_clock=0),
    )
    s, h = window, window["history"]
    assert invoke(s, "create")["native_invoked"]
    assert invoke(s, "start")["native_invoked"]
    select = selection.select
    seen = []

    def selected(*args, **kwargs):
        assert "raw" in h.recorder._entry(h.MODE)
        value = select(*args, **kwargs)
        observed = h.last_vma_custody
        assert type(value) is selection.JointVMAUserView
        assert value.mmap_unresolved is observed.mmaps.unresolved
        assert value.joint_unresolved is observed.joint.joint_unresolved
        assert value.vma_observations[0].original is observed.mmaps.attempts[0]
        assert value.vma_observations[-1].original is observed.joint.retirements[0]
        assert not value.physical_authority and not value.accounting_eligible
        seen.append(value)
        if lose_holder:
            s["port"]["live"] = False
        return value

    monkeypatch.setattr(selection, "select", selected)
    if lose_holder:
        with pytest.raises(GSPRawRejected):
            h.retain(expected_head=h.recorder.journal.state()["head"])
        entry = h.recorder._entry(h.MODE)
        assert seen and h.last_user_task_view is None
        assert "raw" in entry and entry["end"]["reason"] == "Gap"
    else:
        raw = h.retain(expected_head=h.recorder.journal.state()["head"])
        value = h.last_user_task_view
        assert seen == [value]
        s["port"]["live"] = False
        assert h.retain(expected_head="0" * 64) == raw and h.last_user_task_view is value
