"""LOCAL original signed S1/Create/Start, synthetic kernel/OCI, never actual authority."""

# ruff: noqa: F401,F811
from copy import deepcopy

import pytest
import test_runtime_user_task_window as prior
from derived_user_window_fixtures import MATERIALS
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_task_process_window as contract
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
    pytest.mark.parametrize("window", sorted(MATERIALS), indirect=True),
    pytest.mark.parametrize("installed", [False, True], indirect=True),
]


@pytest.mark.parametrize("fault", ["holder", "cut", "boundary"])
def test_derived_Start_rechecks_original_holder_cut_and_live_boundary(window, fault):
    prior.test_new_Start_rechecks_original_holder_and_window_without_new_adoption(window, fault)


@pytest.mark.parametrize("committed", [False, True, "omitted"])
def test_derived_Create_commit_loss_never_reexecutes_or_synthesizes_a_new_cut(
    window, monkeypatch, committed
):
    prior.test_uncertain_window_publication_never_reexecutes_Create(window, monkeypatch, committed)


def test_first_view_after_lost_original_live_holder_keeps_Raw_but_never_adopts_exit_or_replacement(
    window,
):
    prior.test_user_exit_after_Raw_read_preserves_original_bytes_but_no_user_view(window)


def test_every_derived_mode_commits_original_user_cut_before_Start_then_Raw_before_user_view(
    window,
):
    s = window
    assert invoke(s, "create")["native_invoked"]
    h = s["history"]
    state = h.recorder.journal.state()
    cut = state["gpu_driver_process"]["task_window"]
    from gpu_platform_evidence import runtime_gpu_process_observation as process

    assert state["operations"]["create"]["process_observation_profile"] == process.DERIVED_PROFILE
    assert state["gpu_driver_process"]["profile"] == process.DERIVED_PROFILE
    contract.before_create(cut, state["gsp_diagnostics"])
    assert cut["mode"] == h.MODE and cut["profile"] == contract.DERIVED_LINEAGE_PROFILE
    assert h.user_holder[1] is s["reader"].custody
    # Removing the cut or downgrading its binding cannot launder a v2 intent.
    for field in ("task_window", "profile"):
        value = deepcopy(state["gpu_driver_process"])
        if field == "task_window":
            value.pop(field)
        else:
            value[field] = process.PROFILE
        with pytest.raises(ValueError):
            process.validate(
                value,
                h.recorder.journal.binding,
                state["gpu_driver_capture_start"],
                state["gpu_driver_capture_ready"],
                state["gpu_process"],
                state["operations"]["create"] | dict(exit_code=None),
                state.get("deadline_kernel") or state["deadline_anchor"],
                diagnostics=state["gsp_diagnostics"],
            )
    assert invoke(s, "start")["native_invoked"]
    raw = h.retain(expected_head=h.recorder.journal.state()["head"])
    assert h.last_user_task_view.process_sha256 == digest(state["gpu_process"])
    assert h.last_user_task_view.invocations
    assert h.last_task_file_custody is not None
    assert not h.last_user_task_view.physical_authority
    assert not h.last_user_task_view.accounting_eligible
    view = h.last_user_task_view
    s["port"]["live"] = False
    assert h.retain(expected_head="0" * 64) == raw and h.last_user_task_view is view


def test_old_committed_binding_without_cut_denies_new_Start_no_rewrite_and_Owned_cleanup(
    window, monkeypatch
):
    s = window
    from gpu_platform_agent import runtime_dispatch_journal as dispatch
    from gpu_platform_evidence.runtime_gpu_process_observation import PROFILE

    # Deterministically emulate OLD producer omission BEFORE its original COMMIT.
    with monkeypatch.context() as p:
        p.setattr(dispatch, "intent_profile", lambda _: PROFILE)
        p.setattr(s["capture"], "_task_history", lambda: None)
        p.setattr(s["capture"], "check_process", lambda _: None)
        assert invoke(s, "create")["native_invoked"]
    h = s["history"]
    before = deepcopy(h.recorder.journal.bundle())
    assert "task_window" not in h.recorder.journal.state()["gpu_driver_process"]
    handles = tuple(s["port"]["handles"])
    with pytest.raises(ValueError):
        invoke(s, "start")
    assert h.recorder.journal.bundle() == before and h.user_holder is None
    assert tuple(s["port"]["handles"]) == handles
    assert invoke(s, "delete")["native_invoked"]
