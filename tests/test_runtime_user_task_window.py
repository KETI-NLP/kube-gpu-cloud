"""Real LOCAL S1 and custody ports; task/kernel/OCI positives are TEST only."""

import struct
import threading
from copy import deepcopy

import pytest
import test_runtime_gpu_process_observation as f
from gpu_platform_agent import rm_history_actor_port as actor
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence import runtime_task_process_window as contract
from test_joint_history_transport import coverage
from test_rm_task_file_custody import scenario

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


def material(scope):
    _, raw = scenario(scope)
    frames = list(raw["frames"])
    calls = bytearray(frames[1])
    for i in range(4):
        struct.pack_into("<Q", calls, i * 128 + 8, 200 << 32 | 200)
    frames[1] = bytes(calls)
    task = bytearray(frames[19])
    struct.pack_into("<Q", task, 128, 200 << 32 | 200)
    frames[19] = bytes(task)
    return dict(raw, frames=tuple(frames))


@pytest.fixture
def window(linked, monkeypatch, request):
    s = linked
    descendants = getattr(request, "param", False)
    derived = type(descendants) is str and descendants in contract.DERIVED_MODES
    large = descendants == "large" or derived
    mode = (
        descendants
        if derived
        else m.contract.TASK_LINEAGE_LARGE_MODE
        if large
        else m.contract.TASK_LINEAGE_MODE
        if descendants
        else m.contract.TASK_FILE_MODE
    )
    control = dict(fault=None, after_read=lambda: None, boundaries=0)

    class Trace:
        def __init__(self, current, scope, *, joint=False, mapping_context=False):
            assert joint is (mode in {m.contract.VMA_JOINT_MODE, m.contract.VMA_CONTEXT_MODE})
            assert mapping_context is (mode == m.contract.VMA_CONTEXT_MODE)
            self.current, self.scope, self.tid = current, scope, threading.get_native_id()
            self.baseline_coverage = coverage(mode)
            self.arm_attempted = self.seal_attempted = self.sample_attempted = False
            self.close_result = None

        def check(self):
            assert self.tid == threading.get_native_id()
            self.current()

        def __enter__(self):
            self.check()
            return self

        def arm(self):
            self.check()
            assert not self.arm_attempted
            self.arm_attempted = True

        def boundary(self, *, init_pid=None):
            self.check()
            assert self.arm_attempted and not self.seal_attempted
            control["boundaries"] += 1
            if control["fault"] == "boundary":
                raise OSError("TEST unstable boundary")
            value = dict(
                native_calls=2,
                native_clock=4,
                task_count=2 if descendants else 1,
                observer_worker=41 << 32 | 42,
                observer_start_ticks=1,
            )
            if descendants:
                assert init_pid == 200
                value["origin_task"] = dict(ordinal=1, worker=200 << 32 | 200, start_boottime_ns=90)
            else:
                assert init_pid is None
            return value

        def seal(self):
            self.check()
            self.seal_attempted = True

        def sample(self):
            self.check()
            assert not self.sample_attempted
            self.sample_attempted = True
            if derived:
                from derived_user_window_fixtures import material as derived_material

                raw = derived_material(mode, self.scope)
            elif large:
                from test_rm_large_task_lineage import material as large_material

                raw = large_material(self.scope, count=4)
            elif descendants:
                from test_task_lineage_program import material as lineage_material

                raw = lineage_material(self.scope)
            else:
                raw = material(self.scope)
            control["after_read"]()
            return raw, coverage(mode)

        def final_links(self):
            return coverage(mode)

        def close(self):
            self.close_result = True

    trace_name = (
        {
            m.contract.PAGE_GUARD_MODE: "_PageGuardS1Capture",
            m.contract.TASK_PAGE_MODE: "_TaskPageOriginCapture",
            m.contract.POLICY_COPY_MODE: "_CopyPolicyCapture",
            m.contract.UNIX_REGISTRATION_MODE: "_RegistrationCapture",
            m.contract.UNIX_FILE_MODE: "_UnixFileCapture",
            m.contract.CLIENT_CONTEXT_MODE: "_ClientContextCapture",
            m.contract.FIRMWARE_CONTROL_MODE: "_FirmwareControlCapture",
            m.contract.CONTROL_COPY_MODE: "_ControlCopyCapture",
            m.contract.CONTROL_QUEUE_MODE: "_ControlQueueCapture",
            m.contract.CONTROL_QUEUE_COMPACT_MODE: "_CompactControlQueueCapture",
            m.contract.CLOSE_SPAN_MODE: "_CloseSpanCapture",
            m.contract.OUTER_CLOSE_MODE: "_OuterCloseCapture",
            m.contract.ROOT_FREE_MODE: "_RootFreeCapture",
            m.contract.VMA_CUSTODY_MODE: "_VMACapture",
            m.contract.VMA_JOINT_MODE: "_VMACapture",
            m.contract.VMA_CONTEXT_MODE: "_VMACapture",
            m.contract.CLIENT_STORAGE_MODE: "_ClientStorageCapture",
        }[mode]
        if derived
        else "_LargeTaskLineageCapture"
        if large
        else "_TaskLineageCapture"
        if descendants
        else "_TaskFileCapture"
    )
    monkeypatch.setattr(m, trace_name, Trace)
    monkeypatch.setattr(actor, trace_name, Trace)
    monkeypatch.setattr(m, "_context", lambda boot, current, **kw: (current, None, None))
    monkeypatch.setattr(m, "_compiled_profile", lambda current: None)
    monkeypatch.setattr(actor, "_compiled_profile", lambda current: None)
    history = m.OriginalRMHistoryCapture(
        s["capture"],
        profile=(
            next(p for p, value in m.PROFILES.items() if value == mode)
            if derived
            else m.TASK_LINEAGE_LARGE_PROFILE
            if large
            else m.TASK_LINEAGE_PROFILE
            if descendants
            else m.TASK_FILE_PROFILE
        ),
    )
    s["capture"].rm_history = s["capture"].rm_history_pin = history
    history.start(expected_head=history.recorder.journal.state()["head"])
    try:
        yield s | dict(history=history, task_control=control)
    finally:
        s["capture"].close()


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_original_callback_cut_before_Start_and_only_post_cut_user_calls(window):
    s = window
    assert f.invoke(s, "create")["native_invoked"]
    h = s["history"]
    state = h.recorder.journal.state()
    cut = state["gpu_driver_process"]["task_window"]
    contract.before_create(cut, state["gsp_diagnostics"])
    assert cut["native_calls"] == 2 and h.user_holder[1] is s["reader"].custody
    assert f.invoke(s, "start")["native_invoked"]
    raw = h.retain(expected_head=h.recorder.journal.state()["head"])
    view = h.last_user_task_view
    assert view.process_sha256 == digest(state["gpu_process"])
    assert [i[1] for i in view.invocations] == [3, 4]
    assert len(view.imports) == 1 and view.imports[0].invocation[1] == 3
    assert len(view.import_lifetimes) == 1
    assert view.import_lifetimes[0].invocation == view.imports[0].invocation
    assert view.import_lifetimes[0].file_release_callback_returned is True
    assert view.import_lifetimes[0].exporter_release_callback_returned is True
    assert not view.accounting_eligible and not view.physical_authority
    # Known Raw/history is immutable and retransmittable after the user's exit.
    s["port"]["live"] = False
    assert h.retain(expected_head="0" * 64) == raw and h.last_user_task_view is view
    assert not h.recorder.journal.state()["release_verified"]


@pytest.mark.parametrize("installed", [False, True], indirect=True)
def test_user_exit_after_Raw_read_preserves_original_bytes_but_no_user_view(window):
    s = window
    f.invoke(s, "create")
    f.invoke(s, "start")
    h = s["history"]
    s["task_control"]["after_read"] = lambda: s["port"].update(live=False)
    with pytest.raises(GSPRawRejected):
        h.retain(expected_head=h.recorder.journal.state()["head"])
    entry = h.recorder._entry(h.MODE)
    assert "raw" in entry and "end" in entry and h.last_user_task_view is None
    assert entry["cleanup"]["resources_closed"]


@pytest.mark.parametrize("installed", [False, True], indirect=True)
@pytest.mark.parametrize("fault", ["holder", "cut", "boundary"])
def test_new_Start_rechecks_original_holder_and_window_without_new_adoption(window, fault):
    s = window
    f.invoke(s, "create")
    h = s["history"]
    before = h.recorder.journal.bundle()
    handles = tuple(s["port"]["handles"])
    if fault == "holder":
        s["reader"].custody = None
    elif fault == "cut":
        h.user_window_pin = b"TEST replaced"
    else:
        s["task_control"]["fault"] = "boundary"
    with pytest.raises(ValueError):
        f.invoke(s, "start")
    assert h.recorder.journal.bundle() == before
    assert tuple(s["port"]["handles"]) == handles
    assert h.recorder.journal.state()["operations"].get("start") is None
    assert f.invoke(s, "delete")["native_invoked"]


@pytest.mark.parametrize("committed", [False, True, "omitted"])
def test_uncertain_window_publication_never_reexecutes_Create(window, monkeypatch, committed):
    f.test_binding_publication_loss_keeps_unknown_no_reexecution_and_owned_cleanup(
        window, monkeypatch, committed
    )


def test_forged_window_cannot_reference_another_ready_or_post_Read(window):
    s = window
    f.invoke(s, "create")
    h = s["history"]
    before = h.recorder.journal.bundle()
    cut = deepcopy(h.recorder.journal.state()["gpu_driver_process"]["task_window"])
    cut["ready_sha256"] = "1" * 64
    with pytest.raises(ValueError):
        contract.before_create(cut, h.recorder.journal.state()["gsp_diagnostics"])
    state = dispatch.replay(before, before["scope"], before["journal_key"])
    assert state["gpu_driver_process"]["task_window"]["native_calls"] == 2


def test_outside_original_Create_completion_cannot_consume_a_process_window(window):
    s = window
    h = s["history"]
    before = h.recorder.journal.bundle()
    handles = tuple(s["port"]["handles"])
    with pytest.raises(ValueError):
        h.process_window(s["reader"])
    assert h.user_holder is None and h.user_window_pin is None
    assert s["task_control"]["boundaries"] == 0
    assert tuple(s["port"]["handles"]) == handles
    assert h.recorder.journal.bundle() == before
    assert f.invoke(s, "create")["native_invoked"]
