"""Real LOCAL S1/holder, synthetic native Root/kernel. No physical authority."""

# ruff: noqa: F401,F811
import pytest
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent import runtime_rm_user_tasks as selection
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_gsp_diagnostic import ROOT_FREE_MODE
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
    pytest.mark.parametrize("window", [ROOT_FREE_MODE], indirect=True),
    pytest.mark.parametrize("installed", [False, True], indirect=True),
]


def initial_cut(monkeypatch):
    original = history._RootFreeCapture.boundary

    def before_user_work(self, **kwargs):
        # Synthetic NEW original counter cut before Create, never edit a
        # committed S1/window or a production gate. Native Root happens later.
        value = original(self, **kwargs)
        return value | dict(native_calls=0, native_clock=0)

    monkeypatch.setattr(history._RootFreeCapture, "boundary", before_user_work)


def test_same_COMMIT_after_cut_Root_selected_then_known_view_survives_exit(window, monkeypatch):
    initial_cut(monkeypatch)
    s, h = window, window["history"]
    assert invoke(s, "create")["native_invoked"]
    assert invoke(s, "start")["native_invoked"]
    raw = h.retain(expected_head=h.recorder.journal.state()["head"])
    view = h.last_user_task_view
    assert type(view) is selection.RootUserView and len(view.root_observations) == 1
    assert view.root_observations[0] is h.last_root_free.roots[0]
    assert view.root_observations[0].invocation in view.invocations
    assert not view.physical_authority and not view.accounting_eligible
    old_root = view.root_observations[0]
    s["port"]["live"] = False
    assert h.retain(expected_head="0" * 64) == raw and h.last_user_task_view is view
    assert view.root_observations[0] is old_root


def test_holder_loss_after_Root_selection_keeps_COMMIT_Gap_but_no_new_user_view(
    window, monkeypatch
):
    initial_cut(monkeypatch)
    s, h = window, window["history"]
    assert invoke(s, "create")["native_invoked"]
    assert invoke(s, "start")["native_invoked"]
    original = selection.select
    seen = []

    def lose_holder(*args, **kwargs):
        view = original(*args, **kwargs)
        assert view.root_observations
        seen.append(view)
        s["port"]["live"] = False
        return view

    monkeypatch.setattr(selection, "select", lose_holder)
    with pytest.raises(GSPRawRejected):
        h.retain(expected_head=h.recorder.journal.state()["head"])
    entry = h.recorder._entry(h.MODE)
    assert seen and h.last_user_task_view is None and "raw" in entry
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    assert not h.recorder.journal.state()["release_verified"]


@pytest.mark.parametrize("fault", ["holder", "cut", "boundary"])
def test_new_Start_never_reconstructs_Root_user_scope_after_original_binding_loss(window, fault):
    from test_runtime_user_task_window import (
        test_new_Start_rechecks_original_holder_and_window_without_new_adoption,
    )

    test_new_Start_rechecks_original_holder_and_window_without_new_adoption(window, fault)


@pytest.mark.parametrize("lose_after_selection", [False, True])
def test_same_COMMIT_backing_aliases_keep_original_holder_and_Gap_boundaries(
    window, monkeypatch, lose_after_selection
):
    import derived_user_window_fixtures as materials
    from test_user_backing_selection import material

    initial_cut(monkeypatch)
    original_material = materials.material
    monkeypatch.setattr(
        materials,
        "material",
        lambda mode, scope: (
            material(scope) if mode == ROOT_FREE_MODE else original_material(mode, scope)
        ),
    )
    s, h = window, window["history"]
    assert invoke(s, "create")["native_invoked"]
    assert invoke(s, "start")["native_invoked"]
    original = selection.select
    seen = []

    def selected(*args, **kwargs):
        view = original(*args, **kwargs)
        (linked,) = view.backing_observations
        assert len(linked.references) == 3
        assert [r.invocation_selected for r in linked.references] == [True, False, True]
        assert (
            linked.obligation
            is h.last_root_free.original.original.original.original.allocations.backing_obligations[
                0
            ]
        )
        seen.append(view)
        if lose_after_selection:
            s["port"]["live"] = False
        return view

    monkeypatch.setattr(selection, "select", selected)
    if lose_after_selection:
        with pytest.raises(GSPRawRejected):
            h.retain(expected_head=h.recorder.journal.state()["head"])
        entry = h.recorder._entry(h.MODE)
        assert seen and h.last_user_task_view is None and "raw" in entry
        assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
        assert not h.recorder.journal.state()["release_verified"]
    else:
        raw = h.retain(expected_head=h.recorder.journal.state()["head"])
        assert seen == [h.last_user_task_view]
        s["port"]["live"] = False
        assert h.retain(expected_head="0" * 64) == raw and h.last_user_task_view is seen[0]


@pytest.mark.parametrize("lose_after_selection", [False, True])
def test_same_COMMIT_callback_graph_preserves_original_backings_holder_and_Gap(
    window, monkeypatch, lose_after_selection
):
    import test_user_backing_selection as backings
    from test_user_resource_selection import material

    monkeypatch.setattr(backings, "material", material)
    original = selection.select
    seen = []

    def observe(*args, **kwargs):
        view = original(*args, **kwargs)
        (linked,) = view.backing_observations
        assert {row.kind for row in linked.resources} == {
            "system-pages",
            "contiguous-pages",
            "import",
            "SGT",
            "DMA",
        }
        original_graph = args[0].files.buffers.graph
        assert all(
            link.original is row
            for link, row in zip(view.resource_observations, original_graph.resources, strict=True)
        )
        assert any(link.native_invocation_selected is None for link in view.resource_observations)
        assert not view.physical_authority and not linked.backing_identity_verified
        seen.append(view)
        return view

    monkeypatch.setattr(selection, "select", observe)
    test_same_COMMIT_backing_aliases_keep_original_holder_and_Gap_boundaries(
        window, monkeypatch, lose_after_selection
    )
    assert len(seen) == 1


@pytest.mark.parametrize("lose_after_selection", [False, True])
def test_same_COMMIT_import_lifetimes_keep_original_records_holder_and_Gap(
    window, monkeypatch, lose_after_selection
):
    import test_user_resource_selection as resources
    from test_user_import_links import material

    monkeypatch.setattr(resources, "material", material)
    original = selection.select
    seen = []

    def observe(*args, **kwargs):
        view = original(*args, **kwargs)
        (link,) = view.import_observations
        assert link.lifetime is not None
        assert link.original is args[0].imports[0]
        assert link.lifetime.file is args[0].files.files[0]
        assert link.lifetime.exporter is args[0].files.buffers.buffers[0]
        assert view.backing_observations[0].import_observations == (link,)
        assert not link.complete_FD_VMA_history and not view.accounting_eligible
        seen.append(view)
        return view

    monkeypatch.setattr(selection, "select", observe)
    test_same_COMMIT_callback_graph_preserves_original_backings_holder_and_Gap(
        window, monkeypatch, lose_after_selection
    )
    assert len(seen) == 1
