"""Real OS AF_UNIX/libsystemd codec only; never PID1/root/host stop proof."""

import ctypes as c
import os
import socket
from contextlib import contextmanager
from threading import Event, Thread

import pytest
from gpu_platform_agent import systemd_private_manager as m
from gpu_platform_agent.systemd_host_jobs import HostJobWatch, value
from gpu_platform_evidence import canonical
from test_systemd_private_manager import ID128, append, live_codec_pair
from test_systemd_private_manager import codec as codec

UNIT = "gp-TEST-creator.scope"
JOB = "/org/freedesktop/systemd1/job/900"


@contextmanager
def signal(
    lib,
    bus,
    *,
    body=(900, JOB, UNIT, "done"),
    signature="uoss",
    path=m.BASE,
    interface=m.IFACE + "Manager",
    member="JobRemoved",
):
    lib.sd_bus_message_new_signal.argtypes = [
        c.c_void_p,
        c.POINTER(c.c_void_p),
        c.c_char_p,
        c.c_char_p,
        c.c_char_p,
    ]
    lib.sd_bus_message_new_signal.restype = c.c_int
    msg = c.c_void_p()
    assert (
        lib.sd_bus_message_new_signal(
            bus, c.byref(msg), path.encode(), interface.encode(), member.encode()
        )
        >= 0
    )
    try:
        for kind, field in zip(signature, body, strict=True):
            append(lib, msg, kind, field)
        yield msg
    finally:
        lib.sd_bus_message_unref(msg)


@contextmanager
def watched(lib, monkeypatch):
    left, right = socket.socketpair()
    bus = m._Bus(lib, left)
    # TEST Subscribe reply, real socket/bus/slot/C callback/message parser.
    monkeypatch.setattr(bus, "call", lambda *a, **kw: canonical({"type": "", "data": []}))
    watch = HostJobWatch(bus, UNIT)
    try:
        yield bus, watch
    finally:
        watch.close()
        bus.close()
        left.close()
        right.close()


def deliver(lib, bus, watch, **kwargs):
    with signal(lib, bus.bus, **kwargs) as msg:
        assert lib.sd_bus_message_seal(msg, 1, 0) >= 0
        assert lib.sd_bus_message_rewind(msg, 1) >= 0
        return watch.callback(msg, None, None)


def test_real_typed_stop_job_decoder_not_unit_path(codec):
    with live_codec_pair(codec, signature="o", value=JOB, variant=False) as (bus, calls):
        response = bus.call(
            m.BASE, m.IFACE + "Manager", "StopUnit", [UNIT, "fail"], "o", variant=False
        )
        assert response == canonical({"type": "o", "data": [JOB]})
        assert calls == [(m.BASE.encode(), (m.IFACE + "Manager").encode(), b"StopUnit")]


@pytest.mark.parametrize("prior_watch", [False, True])
def test_typed_stop_decoder_independent_of_prior_watch_codec(codec, monkeypatch, prior_watch):
    if prior_watch:
        with watched(codec, monkeypatch):
            pass
        assert codec.sd_bus_message_get_path.restype is c.c_void_p
    with live_codec_pair(codec, signature="o", value=JOB, variant=False) as (bus, calls):
        assert bus.call(
            m.BASE, m.IFACE + "Manager", "StopUnit", [UNIT, "fail"], "o", variant=False
        ) == canonical({"type": "o", "data": [JOB]})
        assert calls == [(m.BASE.encode(), (m.IFACE + "Manager").encode(), b"StopUnit")]


@pytest.mark.parametrize(
    "result", ["done", "canceled", "timeout", "failed", "dependency", "skipped"]
)
def test_real_OS_signal_callback_and_detached_result(codec, monkeypatch, result):
    with watched(codec, monkeypatch) as (bus, watch):
        assert deliver(codec, bus, watch, body=(900, JOB, UNIT, result)) == 1
        current = []
        result = watch.result(JOB, timeout=0.1, current=lambda: current.append(True))
        assert len(current) == 2 and result == watch.rows[JOB]
        result["result"] = "foreign"
        assert watch.rows[JOB]["result"] != "foreign"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"path": m.BASE + "/foreign"},
        {"interface": "org.TEST.Manager"},
        {"member": "JobNew"},
        {"signature": "uossu", "body": (900, JOB, UNIT, "done", 1)},
        {"signature": "soss", "body": ("900", JOB, UNIT, "done")},
        {"body": (0, JOB, UNIT, "done")},
        {"body": (901, JOB, UNIT, "done")},
        {"body": (900, "/org/freedesktop/systemd1/unit/900", UNIT, "done")},
        {"body": (900, JOB, UNIT, "unknown")},
        {"body": (900, JOB, UNIT, "x" * 4097)},
    ],
)
def test_real_OS_malformed_signal_callback_never_throws_across_C(codec, monkeypatch, kwargs):
    with watched(codec, monkeypatch) as (bus, watch):
        assert deliver(codec, bus, watch, **kwargs) == 0
        assert watch.failed
        with pytest.raises(ValueError):
            watch.result(JOB, timeout=0.1, current=lambda: None)


def test_unrelated_signal_ignored_conflicting_or_fifth_result_fails(codec, monkeypatch):
    with watched(codec, monkeypatch) as (bus, watch):
        assert deliver(codec, bus, watch, body=(900, JOB, "foreign.scope", "unknown")) == 0
        assert not watch.failed and not watch.rows
        for number in range(900, 904):
            body = (number, m.BASE + "/job/" + str(number), UNIT, "done")
            assert deliver(codec, bus, watch, body=body) == 1
        assert deliver(codec, bus, watch) == 1  # Exact replay.
        assert deliver(codec, bus, watch, body=(900, JOB, UNIT, "failed")) == 0
        assert watch.failed
    with watched(codec, monkeypatch) as (bus, watch):
        for number in range(900, 905):
            result = deliver(
                codec, bus, watch, body=(number, m.BASE + "/job/" + str(number), UNIT, "done")
            )
        assert result == 0 and watch.failed and len(watch.rows) == 4


def test_timeout_current_revocation_and_closed_observer_do_not_resignal(codec, monkeypatch):
    with watched(codec, monkeypatch) as (bus, watch):

        def revoked():
            raise ValueError("TEST permission revoked")

        with pytest.raises(ValueError, match="revoked"):
            watch.result(JOB, timeout=0.01, current=revoked)
        with pytest.raises(ValueError):
            watch.result(JOB, timeout=0.01, current=lambda: None)
        assert not watch.rows
        deliver(codec, bus, watch)
        with pytest.raises(ValueError, match="revoked"):
            watch.result(JOB, timeout=0.01, current=revoked)
        watch.close()
        watch.close()
        with pytest.raises(ValueError):
            watch.result(JOB, timeout=0.01, current=lambda: None)


def test_real_original_stream_subscribe_signal_before_stop_reply(codec):
    """The private TEST peer emits the exact JobRemoved before StopUnit returns."""
    lib = codec
    lib.sd_bus_set_server.argtypes, lib.sd_bus_set_server.restype = (
        [c.c_void_p, c.c_int, ID128],
        c.c_int,
    )
    left, right = socket.socketpair()
    server = c.c_void_p()
    assert lib.sd_bus_new(c.byref(server)) >= 0
    duplicate = os.dup(right.fileno())
    assert lib.sd_bus_set_fd(server, duplicate, duplicate) >= 0
    assert lib.sd_bus_set_server(server, 1, ID128((c.c_uint8 * 16)(*[1] * 16))) >= 0
    assert lib.sd_bus_start(server) >= 0
    finished, calls, failures = Event(), [], []

    def serve():
        try:
            while not finished.is_set():
                msg = c.c_void_p()
                processed = lib.sd_bus_process(server, c.byref(msg))
                assert processed >= 0
                if msg.value is None:
                    if processed == 0:
                        assert lib.sd_bus_wait(server, 10_000) >= 0
                    continue
                try:
                    method = lib.sd_bus_message_get_member(msg)
                    calls.append(method)
                    assert method in {b"Subscribe", b"StopUnit"}
                    reply = c.c_void_p()
                    assert lib.sd_bus_message_new_method_return(msg, c.byref(reply)) >= 0
                    try:
                        if method == b"StopUnit":
                            assert calls == [b"Subscribe", b"StopUnit"]
                            with signal(lib, server) as event:
                                assert lib.sd_bus_send(server, event, None) >= 0
                            append(lib, reply, "o", JOB)
                        assert lib.sd_bus_send(server, reply, None) >= 0
                    finally:
                        lib.sd_bus_message_unref(reply)
                finally:
                    lib.sd_bus_message_unref(msg)
        except Exception as exc:
            failures.append(type(exc).__name__)

    thread = Thread(target=serve, daemon=True, name="TEST-job-removed-codec")
    thread.start()
    bus = watch = None
    try:
        bus = m._Bus(lib, left)
        watch = HostJobWatch(bus, UNIT)
        assert bus.call(
            m.BASE, m.IFACE + "Manager", "StopUnit", [UNIT, "fail"], "o", variant=False
        ) == canonical({"type": "o", "data": [JOB]})
        assert watch.result(JOB, timeout=1, current=lambda: None) == value(
            UNIT, dict(id=900, job=JOB, unit=UNIT, result="done")
        )
        assert calls == [b"Subscribe", b"StopUnit"]
    finally:
        finished.set()
        thread.join(timeout=1)
        assert not thread.is_alive() and not failures
        if watch is not None:
            watch.close()
        if bus is not None:
            bus.close()
        lib.sd_bus_close_unref(server)
        left.close()
        right.close()
