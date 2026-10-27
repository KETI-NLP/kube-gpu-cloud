"""Real original S1/SQLite/threads; fake kernel/native scalar producer only."""

# ruff: noqa: F811
import json
import multiprocessing
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from gpu_platform_agent import rm_history_actor_port as actor_port
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_observation import OriginalGSPObservationPublisher
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected, GSPRawStale
from gpu_platform_evidence import gsp_observation
from gpu_platform_evidence.runtime_target_driver import V2
from test_rm_dispatch_history import VM, alloc, free
from test_rm_history_s1 import coverage
from test_runtime_gsp_observation import box_for
from test_runtime_gsp_raw import (  # noqa: F401
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    native_os,
    native_setup,
    prepared,
    setup,
    target,
)

pytestmark = pytest.mark.parametrize("installed", [False, V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch):
    capture, setup, counters = installed
    setup[2].allocate()
    events, control = [], dict(fault=None, after_read=lambda: None)
    append = capture.authority.journal.append

    def committed(kind, *args):
        if s.threaded:
            assert threading.get_native_id() != s.actor.thread.native_id
        result = append(kind, *args)
        control["entry"] = s.recorder._entry(s.MODE)
        return result

    monkeypatch.setattr(capture.authority.journal, "append", committed)

    class Trace:
        def __init__(self, current, scope):
            self.current, self.scope = current, scope
            self.tid = threading.get_native_id()
            self.baseline_coverage = coverage()
            self.close_result = None
            self.arm_attempted = self.seal_attempted = self.sample_attempted = False
            self.vm = VM(scope)
            events.append(("construct", self.tid))

        def call(self, name, authorize=True):
            assert self.tid == threading.get_native_id()
            if authorize:
                self.current()
            events.append((name, self.tid))
            if control["fault"] == name:
                raise OSError("TEST native failure")

        def __enter__(self):
            entry = control["entry"]
            assert "begin" in entry and "ready" not in entry
            self.call("install")
            return self

        def arm(self):
            assert not self.arm_attempted
            self.arm_attempted = True
            entry = control["entry"]
            assert "ready" in entry and "read" not in entry
            self.call("arm")

        def seal(self):
            assert self.arm_attempted and not self.seal_attempted
            self.seal_attempted = True
            entry = control["entry"]
            assert "read" in entry and "raw" not in entry
            self.call("seal")
            self.vm.event(alloc(obj=11))
            self.vm.event(free(11), command=0x29)
            assert self.vm.seal() == 1
            if control["fault"] == "hole":
                self.vm.put(self.vm.RECORDS, 0)

        def sample(self):
            assert self.seal_attempted and not self.sample_attempted
            self.sample_attempted = True
            self.call("sample")
            result = self.vm.projection(), coverage()
            control["after_read"]()
            return result

        def final_links(self):
            self.call("links", False)
            return coverage()

        def close(self):
            assert self.close_result is None
            self.close_result = False
            self.call("close", False)
            self.close_result = True

    monkeypatch.setattr(m, "_HistoryTrace", Trace)
    monkeypatch.setattr(actor_port, "_HistoryTrace", Trace)
    monkeypatch.setattr(m, "_context", lambda boot, current, **_: (current, 1, 1))
    monkeypatch.setattr(m, "_compiled_profile", lambda current: current())
    monkeypatch.setattr(actor_port, "_compiled_profile", lambda current: current())
    s = m.OriginalRMHistoryCapture(capture)
    capture.rm_history = capture.rm_history_pin = s
    return s, events, control, capture


def start(sensor):
    s = sensor[0]
    s.start(expected_head=s.recorder.journal.state()["head"])
    return s


def assert_same_retained_retry(sensor, raw):
    """Same-owner replay keeps every original graph, journal and sensor event."""
    s, events, *_ = sensor
    views = {name: value for name, value in vars(s).items() if name.startswith("last_")}
    assert views and any(value is not None for value in views.values())
    journal = s.recorder.journal.state()
    before = list(events)
    for expected_head in ("0" * 64, journal["head"]):
        assert s.retain(expected_head=expected_head) == raw
        assert events == before
        assert s.recorder.journal.state() == journal
        current = {name: value for name, value in vars(s).items() if name.startswith("last_")}
        assert current.keys() == views.keys()
        assert all(current[name] is value for name, value in views.items())


def test_begin_ready_Read_seal_Raw_before_decode_same_owner_no_grant(sensor, monkeypatch):
    s = start(sensor)
    original = m.lineage.decode

    def decode(*args, **kwargs):
        assert "raw" in s.recorder._entry(s.MODE)
        return original(*args, **kwargs)

    monkeypatch.setattr(m.lineage, "decode", decode)
    value = s.recorder.capture.retain_rm_history(expected_head=s.recorder.journal.state()["head"])
    assert value["mode"] == s.MODE and s.last_diagnostic.native_metadata_closed
    assert not s.last_diagnostic.physical_authority and not s.last_diagnostic.accounting_eligible
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Planned" and entry["cleanup"]["resources_closed"]
    assert (
        [name for name, _ in sensor[1]].count("seal")
        == [name for name, _ in sensor[1]].count("sample")
        == 1
    )
    if s.threaded:
        assert {tid for _, tid in sensor[1]} == {s.actor.thread.native_id}


def test_known_Raw_retry_preserves_original_decoded_graph(sensor):
    s = start(sensor)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    original = s.last_diagnostic, s.last_resource_inventory
    bundle = s.recorder.journal.bundle()
    assert s.retain(expected_head="0" * 64) == raw
    assert s.last_diagnostic is original[0]
    assert s.last_resource_inventory is original[1]
    assert s.recorder.journal.bundle() == bundle
    assert [name for name, _ in sensor[1]].count("sample") == 1


def test_known_Raw_never_calls_decoder_again_and_serializes_owned_readers(sensor, monkeypatch):
    s = start(sensor)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    original = s.last_diagnostic, s.last_resource_inventory
    monkeypatch.setattr(m.lineage, "decode", lambda *a, **kw: pytest.fail("no second decode"))
    if s.threaded:
        with ThreadPoolExecutor(max_workers=2) as pool:
            answers = list(pool.map(lambda _: s.retain(expected_head="0" * 64), range(2)))
    else:
        answers = [s.retain(expected_head="0" * 64) for _ in range(2)]
    assert answers == [raw, raw]
    assert s.last_diagnostic is original[0] and s.last_resource_inventory is original[1]


@pytest.mark.parametrize("field", ["last_diagnostic", "last_resource_inventory"])
def test_known_Raw_rejects_changed_or_equal_foreign_view_without_repair(sensor, field):
    s = start(sensor)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    original = getattr(s, field)
    replacement = deepcopy(original) if original is not None else object()
    if original is not None:
        assert replacement == original
    assert replacement is not original
    setattr(s, field, replacement)
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head="0" * 64)
    assert getattr(s, field) is replacement  # Reject, never adopt or repair the graph.
    entry = s.recorder._entry(s.MODE)
    assert entry["raw"] == raw and entry["end"]["reason"] == "Gap"
    assert entry["cleanup"]["resources_closed"] and s.closed
    assert [name for name, _ in sensor[1]].count("sample") == 1
    assert [name for name, _ in before].count("sample") == 1


def test_known_Raw_does_not_cache_current_permission(sensor, monkeypatch):
    s = start(sensor)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    original = s.last_diagnostic, s.last_resource_inventory

    def revoked():
        raise ValueError("TEST current permission revoked after a successful decode")

    with monkeypatch.context() as patch:
        patch.setattr(s.recorder.capture, "original_current", revoked)
        with pytest.raises(GSPRawRejected):
            s.retain(expected_head="0" * 64)
    assert s.recorder._entry(s.MODE)["raw"] == raw
    assert s.last_diagnostic is original[0] and s.last_resource_inventory is original[1]
    assert [name for name, _ in sensor[1]].count("sample") == 1
    # Inherited ambiguous-Raw handling may retain the original owner. Explicit
    # Owned cleanup, not this denied read or timeout, closes its resources.
    s.close(reason="Gap", expected_head=s.recorder.journal.state()["head"])
    assert s.closed and s.close_result


def test_known_decode_pin_is_not_created_when_parser_fails_after_COMMIT(sensor, monkeypatch):
    s = start(sensor)

    def failed(*args, **kwargs):
        raise ValueError("TEST committed Raw, failed semantic decode")

    monkeypatch.setattr(m.lineage, "decode", failed)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert "raw" in entry and entry["end"]["reason"] == "Gap"
    assert s._retained_decode is None and entry["cleanup"]["resources_closed"]


def test_known_decode_rejects_changed_Raw_port_without_reparsing_or_rewriting_S1(
    sensor, monkeypatch
):
    s = start(sensor)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    pin = s._retained_decode
    changed = deepcopy(raw)
    changed["current_after_read"] = False
    # Explicit TEST corruption of the parent return port, not a journal edit.
    monkeypatch.setattr(m.OriginalGSPOriginCapture, "retain", lambda *a, **kw: changed)
    monkeypatch.setattr(m.lineage, "decode", lambda *a, **kw: pytest.fail("no second decode"))
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head="0" * 64)
    entry = s.recorder._entry(s.MODE)
    assert entry["raw"] == raw and entry["end"]["reason"] == "Gap"
    assert s._retained_decode is pin and entry["cleanup"]["resources_closed"]


def test_successful_decode_in_fork_cannot_adopt_parent_graph_or_touch_owned_capture(sensor):
    s = start(sensor)
    raw = s.retain(expected_head=s.recorder.journal.state()["head"])
    pin = s._retained_decode
    before = s.recorder.journal.bundle(), list(sensor[1])
    receiver, sender = multiprocessing.get_context("fork").Pipe(duplex=False)

    def work():
        try:
            s.retain(expected_head="0" * 64)
        except GSPRawRejected:
            sender.send(True)

    child = multiprocessing.get_context("fork").Process(target=work)
    child.start()
    try:
        assert receiver.poll(3) and receiver.recv() is True
        child.join(3)
        assert child.exitcode == 0
    finally:
        receiver.close()
        sender.close()
    assert s._retained_decode is pin and not s.closed
    assert (s.recorder.journal.bundle(), sensor[1]) == before
    assert s.retain(expected_head="0" * 64) == raw


@pytest.mark.parametrize(
    "phase", ["GSPDiagnosticBegin", "GSPDiagnosticReady", "GSPDiagnosticRead", "GSPDiagnosticRaw"]
)
@pytest.mark.parametrize("committed", [False, True])
def test_commit_uncertainty_never_reinstalls_rearms_reseals_or_resamples(
    sensor, monkeypatch, phase, committed
):
    s = sensor[0]
    if phase in {"GSPDiagnosticRead", "GSPDiagnosticRaw"}:
        start(sensor)
    append = s.recorder.journal.append

    def lost(kind, *args):
        if kind == phase:
            if committed:
                append(kind, *args)
            raise OSError("TEST ambiguous commit")
        return append(kind, *args)

    monkeypatch.setattr(s.recorder.journal, "append", lost)
    with pytest.raises(GSPRawRejected):
        if phase in {"GSPDiagnosticBegin", "GSPDiagnosticReady"}:
            start(sensor)
        else:
            s.retain(expected_head=s.recorder.journal.state()["head"])
    before = list(sensor[1])
    if phase == "GSPDiagnosticRaw" and committed:
        value = s.retain(expected_head="0" * 64)
        assert value == s.recorder._entry(s.MODE)["raw"]
    else:
        with pytest.raises(GSPRawRejected):
            s.retain(expected_head=s.recorder.journal.state()["head"])
    assert sensor[1] == before
    if phase == "GSPDiagnosticReady" and not committed:
        entry = s.recorder._entry(s.MODE)
        assert "ready" not in entry and entry["end"]["links"] == []
        assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
        assert [name for name, _ in before].count("close") == 1


def test_stale_CAS_cannot_consume_Read_seal_or_close_live_history(sensor):
    s = start(sensor)
    before = list(sensor[1])
    with pytest.raises(GSPRawStale):
        s.retain(expected_head="0" * 64)
    assert sensor[1] == before and not s.closed and "read" not in s.recorder._entry(s.MODE)


@pytest.mark.parametrize("fault", ["seal", "sample", "hole"])
def test_native_failure_and_bad_semantics_preserve_Raw_or_intent_then_Gap_cleanup(sensor, fault):
    s = start(sensor)
    sensor[2]["fault"] = fault
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert "read" in entry and ("raw" in entry) == (fault == "hole")
    assert entry["end"]["reason"] in {"ReadFailed", "Gap"} and entry["cleanup"]["resources_closed"]
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert sensor[1] == before and s.closed


def test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup(sensor, monkeypatch):
    s = start(sensor)
    live = [True]
    current = s.recorder.capture.original_current

    def authorized():
        assert live[0]
        current()

    monkeypatch.setattr(s.recorder.capture, "original_current", authorized)
    sensor[2]["after_read"] = lambda: live.__setitem__(0, False)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert not entry["raw"]["current_after_read"] and entry["end"]["reason"] == "ScopeLost"
    assert entry["cleanup"]["resources_closed"] and s.closed
    live[0] = True


def test_missing_permission_cannot_prevent_owned_observer_FD_cleanup(sensor, monkeypatch):
    s = start(sensor)
    with monkeypatch.context() as patch:

        def denied(*args, **kwargs):
            raise OSError("TEST unavailable lease")

        patch.setattr(s.recorder.authority, "lease", denied)
        with pytest.raises(GSPRawRejected):
            s.retain(expected_head=s.recorder.journal.state()["head"])
        assert s.closed and s.close_result
        assert "cleanup" not in s.recorder._entry(s.MODE)
    before = list(sensor[1])
    s.close(reason="Gap", expected_head=s.recorder.journal.state()["head"])
    assert sensor[1] == before
    assert s.recorder._entry(s.MODE)["cleanup"]["resources_closed"]


def test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox(sensor):
    s = start(sensor)
    parent, child = multiprocessing.get_context("fork").Pipe(duplex=False)

    def work():
        try:
            s.retain(expected_head="0" * 64)
        except GSPRawRejected:
            child.send(True)

    process = multiprocessing.get_context("fork").Process(target=work)
    process.start()
    try:
        assert parent.poll(3) and parent.recv() is True
        process.join(3)
        assert process.exitcode == 0 and not s.closed
    finally:
        parent.close()
        child.close()


def test_same_S1_chunks_from_coordinator_no_new_native_read_on_repeat(sensor, tmp_path):
    s = start(sensor)
    box = box_for((s.recorder,), tmp_path)
    try:
        s.retain(expected_head=s.recorder.journal.state()["head"])
        s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
        publisher = OriginalGSPObservationPublisher(s.recorder, box)
        assert publisher.copy()["retained"] == 22
        rows = [json.loads(raw) for (raw,) in box.c.execute("SELECT raw FROM batches ORDER BY seq")]
        assert (
            gsp_observation.prefix(rows, box.registered)["raw"] == s.recorder._entry(s.MODE)["raw"]
        )
        before = list(sensor[1])
        assert publisher.copy()["retained"] == 22 and sensor[1] == before
    finally:
        box.close()
