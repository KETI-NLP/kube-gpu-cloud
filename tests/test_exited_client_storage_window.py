"""LOCAL S1; positive-exit/OCI/GPU/cgroup ports here are explicitly TEST only.

Actual disposable-child pidfd tests live in test_original_pidfd_diagnostic.
No terminal diagnostic view is a GPU return/fence/accounting proof.
"""

import multiprocessing
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier, Event

import pytest
import test_runtime_user_task_window as f
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent import runtime_sandbox_process as p
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected, GSPRawStale
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_runtime_gpu_process_observation import invoke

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
installed = f.installed
linked = f.linked
window = f.window

pytestmark = [
    pytest.mark.parametrize("window", [wire.CLIENT_STORAGE_MODE], indirect=True),
    pytest.mark.parametrize("installed", [False, True], indirect=True),
]


@pytest.fixture
def exited(window, monkeypatch):
    install_exit_port(window, monkeypatch)
    # Explicit synthetic user cut includes the storage-bearing invocation.
    boundary = m._ClientStorageCapture.boundary
    monkeypatch.setattr(
        m._ClientStorageCapture,
        "boundary",
        lambda self, **kw: boundary(self, **kw) | dict(native_calls=0, native_clock=0),
    )
    invoke(window, "create")
    return window


def install_exit_port(window, monkeypatch):
    # The TEST port must affirm original pidfd exit explicitly. live=False
    # alone still raises; never change the old loss/404 fixture into proof.
    port = window["port"]
    port.update(positive_exit=False, exit_error=False, exit_reads=0)

    def observe(held):
        port["exit_reads"] += 1
        if held.closed or port["exit_error"]:
            raise OSError("TEST original pidfd observation unavailable")
        if port["positive_exit"]:
            assert not port["live"]
            return "Exited"
        held.inspect()
        return "Live"

    monkeypatch.setattr(p._InitHandle, "observe_state", observe, raising=False)


def stop(s):
    s["port"].update(live=False, positive_exit=True)


def retain(s):
    return s["capture"].retain_exited_rm_history(
        expected_head=s["history"].recorder.journal.state()["head"]
    )


def test_explicit_exited_original_S1_retention_keeps_graph_but_cannot_start_or_release(exited):
    s, h = exited, exited["history"]
    stop(s)
    raw = retain(s)
    view, graph, before = h.last_user_task_view, h.last_client_storage, h.recorder.journal.bundle()
    assert view.client_storage[0] is graph.storage[0]
    assert all(not x.physical_authority and not x.accounting_eligible for x in view.backing_storage)
    assert not view.physical_authority and not view.accounting_eligible
    with pytest.raises((p.SandboxProcessError, OSError)):
        s["reader"].custody.inspect()
    with pytest.raises(ValueError):
        invoke(s, "start")
    assert (
        h.recorder.journal.bundle() == before and not h.recorder.journal.state()["release_verified"]
    )
    # Cached graph/Raw copies after custody close are metadata, not fresh exit.
    reads = s["port"]["exit_reads"]
    s["reader"].custody.close()
    assert h.retain_exited(expected_head="0" * 64) == raw
    assert h.retain(expected_head="0" * 64) == raw and h.last_user_task_view is view
    assert s["port"]["exit_reads"] == reads and h.recorder.journal.bundle() == before


@pytest.mark.parametrize(
    "fault", ["live", "absent", "permission", "holder", "pidfd", "cgroup", "cut"]
)
def test_no_adoption_or_failed_inspection_exit_before_Read(exited, fault):
    s, h = exited, exited["history"]
    held = s["reader"].custody
    stop(s)
    if fault == "live":
        s["port"].update(live=True, positive_exit=False)
    elif fault == "absent":
        s["port"]["positive_exit"] = False
    elif fault == "permission":
        s["port"]["exit_error"] = True
    elif fault == "holder":
        s["reader"].custody = None
    elif fault == "pidfd":
        held.process = object()  # Same numeric PID cannot replace the original FD.
    elif fault == "cgroup":
        s["port"]["group"] = replace(s["port"]["group"], inode=99)
    else:
        h.user_window_pin = b"TEST replaced cut"
    before, handles = h.recorder.journal.bundle(), tuple(s["port"]["handles"])
    with pytest.raises(GSPRawRejected):
        retain(s)
    assert h.recorder.journal.bundle() == before and not h.closed
    assert h._exited_attempt is h._retained_decode is None
    assert tuple(s["port"]["handles"]) == handles
    # Restore references solely so the TEST owns/cleans its synthetic handles.
    held.process = held.handles_pin[0]
    s["reader"].custody = held


def test_stale_terminal_CAS_has_no_pidfd_read_and_live_rejection_can_later_exit(exited):
    s, h = exited, exited["history"]
    before, reads = h.recorder.journal.bundle(), s["port"]["exit_reads"]
    with pytest.raises(GSPRawStale):
        h.retain_exited(expected_head="0" * 64)
    assert s["port"]["exit_reads"] == reads and h.recorder.journal.bundle() == before
    with pytest.raises(GSPRawRejected):
        retain(s)  # Live, no terminal attempt consumed.
    assert h._exited_attempt is None and h.recorder.journal.bundle() == before
    stop(s)
    assert retain(s) and h.last_user_task_view is not None


@pytest.mark.parametrize("committed", [False, True])
def test_terminal_Raw_reply_loss_replays_same_attempt_or_keeps_uncertain_Read(
    exited, monkeypatch, committed
):
    s, h = exited, exited["history"]
    stop(s)
    append = h.recorder.journal.append

    def lost(kind, *args):
        if kind == "GSPDiagnosticRaw":
            if committed:
                append(kind, *args)
            raise OSError("TEST Raw reply lost")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(h.recorder.journal, "append", lost)
        with pytest.raises(GSPRawRejected):
            retain(s)
    assert h._exited_attempt is not None and h._retaining_exited is None
    assert h._retained_decode is h.last_user_task_view is None
    entry, before = h.recorder._entry(h.MODE), h.recorder.journal.bundle()
    with pytest.raises(GSPRawRejected):
        h.retain(expected_head=h.recorder.journal.state()["head"])
    assert h.recorder.journal.bundle() == before  # No fallback into live decoding.
    if committed:
        fresh = m.OriginalRMHistoryCapture(s["capture"], profile=m.CLIENT_STORAGE_PROFILE)
        fresh.user_holder, fresh.user_window_pin = h.user_holder, h.user_window_pin
        fresh.started = True  # TEST forged local state still cannot adopt old Read/Raw.
        with pytest.raises(GSPRawRejected):
            fresh.retain_exited(expected_head=h.recorder.journal.state()["head"])
        assert fresh._exited_attempt is None and h.recorder.journal.bundle() == before
        assert retain(s) == entry["raw"] and h.last_user_task_view is not None
        assert h.recorder.journal.bundle() == before
    else:
        assert "read" in entry and "raw" not in entry
        with pytest.raises(GSPRawRejected):
            retain(s)
        assert h.recorder._entry(h.MODE)["end"]["reason"] == "Gap"


@pytest.mark.parametrize("fault", ["permission", "cgroup", "holder"])
def test_after_Read_loss_preserves_Raw_and_Gap_no_terminal_view(exited, fault):
    s, h = exited, exited["history"]
    stop(s)
    held = s["reader"].custody

    def lose():
        if fault == "permission":
            s["port"]["exit_error"] = True
        elif fault == "cgroup":
            s["port"]["group"] = replace(s["port"]["group"], inode=99)
        else:
            s["reader"].custody = None

    s["task_control"]["after_read"] = lose
    with pytest.raises(GSPRawRejected):
        retain(s)
    entry = h.recorder._entry(h.MODE)
    assert "raw" in entry and entry["end"]["reason"] == "Gap"
    assert entry["cleanup"]["resources_closed"] and h.last_user_task_view is None
    assert h._retained_decode is None and h._retaining_exited is None
    s["reader"].custody = held


@pytest.mark.parametrize("phase", ["before", "after"])
def test_current_revocation_is_sticky_and_closes_owned_sensor_not_history(
    exited, monkeypatch, phase
):
    s, h = exited, exited["history"]
    stop(s)
    original, lost = h.recorder._current, [phase == "before"]

    def current():
        if lost[0]:
            raise PermissionError("TEST current rights revoked")
        return original()

    monkeypatch.setattr(h.recorder, "_current", current)
    if phase == "after":
        s["task_control"]["after_read"] = lambda: lost.__setitem__(0, True)
    with pytest.raises(GSPRawRejected):
        retain(s)
    entry = h.recorder._entry(h.MODE)
    assert ("raw" in entry) is (phase == "after")
    if phase == "after":
        assert entry["raw"]["current_after_read"] is False
        assert entry["end"]["reason"] == "ScopeLost"
    assert h.MODE in s["capture"].gsp_diagnostic_lost_modes
    assert h.closed and h.close_result is True and h.last_user_task_view is None
    before = h.recorder.journal.bundle()
    lost[0] = False  # Restore TEST permission; never restore observed continuity.
    with pytest.raises(GSPRawRejected):
        retain(s)
    assert h.recorder.journal.bundle() == before and h.last_user_task_view is None


def test_completed_live_Raw_cannot_be_relabelled_terminal(exited):
    s, h = exited, exited["history"]
    raw = h.retain(expected_head=h.recorder.journal.state()["head"])
    stop(s)
    before = h.recorder.journal.bundle()
    with pytest.raises(GSPRawRejected):
        retain(s)
    assert h._exited_attempt is None and h.recorder.journal.bundle() == before
    assert h.retain(expected_head="0" * 64) == raw


def test_fork_and_foreign_thread_cannot_use_terminal_attempt(exited):
    s, h = exited, exited["history"]
    stop(s)
    before = h.recorder.journal.bundle()
    expected_head = h.recorder.journal.state()["head"]  # Parent BEFORE inherited locks.
    receiver, sender = multiprocessing.get_context("fork").Pipe(duplex=False)

    def child():
        try:
            h.retain_exited(expected_head=expected_head)
        except GSPRawRejected:
            pass
        else:
            sender.send(False)
            return
        try:
            s["capture"].retain_exited_rm_history(expected_head=expected_head)
        except ValueError as error:
            sender.send(str(error) == "RMDestructorProbeRejected")
        else:
            sender.send(False)

    # Parent lock deliberately held: child must reject BEFORE inherited lock.
    with h.recorder.owner.metadata:
        task = multiprocessing.get_context("fork").Process(target=child)
        task.start()
        try:
            assert receiver.poll(5) and receiver.recv() is True
            task.join(5)
            assert task.exitcode == 0
        finally:
            if task.is_alive():
                task.terminate()
                task.join(5)
            receiver.close()
            sender.close()
    if not h.threaded:
        with ThreadPoolExecutor(max_workers=1) as pool:
            with pytest.raises(GSPRawRejected):
                pool.submit(h.retain_exited, expected_head=expected_head).result(timeout=10)
    assert h.recorder.journal.bundle() == before


def test_original_terminal_S1_archive_head_ACK_lost_reply_keyless_no_settlement(
    window, h, submit, tmp_path, monkeypatch
):
    from test_client_storage_user_window import storage_delivery

    install_exit_port(window, monkeypatch)

    def terminal():
        stop(window)
        return retain(window)

    storage_delivery(window, h, submit, tmp_path, monkeypatch, retain_raw=terminal)


def test_actor_terminal_first_read_race_or_foreign_thread_rejects_without_resample(exited):
    s, h = exited, exited["history"]
    stop(s)
    # Pin one pre-effect CAS head before foreign or permitted workers call the
    # guarded API. The helper's unguarded journal snapshot is not a worker API.
    expected_head = h.recorder.journal.state()["head"]
    if not h.threaded:
        before = h.recorder.journal.bundle()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [
                pool.submit(s["capture"].retain_exited_rm_history, expected_head=expected_head)
                for _ in range(2)
            ]
            for future in futures:
                with pytest.raises(GSPRawRejected):
                    future.result(timeout=10)
        assert h.recorder.journal.bundle() == before and h._exited_attempt is None
        return
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda _: s["capture"].retain_exited_rm_history(expected_head=expected_head),
                range(2),
            )
        )
    entry = h.recorder._entry(h.MODE)
    assert results == [entry["raw"], entry["raw"]]
    assert h.last_user_task_view is not None
    bodies = [r["body"] for r in h.recorder.journal.bundle()["records"]]
    assert sum(r["kind"] == "GSPDiagnosticRead" for r in bodies) == 1
    assert sum(r["kind"] == "GSPDiagnosticRaw" for r in bodies) == 1


def test_terminal_stale_competitor_rejects_before_read_and_valid_owner_keeps_one_raw(exited):
    s, h = exited, exited["history"]
    stop(s)
    expected_head = h.recorder.journal.state()["head"]
    before, reads = h.recorder.journal.bundle(), s["port"]["exit_reads"]
    started, rejected = Barrier(2), Event()

    def stale():
        started.wait(timeout=10)
        try:
            with pytest.raises(GSPRawStale if h.threaded else GSPRawRejected):
                s["capture"].retain_exited_rm_history(expected_head="0" * 64)
            assert h.recorder.journal.bundle() == before and s["port"]["exit_reads"] == reads
            assert h._exited_attempt is h._retained_decode is h.last_user_task_view is None
            assert not h.closed and h._retaining_exited is None
        finally:
            rejected.set()

    def valid():
        started.wait(timeout=10)
        assert rejected.wait()  # Test ordering only; never an authorization timeout.
        if not h.threaded:
            with pytest.raises(GSPRawRejected):
                s["capture"].retain_exited_rm_history(expected_head=expected_head)
            return None
        return s["capture"].retain_exited_rm_history(expected_head=expected_head)

    with ThreadPoolExecutor(max_workers=2) as pool:
        stale_result, valid_result = pool.submit(stale), pool.submit(valid)
        assert stale_result.result() is None
        raw = valid_result.result()
    if not h.threaded:
        assert raw is None and h.recorder.journal.bundle() == before
        raw = s["capture"].retain_exited_rm_history(expected_head=expected_head)
    entry = h.recorder._entry(h.MODE)
    assert raw == entry["raw"]
    bodies = [r["body"] for r in h.recorder.journal.bundle()["records"]]
    assert sum(r["kind"] == "GSPDiagnosticRead" for r in bodies) == 1
    assert sum(r["kind"] == "GSPDiagnosticRaw" for r in bodies) == 1
    view = h.last_user_task_view
    assert view is not None
    before, reads = h.recorder.journal.bundle(), s["port"]["exit_reads"]
    assert s["capture"].retain_exited_rm_history(expected_head="0" * 64) == raw
    assert h.last_user_task_view is view and h.recorder.journal.bundle() == before
    assert s["port"]["exit_reads"] == reads
    assert not view.physical_authority and not view.accounting_eligible
