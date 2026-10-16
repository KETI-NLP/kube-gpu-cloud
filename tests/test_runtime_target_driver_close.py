"""Prospective original Close; signed S1/outbox real, kernel/driver TEST only."""

import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta

import pytest
import test_runtime_target_driver_end as previous
from gpu_platform_agent.runtime_gpu_physical_fact import OriginalGPUPhysicalReleaseFactIssuer
from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_target_driver as contract

target = previous.target
elf = previous.elf
native_setup = previous.native_setup
native_os = previous.native_os
head = previous.head
handler_setup = previous.handler_setup
gpu_setup = previous.gpu_setup
image_native = previous.image_native
inputs = previous.inputs
prepared = previous.prepared
setup = previous.setup
installed = previous.installed
ended = previous.ended
dispatch = previous.dispatch


def physical_interlock(capture):
    # This invokes ONLY the deny interlock, never a physical producer/authority.
    value = object.__new__(OriginalGPUPhysicalReleaseFactIssuer)
    value.issuer, value.creation_lease = capture.issuer, capture.issuer.creation_lease
    return value._target_observation()


def bodies(capture):
    return [r["body"] for r in capture.authority.journal.bundle()["records"]]


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
@pytest.mark.parametrize("retired", [False, True])
def test_completed_raw_then_only_new_Close_then_terminal_for_explicit_end_mode(
    ended, monkeypatch, retired
):
    capture, setup, _, control, *_ = ended
    previous.fixture.original_end(capture, setup, monkeypatch, retired=retired)
    control["pending"] = False
    other = "inspect_end" if retired else "inspect_retired_end"

    def forbidden(*_):
        raise AssertionError("TEST no implicit end-mode fallback")

    monkeypatch.setattr(capture.issuer.custody, other, forbidden)
    effects, claim = len(setup[5]), dict(setup[3].gpu_claims)
    op = "allocation-close-retired" if retired else "allocation-close"
    assert dispatch(setup[1], op)["driver_observation_closed"]
    rows = bodies(capture)
    end = next(i for i, b in enumerate(rows) if b["kind"] == "GPUAllocationClose")
    first = [b for b in rows[:end] if b["kind"] == "GPUDriverObservation"][-1]["payload"]
    last = [b for b in rows[end + 1 :] if b["kind"] == "GPUDriverObservation"][-1]["payload"]
    assert first["capture_closed"] is False and last == first | {"capture_closed": True}
    assert contract.objects_drained(first) and physical_interlock(capture) == canonical(last)
    assert capture.end_sampling is None and setup[3].gpu_claims == claim
    assert len(setup[5]) == effects
    assert all(last[k] is False for k in contract.FALSE.split())


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
def test_pending_end_across_metadata_worker_replacement_keeps_Open_time_and_original_actor(
    ended, monkeypatch
):
    capture, setup, _, control, *_ = ended
    owner, actor = setup[3], capture.actor
    opened = deepcopy(capture.authority.journal.state()["gpu_allocation_open"])
    claim = dict(owner.gpu_claims)

    def gone(*_):
        raise FileNotFoundError("TEST retired original live path")

    monkeypatch.setattr(capture.group, "inspect", gone)
    monkeypatch.setattr(capture.held, "inspect", gone)
    for _ in range(2):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(
                pool.map(lambda _: dispatch(setup[1], "allocation-close-retired"), range(4))
            )
        assert all(
            r["driver_observation_pending"] and not r["driver_observation_closed"] for r in results
        )
        state = capture.authority.journal.state()
        assert state.get("gpu_allocation_close") is None and state["gpu_allocation_open"] == opened
        assert capture.actor is actor and actor.thread.is_alive() and capture.end_sampling is None
    setup[0][5][0] += timedelta(seconds=11)
    control["pending"] = False
    assert dispatch(setup[1], "allocation-close-retired")["driver_observation_closed"]
    closed = deepcopy(capture.authority.journal.state()["gpu_allocation_close"])
    assert closed["snapshot"]["allocation"]["ended_at"] == setup[1].handler.clock().isoformat()
    assert owner.gpu_claims == claim and physical_interlock(capture) is not None
    before = capture.authority.journal.bundle()
    assert dispatch(setup[1], "allocation-close-retired")["driver_observation_closed"]
    assert capture.authority.journal.bundle() == before


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
@pytest.mark.parametrize("fault", ["permission", "slot", "index"])
def test_current_or_original_slot_loss_after_completed_sample_prevents_fresh_Close(
    ended, monkeypatch, fault
):
    capture, setup, _, control, *_ = ended
    control["pending"] = False
    sample = capture.retain_ended

    def changed(**kwargs):
        result = sample(**kwargs)
        if fault == "permission":
            reader = capture.authority.current_reader
            capture.authority.current_reader = lambda *a: replace(
                reader(*a), permission_current=False
            )
        elif fault == "slot":
            capture.issuer.driver_lifecycle = None
        else:
            setup[3].gpu_driver_captures.pop(capture.target.sha256)
        return result

    monkeypatch.setattr(capture, "retain_ended", changed)
    with pytest.raises(ValueError):
        dispatch(setup[1], "allocation-close-retired")
    assert capture.authority.journal.state().get("gpu_allocation_close") is None
    assert capture.end_sampling is None and setup[3].gpu_claims
    assert previous.fixture.rows(capture)[-1]["capture_closed"] is False


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
@pytest.mark.parametrize("committed", [False, True])
def test_completed_observation_append_loss_never_rearms_or_fabricates_Close(
    ended, monkeypatch, committed
):
    capture, setup, _, control, *_ = ended
    control["pending"] = False
    journal, original = capture.authority.journal, capture.authority.journal.append

    def lost(kind, *args):
        if kind == "GPUDriverObservation":
            if committed:
                original(kind, *args)
            raise OSError("TEST signed observation response lost")
        return original(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(journal, "append", lost)
        with pytest.raises(ValueError):
            dispatch(setup[1], "allocation-close-retired")
    raw = journal.bundle()
    assert capture.closed and capture.failed and capture.end_sampling is None
    assert len(previous.fixture.rows(capture)) == int(committed)
    with pytest.raises(ValueError):
        dispatch(setup[1], "allocation-close-retired")
    assert journal.bundle() == raw and journal.state().get("gpu_allocation_close") is None
    assert setup[3].gpu_claims


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
@pytest.mark.parametrize("phase", ["GPUAllocationClose", "AllocationSnapshot", "outbox"])
@pytest.mark.parametrize("committed", [False, True])
def test_close_publication_loss_preserves_completed_prefix_and_immutable_commit_time(
    ended, monkeypatch, phase, committed
):
    capture, setup, _, control, *_ = ended
    control["pending"] = False
    journal = capture.authority.journal
    obj = capture.issuer.reader.box if phase == "outbox" else journal
    original, fired = obj.append, []

    def lost(*args, **kwargs):
        if not fired and (phase == "outbox" or args[0] == phase):
            fired.append(True)
            if committed:
                original(*args, **kwargs)
            raise OSError("TEST committed publication response lost")
        return original(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(obj, "append", lost)
        with pytest.raises(ValueError):
            dispatch(setup[1], "allocation-close-retired")
    old = deepcopy(journal.state().get("gpu_allocation_close"))
    assert fired and not capture.closed and capture.actor.thread.is_alive()
    assert contract.objects_drained(previous.fixture.rows(capture)[-1])
    setup[0][5][0] += timedelta(seconds=8)
    assert dispatch(setup[1], "allocation-close-retired")["driver_observation_closed"]
    current = journal.state()["gpu_allocation_close"]
    if old is not None:
        assert current == old
    else:
        assert current["snapshot"]["allocation"]["ended_at"] == setup[1].handler.clock().isoformat()
    assert capture.end_sampling is None and physical_interlock(capture) is not None
    assert setup[3].gpu_claims


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
def test_early_planned_terminal_is_not_a_continuous_original_Close(ended):
    capture, setup, _, control, *_ = ended
    control["pending"] = False
    capture.retain()
    capture.retain(close=True)
    raw = capture.authority.journal.bundle()
    with pytest.raises(ValueError):
        dispatch(setup[1], "allocation-close-retired")
    assert capture.authority.journal.bundle() == raw
    assert capture.authority.journal.state().get("gpu_allocation_close") is None
    assert setup[3].gpu_claims


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
@pytest.mark.parametrize("both", [False, True])
def test_lost_original_capture_cannot_bypass_prospective_Close_with_known_signed_history(
    ended, monkeypatch, both
):
    capture, setup, _, control, *_ = ended
    control["pending"] = False
    capture.retain()
    raw = capture.authority.journal.bundle()
    monkeypatch.setattr(capture.issuer, "driver_lifecycle", None)
    if both:
        setup[3].gpu_driver_captures.pop(capture.target.sha256)
    with pytest.raises(ValueError):
        dispatch(setup[1], "allocation-close-retired")
    assert capture.authority.journal.bundle() == raw and setup[3].gpu_claims


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
@pytest.mark.parametrize("retired", [None, 1, {}, [], "retired"])
def test_end_mode_is_closed_boolean_and_rejected_before_lock_or_sampling(ended, retired):
    capture, _, counters, *_ = ended
    before = counters["observations"]
    with pytest.raises(ValueError):
        capture.retain_ended(retired=retired)
    assert capture.end_sampling is None and counters["observations"] == before
    assert capture.actor.thread.is_alive()


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
def test_another_callers_end_scope_is_not_adopted(ended, monkeypatch):
    capture, setup, counters, *_ = ended
    before = counters["observations"]
    with monkeypatch.context() as patch:
        patch.setattr(capture, "end_sampling", (threading.get_ident() + 1, True))
        with pytest.raises(ValueError):
            capture.retain()
    assert capture.end_sampling is None and capture.failed and capture.closed
    assert counters["observations"] == before and setup[3].gpu_claims
    assert capture.authority.journal.state().get("gpu_allocation_close") is None


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
def test_positive_end_loss_during_sample_clears_scope_and_preserves_original_Open(
    ended, monkeypatch
):
    capture, setup, _, control, _, scans = ended
    control["pending"] = False
    original = capture.issuer.custody.inspect_retired_end

    def lost(*args):
        if len(scans) >= 2:
            raise OSError("TEST original end readback lost during sample")
        return original(*args)

    monkeypatch.setattr(capture.issuer.custody, "inspect_retired_end", lost)
    with pytest.raises(ValueError):
        dispatch(setup[1], "allocation-close-retired")
    assert capture.end_sampling is None and capture.failed and capture.closed
    assert capture.authority.journal.state().get("gpu_allocation_close") is None
    assert not previous.fixture.rows(capture) and setup[3].gpu_claims
