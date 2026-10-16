"""Real retained threads/mailbox; kernel/driver observations are TEST only."""

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_cleanup_probe as base
from gpu_platform_agent import runtime_target_driver_actor as m


@pytest.fixture
def actor(monkeypatch):
    events, controls = [], {"fault": None}

    def context(boot, cb, *, driver, thread_bound):
        assert driver and thread_bound and boot == "TEST-boot"
        owner = os.getpid(), threading.get_native_id()

        def current():
            assert owner == (os.getpid(), threading.get_native_id())
            cb()
            if controls["fault"] == "current":
                raise OSError("TEST current lost")

        return current, *owner

    class Trace:
        def __init__(self, current, group, level, *, rm, thread_bound):
            assert (group, level, thread_bound) == (77, 4, True)
            self.current, self.rm, self.closed = current, rm, False
            self.tid = threading.get_native_id()
            self.baseline_coverage = [dict(TEST=True, rm=rm)]
            events.append(("construct", rm, self.tid))

        def __enter__(self):
            self.current()
            if controls["fault"] == "start" and not self.rm:
                raise OSError("TEST partial hook")
            return self

        def state(self):
            self.current()
            assert threading.get_native_id() == self.tid and not self.closed
            if controls["fault"] == "delay":
                controls["entered"].set()
                assert controls["release"].wait(2)
            if controls["fault"] == "state":
                raise OSError("TEST lost read")
            events.append(("state", self.rm, self.tid))
            return {"TEST-count": 3}

        def coverage(self):
            self.state()
            return self.baseline_coverage

        def close(self):
            assert threading.get_native_id() == self.tid
            if not self.closed:
                self.closed = True
                events.append(("close", self.rm, self.tid))
                if controls["fault"] == "close" and not self.rm:
                    raise OSError("TEST uncertain close")

    monkeypatch.setattr(m, "_context", context)
    monkeypatch.setattr(m, "_compiled_profile", lambda cb: (cb(), {"TEST": True})[1])
    monkeypatch.setattr(m, "_loaded_profile", lambda cb: cb())
    monkeypatch.setattr(m, "Path", lambda _: SimpleNamespace(read_text=lambda: "580.178.04"))
    monkeypatch.setattr(m, "TargetTrace", Trace)
    value = m.OriginalTargetTraceActor("TEST-boot", 77, 4)
    yield value, events, controls
    try:
        value.close()
    except ValueError:
        assert controls["fault"] == "close" and value.cleanup_failed


def test_many_metadata_threads_keep_one_original_FD_thread_and_close(actor):
    value, events, _ = actor
    ports = value.start()
    original = value.thread
    assert value.tid != threading.get_native_id()
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(lambda i: ports[i % 2].state(), range(40))) == [{"TEST-count": 3}] * 40
    assert {tid for _, _, tid in events} == {value.tid}
    assert value.thread is original and sum(op == "construct" for op, *_ in events) == 2
    value.close()
    value.close()
    assert not original.is_alive() and sum(op == "close" for op, *_ in events) == 2
    with pytest.raises(ValueError):
        value.start()
    with pytest.raises(ValueError):
        ports[0].state()


@pytest.mark.parametrize("fault", ["start", "current", "state", "close"])
def test_failures_cleanup_same_traces_never_restart_or_rearm(actor, fault):
    value, events, controls = actor
    if fault == "start":
        controls["fault"] = fault
        with pytest.raises(ValueError):
            value.start()
    else:
        ports = value.start()
        controls["fault"] = fault
        with pytest.raises(ValueError):
            ports[1].close() if fault == "close" else ports[0].state()
    assert value.finished.wait(2) and value.failed
    if fault == "close":
        with pytest.raises(ValueError):
            value.close()
        assert value.cleanup_failed
    else:
        value.close()
    assert sum(op == "close" for op, *_ in events) == 2 and not value.thread.is_alive()
    before = list(events)
    with pytest.raises(ValueError):
        value.start()
    assert events == before


@pytest.mark.parametrize(
    "field", ["pid", "boot_id", "group_id", "level", "thread", "mailbox", "lock", "profile"]
)
def test_scope_or_transport_substitution_cannot_be_adopted(actor, field):
    value, _, _ = actor
    ports = value.start()
    original = getattr(value, field)
    setattr(value, field, object())
    with pytest.raises(ValueError):
        ports[0].state()
    setattr(value, field, original)
    assert ports[0].state() == {"TEST-count": 3}


def test_existing_single_thread_probe_still_rejects_non_main_owner():
    def denied():
        with pytest.raises(ValueError):
            base._Trace(lambda: None)
        trace = base._Trace(lambda: None, thread_bound=True)
        try:
            trace._owned()
            return trace.owner
        finally:
            trace.close()

    with ThreadPoolExecutor(max_workers=1) as pool:
        owner = pool.submit(denied).result()
    assert owner[0] == os.getpid() and owner[1] != os.getpid()


def test_delayed_same_request_is_waited_not_replayed_or_replaced(actor):
    value, events, controls = actor
    ports = value.start()
    controls.update(fault="delay", entered=threading.Event(), release=threading.Event())
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(ports[0].state)
        assert controls["entered"].wait(1)
        assert not future.done() and value.thread.is_alive() and not value.failed
        controls["release"].set()
        assert future.result(timeout=2) == {"TEST-count": 3}
    assert sum(op == "construct" for op, *_ in events) == 2
    assert sum(op == "state" for op, *_ in events) == 1


@pytest.mark.parametrize(
    "profile", [None, True, {}, [], "runtime-original-target-driver-lifecycle/v5"]
)
def test_closed_profile_rejected_before_start_thread_or_kernel(profile):
    with pytest.raises(ValueError):
        m.OriginalTargetTraceActor("TEST-boot", 77, 4, profile=profile)
