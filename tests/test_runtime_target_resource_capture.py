"""Original signed S1/actor integration; ALL driver/kernel inputs are TEST."""

import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace

import pytest
import test_runtime_rm_resource_contract as reports
import test_runtime_target_driver as f
from gpu_platform_agent import runtime_rm_resource_graph as native
from gpu_platform_evidence import runtime_rm_resource_graph as graph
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
            ("destroy-return", "destroy-entry", "create-return", "create-entry") * 4
        )
    ]


@pytest.fixture
def resource_kernel(monkeypatch):
    control = dict(pending=False, fault=None, constructed=0, closed=0, reads=0)

    def enter(pack):
        pack.current()
        assert not pack.started
        pack.started = True
        pack.tid = threading.get_native_id()
        control["constructed"] += 1
        pack.baseline_coverage = coverage()
        if control["fault"] == "start":
            raise OSError("TEST partial resource hook")
        return pack

    def state(pack):
        pack.current()
        assert pack.tid == threading.get_native_id() and not pack.closed
        control["reads"] += 1
        if control["fault"] == "read":
            raise OSError("TEST lost resource map")
        value = reports.value(mappings=1, freed=not control["pending"])
        if control["fault"] == "race":
            value["resources"][3] = reports.row(graph.MODES[3], control["reads"], control["reads"])
        if control["fault"] == "authority":
            value[graph.FALSE.split()[0]] = True
        return value

    def covered(pack):
        pack.current()
        assert not pack.closed and pack.tid == threading.get_native_id()
        rows = coverage()
        if control["fault"] == "coverage":
            rows[-1]["kernel_probe_missed"] = 1
        return rows

    def close(pack):
        if not pack.closed:
            pack.closed = True
            control["closed"] += 1

    monkeypatch.setattr(native.RMResourceGraphTrace, "__enter__", enter)
    monkeypatch.setattr(native.RMResourceGraphTrace, "state", state)
    monkeypatch.setattr(native.RMResourceGraphTrace, "coverage", covered)
    monkeypatch.setattr(native.RMResourceGraphTrace, "close", close)
    return control


@pytest.fixture
def installed(setup, monkeypatch, tmp_path, request, resource_kernel):
    stream = f.installed.__wrapped__(
        setup, monkeypatch, tmp_path, SimpleNamespace(param=getattr(request, "param", c.V4))
    )
    result = next(stream)
    try:
        yield (*result, resource_kernel)
    finally:
        next(stream, None)


@pytest.mark.parametrize("installed", [c.V4, (False, c.V4)], indirect=True)
def test_signed_start_ready_before_grant_full_resource_report_and_exact_replay(installed):
    capture, setup, state, control = installed
    ready = capture.authority.journal.state()["gpu_driver_capture_ready"]
    assert len(capture.traces) == 4 and not setup[3].gpu_claims
    assert all(len(ready["capture"][key]) == 4 for key in c.RESOURCE_COVERAGE.split())
    setup[2].allocate()
    state["generation"] = 2
    value = capture.retain()
    graph.validate(value["RM_resources"])
    assert c.objects_drained(value)
    assert all(value[key] is False for key in c.FALSE.split())
    sequence = capture.authority.journal.state()["sequence"]
    assert capture.retain() == value
    assert capture.authority.journal.state()["sequence"] == sequence
    assert control["constructed"] == 1


def test_many_callers_keep_one_original_resource_actor_and_no_rearm(installed):
    capture, setup, _, control = installed
    setup[2].allocate()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: capture.retain(), range(4)))
    assert all(row == results[0] for row in results)
    actor = capture.actor
    capture.close()
    assert actor.finished.is_set() and actor.closed == {0, 1, 2, 3}
    assert control["constructed"] == control["closed"] == 1
    with pytest.raises(ValueError):
        actor.start()


def test_pending_resource_never_closes_capture_on_original_close_until_positive_free(
    installed, monkeypatch
):
    capture, setup, _, control = installed
    setup[2].allocate()
    control["pending"] = True
    assert not c.objects_drained(capture.retain())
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

    assert close()["driver_observation_pending"]
    assert capture.actor.thread.is_alive()
    assert capture.authority.journal.state().get("gpu_allocation_close") is None
    control["pending"] = False
    assert close()["driver_observation_closed"]
    assert f.rows(capture)[-1]["capture_closed"]
    assert all(f.rows(capture)[-1][key] is False for key in c.FALSE.split())


@pytest.mark.parametrize("fault", ["read", "race", "coverage", "authority"])
def test_original_resource_failure_closes_same_actor_and_never_resamples(installed, fault):
    capture, setup, _, control = installed
    setup[2].allocate()
    before = capture.authority.journal.state()["sequence"]
    control["fault"] = fault
    with pytest.raises((ValueError, OSError)):
        capture.retain()
    assert capture.failed and capture.closed and not capture.actor.thread.is_alive()
    control["fault"] = None
    with pytest.raises(ValueError):
        capture.retain()
    assert capture.authority.journal.state()["sequence"] == before
    assert control["constructed"] == control["closed"] == 1


def test_signed_resource_bytes_reject_downgrade_authority_regression_and_foreign_coverage(
    installed,
):
    capture, setup, _, _ = installed
    setup[2].allocate()
    row = capture.retain()
    j = capture.authority.journal
    before = j.state()
    for fault in ("missing", "authority", "downgrade", "regression", "foreign", "leak"):
        value = deepcopy(row)
        if fault == "missing":
            del value["RM_resources"]
        elif fault == "authority":
            value["RM_resources"][graph.FALSE.split()[1]] = True
        elif fault == "downgrade":
            value["profile"] = c.V3
        elif fault == "regression":
            value["RM_resources"] = reports.value(pages=0, mappings=0)
        elif fault == "leak":
            value["RM_resources"]["pointer"] = 123
        else:
            value["capture"][c.RESOURCE_COVERAGE.split()[0]][0]["program_id"] = 9999
        with pytest.raises(ValueError):
            j.append("GPUDriverObservation", c.record_id(j.binding, value), value)
        assert j.state() == before


@pytest.mark.parametrize("committed", [False, True])
def test_ready_response_loss_keeps_start_and_closes_all_original_traces_without_grant(
    setup, monkeypatch, tmp_path, resource_kernel, committed
):
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal

    append = SignedDispatchJournal.append

    def lost(journal, kind, *args):
        if kind == "GPUDriverCaptureReady":
            if committed:
                append(journal, kind, *args)
            raise OSError("TEST lost readiness response")
        return append(journal, kind, *args)

    monkeypatch.setattr(SignedDispatchJournal, "append", lost)
    stream = f.installed.__wrapped__(setup, monkeypatch, tmp_path, SimpleNamespace(param=c.V4))
    with pytest.raises(OSError):
        next(stream)
    capture = setup[1].handler.authority.gpu_allocation_issuer.driver_lifecycle
    assert capture.closed and capture.failed and not capture.actor.thread.is_alive()
    assert capture.actor.closed == {0, 1, 2, 3} and not setup[3].gpu_claims
    state = capture.authority.journal.state()
    assert state["gpu_driver_capture_start"] is not None
    assert (state.get("gpu_driver_capture_ready") is not None) == committed
    assert resource_kernel["constructed"] == resource_kernel["closed"] == 1


def test_partial_graph_attachment_failure_closes_original_actor_before_any_grant(
    setup, monkeypatch, tmp_path, resource_kernel
):
    resource_kernel["fault"] = "start"
    stream = f.installed.__wrapped__(setup, monkeypatch, tmp_path, SimpleNamespace(param=c.V4))
    with pytest.raises(ValueError):
        next(stream)
    capture = setup[1].handler.authority.gpu_allocation_issuer.driver_lifecycle
    assert capture.closed and capture.failed and capture.actor.closed == {0, 1, 2, 3}
    assert not capture.actor.thread.is_alive() and not setup[3].gpu_claims
    assert resource_kernel["constructed"] == resource_kernel["closed"] == 1
    state = capture.authority.journal.state()
    assert state["gpu_driver_capture_start"] is not None
    assert state.get("gpu_driver_capture_ready") is None
