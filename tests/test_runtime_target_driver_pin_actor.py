"""Real thread/rendezvous and caller locks, fixed pin work explicitly TEST."""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import runtime_target_trace_pins as ports
from test_runtime_target_driver_actor import actor as actor


@pytest.fixture
def pin_actor(actor, monkeypatch):
    value, events, controls = actor
    calls = []

    class Port:
        def describe(self, traces):
            assert threading.get_native_id() == value.tid
            assert len(traces) == 2
            calls.append("describe")
            return {"TEST": "original"}

        def pin_objects(self, traces, declaration, *, before_effect):
            assert declaration == {"TEST": "original"}
            assert threading.get_native_id() == value.tid
            for i in range(10):
                before_effect()
                calls.append(i)
                before_effect()
            return {"TEST": "complete"}

    monkeypatch.setattr(ports, "OriginalTargetTracePins", Port)
    value.start()
    return value, events, controls, Port(), calls


def test_caller_keeps_lock_and_permission_callback_out_of_trace_thread(pin_actor):
    value, events, _, port, calls = pin_actor
    lock = threading.RLock()
    caller = threading.get_native_id()
    gates = []

    def permission():
        assert threading.get_native_id() == caller != value.tid
        assert lock._is_owned()
        gates.append(True)

    with lock:
        declaration = value.pins(port, before_io=permission)
        assert value.pins(port, declaration, before_io=permission) == {"TEST": "complete"}
    assert calls == ["describe", *range(10)] and len(gates) == 24
    assert value.thread.is_alive() and not value.failed
    value.close()
    assert sum(op == "construct" for op, *_ in events) == 2


@pytest.mark.parametrize("at", [1, 2, 5, 12, 22])
@pytest.mark.parametrize("cancel", [False, True])
def test_revoked_or_cancelled_same_gate_denies_cleanup_without_retry(pin_actor, at, cancel):
    value, events, _, port, calls = pin_actor
    count = 0

    def permission():
        nonlocal count
        count += 1
        if count == at:
            if cancel:
                raise KeyboardInterrupt("TEST caller cancellation")
            raise PermissionError("TEST caller revoked")

    with pytest.raises(KeyboardInterrupt if cancel else PermissionError):
        value.pins(port, {"TEST": "original"}, before_io=permission)
    assert value.finished.wait(2) and value.failed
    value.close()
    saved = list(calls)
    with pytest.raises(ValueError):
        value.pins(port, {"TEST": "original"}, before_io=lambda: None)
    assert calls == saved and sum(op == "close" for op, *_ in events) == 2


def test_delayed_authorization_waits_same_actor_and_effects_once(pin_actor):
    value, _, _, port, calls = pin_actor
    entered, release = threading.Event(), threading.Event()
    first = True

    def permission():
        nonlocal first
        if first:
            first = False
            entered.set()
            assert release.wait(2)

    original = value.thread
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(value.pins, port, {"TEST": "original"}, before_io=permission)
        assert entered.wait(1) and not future.done()
        assert value.thread is original and original.is_alive() and not calls
        release.set()
        assert future.result(timeout=2) == {"TEST": "complete"}
    assert calls == list(range(10))


def test_interruption_outside_permission_callback_explicitly_cancels_waiter(pin_actor, monkeypatch):
    value, events, _, port, calls = pin_actor
    alive = value.thread.is_alive
    interrupted = False

    def interrupt_once():
        nonlocal interrupted
        if calls and not interrupted:
            interrupted = True
            raise KeyboardInterrupt("TEST between authorization messages, not inside callback")
        return alive()

    monkeypatch.setattr(value.thread, "is_alive", interrupt_once)
    with pytest.raises(KeyboardInterrupt):
        value.pins(port, {"TEST": "original"}, before_io=lambda: None)
    assert interrupted and value.finished.is_set() and value.failed
    value.close()
    assert sum(op == "close" for op, *_ in events) == 2
