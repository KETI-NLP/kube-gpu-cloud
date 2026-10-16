"""Real original signed end/outbox; kernel/driver facts explicitly TEST."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import timedelta

import pytest
import test_runtime_target_driver as fixture
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_allocation as allocation
from gpu_platform_evidence import runtime_target_driver as contract

target = fixture.target
elf = fixture.elf
native_setup = fixture.native_setup
native_os = fixture.native_os
head = fixture.head
handler_setup = fixture.handler_setup
gpu_setup = fixture.gpu_setup
image_native = fixture.image_native
inputs = fixture.inputs
prepared = fixture.prepared
setup = fixture.setup
installed = fixture.installed


def dispatch(node, op="allocation-close"):
    return node.dispatch(
        dict(operation=op, target_sha256=node.target_sha256, custody_sha256=node.custody_sha256)
    )


def legacy_close(ended):
    """NEW TEST historical v646 wire; never overwrite an existing pilot/raw."""
    capture, setup, _, _, proof, _ = ended
    journal = capture.authority.journal
    state = journal.state()
    previous = state["allocation_snapshots"][-1]["snapshot"]
    stamp = setup[1].handler.clock().isoformat()
    value = previous | dict(
        sequence=previous["sequence"] + 1,
        previous_hash=digest(previous),
        observed_at=stamp,
        allocation=previous["allocation"] | dict(ended_at=stamp),
    )
    raw = dict(
        profile=allocation.RETIRED_PROFILE,
        target_sha256=capture.target.sha256,
        open_sha256=digest(state["gpu_allocation_open"]),
        proof=deepcopy(proof),
        registered=state["gpu_allocation_open"]["registered"],
        snapshot=value,
    )
    journal.append("GPUAllocationClose", allocation.close_record_id(journal.binding, raw), raw)


@pytest.fixture
def ended(installed, monkeypatch):
    capture, setup, counters = installed
    _, node, issuer, owner, *_ = setup
    issuer.allocate()
    proof, scans = fixture.original_end(capture, setup, monkeypatch, retired=True)
    control = dict(pending=True)
    counters["generation"] = 2
    for trace in capture.actor.traces:
        sample = trace.state

        def state(sample=sample, trace=trace):
            result = sample()
            if not trace.rm and control["pending"]:
                result.update(deferred_entries=2, deferred_returns=0, retired_objects=0)
            elif not trace.rm:
                result.update(deferred_entries=2, deferred_returns=2, retired_objects=2)
            return result

        monkeypatch.setattr(trace, "state", state)
    yield capture, setup, counters, control, proof, scans


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
def test_original_end_keeps_actor_until_deferred_return_then_same_terminal(ended, monkeypatch):
    capture, setup, counters, control, _, _ = ended
    _, node, issuer, owner, *_ = setup
    actor, claims = capture.actor, dict(owner.gpu_claims)
    result = dispatch(node, "allocation-close-retired")
    assert not result["driver_observation_closed"] and actor.thread.is_alive()
    before = capture.authority.journal.state()
    assert before.get("gpu_allocation_close") is None
    opened = deepcopy(before["gpu_allocation_open"])
    assert not fixture.rows(capture)[-1]["capture_closed"]
    assert not contract.objects_drained(fixture.rows(capture)[-1])

    # Original path/anchor is gone AFTER the signed retired end; never discover
    # replacements. Positive original end readback remains required instead.
    def gone(*_):
        raise FileNotFoundError("TEST original path retired")

    monkeypatch.setattr(capture.group, "inspect", gone)
    monkeypatch.setattr(capture.held, "inspect", gone)
    assert not dispatch(node, "allocation-close-retired")["driver_observation_closed"]
    assert capture.actor is actor and actor.thread.is_alive()
    control["pending"] = False
    setup[0][5][0] += timedelta(seconds=8)
    assert dispatch(node, "allocation-close-retired")["driver_observation_closed"]
    closed = deepcopy(capture.authority.journal.state()["gpu_allocation_close"])
    assert closed["snapshot"]["allocation"]["ended_at"] == setup[1].handler.clock().isoformat()
    assert capture.authority.journal.state()["gpu_allocation_open"] == opened
    assert not actor.thread.is_alive() and contract.objects_drained(fixture.rows(capture)[-1])
    raw, sampled = capture.authority.journal.bundle(), counters["observations"]
    assert dispatch(node, "allocation-close-retired")["driver_observation_closed"]
    assert capture.authority.journal.bundle() == raw and counters["observations"] == sampled
    assert capture.authority.journal.state()["gpu_allocation_close"] == closed
    assert owner.gpu_claims == claims and issuer is capture.issuer
    assert all(fixture.rows(capture)[-1][k] is False for k in contract.FALSE.split())


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
@pytest.mark.parametrize("phase", ["end-rejected", "end-response-lost", "end-outbox-lost"])
def test_failed_or_lost_close_does_not_end_or_replace_capture(ended, monkeypatch, phase):
    capture, setup, _, control, _, _ = ended
    _, node, issuer, owner, *_ = setup
    if phase == "end-rejected":
        original = issuer.custody.inspect_retired_end

        def fail(*_):
            raise OSError("TEST no original end")

        monkeypatch.setattr(issuer.custody, "inspect_retired_end", fail)

        def restore():
            monkeypatch.setattr(issuer.custody, "inspect_retired_end", original)
    else:
        control["pending"] = False
        obj = capture.authority.journal if phase == "end-response-lost" else issuer.reader.box
        original = obj.append

        def fail(*args, **kwargs):
            result = original(*args, **kwargs)
            if phase == "end-outbox-lost" or args[0] == "GPUAllocationClose":
                raise OSError("TEST response lost after commit")
            return result

        monkeypatch.setattr(obj, "append", fail)

        def restore():
            monkeypatch.setattr(obj, "append", original)

    actor = capture.actor
    with pytest.raises(ValueError):
        dispatch(node, "allocation-close-retired")
    assert not capture.closed and actor.thread.is_alive()
    assert len(fixture.rows(capture)) == (0 if phase == "end-rejected" else 1)
    restore()
    control["pending"] = False
    assert dispatch(node, "allocation-close-retired")["driver_observation_closed"]
    assert capture.actor is actor and owner.gpu_claims


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
def test_competing_end_requests_use_one_close_and_same_pending_capture(ended):
    capture, setup, _, control, _, _ = ended
    node = setup[1]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: dispatch(node, "allocation-close-retired"), range(8)))
    assert all(not r["driver_observation_closed"] for r in results)
    assert capture.authority.journal.state().get("gpu_allocation_close") is None
    assert len(fixture.rows(capture)) == 1
    control["pending"] = False
    assert dispatch(node, "allocation-close-retired")["driver_observation_closed"]
    closed = deepcopy(capture.authority.journal.state()["gpu_allocation_close"])
    assert dispatch(node, "allocation-close-retired")["driver_observation_closed"]
    assert capture.authority.journal.state()["gpu_allocation_close"] == closed


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
def test_pending_open_recovery_is_not_an_observation_end(ended, monkeypatch):
    capture, setup, _, control, _, scans = ended
    node, issuer = setup[1:3]
    original = issuer.close_retired_allocation
    # TEST already-covered publisher recovery-only result, not a new Close.
    monkeypatch.setattr(issuer, "close_retired_allocation", lambda: {"retained": 1})
    control["pending"] = False
    assert not dispatch(node, "allocation-close-retired")["driver_observation_closed"]
    assert not scans and capture.authority.journal.state().get("gpu_allocation_close") is None
    monkeypatch.setattr(issuer, "close_retired_allocation", original)
    assert dispatch(node, "allocation-close-retired")["driver_observation_closed"]


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
def test_controller_acquires_original_metadata_before_journal(ended, monkeypatch):
    from contextlib import contextmanager

    capture, setup, *_ = ended
    original = capture.authority.lease
    order = []

    @contextmanager
    def lease(*args, **kwargs):
        assert setup[3].metadata._is_owned()  # Explicit CPython TEST lock probe.
        order.append(True)
        with original(*args, **kwargs) as value:
            yield value

    monkeypatch.setattr(capture.authority, "lease", lease)
    assert not dispatch(setup[1], "allocation-close-retired")["driver_observation_closed"]
    assert order and capture.actor.thread.is_alive()


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
def test_fork_identity_rejected_before_creator_metadata_lock(ended, monkeypatch):
    capture, setup, *_ = ended
    with monkeypatch.context() as patch:
        patch.setattr(capture.issuer, "pid", -1)
        with pytest.raises(ValueError):
            dispatch(setup[1], "allocation-close-retired")
    assert not fixture.rows(capture) and capture.actor.thread.is_alive()


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
@pytest.mark.parametrize(
    "fault",
    [
        "pending",
        "slot",
        "both-slots",
        "failed",
        "logical-end",
        "late-complete",
        "early-end",
        "complete",
    ],
)
def test_existing_physical_interlock_never_promotes_or_ignores_original_observation(
    ended, monkeypatch, fault
):
    from gpu_platform_agent.runtime_gpu_physical_fact import OriginalGPUPhysicalReleaseFactIssuer

    capture, setup, _, control, *_ = ended
    # Only this interlock is tested here, NOT a fabricated physical issuer.
    physical = object.__new__(OriginalGPUPhysicalReleaseFactIssuer)
    physical.issuer, physical.creation_lease = capture.issuer, capture.issuer.creation_lease
    if fault == "complete":
        control["pending"] = False
    else:
        if fault == "early-end":
            control["pending"] = False
            capture.retain()
            capture.retain(close=True)
        legacy_close(ended)
    dispatch(setup[1], "allocation-close-retired")
    if fault in {"slot", "both-slots"}:
        monkeypatch.setattr(capture.issuer, "driver_lifecycle", None)
        if fault == "both-slots":
            setup[3].gpu_driver_captures.pop(capture.target.sha256)
    elif fault == "failed":
        capture.failed = True
        capture.close()
    elif fault == "logical-end":
        capture.retain(close=True)  # Explicit planned end with pending objects.
    elif fault == "late-complete":
        control["pending"] = False
        dispatch(setup[1], "allocation-close-retired")
    if fault == "complete":
        assert physical._target_observation() is not None
    else:
        with pytest.raises(ValueError):
            physical._target_observation()
    assert setup[3].gpu_claims


@pytest.mark.parametrize("installed", [contract.V2], indirect=True)
@pytest.mark.parametrize("fault", ["end-unavailable", "proof-changed", "permission", "actor-dead"])
def test_post_end_loss_does_not_fabricate_terminal_or_physical_return(ended, monkeypatch, fault):
    capture, setup, _, control, proof, _ = ended
    node = setup[1]
    legacy_close(ended)
    dispatch(node, "allocation-close-retired")
    raw = capture.authority.journal.bundle()
    if fault == "end-unavailable":

        def gone(*_):
            raise FileNotFoundError("TEST end custody unavailable")

        monkeypatch.setattr(capture.issuer.custody, "inspect_retired_end", gone)
    elif fault == "proof-changed":
        proof["boundary"]["namespace_inode"] += 1
    elif fault == "permission":
        from dataclasses import replace

        previous = capture.authority.current_reader
        capture.authority.current_reader = lambda *a: replace(
            previous(*a), permission_current=False
        )
    else:
        capture.actor.close()
    control["pending"] = False
    with pytest.raises(ValueError):
        dispatch(node, "allocation-close-retired")
    assert capture.authority.journal.bundle() == raw and setup[3].gpu_claims
    assert not fixture.rows(capture)[-1]["capture_closed"]


@pytest.mark.parametrize("profile", [contract.PROFILE, contract.V2])
@pytest.mark.parametrize("pending", ["none", "create", "destroy", "deferred", "retired"])
def test_closed_counter_completion_is_only_observation_not_authority(profile, pending):
    counts = dict(
        created_entries=2, created_returns=2, destroy_entries=2, destroy_returns=2, errors=0
    )
    value = dict(profile=profile, RM_candidates=dict(counts), UVM=dict(counts))
    if profile == contract.V2:
        value["UVM_release"] = dict(deferred_entries=2, deferred_returns=2, retired_objects=2)
    if pending == "create":
        value["UVM"]["created_entries"] = 3
    elif pending == "destroy":
        value["RM_candidates"]["destroy_returns"] = 1
    elif profile == contract.V2 and pending == "deferred":
        value["UVM_release"]["deferred_returns"] = 1
    elif profile == contract.V2 and pending == "retired":
        value["UVM_release"]["retired_objects"] = 1
    expected = pending == "none" or (
        profile == contract.PROFILE and pending in {"deferred", "retired"}
    )
    assert contract.objects_drained(value) is expected
