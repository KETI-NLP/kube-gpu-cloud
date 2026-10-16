"""Prospective start/ready in real signed S1; kernel/BPF/end are explicit TEST."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

import pytest
import test_runtime_target_driver as fixture
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
from gpu_platform_agent.runtime_gpu_physical_fact import OriginalGPUPhysicalReleaseFactIssuer
from gpu_platform_agent.runtime_target_driver import OriginalTargetDriverLifecycle
from gpu_platform_evidence import canonical, digest, runtime_dispatch
from gpu_platform_evidence import runtime_gpu_allocation as allocation
from gpu_platform_evidence import runtime_target_driver as c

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


def clone_prefix(capture, tmp_path, before, *, omit=()):
    old = capture.authority.journal
    new = SignedDispatchJournal(
        tmp_path / "new-TEST-S1",
        old.binding,
        old.key,
        contract=runtime_dispatch,
        create=True,
        threadsafe=True,
    )
    for row in old.bundle()["records"]:
        body = row["body"]
        if body["kind"] == before:
            break
        if body["kind"] not in omit:
            # Preserve the historical signed prefix byte-for-byte, including
            # observed_ns. Re-signing at today's time would change start_head.
            with patch(
                "gpu_platform_agent.boundary_journal.time.time_ns", return_value=body["observed_ns"]
            ):
                new.append(body["kind"], body["operation_id"], body["payload"])
    return new


@pytest.mark.parametrize("installed", [True, c.V2], indirect=True)
def test_start_ready_are_durable_before_attempt_grant_Open_and_same_worker_actor(installed):
    capture, setup, counters = installed
    journal = capture.authority.journal
    state = journal.state()
    start, ready = state["gpu_driver_capture_start"], state["gpu_driver_capture_ready"]
    assert canonical(start) == capture.start_pin and canonical(ready) == capture.ready_pin
    assert not fixture.rows(capture) and not setup[3].gpu_claims
    assert start["observation_profile"] == ready["observation_profile"] == capture.profile
    assert all(start[k] is ready[k] is False for k in c.FALSE.split())
    assert ready["start_sha256"] == digest(start)
    assert {k: ready["capture"][k] for k in c.IDENTITY.split()} == start["identity"]
    actor = capture.actor

    def check_ready(_):
        with capture.owner.metadata, capture.authority.lease(capture.target, "state"):
            capture._ready()

    capture._ready()
    # Production callers hold SAME metadata -> authority locks. Readiness can
    # be rechecked by another worker but cannot itself claim/allocate anything.
    for opened in (False, True):
        if opened:
            setup[2].allocate()
        state = journal.state()
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(check_ready, range(4)))
        assert capture.actor is actor and actor.thread.is_alive()
        assert journal.state() == state
    kinds = [r["body"]["kind"] for r in journal.bundle()["records"]]
    assert kinds.index("GPUDriverCaptureStart") < kinds.index("GPUDriverCaptureReady")
    assert kinds.index("GPUDriverCaptureReady") < kinds.index("GPUAllocationAttempt")
    assert kinds.index("GPUAllocationAttempt") < kinds.index("GPUAllocationOpen")
    assert counters["observations"] == 0
    capture.retain()
    assert fixture.rows(capture)[0]["capture"] == ready["capture"]


@pytest.mark.parametrize("phase", ["GPUDriverCaptureStart", "GPUDriverCaptureReady"])
@pytest.mark.parametrize("committed", [False, True])
def test_uncertain_start_ready_never_grants_or_rearms_and_keeps_original_history(
    setup, monkeypatch, tmp_path, phase, committed
):
    append = SignedDispatchJournal.append

    def lost(journal, kind, *args):
        if kind == phase:
            if committed:
                append(journal, kind, *args)
            raise OSError("TEST start/ready response lost")
        return append(journal, kind, *args)

    monkeypatch.setattr(SignedDispatchJournal, "append", lost)
    gen = fixture.installed.__wrapped__(setup, monkeypatch, tmp_path, SimpleNamespace(param=c.V2))
    with pytest.raises(OSError):
        next(gen)
    issuer = setup[1].handler.authority.gpu_allocation_issuer
    capture = issuer.driver_lifecycle
    assert (
        capture.failed
        and capture.closed
        and (capture.actor is None or capture.actor.finished.is_set())
    )
    assert not capture.traces or (
        not capture.actor.thread.is_alive()
        and capture.actor.closed == {0, 1}
        and all(t.closed for t in capture.actor.traces)
    )
    state, raw = capture.authority.journal.state(), capture.authority.journal.bundle()
    assert bool(state.get("gpu_driver_capture_start")) == (
        phase != "GPUDriverCaptureStart" or committed
    )
    assert bool(state.get("gpu_driver_capture_ready")) == (
        phase == "GPUDriverCaptureReady" and committed
    )
    assert not fixture.rows(capture) and state.get("gpu_allocation_attempt") is None
    assert "device-allow" not in state["operations"] and not setup[3].gpu_claims
    with pytest.raises(ValueError):
        issuer.allocate()
    with pytest.raises(ValueError):
        OriginalTargetDriverLifecycle(setup[1], threaded=True, profile=c.V2)
    assert capture.authority.journal.bundle() == raw and not setup[3].gpu_claims
    if state.get("gpu_driver_capture_start"):
        issuer.driver_lifecycle = None
        setup[3].gpu_driver_captures.clear()  # TEST complete in-memory index loss.
        with pytest.raises(ValueError):
            OriginalTargetDriverLifecycle(setup[1], threaded=True, profile=c.V2)
        assert capture.authority.journal.bundle() == raw


@pytest.mark.parametrize("installed", [c.V2], indirect=True)
@pytest.mark.parametrize("opened", [False, True])
def test_both_metadata_slots_lost_before_first_raw_cannot_regrant_close_or_return(
    installed, monkeypatch, opened
):
    capture, setup, counters = installed
    _, node, issuer, owner, _, effects, *_ = setup
    if opened:
        issuer.allocate()
        fixture.original_end(capture, setup, monkeypatch, retired=True)
    capture.close()  # TEST owner loss closes original kernel FDs, NOT a positive end.
    raw, claims, count = capture.authority.journal.bundle(), dict(owner.gpu_claims), len(effects)
    assert not fixture.rows(capture)
    issuer.driver_lifecycle = None
    owner.gpu_driver_captures.clear()
    with pytest.raises(ValueError):
        OriginalTargetDriverLifecycle(node, threaded=True, profile=c.V2)
    if opened:
        with pytest.raises(ValueError):
            issuer.close_retired_allocation()
        # The same original committed Open may still be copied, never re-executed.
        issuer.allocate()
    else:
        node.handler.authority.gpu_allocation_issuer = None
        replacement = OriginalGPUAllocationIssuer(node, issuer.custody)
        with pytest.raises(ValueError):
            replacement.allocate()
        issuer = replacement
    physical = object.__new__(OriginalGPUPhysicalReleaseFactIssuer)
    physical.issuer, physical.creation_lease = issuer, issuer.creation_lease
    with pytest.raises(ValueError):
        physical._target_observation()
    assert capture.authority.journal.bundle() == raw and owner.gpu_claims == claims
    assert len(effects) == count and counters["observations"] == 0


@pytest.mark.parametrize(
    "fault",
    [
        "profile",
        "target",
        "creator",
        "mapping",
        "group",
        "level",
        "sequence",
        "head",
        "authority",
        "extra",
    ],
)
def test_start_identity_and_prefix_cannot_be_laundered(installed, tmp_path, fault):
    capture, _, _ = installed
    value = deepcopy(capture.authority.journal.state()["gpu_driver_capture_start"])
    if fault == "profile":
        value["observation_profile"] = "unknown"
    elif fault == "target":
        value["target_sha256"] = "f" * 64
    elif fault in {"creator", "mapping", "head"}:
        value["identity"][
            {"creator": "creator_sha256", "mapping": "mapping_sha256", "head": "start_head"}[fault]
        ] = "bad"
    elif fault == "group":
        value["identity"]["cgroup"]["inode"] += 1
    elif fault == "level":
        value["identity"]["ancestor_level"] = False
    elif fault == "sequence":
        value["identity"]["start_sequence"] += 1
    elif fault == "authority":
        value["execution_enabled"] = True
    else:
        value["all_complete"] = True
    with clone_prefix(capture, tmp_path, "GPUDriverCaptureStart") as journal:
        before = journal.bundle()
        with pytest.raises(ValueError):
            journal.append(
                "GPUDriverCaptureStart",
                c.capture_record_id(journal.binding, "GPUDriverCaptureStart", value),
                value,
            )
        assert journal.bundle() == before


@pytest.mark.parametrize(
    "fault",
    [
        "profile",
        "start",
        "creator",
        "mapping",
        "device",
        "group",
        "coverage",
        "compiled",
        "hash",
        "authority",
        "extra",
    ],
)
def test_ready_must_match_original_start_and_zero_miss_probes(installed, tmp_path, fault):
    capture, _, _ = installed
    value = deepcopy(capture.authority.journal.state()["gpu_driver_capture_ready"])
    if fault == "profile":
        value["observation_profile"] = c.V2
    elif fault == "start":
        value["start_sha256"] = "f" * 64
    elif fault in {"creator", "mapping"}:
        value["capture"][fault + "_sha256"] = "f" * 64
    elif fault == "device":
        value["capture"]["device_uuids"] = ["GPU-TEST-other"]
    elif fault == "group":
        value["capture"]["cgroup"]["inode"] += 1
    elif fault == "coverage":
        value["capture"]["RM_coverage"][0]["kernel_probe_missed"] = 1
    elif fault == "compiled":
        value["capture"]["compiled_profile"]["srcversion"] = "A" * 23
    elif fault == "authority":
        value["all_target_GPU_resources_proven"] = True
    elif fault == "extra":
        value["physical_return"] = True
    value["capture_sha256"] = "f" * 64 if fault == "hash" else digest(value["capture"])
    with clone_prefix(capture, tmp_path, "GPUDriverCaptureReady") as journal:
        before = journal.bundle()
        with pytest.raises(ValueError):
            journal.append(
                "GPUDriverCaptureReady",
                c.capture_record_id(journal.binding, "GPUDriverCaptureReady", value),
                value,
            )
        assert journal.bundle() == before


def test_signed_start_without_ready_cannot_record_allocator_attempt(installed, tmp_path):
    capture, _, _ = installed
    with clone_prefix(capture, tmp_path, "GPUDriverCaptureReady") as journal:
        identity = journal.state()["gpu_driver_capture_start"]["identity"]
        value = dict(
            target_sha256=capture.target.sha256,
            intent_sha256=capture.target.allocation_sha256,
            creator_sha256=identity["creator_sha256"],
            device_uuids=identity["device_uuids"],
        )
        before = journal.bundle()
        with pytest.raises(ValueError):
            journal.append(
                "GPUAllocationAttempt", allocation.attempt_id(journal.binding, value), value
            )
        assert journal.bundle() == before


@pytest.mark.parametrize("kind", ["GPUDriverCaptureStart", "GPUDriverCaptureReady"])
@pytest.mark.parametrize("late", [False, True])
def test_duplicate_or_post_grant_capture_records_cannot_rearm(installed, tmp_path, kind, late):
    capture, setup, _ = installed
    if late:
        setup[2].allocate()
    key = (
        "gpu_driver_capture_start"
        if kind == "GPUDriverCaptureStart"
        else "gpu_driver_capture_ready"
    )
    value = capture.authority.journal.state()[key]
    with clone_prefix(capture, tmp_path, "NOT-PRESENT") as journal:
        before = journal.bundle()
        with pytest.raises(ValueError):
            journal.append(kind, c.capture_record_id(journal.binding, kind, value), value)
        assert journal.bundle() == before


def test_ready_without_original_start_is_not_a_capture(installed, tmp_path):
    capture, _, _ = installed
    value = capture.authority.journal.state()["gpu_driver_capture_ready"]
    with clone_prefix(capture, tmp_path, "GPUDriverCaptureStart") as journal:
        before = journal.bundle()
        with pytest.raises(ValueError):
            journal.append(
                "GPUDriverCaptureReady",
                c.capture_record_id(journal.binding, "GPUDriverCaptureReady", value),
                value,
            )
        assert journal.bundle() == before


@pytest.mark.parametrize("installed", [True, c.V2], indirect=True)
@pytest.mark.parametrize("fault", ["coverage", "miss"])
def test_live_probe_coverage_loss_after_ready_rejects_before_claim_attempt_or_grant(
    installed, fault
):
    capture, setup, counters = installed
    journal = capture.authority.journal
    raw, effects = journal.bundle(), len(setup[5])
    if fault == "coverage":
        counters["fault"] = "coverage"
    else:
        rows = deepcopy(capture.actor.traces[0].baseline_coverage)
        rows[0]["kernel_probe_missed"] = 1
        capture.actor.traces[0].baseline_coverage = rows
    with pytest.raises(ValueError):
        setup[2].allocate()
    assert journal.bundle() == raw and not setup[3].gpu_claims
    assert not setup[2].attempted and len(setup[5]) == effects
    assert counters["observations"] == 0
    if fault == "coverage":
        assert capture.actor.failed and capture.actor.finished.is_set()
        assert not capture.actor.thread.is_alive() and capture.actor.closed == {0, 1}
    else:
        assert capture.actor.thread.is_alive() and not capture.actor.failed
    assert not fixture.rows(capture)


def test_legacy_journal_without_new_capture_records_still_replays_exact_old_shape(
    installed, tmp_path
):
    capture, setup, _ = installed
    setup[2].allocate()
    value = capture.retain()
    with clone_prefix(
        capture, tmp_path, "NOT-PRESENT", omit=("GPUDriverCaptureStart", "GPUDriverCaptureReady")
    ) as journal:
        state = journal.state()
        assert "gpu_driver_capture_start" not in state and "gpu_driver_capture_ready" not in state
        assert state["gpu_driver_observations"] == [value]
        assert (
            state["gpu_allocation_open"] == capture.authority.journal.state()["gpu_allocation_open"]
        )
