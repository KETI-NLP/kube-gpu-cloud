"""Real retained threads/rendezvous; all kernel/driver and GSP IO are TEST."""

# ruff: noqa: F811
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from gpu_platform_agent import gsp_actor_port as gsp
from gpu_platform_agent import runtime_target_driver_actor as actor_module
from test_gsp_allocation_origin import scope
from test_runtime_gsp_raw import coverage, projection
from test_runtime_target_driver_actor import actor  # noqa: F401


@pytest.fixture
def scenario(actor, monkeypatch):
    _, legacy_events, _ = actor
    selected = scope(group_id=77, level=4)
    value = actor_module.OriginalTargetTraceActor(selected.boot_id, 77, 4)
    events, controls = [], dict(fault=None, after_read=lambda: None)

    def context(boot, cb, **_):
        assert boot == selected.boot_id
        owner = threading.get_native_id()

        def current():
            assert owner == threading.get_native_id()
            cb()

        return current, value.pid, owner

    class Trace:
        def __init__(self, current, selected_scope):
            self.current, self.scope = current, selected_scope
            self.tid = threading.get_native_id()
            self.baseline_coverage = coverage()
            self.close_result = None
            events.append(("construct", self.tid))

        def call(self, name, *, authorize=True):
            assert self.tid == threading.get_native_id()
            if authorize:
                self.current()
            events.append((name, self.tid))
            if controls["fault"] == name:
                raise OSError("TEST private kernel failure")

        def __enter__(self):
            self.call("install")
            return self

        def arm(self):
            self.call("arm")

        def sample(self):
            self.call("sample")
            controls["after_read"]()
            return projection(), coverage()

        def final_links(self):
            self.call("links", authorize=False)
            return coverage()

        def close(self):
            assert self.close_result is None
            self.close_result = False
            self.call("close", authorize=False)
            self.close_result = True

    monkeypatch.setattr(actor_module, "_context", context)
    monkeypatch.setattr(gsp, "_compiled_profile", lambda cb: cb())
    monkeypatch.setattr(gsp, "resolve_send", lambda cb: (cb(), selected.send_function)[1])
    monkeypatch.setattr(gsp, "_OriginTrace", Trace)
    ports = value.start()
    try:
        yield value, selected, ports, events, controls, legacy_events
    finally:
        try:
            value.close()
        except ValueError:
            assert controls["fault"] == "close" and value.cleanup_failed


def install(scenario, current=lambda: None):
    value, selected, *_ = scenario
    port = value.origin.port
    assert port.prepare(current) == selected.send_function
    port.install(selected, current)
    return port


def test_each_request_authorizes_on_waiting_original_caller_with_metadata_lock_not_FD_thread(
    scenario,
):
    value, _, ports, events, _, _ = scenario
    metadata = threading.RLock()
    callers = []

    def operation(stage):
        tid = threading.get_native_id()

        def current():
            assert threading.get_native_id() == tid != value.tid
            assert metadata._is_owned()
            callers.append((stage, tid))

        with metadata:
            if stage == "install":
                return install(scenario, current)
            port = value.origin.port
            return port.arm(current) if stage == "arm" else port.sample(current)

    with ThreadPoolExecutor(max_workers=1) as pool:
        port = pool.submit(operation, "install").result(timeout=3)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(operation, "arm").result(timeout=3)
        assert pool.submit(operation, "sample").result(timeout=3) == (projection(), coverage())
    assert {stage for stage, _ in callers} == {"install", "arm", "sample"}
    assert {tid for _, tid in events} == {value.tid}
    port.close()
    port.close()
    assert sum(kind == "close" for kind, _ in events) == 1
    assert ports[0].state() == {"TEST-count": 3} and not value.failed


@pytest.mark.parametrize("fault", ["install", "arm", "sample", "authorize", "close"])
def test_diagnostic_failure_is_sticky_and_cleans_own_FDs_without_killing_old_capture(
    scenario, fault
):
    value, _, ports, events, controls, _ = scenario
    controls["fault"] = fault
    port = value.origin.port
    if fault == "install":
        with pytest.raises(ValueError):
            install(scenario)
    else:
        install(scenario)
        if fault == "authorize":

            def denied():
                raise ValueError("TEST source revoked")

            with pytest.raises(ValueError):
                port.arm(denied)
        elif fault == "arm":
            with pytest.raises(ValueError):
                port.arm(lambda: None)
        elif fault == "sample":
            port.arm(lambda: None)
            with pytest.raises(ValueError):
                port.sample(lambda: None)
        else:
            with pytest.raises(ValueError):
                port.close()
    assert not value.failed and value.thread.is_alive()
    assert ports[0].state() == {"TEST-count": 3}
    before = list(events)
    for operation in (lambda: port.prepare(lambda: None), lambda: port.sample(lambda: None)):
        with pytest.raises(ValueError):
            operation()
    assert events == before and sum(kind == "close" for kind, _ in events) == 1


@pytest.mark.parametrize(
    "field,changed",
    [
        ("group_id", 78),
        ("level", 3),
        ("send_function", 0x2000000),
        ("boot_id", "11111111-1111-4111-8111-111111111111"),
    ],
)
def test_actor_cannot_adopt_foreign_scope_or_caller_supplied_address(scenario, field, changed):
    value, selected, ports, events, *_ = scenario
    port = value.origin.port
    port.prepare(lambda: None)
    with pytest.raises(ValueError):
        port.install(replace(selected, **{field: changed}), lambda: None)
    assert not events and not value.failed and ports[0].state() == {"TEST-count": 3}


def test_copied_raw_survives_post_read_revocation_without_an_actor_side_post_guard(scenario):
    value, *_ = scenario
    port = install(scenario)
    port.arm(lambda: None)
    live = [True]

    def current():
        assert live[0]

    scenario[4]["after_read"] = lambda: live.__setitem__(0, False)
    assert port.sample(current) == (projection(), coverage())
    assert not live[0] and not value.failed
    port.close()  # No fresh sampling permission for local cleanup.


def test_generic_actor_shutdown_closes_diagnostic_in_original_thread_and_cannot_restart(scenario):
    value, *_ = scenario
    port = install(scenario)
    value.close()
    assert value.finished.is_set() and value.origin.close_result is True
    port.close()
    assert port.final_links() == coverage()
    with pytest.raises(ValueError):
        port.prepare(lambda: None)


def test_reconstructed_port_and_unknown_operation_rejected_before_any_kernel_work(scenario):
    value, *_ = scenario
    forged = gsp._OriginPort(value.origin)
    with pytest.raises(ValueError):
        forged.prepare(lambda: None)
    with pytest.raises(ValueError):
        value.origin_call(value.origin.port, "caller-selected-hook", before_io=lambda: None)
    assert not value.origin.attempted


@pytest.mark.parametrize("operation", ["links", "close"])
def test_actor_finishes_between_original_port_check_and_mailbox_lock(
    scenario, monkeypatch, operation
):
    value, _, _, events, *_ = scenario
    port = install(scenario)
    exchange = value._exchange
    entered, release = threading.Event(), threading.Event()

    def paused(selected, index, before_io=None):
        if selected == "gsp-origin":
            entered.set()
            assert release.wait(3)
        return exchange(selected, index, before_io)

    monkeypatch.setattr(value, "_exchange", paused)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(port.final_links if operation == "links" else port.close)
        try:
            assert entered.wait(2) and not future.done() and value.thread.is_alive()
            value.close()  # The SAME original FD thread really terminates.
            assert value.finished.is_set() and not value.thread.is_alive()
        finally:
            release.set()
        assert future.result(timeout=3) == (coverage() if operation == "links" else None)
    before = list(events)
    assert sum(kind == "close" for kind, _ in events) == 1
    port.close()
    assert port.final_links() == coverage() and events == before


@pytest.mark.parametrize("index", [0, 1])
def test_original_trace_close_uses_terminal_result_after_waiting_for_dispatch(
    actor, monkeypatch, index
):
    value, events, _ = actor
    ports = value.start()
    exchange = value._exchange
    entered, release = threading.Event(), threading.Event()
    caller = threading.get_native_id()

    def paused(operation, selected, before_io=None):
        if operation == "close" and threading.get_native_id() != caller:
            entered.set()
            assert release.wait(3)
        return exchange(operation, selected, before_io)

    monkeypatch.setattr(value, "_exchange", paused)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(ports[index].close)
        try:
            assert entered.wait(2) and not future.done()
            value.close()
            assert value.finished.is_set() and not value.thread.is_alive()
        finally:
            release.set()
        assert future.result(timeout=3) is None
    assert sum(kind == "close" for kind, *_ in events) == 2


@pytest.mark.parametrize("operation", ["links", "close"])
@pytest.mark.parametrize("failure", [False, True])
def test_terminal_cleanup_in_progress_waits_for_same_thread_without_unconsumed_mailbox(
    scenario, monkeypatch, operation, failure
):
    value, _, ports, events, _, legacy_events = scenario
    port = install(scenario)
    closing, finish, at_lock = threading.Event(), threading.Event(), threading.Event()
    original_close = value.origin.trace.close
    local = value._local
    requester = []

    def hold_cleanup():
        closing.set()
        assert finish.wait(5)
        original_close()

    def checked():
        local()
        if requester == [threading.get_native_id()] and value.lock.locked():
            at_lock.set()

    def request():
        requester.append(threading.get_native_id())
        return port.final_links() if operation == "links" else port.close()

    def terminate():
        if failure:
            # Fail the SAME original trace; no replacement/restart thread.
            value.traces[0].current = lambda: (_ for _ in ()).throw(ValueError("TEST lost"))
            with pytest.raises(ValueError):
                ports[0].state()
        else:
            value.close()

    monkeypatch.setattr(value.origin.trace, "close", hold_cleanup)
    monkeypatch.setattr(value, "_local", checked)
    with ThreadPoolExecutor(max_workers=2) as pool:
        terminal = pool.submit(terminate)
        try:
            assert closing.wait(3) and value.thread.is_alive() and not value.finished.is_set()
            if not failure:
                # Last close's response has left the mutex, but final cleanup
                # still runs on the original FD thread.
                with value.lock:
                    assert value.closed == set(value.indices())
            future = pool.submit(request)
            assert at_lock.wait(3)
            assert not future.done()
        finally:
            finish.set()
        terminal.result(timeout=3)
        assert future.result(timeout=3) == (coverage() if operation == "links" else None)
    assert value.finished.is_set() and not value.thread.is_alive()
    assert value.mailbox.empty() and sum(kind == "close" for kind, _ in events) == 1
    assert sum(kind == "close" for kind, *_ in legacy_events) == 2


@pytest.mark.parametrize("operation", ["links", "close"])
def test_terminal_cleanup_rejects_extra_payload_without_new_effect(scenario, operation):
    value, *_ = scenario
    port = install(scenario)
    value.close()
    before = list(scenario[3])
    with pytest.raises(ValueError):
        value.origin_call(port, operation, {"caller_selected_result": True})
    assert scenario[3] == before and value.mailbox.empty()


@pytest.mark.parametrize("operation", ["install", "arm", "sample"])
def test_terminal_result_cannot_authorize_reinstall_rearm_or_read(scenario, operation):
    value, selected, *_ = scenario
    port = install(scenario)
    value.close()
    before, calls = list(scenario[3]), []
    with pytest.raises(ValueError):
        value.origin_call(
            port,
            operation,
            selected if operation == "install" else None,
            before_io=lambda: calls.append(True),
        )
    assert not calls and scenario[3] == before and value.mailbox.empty()


def test_uncertain_original_cleanup_remains_false_for_concurrent_terminal_callers(scenario):
    value, _, _, events, controls, _ = scenario
    port = install(scenario)
    controls["fault"] = "close"
    with pytest.raises(ValueError):
        value.close()
    before = list(events)
    assert value.finished.is_set() and value.cleanup_failed
    assert value.origin.close_result is False

    def closed(_):
        with pytest.raises(ValueError):
            port.close()

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(closed, range(8)))
    assert port.close_result is False and value.origin.close_result is False
    assert events == before and sum(kind == "close" for kind, _ in events) == 1
