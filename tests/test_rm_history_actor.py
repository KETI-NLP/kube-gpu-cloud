"""Real original threads/rendezvous; all kernel/maps/native IO are TEST."""

# ruff: noqa: F811
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from gpu_platform_agent import rm_history_actor_port as history
from gpu_platform_agent import runtime_target_driver_actor as actor_module
from test_rm_dispatch_completion import scope
from test_rm_dispatch_history import VM, alloc, free
from test_rm_history_s1 import coverage
from test_runtime_target_driver_actor import actor  # noqa: F401


@pytest.fixture
def scenario(actor, monkeypatch):
    selected = scope(group_id=77, level=4)
    value = actor_module.OriginalTargetTraceActor(selected.boot_id, 77, 4)
    events, controls = [], dict(fault=None, after_read=lambda: None)

    def context(boot, cb, **_):
        assert boot == selected.boot_id
        tid = threading.get_native_id()

        def current():
            assert tid == threading.get_native_id()
            cb()

        return current, value.pid, tid

    class Trace:
        def __init__(self, current, selected_scope):
            self.current, self.scope = current, selected_scope
            self.tid = threading.get_native_id()
            self.baseline_coverage = coverage()
            self.arm_attempted = self.seal_attempted = False
            self.close_result = None
            self.vm = VM(selected_scope)
            events.append(("construct", self.tid))

        def call(self, name, *, authorize=True):
            assert self.tid == threading.get_native_id()
            if authorize:
                self.current()
            events.append((name, self.tid))
            if controls["fault"] == name:
                raise OSError("TEST private native failure")

        def __enter__(self):
            self.call("install")
            return self

        def arm(self):
            assert not self.arm_attempted
            self.arm_attempted = True
            self.call("arm")

        def seal(self):
            assert self.arm_attempted and not self.seal_attempted
            self.seal_attempted = True
            self.call("seal")
            self.vm.event(alloc(obj=11))
            self.vm.event(free(11), command=0x29)
            assert self.vm.seal() == 1

        def sample(self):
            assert self.seal_attempted
            self.call("sample")
            controls["after_read"]()
            return self.vm.projection(), coverage()

        def final_links(self):
            self.call("links", authorize=False)
            return coverage()

        def close(self):
            assert self.close_result is None
            self.close_result = False
            self.call("close", authorize=False)
            self.close_result = True

    monkeypatch.setattr(actor_module, "_context", context)
    monkeypatch.setattr(history, "_compiled_profile", lambda cb: cb())
    monkeypatch.setattr(history, "_HistoryTrace", Trace)
    ports = value.start()
    try:
        yield value, selected, ports, events, controls
    finally:
        try:
            value.close()
        except ValueError:
            assert controls["fault"] == "close" and value.cleanup_failed


def install(scenario, current=lambda: None):
    value, selected, *_ = scenario
    port = value.history.port
    assert port.prepare(current) is None
    port.install(selected, current)
    return port


def test_one_same_FD_thread_and_original_caller_authorization_before_each_effect(scenario):
    value, _, ports, events, _ = scenario
    lock = threading.RLock()
    callers = []

    def work(stage):
        tid = threading.get_native_id()

        def current():
            assert threading.get_native_id() == tid != value.tid and lock._is_owned()
            callers.append((stage, tid))

        with lock:
            if stage == "install":
                return install(scenario, current)
            return getattr(value.history.port, stage)(current)

    with ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(work, "install").result(timeout=3)
        pool.submit(work, "arm").result(timeout=3)
        pool.submit(work, "seal").result(timeout=3)
        result = pool.submit(work, "sample").result(timeout=3)
    assert result[0]["status"]["sealed"]
    assert {stage for stage, _ in callers} == {"install", "arm", "seal", "sample"}
    assert {tid for _, tid in events} == {value.tid}
    value.history.port.close()
    value.history.port.close()
    assert sum(name == "close" for name, _ in events) == 1
    assert ports[0].state() == {"TEST-count": 3} and not value.failed


@pytest.mark.parametrize("fault", ["install", "arm", "seal", "sample", "authorize", "close"])
def test_history_failure_is_sticky_no_rearm_or_resample_and_old_traces_survive(scenario, fault):
    value, _, ports, events, controls = scenario
    controls["fault"] = fault
    port = value.history.port
    if fault == "install":
        with pytest.raises(ValueError):
            install(scenario)
    else:
        install(scenario)
        if fault == "authorize":

            def current():
                raise ValueError("TEST revoked")

            def action():
                port.arm(current)
        elif fault == "arm":

            def action():
                port.arm(lambda: None)
        elif fault == "close":
            action = port.close
        else:
            port.arm(lambda: None)
            if fault == "sample":
                port.seal(lambda: None)

            def action():
                getattr(port, fault)(lambda: None)

        with pytest.raises(ValueError):
            action()
    assert not value.failed and value.thread.is_alive()
    assert ports[0].state() == {"TEST-count": 3}
    before = list(events)
    with pytest.raises(ValueError):
        port.prepare(lambda: None)
    with pytest.raises(ValueError):
        port.sample(lambda: None)
    assert events == before and sum(name == "close" for name, _ in events) == 1


@pytest.mark.parametrize(
    "field,changed",
    [("group_id", 78), ("level", 3), ("boot_id", "11111111-1111-4111-8111-111111111111")],
)
def test_foreign_scope_rejected_before_history_FDs(scenario, field, changed):
    value, selected, ports, events, _ = scenario
    port = value.history.port
    port.prepare(lambda: None)
    with pytest.raises(ValueError):
        port.install(replace(selected, **{field: changed}), lambda: None)
    assert not events and not value.failed and ports[0].state() == {"TEST-count": 3}


def test_reconstructed_port_or_wrong_operation_cannot_select_arbitrary_trace(scenario):
    value, *_ = scenario
    forged = history._HistoryPort(value.history)
    with pytest.raises(ValueError):
        forged.prepare(lambda: None)
    with pytest.raises(ValueError):
        value.history_call(value.history.port, "arbitrary-offset", before_io=lambda: None)
    with pytest.raises(ValueError):
        value.origin_call(value.history.port, "prepare", before_io=lambda: None)
    assert not value.history.attempted


def test_copied_raw_retained_after_revocation_no_actor_side_post_check(scenario):
    port = install(scenario)
    port.arm(lambda: None)
    port.seal(lambda: None)
    live = [True]
    scenario[4]["after_read"] = lambda: live.__setitem__(0, False)

    def current():
        assert live[0]

    assert port.sample(current)[0]["status"]["stable"]
    assert not live[0]
    port.close()


@pytest.mark.parametrize("operation", ["links", "close"])
def test_actor_finishes_between_port_check_and_mailbox_lock_joins_same_thread(
    scenario, monkeypatch, operation
):
    value, _, _, events, _ = scenario
    port = install(scenario)
    exchange = value._exchange
    entered, release = threading.Event(), threading.Event()

    def paused(selected, index, before_io=None):
        if selected == "rm-history":
            entered.set()
            assert release.wait(3)
        return exchange(selected, index, before_io)

    monkeypatch.setattr(value, "_exchange", paused)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(port.final_links if operation == "links" else port.close)
        try:
            assert entered.wait(2) and value.thread.is_alive()
            value.close()
            assert value.finished.is_set() and not value.thread.is_alive()
        finally:
            release.set()
        result = future.result(timeout=3)
    assert result == (coverage() if operation == "links" else None)
    assert sum(name == "close" for name, _ in events) == 1
    with pytest.raises(ValueError):
        port.prepare(lambda: None)
