"""Original V5 signed S1/pins/recovery. Kernel/driver/authority are TEST only."""

import threading
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_rm_resource_contract as reports
import test_runtime_target_driver as f
import test_runtime_target_resource_capture as prior_capture
import test_runtime_target_resource_pins as prior_pins
from gpu_platform_agent import runtime_rm_imported_resource_graph as native
from gpu_platform_evidence import runtime_rm_imported_resource_graph as graph
from gpu_platform_evidence import runtime_target_driver as c
from gpu_platform_evidence import runtime_target_trace_pins as pin_contract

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


def coverage():
    return [
        dict(
            kind=kind,
            link_id=2001 + i,
            program_id=2101 + i,
            program_tag="c" * 16,
            kernel_probe_missed=0,
            BPF_recursion_missed=0,
        )
        for i, kind in enumerate(
            ("destroy-return", "destroy-entry", "create-return", "create-entry") * 5
        )
    ]


def value(*, mappings=1, freed=False):
    assert mappings == 1
    return dict(
        profile=graph.PROFILE,
        resources=[
            reports.row(mode, int(i >= 2), int(i >= 2 and freed))
            for i, mode in enumerate(graph.MODES)
        ],
        prospective_page_DMA_edges=0,
        positive_unmap_and_same_generation_page_free=0,
        prospective_SGT_DMA_edges=1,
        positive_unmap_and_same_generation_unregister=int(freed),
        unresolved_or_preexisting_DMA_inputs=0,
        prospective_import_SGT_edges=1,
        positive_unregister_and_import_release=int(freed),
        unresolved_SGT_inputs=0,
        positive_complete_import_SGT_DMA_chains=int(freed),
        **{k: False for k in graph.FALSE.split()},
    )


@pytest.fixture
def resource_kernel(monkeypatch):
    # Reuse failure/owner/thread test ports; replace only this TEST module's providers.
    monkeypatch.setattr(
        prior_capture,
        "native",
        SimpleNamespace(RMResourceGraphTrace=native.RMImportedResourceGraphTrace),
    )
    monkeypatch.setattr(prior_capture, "coverage", coverage)
    monkeypatch.setattr(prior_capture, "reports", SimpleNamespace(value=value, row=reports.row))
    monkeypatch.setattr(prior_capture, "graph", graph)
    return prior_capture.resource_kernel.__wrapped__(monkeypatch)


@pytest.fixture
def installed(setup, monkeypatch, tmp_path, request, resource_kernel):
    stream = f.installed.__wrapped__(
        setup, monkeypatch, tmp_path, SimpleNamespace(param=getattr(request, "param", c.V5))
    )
    result = next(stream)
    try:
        yield (*result, resource_kernel)
    finally:
        next(stream, None)


@pytest.mark.parametrize("installed", [c.V5, (False, c.V5)], indirect=True)
def test_signed_V5_start_ready_38_hooks_before_grant_and_same_original_snapshot(installed):
    capture, setup, state, control = installed
    ready = capture.authority.journal.state()["gpu_driver_capture_ready"]
    assert ready["observation_profile"] == c.V5 and not setup[3].gpu_claims
    assert all(len(ready["capture"][k]) == 4 for k in c.IMPORTED_COVERAGE.split())
    rows = ready["capture"]["RM_coverage"] + ready["capture"]["UVM_coverage"]
    rows += ready["capture"]["generation_OS_coverage"] + ready["capture"]["generation_RW_coverage"]
    rows += sum([ready["capture"][k] for k in c.IMPORTED_COVERAGE.split()], [])
    assert len(rows) == len({r["link_id"] for r in rows}) == 38
    setup[2].allocate()
    state["generation"] = 2
    control["pending"] = True
    pending = capture.retain()
    assert pending["profile"] == c.V5 and not c.objects_drained(pending)
    control["pending"] = False
    complete = capture.retain()
    assert complete["RM_resources"]["positive_complete_import_SGT_DMA_chains"] == 1
    assert c.objects_drained(complete) and all(complete[k] is False for k in c.FALSE.split())
    assert capture.retain() == complete
    capture.close()
    assert control["constructed"] == 1 and control["closed"] == 1


@pytest.fixture
def pin_setup(setup, monkeypatch, tmp_path, resource_kernel):
    return prior_pins.pin_setup.__wrapped__(
        setup, monkeypatch, tmp_path, resource_kernel, imported=True
    )


@pytest.fixture
def pinned(pin_setup):
    stream = pin_setup.start(c.V5)
    result = next(stream)
    try:
        yield (*result, pin_setup)
    finally:
        next(stream, None)


def test_original_V5_115_pins_with_explicit_dependencies_and_closed_legacy_profiles(pinned):
    capture, setup, _, p = pinned
    state = capture.authority.journal.state()
    d = state["gpu_driver_capture_pin_intent"]["declaration"]
    receipt = state["gpu_driver_capture_pins"]["receipt"]
    assert d["profile"] == receipt["profile"] == pin_contract.IMPORTED
    assert len(d["objects"]) == len(receipt["pins"]) == len(p.state["effects"]) == 115
    assert sum(r["object"]["kind"] == "map" for r in d["objects"]) == 39
    assert not setup[3].gpu_claims and capture.actor.profile == c.V5
    pin_contract.validate_receipt(receipt, state["gpu_driver_capture_pin_intent"])
    for fault in (
        "missing",
        "SGT-dependency",
        "import-dependency",
        "foreign-map",
        "wrong-name",
        "V4-downgrade",
        "wrong-shape",
    ):
        changed = deepcopy(d)
        rows = {r["role"]: r["object"] for r in changed["objects"]}
        if fault == "missing":
            changed["objects"].pop()
        elif fault == "SGT-dependency":
            rows["DMA/program-create-entry"]["map_ids"].remove(rows["SGT/map-objects"]["id"])
        elif fault == "import-dependency":
            rows["SGT/program-create-return"]["map_ids"].remove(rows["IMPORT/map-objects"]["id"])
        elif fault == "foreign-map":
            rows["SGT/program-create-entry"]["map_ids"].append(99999)
        elif fault == "wrong-name":
            rows["SGT/link-create-entry"]["name"] = "nv_alloc_system_pages"
        elif fault == "wrong-shape":
            rows["SGT/map-history"]["value_size"] = 24
        else:
            changed["profile"] = pin_contract.RESOURCES
        with pytest.raises(ValueError):
            pin_contract._validate(changed)
    capture.close()
    assert len(list(p.directory.iterdir())) == 115
    assert capture.actor.closed == {0, 1, 2, 3}


@pytest.mark.parametrize("lost", [52, 115])
def test_partial_or_last_pin_response_loss_keeps_original_intent_and_never_grants(pin_setup, lost):
    p = pin_setup
    p.state["pin_loss"] = lost
    stream = p.start(c.V5)
    with pytest.raises((OSError, ValueError)):
        next(stream)
    capture = p.setup[1].handler.authority.gpu_allocation_issuer.driver_lifecycle
    state = capture.authority.journal.state()
    assert len(p.state["effects"]) == len(list(p.directory.iterdir())) == lost
    assert len(state["gpu_driver_capture_pin_intent"]["declaration"]["objects"]) == 115
    assert (
        state.get("gpu_driver_capture_pins") is None
        and state.get("gpu_driver_capture_ready") is None
    )
    assert not p.setup[3].gpu_claims and capture.failed and capture.closed


@pytest.fixture
def original(pin_setup, tmp_path, monkeypatch):
    stream = prior_pins.original.__wrapped__(pin_setup, tmp_path, monkeypatch, imported=True)
    result = next(stream)
    try:
        yield result
    finally:
        next(stream, None)


def test_original_V5_owner_loss_keyless_read_uses_same_import_SGT_DMA_history(original):
    s = original
    prior_pins.prior.recovery.release(s)
    database = Path(s.value["directory"], "boundary.sqlite3")
    before = database.read_bytes()
    pins = sorted((p.name, p.stat().st_ino) for p in s.p.directory.iterdir())
    for _ in range(2):
        with closing(prior_pins.prior.recovery.reader(s)) as reader:
            result = reader.sample()
            report = result["RM_resources"]
            assert report["profile"] == graph.PROFILE
            assert report["positive_complete_import_SGT_DMA_chains"] == 1
            assert report["positive_unmap_and_same_generation_unregister"] == 1
            assert (
                not result["continuity_verified"] and not result["all_target_GPU_resources_proven"]
            )
            assert all(report[k] is False for k in graph.FALSE.split())
    assert database.read_bytes() == before
    assert sorted((p.name, p.stat().st_ino) for p in s.p.directory.iterdir()) == pins
    assert len(s.p.state["effects"]) == 115


def test_explicit_V5_actor_shape_is_four_ports_without_starting_native_work():
    from gpu_platform_agent.runtime_target_driver_actor import OriginalTargetTraceActor

    actor = OriginalTargetTraceActor("TEST-boot", 77, 4, profile=c.V5)
    assert actor.indices() == (0, 1, 2, 3) and not actor.attempted
    assert threading.get_native_id() == actor.pid


def test_V5_concurrent_callers_keep_one_original_actor_and_never_rearm(installed):
    prior_capture.test_many_callers_keep_one_original_resource_actor_and_no_rearm(installed)


@pytest.mark.parametrize("installed", [c.V5, (False, c.V5)], indirect=True)
def test_V5_second_signed_observation_replays_original_imported_graph(installed):
    capture, setup, state, _control = installed
    setup[2].allocate()
    first = capture.retain()
    state["generation"] = 2
    second = capture.retain()
    journal = capture.authority.journal
    rows = journal.state()["gpu_driver_observations"]
    assert rows == [first, second]
    assert second["RM_resources"]["profile"] == graph.PROFILE
    assert all(second[key] is False for key in c.FALSE.split())
    assert capture.retain() == second and journal.state()["gpu_driver_observations"] == rows
    capture.close()


def test_signed_V5_observation_rejects_downgrade_regression_foreign_hooks_and_authority(installed):
    capture, setup, _, _ = installed
    setup[2].allocate()
    row = capture.retain()
    journal = capture.authority.journal
    before = journal.state()
    for fault in ("missing", "authority", "V4", "regression", "SGT-hook", "leak"):
        changed = deepcopy(row)
        if fault == "missing":
            del changed["RM_resources"]
        elif fault == "authority":
            changed["RM_resources"]["settlement_authorized"] = True
        elif fault == "V4":
            changed["profile"] = c.V4
        elif fault == "regression":
            changed["RM_resources"] = dict(
                profile=graph.PROFILE,
                resources=[reports.row(mode, 0, 0) for mode in graph.MODES],
                **{k: 0 for k in graph.COUNTS.split()},
                **{k: False for k in graph.FALSE.split()},
            )
            graph.validate(changed["RM_resources"])
        elif fault == "SGT-hook":
            changed["capture"]["resource_SGT_coverage"][0]["program_id"] = 99999
        else:
            changed["RM_resources"]["pointer"] = 123
        with pytest.raises(ValueError):
            journal.append("GPUDriverObservation", c.record_id(journal.binding, changed), changed)
        assert journal.state() == before


@pytest.mark.parametrize("fault", ["read", "race", "coverage", "authority"])
def test_V5_snapshot_failure_closes_original_actor_and_cannot_retry(installed, fault):
    prior_capture.test_original_resource_failure_closes_same_actor_and_never_resamples(
        installed, fault
    )


@pytest.mark.parametrize("committed", [False, True])
def test_V5_ready_response_loss_keeps_start_and_never_grants(
    setup, monkeypatch, tmp_path, resource_kernel, committed
):
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal

    append = SignedDispatchJournal.append

    def lost(journal, kind, *args):
        if kind == "GPUDriverCaptureReady":
            if committed:
                append(journal, kind, *args)
            raise OSError("TEST V5 readiness response lost")
        return append(journal, kind, *args)

    monkeypatch.setattr(SignedDispatchJournal, "append", lost)
    stream = f.installed.__wrapped__(setup, monkeypatch, tmp_path, SimpleNamespace(param=c.V5))
    with pytest.raises(OSError):
        next(stream)
    capture = setup[1].handler.authority.gpu_allocation_issuer.driver_lifecycle
    assert capture.closed and capture.failed and not capture.actor.thread.is_alive()
    assert capture.actor.closed == {0, 1, 2, 3} and not setup[3].gpu_claims
    state = capture.authority.journal.state()
    assert state["gpu_driver_capture_start"]["observation_profile"] == c.V5
    assert (state.get("gpu_driver_capture_ready") is not None) == committed
    assert resource_kernel["constructed"] == resource_kernel["closed"] == 1


def test_V5_partial_graph_attach_failure_closes_original_ports_without_grant(
    setup, monkeypatch, tmp_path, resource_kernel
):
    resource_kernel["fault"] = "start"
    stream = f.installed.__wrapped__(setup, monkeypatch, tmp_path, SimpleNamespace(param=c.V5))
    with pytest.raises(ValueError):
        next(stream)
    capture = setup[1].handler.authority.gpu_allocation_issuer.driver_lifecycle
    assert capture.closed and capture.failed and capture.actor.closed == {0, 1, 2, 3}
    assert not capture.actor.thread.is_alive() and not setup[3].gpu_claims
    assert resource_kernel["constructed"] == resource_kernel["closed"] == 1
    state = capture.authority.journal.state()
    assert state["gpu_driver_capture_start"]["observation_profile"] == c.V5
    assert state.get("gpu_driver_capture_ready") is None
