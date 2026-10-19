"""Actual LOCAL original S1/custody; creator/OCI positives remain TEST."""

# ruff: noqa: F811
from copy import deepcopy

import pytest
import test_runtime_user_task_window as prior
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_process_observation as binding_contract
from gpu_platform_evidence import runtime_task_process_window as contract
from test_runtime_user_task_window import (  # noqa: F401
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

pytestmark = pytest.mark.parametrize("window", [True], indirect=True)


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_original_callback_seed_and_child_calls_use_same_committed_window(window):
    prior.f.invoke(window, "create")
    h = window["history"]
    state = h.recorder.journal.state()
    cut = state["gpu_driver_process"]["task_window"]
    assert cut["profile"] == contract.LINEAGE_PROFILE
    assert cut["origin_task"] == dict(ordinal=1, worker=200 << 32 | 200, start_boottime_ns=90)
    contract.before_create(cut, state["gsp_diagnostics"])
    assert h.user_holder[1] is window["reader"].custody
    prior.f.invoke(window, "start")
    before = h.recorder.journal.state()["head"]
    raw = h.retain(expected_head=before)
    view = h.last_user_task_view
    assert view.process_sha256 == digest(state["gpu_process"])
    assert [i[1] for i in view.invocations] == [3, 4]
    assert {i[1] for i in view.task_generations} == {2}
    assert all(c.worker >> 32 == 300 for c in h.last_task_generations.allocations.native.calls)
    assert len(view.import_lifetimes) == len(view.imports) == 1
    assert view.import_lifetimes[0].buffer_generation == view.imports[0].buffer_generation
    assert view.import_lifetimes[0].file_release_callback_returned is True
    assert view.import_lifetimes[0].exporter_release_callback_returned is True
    assert not view.physical_authority and not view.accounting_eligible
    window["port"]["live"] = False
    assert h.retain(expected_head="0" * 64) == raw and h.last_user_task_view is view


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_exit_after_Raw_read_keeps_bytes_and_no_new_view(window):
    prior.test_user_exit_after_Raw_read_preserves_original_bytes_but_no_user_view(window)


@pytest.mark.parametrize("fault", ["holder", "cut", "boundary"])
def test_Start_cannot_reopen_or_substitute_the_original_seed(window, fault):
    prior.test_new_Start_rechecks_original_holder_and_window_without_new_adoption(window, fault)


@pytest.mark.parametrize("committed", [False, True, "omitted"])
def test_Create_or_seed_commit_loss_never_reexecutes_native_Create(window, monkeypatch, committed):
    prior.test_uncertain_window_publication_never_reexecutes_Create(window, monkeypatch, committed)


def test_claimed_lineage_mode_cannot_drop_its_origin_cut(window):
    prior.f.invoke(window, "create")
    bundle = window["history"].recorder.journal.bundle()
    binding = next(r for r in bundle["records"] if r["body"]["kind"] == "GPUDriverProcess")
    value = deepcopy(binding["body"]["payload"])
    value.pop("task_window")
    journal = window["history"].recorder.journal
    state = journal.state()

    def validate(payload):
        binding_contract.validate(
            payload,
            bundle["scope"],
            state["gpu_driver_capture_start"],
            state["gpu_driver_capture_ready"],
            state["gpu_process"],
            dict(state["operations"]["create"], exit_code=None),
            state.get("deadline_kernel") or state["deadline_anchor"],
            diagnostics=state["gsp_diagnostics"],
        )

    validate(binding["body"]["payload"])
    with pytest.raises(ValueError):
        validate(value)


@pytest.mark.parametrize("fault", ["ordinal", "worker", "start"])
def test_new_Start_rechecks_the_exact_original_seed_not_only_counters(window, monkeypatch, fault):
    prior.f.invoke(window, "create")
    h = window["history"]
    original = h._boundary

    def changed(**kw):
        raw = deepcopy(original(**kw))
        name = {"ordinal": "ordinal", "worker": "worker", "start": "start_boottime_ns"}[fault]
        raw["origin_task"][name] += 1
        return raw

    monkeypatch.setattr(h, "_boundary", changed)
    before = h.recorder.journal.bundle()
    with pytest.raises(ValueError):
        prior.f.invoke(window, "start")
    assert h.recorder.journal.bundle() == before
