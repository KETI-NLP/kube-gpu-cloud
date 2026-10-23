"""LOCAL original S1/COMMIT and held-user port; all kernel inputs are TEST."""

# ruff: noqa: F401,F811
import pytest
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent import runtime_rm_user_tasks as users
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_CONTEXT_MODE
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
    pytest.mark.parametrize("window", [VMA_CONTEXT_MODE], indirect=True),
    pytest.mark.parametrize("installed", [False, True], indirect=True),
]


@pytest.mark.parametrize("lose_holder", [False, True])
def test_original_COMMIT_precedes_context_user_view_and_holder_loss_keeps_Raw(
    window, monkeypatch, lose_holder
):
    original = history._VMACapture.boundary
    monkeypatch.setattr(
        history._VMACapture,
        "boundary",
        lambda self, **kw: original(self, **kw) | dict(native_calls=0, native_clock=0),
    )
    s, h = window, window["history"]
    assert invoke(s, "create")["native_invoked"] and invoke(s, "start")["native_invoked"]
    select = users.select
    seen = []

    def selected(*args, **kwargs):
        assert "raw" in h.recorder._entry(h.MODE)
        view = select(*args, **kwargs)
        assert type(view) is users.MappingContextUserView
        assert view.mapping_contexts is h.last_vma_custody.mapping.original_contexts.attempts
        assert view.mapping_links is h.last_vma_custody.mapping.links
        assert len(view.mapping_ancestry) == len(view.vma_observations)
        assert all(
            a.original_observation is o
            for a, o in zip(view.mapping_ancestry, view.vma_observations, strict=True)
        )
        assert not any(a.physical_authority or a.accounting_eligible for a in view.mapping_ancestry)
        assert not view.physical_authority and not view.accounting_eligible
        seen.append(view)
        if lose_holder:
            s["port"]["live"] = False
        return view

    monkeypatch.setattr(users, "select", selected)
    if lose_holder:
        with pytest.raises(GSPRawRejected):
            h.retain(expected_head=h.recorder.journal.state()["head"])
        entry = h.recorder._entry(h.MODE)
        assert (
            seen
            and h.last_user_task_view is None
            and "raw" in entry
            and entry["end"]["reason"] == "Gap"
        )
    else:
        raw = h.retain(expected_head=h.recorder.journal.state()["head"])
        assert seen == [h.last_user_task_view]
        s["port"]["live"] = False
        assert h.retain(expected_head="0" * 64) == raw
