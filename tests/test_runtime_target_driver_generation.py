"""Real signed S1/actor; generation/kernel/cgroup observations explicitly TEST."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace

import pytest
import test_runtime_target_driver as f
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_evidence import runtime_rm_generation as g
from gpu_platform_evidence import runtime_target_driver as c

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
prepared = f.prepared
setup = f.setup


@pytest.fixture
def installed(setup, monkeypatch, tmp_path, request):
    stream = f.installed.__wrapped__(
        setup, monkeypatch, tmp_path, SimpleNamespace(param=getattr(request, "param", c.V3))
    )
    result = next(stream)
    try:
        yield result
    finally:
        next(stream, None)


@pytest.mark.parametrize("installed", [c.V3, (False, c.V3)], indirect=True)
def test_original_v3_start_ready_before_grant_capture_history_and_idempotency(installed):
    capture, setup, state = installed
    ready = capture.authority.journal.state()["gpu_driver_capture_ready"]
    assert capture.profile == c.V3 and len(capture.traces) == 3
    assert len(ready["capture"]["RM_coverage"]) == 4 and len(ready["capture"]["UVM_coverage"]) == 6
    assert (
        len(ready["capture"]["generation_OS_coverage"])
        == len(ready["capture"]["generation_RW_coverage"])
        == 4
    )
    assert not f.rows(capture) and not setup[3].gpu_claims
    setup[2].allocate()
    state["generation"] = 3
    value = capture.retain()
    g.validate(value["RM_generations"])
    assert c.objects_drained(value) and value["UVM_release"]["retired_objects"] == 3
    assert value["RM_generations"]["generations"] == 3 and all(
        value[k] is False for k in c.FALSE.split()
    )
    sequence = capture.authority.journal.state()["sequence"]
    assert capture.retain() == value and capture.authority.journal.state()["sequence"] == sequence


def test_many_callers_use_one_original_actor_for_generation_snapshot(installed):
    capture, setup, state = installed
    actor = capture.actor
    setup[2].allocate()
    state["generation"] = 2
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: capture.retain(), range(12)))
    assert (
        all(v == values[0] for v in values) and capture.actor is actor and actor.thread.is_alive()
    )
    assert len(f.rows(capture)) == 1 and len(actor.traces) == 3
    capture.close()
    assert actor.finished.is_set() and not actor.thread.is_alive() and actor.closed == {0, 1, 2}
    assert state["closes"].count("generations") == 1
    with pytest.raises(ValueError):
        actor.start()


def test_inflight_generation_keeps_same_capture_and_cannot_be_terminal(installed, monkeypatch):
    capture, setup, state = installed
    setup[2].allocate()
    state["generation"] = 3
    state["fault"] = "gen-pending"
    value = capture.retain()
    assert not c.objects_drained(value)
    # Require-drained is an explicit original Close path; no timeout/map reset.
    f.original_end(capture, setup, monkeypatch)
    node = setup[1]

    def close():
        return node.dispatch(
            dict(
                operation="allocation-close",
                target_sha256=node.target_sha256,
                custody_sha256=node.custody_sha256,
            )
        )

    delayed = close()
    assert delayed["driver_observation_pending"] and capture.actor.thread.is_alive()
    assert capture.authority.journal.state().get("gpu_allocation_close") is None
    state["fault"] = None
    assert close()["driver_observation_closed"]
    final = f.rows(capture)[-1]
    assert (
        final["capture_closed"] and c.objects_drained(final) and not capture.actor.thread.is_alive()
    )


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "unverified",
        "authority",
        "wrong-count",
        "pending",
        "addresses",
        "extra",
        "bool",
        "wrong-profile",
        "RW-count",
    ],
)
def test_signed_record_cannot_launder_bad_generation_state(installed, fault):
    capture, setup, state = installed
    setup[2].allocate()
    state["generation"] = 3
    value = deepcopy(capture.retain())
    value["capture_closed"] = True
    row = value["RM_generations"]
    if fault == "missing":
        del value["RM_generations"]
    elif fault == "unverified":
        row["metadata_history_verified"] = False
    elif fault == "authority":
        row[g.FALSE] = True
    elif fault == "wrong-count":
        row["generations"] += 1
    elif fault == "pending":
        row["pending_generations"] = 1
    elif fault == "addresses":
        row["retained_address_rows"] = 0
    elif fault == "extra":
        row["pointer"] = 123
    elif fault == "bool":
        row["generations"] = True
    elif fault == "wrong-profile":
        row["profile"] = "unknown"
    else:
        row["RW"]["created_returns"] = 1
    j = capture.authority.journal
    before = j.state()
    with pytest.raises(ValueError):
        j.append("GPUDriverObservation", c.record_id(j.binding, value), value)
    assert j.state() == before


@pytest.mark.parametrize(
    "field",
    [
        "generations",
        "retained_address_rows",
        "retained_prior_generations",
        "positive_ordinary_free_returns",
        "positive_RW_free_returns",
        "pending_generations",
    ],
)
def test_pointer_free_history_contract_requires_exact_integer_bounds(installed, field):
    capture, setup, _ = installed
    setup[2].allocate()
    row = deepcopy(capture.retain()["RM_generations"])
    for bad in (-1, 1025, True, "0"):
        row[field] = bad
        with pytest.raises(ValueError):
            g.validate(row)


@pytest.mark.parametrize("committed", [False, True])
def test_ready_response_loss_closes_all_three_and_never_rearms(
    setup, monkeypatch, tmp_path, committed
):
    append = SignedDispatchJournal.append

    def lost(j, kind, *args):
        if kind == "GPUDriverCaptureReady":
            if committed:
                append(j, kind, *args)
            raise OSError("TEST response loss")
        return append(j, kind, *args)

    monkeypatch.setattr(SignedDispatchJournal, "append", lost)
    stream = f.installed.__wrapped__(setup, monkeypatch, tmp_path, SimpleNamespace(param=c.V3))
    with pytest.raises(OSError):
        next(stream)
    capture = setup[1].handler.authority.gpu_allocation_issuer.driver_lifecycle
    assert capture.closed and capture.failed and len(capture.actor.traces) == 3
    assert all(t.closed for t in capture.actor.traces) and not capture.actor.thread.is_alive()
    assert not setup[3].gpu_claims
    assert (
        capture.authority.journal.state().get("gpu_driver_capture_ready") is not None
        if committed
        else capture.authority.journal.state().get("gpu_driver_capture_ready") is None
    )


def test_v2_cannot_be_relabelled_with_extra_metadata_in_original_journal(installed):
    capture, setup, _ = installed
    setup[2].allocate()
    row = deepcopy(capture.retain())
    row["profile"] = c.V2
    j = capture.authority.journal
    with pytest.raises(ValueError):
        j.append("GPUDriverObservation", c.record_id(j.binding, row), row)
