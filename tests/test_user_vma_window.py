"""LOCAL held-user cut, original COMMIT, synthetic native VMA frames."""

# ruff: noqa: F401,F811
import pytest
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent import runtime_rm_user_tasks as selection
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_CUSTODY_MODE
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
    pytest.mark.parametrize("window", [VMA_CUSTODY_MODE], indirect=True),
    pytest.mark.parametrize("installed", [False, True], indirect=True),
]


@pytest.mark.parametrize("lose_holder", [False, True])
@pytest.mark.parametrize("pending", [False, True])
def test_original_user_backing_view_gets_same_VMA_objects_and_holder_loss_keeps_Raw(
    window, monkeypatch, lose_holder, pending
):
    import derived_user_window_fixtures as materials
    from test_rm_vma_custody_decode import material

    def raw_material(mode, scope=None):
        assert mode == VMA_CUSTODY_MODE
        return material(scope, pending=pending)

    monkeypatch.setattr(materials, "material", raw_material)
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

    def selected(*args, **kw):
        view = select(*args, **kw)
        assert type(view) is selection.VMAUserView and view.vma_observations
        assert view.vma_observations[0].original is h.last_vma_custody.mmaps.attempts[0]
        assert view.vma_observations[0].selected_root_observations[0] is view.root_observations[0]
        assert view.vma_mmap_unresolved is h.last_vma_custody.mmaps.unresolved
        assert view.vma_callback_unresolved is h.last_vma_custody.callbacks.unresolved
        if pending:
            assert any(
                reason == "callback-return-unobserved" for _, reason in view.vma_callback_unresolved
            )
        assert not view.physical_authority and not view.accounting_eligible
        seen.append(view)
        if lose_holder:
            s["port"]["live"] = False
        return view

    monkeypatch.setattr(selection, "select", selected)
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
        view = h.last_user_task_view
        s["port"]["live"] = False
        assert h.retain(expected_head="0" * 64) == raw and h.last_user_task_view is view
