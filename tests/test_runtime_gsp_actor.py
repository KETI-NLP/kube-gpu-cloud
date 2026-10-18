"""Real signed S1/rendezvous threads; kernel/FD/worker inputs explicitly TEST."""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_runtime_gsp_raw as fixture
from gpu_platform_agent import gsp_actor_port as port_module
from gpu_platform_agent.gsp_origin_trace import _OriginTrace
from gpu_platform_agent.runtime_gsp_observation import OriginalGSPObservationPublisher
from gpu_platform_agent.runtime_gsp_origin import MODE, OriginalGSPOriginCapture
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from test_gsp_allocation_origin import VM
from test_gsp_origin_trace import configure
from test_runtime_gsp_observation import box_for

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
raw = fixture.raw


@pytest.mark.parametrize("installed", [True], indirect=True)
@pytest.mark.parametrize("operation", ["links", "close"])
def test_same_actor_terminal_race_preserves_signed_Planned_and_exact_cleanup(
    sensor, raw, monkeypatch, operation
):
    value, state = started(sensor)
    value.retain(expected_head=value.recorder.journal.state()["head"])
    before = value.recorder._entry(MODE)["raw"]
    actor = value.actor
    original = actor._exchange
    entered, release = threading.Event(), threading.Event()

    def paused(selected, request, before_io=None):
        if selected == "gsp-origin" and request[0] == operation:
            entered.set()
            assert release.wait(5)
        return original(selected, request, before_io)

    monkeypatch.setattr(actor, "_exchange", paused)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(
            value.close, reason="Planned", expected_head=value.recorder.journal.state()["head"]
        )
        try:
            assert entered.wait(3) and not future.done()
            actor.close()
            assert actor.finished.is_set() and not actor.thread.is_alive()
        finally:
            release.set()
        future.result(timeout=5)
    entry = value.recorder._entry(MODE)
    assert entry["raw"] == before
    assert entry["end"]["reason"] == "Planned"
    assert entry["end"]["resources_closed"] is entry["cleanup"]["resources_closed"] is True
    assert state["closed"] == list(reversed(actor.origin.trace.fds))
    assert state["ops"].count(("extra", 10)) == 1
    assert not actor.cleanup_failed


@pytest.fixture
def sensor(raw, monkeypatch):
    _, capture, *_ = raw
    assert capture.threaded
    states, writes = [], []
    controls = dict(ready=False, read=False, live=True)
    init = _OriginTrace.__init__
    sensor = OriginalGSPOriginCapture(capture)
    capture.gsp_origin = capture.gsp_origin_pin = sensor
    append = sensor.recorder.journal.append
    original_current = sensor.recorder._current

    def current():
        assert threading.get_native_id() != capture.actor.thread.native_id
        assert controls["live"]
        original_current()

    def store(kind, *args):
        assert threading.get_native_id() != capture.actor.thread.native_id
        result = append(kind, *args)
        writes.append(kind)
        if kind == "GSPDiagnosticReady":
            controls["ready"] = True
        if kind == "GSPDiagnosticRead":
            controls["read"] = True
        return result

    def install(self, current, scope):
        from gpu_platform_agent import runtime_uvm_lifecycle_probe as shared

        monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))
        init(self, current, scope)
        state = configure(monkeypatch, self)
        state["before_arm"] = lambda: controls["ready"] or pytest.fail("Ready BEFORE arm")
        state["after_map"] = lambda: controls["read"] or pytest.fail("Read BEFORE sample")
        states.append(state)

    monkeypatch.setattr(sensor.recorder, "_current", current)
    monkeypatch.setattr(sensor.recorder.journal, "append", store)
    monkeypatch.setattr(_OriginTrace, "__init__", install)
    monkeypatch.setattr(port_module, "_compiled_profile", lambda cb: cb())
    monkeypatch.setattr(port_module, "resolve_send", lambda cb: (cb(), 0x1000000)[1])
    try:
        yield sensor, states, writes, controls
    finally:
        if not sensor.closed:
            sensor.close(reason="Gap", expected_head=sensor.recorder.journal.state()["head"])


def started(sensor):
    value, states, *_ = sensor
    value.start(expected_head=value.recorder.journal.state()["head"])
    vm = VM(value.actor.origin.trace.scope)
    vm.tx()
    states[0]["raw"] = vm.raw
    return value, states[0]


@pytest.mark.parametrize("installed", [True], indirect=True)
def test_original_S1_writer_stays_on_caller_while_FDs_stay_on_same_actor_across_workers(
    sensor, raw, tmp_path
):
    value, _, writes, _ = sensor
    with ThreadPoolExecutor(max_workers=1) as pool:
        _, state = pool.submit(started, sensor).result(timeout=10)
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(
            raw[1].retain_gsp_origin, expected_head=value.recorder.journal.state()["head"]
        ).result(timeout=10)
    assert result["status"]["phase"] == 2
    with ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(
            value.close, reason="Planned", expected_head=value.recorder.journal.state()["head"]
        ).result(timeout=10)
    assert writes[-6:] == [
        "GSPDiagnosticBegin",
        "GSPDiagnosticReady",
        "GSPDiagnosticRead",
        "GSPDiagnosticRaw",
        "GSPDiagnosticEnd",
        "GSPDiagnosticCleanup",
    ]
    actual = value.actor.origin.trace
    assert actual.owner == (value.owner[0], value.actor.thread.native_id)
    assert state["closed"] == list(reversed(actual.fds))
    assert not value.actor.failed and value.actor.thread.is_alive()
    box = box_for(raw, tmp_path)
    try:
        assert OriginalGSPObservationPublisher(value.recorder, box).copy()["retained"] == 6
    finally:
        box.close()


@pytest.mark.parametrize("installed", [True], indirect=True)
def test_post_map_revocation_preserves_original_raw_and_ScopeLost_before_actor_cleanup(sensor):
    value, state = started(sensor)
    state["after_map"] = lambda: sensor[3].update(live=False)
    with pytest.raises(GSPRawRejected):
        value.retain(expected_head=value.recorder.journal.state()["head"])
    entry = value.recorder._entry(MODE)
    assert entry["raw"]["current_after_read"] is False and entry["end"]["reason"] == "ScopeLost"
    assert entry["cleanup"]["resources_closed"] is True
    assert value.closed and value.actor.origin.close_result is True
    assert not value.actor.failed and value.actor.thread.is_alive()


@pytest.mark.parametrize("installed", [True], indirect=True)
def test_consumed_Read_response_loss_never_resamples_or_reconstructs_actor(sensor, monkeypatch):
    value, state = started(sensor)
    append = value.recorder.journal.append

    def uncertain(kind, *args):
        result = append(kind, *args)
        if kind == "GSPDiagnosticRead":
            raise OSError("TEST consuming Read response lost")
        return result

    monkeypatch.setattr(value.recorder.journal, "append", uncertain)
    with pytest.raises(GSPRawRejected):
        value.retain(expected_head=value.recorder.journal.state()["head"])
    entry = value.recorder._entry(MODE)
    assert "read" in entry and "raw" not in entry and entry["end"]["reason"] == "Gap"
    before = list(state["ops"])
    with pytest.raises(GSPRawRejected):
        value.retain(expected_head=value.recorder.journal.state()["head"])
    assert state["ops"] == before and value.closed and not value.actor.failed


@pytest.mark.parametrize("installed", [True], indirect=True)
def test_concurrent_worker_reads_replay_one_committed_raw_without_second_map_sample(sensor):
    value, state = started(sensor)
    reads = []
    state["after_map"] = lambda: reads.append(True)
    before = value.recorder.journal.state()["head"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(lambda _: value.retain(expected_head=before), range(2)))
    assert rows[0] == rows[1] == value.recorder._entry(MODE)["raw"]
    assert reads == [True] and not value.closed
    original = list(state["ops"])
    with pytest.raises(GSPRawRejected):
        value.start(expected_head=before)
    assert state["ops"] == original and not value.closed


@pytest.mark.parametrize("installed", [True], indirect=True)
@pytest.mark.parametrize("journal_loss", [False, True])
def test_terminal_original_owner_closes_actor_FDs_even_when_S1_receipt_is_unavailable(
    sensor, raw, monkeypatch, journal_loss
):
    value, state = started(sensor)
    capture = raw[1]
    if journal_loss:
        with monkeypatch.context() as patch:

            def unavailable():
                raise OSError("TEST original journal unavailable")

            patch.setattr(value.recorder.journal, "state", unavailable)
            with pytest.raises(ValueError):
                capture.close()
    else:
        capture.close()
    assert capture.closed and value.closed and capture.actor.finished.is_set()
    actual = capture.actor.origin.trace
    assert state["closed"] == list(reversed(actual.fds))
    original = list(state["ops"])
    if journal_loss:
        # SAME owner's restored journal may record cleanup, never recreate FDs.
        assert "end" not in value.recorder._entry(MODE)
        capture.close()
    entry = value.recorder._entry(MODE)
    assert "read" not in entry and "raw" not in entry and entry["end"]["reason"] == "Gap"
    assert entry["cleanup"]["resources_closed"] is True
    assert state["ops"] == original
