"""Real signed S1/SQLite + original custody; new kernel/FDs explicitly FAKE."""

import multiprocessing
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_runtime_gsp_raw as existing
from gpu_platform_agent import runtime_gsp_origin as m
from gpu_platform_agent.gsp_origin_trace import _OriginTrace
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected, GSPRawStale, OriginalGSPRawJournal
from test_gsp_allocation_origin import VM
from test_gsp_origin_trace import configure

target = existing.target
elf = existing.elf
native_setup = existing.native_setup
native_os = existing.native_os
head = existing.head
handler_setup = existing.handler_setup
gpu_setup = existing.gpu_setup
image_native = existing.image_native
inputs = existing.inputs
prepared = existing.prepared
setup = existing.setup
installed = existing.installed
raw = existing.raw


@pytest.fixture
def sensor(raw, monkeypatch):
    recorder, capture, *_ = raw
    states = []
    original = _OriginTrace.__init__

    def install(self, current, scope):
        from gpu_platform_agent import runtime_uvm_lifecycle_probe as shared

        monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))
        original(self, current, scope)
        state = configure(monkeypatch, self)

        def ready():
            entry = recorder._entry(m.MODE)
            assert "ready" in entry and "read" not in entry and "raw" not in entry

        state["before_arm"] = ready
        states.append(state)

    monkeypatch.setattr(_OriginTrace, "__init__", install)
    monkeypatch.setattr(m, "_context", lambda boot, current, **kw: (current, 1, 1))
    monkeypatch.setattr(m, "_compiled_profile", lambda current: current())
    # Pure resolver is separately checked; no actual kallsyms/host read here.
    monkeypatch.setattr(m, "resolve_send", lambda current: 0x1000000)
    return m.OriginalGSPOriginCapture(capture), states


def start(sensor):
    s, states = sensor
    s.start(expected_head=s.recorder.journal.state()["head"])
    return s, states[0]


def complete(s, state):
    vm = VM(s.trace.scope)
    vm.tx()
    state["raw"] = vm.raw


def test_original_custody_ready_BEFORE_atomic_arm_and_Read_BEFORE_raw_no_caller_FDs(sensor):
    s, state = start(sensor)
    complete(s, state)

    def consuming():
        entry = s.recorder._entry(m.MODE)
        assert "read" in entry and "raw" not in entry

    state["after_map"] = consuming
    value = s.retain(expected_head=s.recorder.journal.state()["head"])
    assert value["status"]["phase"] == 2 and all(
        value[k] is False for k in m.contract.FALSE.split()
    )
    assert state["ops"].count(("extra", 2)) == state["ops"].count(("extra", 10)) == 1
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(m.MODE)
    assert entry["end"]["reason"] == "Planned" and entry["cleanup"]["resources_closed"] is True
    assert state["closed"] == list(reversed(s.trace.fds))


@pytest.mark.parametrize("kind", ["GSPDiagnosticBegin", "GSPDiagnosticReady"])
@pytest.mark.parametrize("committed", [False, True])
def test_uncertain_install_commit_never_reattaches_and_owned_fds_close(
    sensor, monkeypatch, kind, committed
):
    s, states = sensor
    append = s.recorder.journal.append

    def lost(selected, *args):
        if selected == kind:
            if committed:
                append(selected, *args)
            raise OSError("TEST sensitive lost COMMIT")
        return append(selected, *args)

    monkeypatch.setattr(s.recorder.journal, "append", lost)
    with pytest.raises(GSPRawRejected):
        s.start(expected_head=s.recorder.journal.state()["head"])
    assert s.closed
    if states:
        assert s.trace.closed and states[0]["closed"] == list(reversed(s.trace.fds))
        assert ("extra", 10) not in states[0]["ops"]
    before = len(states)
    with pytest.raises(GSPRawRejected):
        s.start(expected_head=s.recorder.journal.state()["head"])
    assert len(states) == before


def test_stale_CAS_does_not_load_sample_or_close_live_capture(sensor):
    s, states = sensor
    with pytest.raises(GSPRawStale):
        s.start(expected_head="0" * 64)
    assert not states
    s, state = start(sensor)
    before = list(state["ops"])
    with pytest.raises(GSPRawStale):
        s.retain(expected_head="0" * 64)
    with pytest.raises(GSPRawStale):
        s.close(reason="Gap", expected_head="0" * 64)
    assert state["ops"] == before and not s.closed
    s.close(reason="Gap", expected_head=s.recorder.journal.state()["head"])


@pytest.mark.parametrize("where", ["read", "post-COMMIT"])
def test_scope_loss_preserves_raw_original_End_and_separate_cleanup_no_grant(
    sensor, monkeypatch, where
):
    s, state = start(sensor)
    complete(s, state)
    live = [True]
    original = s.recorder.capture.original_current

    def current():
        if not live[0]:
            raise ValueError("TEST revoked")
        original()

    monkeypatch.setattr(s.recorder.capture, "original_current", current)
    if where == "read":
        state["after_map"] = lambda: live.__setitem__(0, False)
    else:
        append = s.recorder.journal.append

        def revoked(kind, *args):
            result = append(kind, *args)
            if kind == "GSPDiagnosticRaw":
                live[0] = False
            return result

        monkeypatch.setattr(s.recorder.journal, "append", revoked)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(m.MODE)
    assert entry["end"]["reason"] == "ScopeLost" and entry["cleanup"]["resources_closed"] is True
    assert entry["raw"]["current_after_read"] is (where == "post-COMMIT")
    assert s.closed and s.trace.closed
    live[0] = True
    before = list(state["ops"])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert state["ops"] == before


@pytest.mark.parametrize("kind", ["GSPDiagnosticRaw", "GSPDiagnosticEnd", "GSPDiagnosticCleanup"])
def test_committed_response_loss_replays_same_raw_or_cleanup_without_FD_reuse(
    sensor, monkeypatch, kind
):
    s, state = start(sensor)
    complete(s, state)
    append = s.recorder.journal.append

    def lost(selected, *args):
        result = append(selected, *args)
        if selected == kind:
            raise OSError("TEST lost response")
        return result

    monkeypatch.setattr(s.recorder.journal, "append", lost)
    if kind == "GSPDiagnosticRaw":
        head = s.recorder.journal.state()["head"]
        with pytest.raises(GSPRawRejected):
            s.retain(expected_head=head)
        before = list(state["ops"])
        result = s.retain(expected_head=head)
        assert (
            state["ops"] == before
            and result["frames"] == s.recorder._entry(m.MODE)["raw"]["frames"]
        )
    else:
        s.retain(expected_head=s.recorder.journal.state()["head"])
        with pytest.raises(GSPRawRejected):
            s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
        before = list(state["ops"]), list(state["closed"])
        s.close(reason="Planned", expected_head="0" * 64)
        assert before == (state["ops"], state["closed"])
    if not s.closed:
        s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


@pytest.mark.parametrize("fault", ["miss", "recursion", "partial"])
def test_missing_or_partial_capture_keeps_raw_Gap_then_closes_without_physical_acceptance(
    sensor, fault
):
    s, state = start(sensor)
    complete(s, state)
    if fault == "partial":
        state["raw"] = state["raw"][:16] + bytes(8) + state["raw"][24:]
    else:
        state["fault"] = fault
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(m.MODE)
    assert (
        "raw" in entry
        and entry["end"]["reason"] == "Gap"
        and entry["cleanup"]["resources_closed"] is True
    )
    assert all(entry["cleanup"][k] is False for k in m.contract.FALSE.split())


def test_failed_cleanup_sticky_false_record_never_retries_FDs_or_erases_End(sensor):
    s, state = start(sensor)
    state["closes_fail"] = True
    with pytest.raises(GSPRawRejected):
        s.close(reason="Gap", expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(m.MODE)
    assert entry["cleanup"]["resources_closed"] is False
    before = list(state["ops"]), list(state["closed"]), s.recorder.journal.bundle()
    with pytest.raises(GSPRawRejected):
        s.close(reason="Gap", expected_head=s.recorder.journal.state()["head"])
    assert before == (state["ops"], state["closed"], s.recorder.journal.bundle())


def test_fork_and_other_thread_cannot_touch_original_FDs_or_lock(sensor):
    s, state = start(sensor)
    before = list(state["ops"])
    with ThreadPoolExecutor() as pool:

        def wrong_thread():
            with pytest.raises(GSPRawRejected):
                s.close(reason="Gap", expected_head="0" * 64)

        pool.submit(wrong_thread).result()
    parent, child = multiprocessing.get_context("fork").Pipe()

    def run():
        try:
            s.close(reason="Gap", expected_head="0" * 64)
        except GSPRawRejected:
            child.send(True)

    process = multiprocessing.get_context("fork").Process(target=run)
    try:
        with s.recorder.owner.metadata:
            process.start()
            assert parent.poll(3) and parent.recv() is True
        process.join(3)
        assert process.exitcode == 0 and state["ops"] == before
    finally:
        if process.is_alive():
            process.terminate()
        process.join(3)
        parent.close()
    s.close(reason="Gap", expected_head=s.recorder.journal.state()["head"])


@pytest.mark.parametrize("fault", ["revoked-after-arm", "map-changed-before-arm"])
def test_uncertain_or_invalid_arm_never_rearms_and_closes_installed_FDs(sensor, monkeypatch, fault):
    s, states = sensor
    live = [True]
    current = s.recorder.capture.original_current

    def checked():
        if not live[0]:
            raise ValueError("TEST revoked during arm")
        current()

    monkeypatch.setattr(s.recorder.capture, "original_current", checked)
    original = _OriginTrace.arm

    def arm(trace):
        state = states[0]
        before = state["before_arm"]

        def race():
            before()
            if fault == "revoked-after-arm":
                live[0] = False
            else:
                state["raw"] = state["raw"][:48] + bytes([1]) + state["raw"][49:]

        state["before_arm"] = race
        return original(trace)

    monkeypatch.setattr(_OriginTrace, "arm", arm)
    with pytest.raises(GSPRawRejected):
        s.start(expected_head=s.recorder.journal.state()["head"])
    assert s.closed and s.trace.closed and s.recorder._entry(m.MODE)["end"]["reason"] == "Gap"
    assert states[0]["ops"].count(("extra", 10)) == 1


def test_new_wrapper_cannot_reinstall_or_adopt_original_live_sensor(sensor):
    s, state = start(sensor)
    another = m.OriginalGSPOriginCapture(s.recorder.capture)
    before = list(state["ops"])
    with pytest.raises(GSPRawRejected):
        another.start(expected_head=s.recorder.journal.state()["head"])
    with pytest.raises(GSPRawRejected):
        another.retain(expected_head=s.recorder.journal.state()["head"])
    assert state["ops"] == before
    s.close(reason="Gap", expected_head=s.recorder.journal.state()["head"])


def test_unavailable_authority_lease_cannot_prevent_local_owned_FD_cleanup(sensor, monkeypatch):
    s, state = start(sensor)
    head = s.recorder.journal.state()["head"]
    with monkeypatch.context() as change:

        def unavailable(*args, **kwargs):
            raise OSError("TEST authority lease unavailable")

        change.setattr(s.recorder.authority, "lease", unavailable)
        with pytest.raises(GSPRawRejected):
            s.close(reason="Gap", expected_head=head)
        assert s.closed and s.trace.closed
        assert state["closed"] == list(reversed(s.trace.fds))
        assert "end" not in s.recorder._entry(m.MODE)  # No invented signed receipt.
    before = list(state["ops"]), list(state["closed"])
    s.close(reason="Gap", expected_head="0" * 64)
    assert before == (state["ops"], state["closed"])
    assert s.recorder._entry(m.MODE)["cleanup"]["resources_closed"] is True


def test_unavailable_journal_cannot_gate_own_FD_close_or_forge_cleanup_receipt(sensor, monkeypatch):
    s, state = start(sensor)
    head = s.recorder.journal.state()["head"]
    with monkeypatch.context() as change:

        def unavailable():
            raise OSError("TEST retained journal unavailable")

        change.setattr(s.recorder.journal, "state", unavailable)
        with pytest.raises(GSPRawRejected):
            s.close(reason="Gap", expected_head=head)
        assert s.closed and s.trace.closed
        assert state["closed"] == list(reversed(s.trace.fds))
    assert "end" not in s.recorder._entry(m.MODE)
    before = list(state["ops"]), list(state["closed"])
    s.close(reason="Gap", expected_head="0" * 64)
    assert before == (state["ops"], state["closed"])
    assert s.recorder._entry(m.MODE)["cleanup"]["resources_closed"] is True


def test_cleanup_local_lease_loss_during_retain_stops_own_FDs(sensor, monkeypatch):
    s, state = start(sensor)
    head = s.recorder.journal.state()["head"]
    with monkeypatch.context() as change:

        def unavailable(*args, **kwargs):
            raise OSError("TEST lease disappeared")

        change.setattr(s.recorder.authority, "lease", unavailable)
        with pytest.raises(GSPRawRejected):
            s.retain(expected_head=head)
        assert s.closed and s.trace.closed
        assert state["closed"] == list(reversed(s.trace.fds))
    s.close(reason="Gap", expected_head="0" * 64)


def test_cleanup_local_journal_loss_after_CAS_cannot_gate_Planned_close(sensor, monkeypatch):
    s, state = start(sensor)
    complete(s, state)
    s.retain(expected_head=s.recorder.journal.state()["head"])
    head = s.recorder.journal.state()["head"]
    original = s.recorder.journal.state
    calls = []
    with monkeypatch.context() as change:

        def unavailable():
            calls.append(True)
            if len(calls) == 2:
                raise OSError("TEST second read lost")
            return original()

        change.setattr(s.recorder.journal, "state", unavailable)
        with pytest.raises(GSPRawRejected):
            s.close(reason="Planned", expected_head=head)
        assert s.closed and s.trace.closed
        assert state["closed"] == list(reversed(s.trace.fds))
    s.close(reason="Gap", expected_head="0" * 64)


def test_lost_ScopeLost_End_commit_cannot_be_laundered_by_fresh_raw_wrapper(sensor, monkeypatch):
    s, state = start(sensor)
    complete(s, state)
    current, append = s.recorder.capture.original_current, s.recorder.journal.append
    live = [True]

    def checked():
        if not live[0]:
            raise ValueError("TEST revoked at Raw COMMIT")
        current()

    def uncertain(kind, *args):
        if kind == "GSPDiagnosticEnd":
            raise OSError("TEST End not committed")
        result = append(kind, *args)
        if kind == "GSPDiagnosticRaw":
            live[0] = False
        return result

    monkeypatch.setattr(s.recorder.capture, "original_current", checked)
    monkeypatch.setattr(s.recorder.journal, "append", uncertain)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert s.closed and s.trace.closed
    entry = s.recorder._entry(m.MODE)
    assert entry["raw"]["current_after_read"] is True and "end" not in entry
    live[0] = True
    another = OriginalGSPRawJournal(s.recorder.capture)
    with pytest.raises(GSPRawRejected):
        another.retain(
            m.MODE,
            lambda: pytest.fail("must not sample or interpret"),
            expected_head=another.journal.state()["head"],
        )
    monkeypatch.setattr(s.recorder.journal, "append", append)
    s.close(reason="Gap", expected_head=s.recorder.journal.state()["head"])
    assert s.recorder._entry(m.MODE)["cleanup"]["resources_closed"] is True
