"""Actual local Go/kernel/journal, fixture native/CPU rights and Pod/TLS.

Diagnostics are not acceptance, authority, retry, cancellation or accounting.
"""

import json
import threading
from contextlib import contextmanager
from dataclasses import FrozenInstanceError, asdict, replace

import pytest
import test_runtime_sandbox_launch as launch
from gpu_platform_agent import runtime_cri_control as control
from gpu_platform_agent import runtime_cri_origin as origin

target = launch.target
elf = launch.elf
oracle = launch.oracle
original_go_manager = launch.original_go_manager
setup = launch.setup


@pytest.mark.parametrize("failure", [None, "original-origin", "finish-ack", "origin-close"])
def test_original_Go_CPU_Finish_diagnostic_is_sanitized_and_keeps_native_history(
    setup, monkeypatch, failure
):
    finish = threading.Event()
    observed = {}
    request = control.PreCreateControl._request
    reply = control.PreCreateControl._reply
    original_current = origin.ShimOrigin.current
    precreate = control.precreate_scope
    original_source = launch.source

    def receive(self, *args):
        value = request(self, *args)
        if value["operation"] == "finish":
            finish.set()
        return value

    def lost(channel, query, state):
        if state == "finished" and failure == "finish-ack":
            raise OSError("TEST secret/token/payload must never be retained")
        return reply(channel, query, state)

    def current(self):
        if finish.is_set() and failure == "original-origin":
            raise ValueError("TEST secret/token/payload must never be retained")
        return original_current(self)

    @contextmanager
    def scope(*args, **kwargs):
        with precreate(*args, **kwargs) as first:
            yield first
        if failure == "origin-close":
            raise ValueError("TEST secret/token/payload must never be retained")

    @contextmanager
    def source(*args, **kwargs):
        with original_source(*args, **kwargs) as values:
            try:
                yield values
            finally:
                server = values[0].control
                # A source Begin failure is not a control/Finish diagnostic.
                # Never mask that original failure by dereferencing no session.
                if (
                    server is not None
                    and server.first is not None
                    and server.first.node is not None
                ):
                    observed.update(server=server, diagnostic=server.diagnostic())
                    observed["history"] = server.first.node.handler.authority.journal.bundle()
                    observed["receipt"] = server.first.receipt

    monkeypatch.setattr(control.PreCreateControl, "_request", receive)
    monkeypatch.setattr(control.PreCreateControl, "_reply", staticmethod(lost))
    monkeypatch.setattr(origin.ShimOrigin, "current", current)
    monkeypatch.setattr(control, "precreate_scope", scope)
    monkeypatch.setattr(launch, "source", source)
    if failure is None:
        launch.test_original_Go_CPU_source_Publish_same_launch_owner_and_post_mount_first_dispatch(
            setup, True, monkeypatch
        )
    else:
        with pytest.raises(AssertionError) as caught:
            launch.test_original_Go_CPU_source_Publish_same_launch_owner_and_post_mount_first_dispatch(
                setup, True, monkeypatch
            )
        # An earlier Begin/Publish/native failure is not the injected Finish
        # failure. Preserve that first assertion instead of hiding it behind
        # KeyError while reading a session that was never captured.
        if "server" not in observed:
            raise caught.value
    server = observed["server"]
    value = observed["diagnostic"]
    assert value == server.diagnostic()
    assert set(value) == {
        "profile",
        "failure",
        "native_execution_granted",
        "physical_release_verified",
        "settlement_authorized",
    }
    assert all(
        value[name] is False
        for name in [
            "native_execution_granted",
            "physical_release_verified",
            "settlement_authorized",
        ]
    )
    if failure is None:
        assert value["failure"] is None
    else:
        record = server.failure
        assert type(record) is control.ControlFailure and record.stage == failure
        assert record.operation == "finish" and record.sequence == 2 and record.finish_received
        assert 0 <= record.finish_elapsed_seconds <= record.elapsed_seconds
        with pytest.raises(FrozenInstanceError):
            record.stage = "changed"
        # A later untrusted attempt cannot overwrite the consumed failure.
        with pytest.raises(control.CRIControlError):
            server.handle(object())
        assert server.failure is record and server.diagnostic() == value
    assert "secret" not in json.dumps(value) and "payload" not in json.dumps(value)
    assert launch.calls(setup["root"]) == ["create"]
    assert server.used and server.first.started and server.first.node is not None
    assert observed["receipt"] and observed["history"]


@pytest.mark.parametrize("failure", ["original-origin", "finish-ack", "origin-close"])
def test_earlier_source_assertion_not_hidden_by_missing_finish_session(monkeypatch, failure):
    first = AssertionError("TEST earlier source failure, not the injected Finish failure")

    def rejected(*_args, **_kwargs):
        raise first

    monkeypatch.setattr(
        launch,
        "test_original_Go_CPU_source_Publish_same_launch_owner_and_post_mount_first_dispatch",
        rejected,
    )
    with pytest.raises(AssertionError) as caught:
        test_original_Go_CPU_Finish_diagnostic_is_sanitized_and_keeps_native_history(
            object(), monkeypatch, failure
        )
    assert caught.value is first


@pytest.mark.parametrize(
    "changes",
    [
        {"stage": "private secret"},
        {"operation": "private payload"},
        {"sequence": True},
        {"sequence": 4},
        {"finish_received": 1},
        {"elapsed_seconds": float("inf")},
        {"elapsed_seconds": -1.0},
        {"finish_elapsed_seconds": -1.0},
        {"finish_elapsed_seconds": 2.0},
        {"finish_received": False},
    ],
)
def test_control_failure_closed_record_rejects_arbitrary_or_inconsistent_values(changes):
    record = control.ControlFailure("finish-ack", "finish", 2, True, 1.0, 0.5)
    with pytest.raises(control.CRIControlError):
        replace(record, **changes)
    assert asdict(record)["stage"] == "finish-ack"
