"""Fresh native State under existing custody; fixtures confer no authority."""

import gc
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, replace
from datetime import timedelta

import pytest
import test_runtime_dispatch_journal as journal_fixture
from gpu_platform_agent import scoped_runc as native
from gpu_platform_agent import scoped_runtime_guard as guard
from test_workload_compiler import NOW

elf = journal_fixture.elf
target = journal_fixture.target
native_setup = journal_fixture.native_setup
setup = journal_fixture.setup


def payload(setup, **changes):
    return {
        "id": setup[0].container_id,
        "bundle": str(setup[7]),
        "status": "running",
        "pid": 1234,
        "annotations": {"secret": "private-native-annotation"},
        **changes,
    }


def write(setup, value=None, *, raw=None):
    (setup[6] / "state-output").write_bytes(
        raw if raw is not None else json.dumps(value or payload(setup)).encode()
    )


def read(setup, **kwargs):
    return setup[1].observe_state(clock=lambda: NOW, **kwargs)


@pytest.mark.parametrize("status,pid", [("created", 12), ("running", 1234), ("stopped", 0)])
def test_closed_state_and_consumer_are_fresh_no_journal_write(setup, capfd, status, pid):
    write(setup, payload(setup, status=status, pid=pid))
    before = setup[2].journal.bundle()
    seen = []
    value = read(setup, on_state=lambda state: seen.append(state))
    assert seen == [guard.RuntimeState(setup[0].container_id, status, pid)]
    with pytest.raises(FrozenInstanceError):
        seen[0].pid = 999
    assert value["state"] == {"container_id": setup[0].container_id, "status": status, "pid": pid}
    assert "private-native" not in json.dumps(value)
    assert all(
        value[k] is False
        for k in (
            "allocation_authority_verified",
            "independent_deadline_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    write(setup, payload(setup, pid=5678))
    assert read(setup)["state"]["pid"] == 5678
    assert setup[2].journal.bundle() == before
    assert capfd.readouterr() == ("", "")


@pytest.mark.parametrize(
    "change",
    [
        {"id": "3" * 64},
        {"bundle": "/private/wrong"},
        {"status": "paused"},
        {"status": True},
        {"pid": True},
        {"pid": "1234"},
        {"pid": -1},
        {"pid": 0},
        {"pid": 2**31},
        {"status": "stopped", "pid": 1234},
        {"status": None},
    ],
)
def test_wrong_identity_status_or_pid_rejected_without_raw_leak(setup, change, capfd):
    write(setup, payload(setup, **change))
    before = setup[2].journal.bundle()
    seen = []
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        read(setup, on_state=seen.append)
    assert seen == [] and setup[2].journal.bundle() == before
    assert capfd.readouterr() == ("", "")


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"private invalid native JSON",
        b"[]",
        b"null",
        b"\xff",
        b'{"id":"a","id":"b"}',
        b'{"other":NaN}',
        b'{"other":1e999}',
        pytest.param(b" " * 65537, id="oversized"),
    ],
)
def test_bounded_unique_finite_json_required(setup, raw):
    write(setup, raw=raw)
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        read(setup)
    assert setup[2].journal.bundle()["records"] == []


@pytest.mark.parametrize("mode", ["sleep", "signal", "exit7"])
def test_native_failure_is_unknown_read_not_absence_or_cached_failure(setup, mode):
    write(setup)
    (setup[6] / "behavior").write_text(mode)
    setup[1].timeout = 0.05
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        read(setup)
    assert setup[2].journal.bundle()["records"] == []
    (setup[6] / "behavior").unlink()
    assert read(setup)["state"]["pid"] == 1234


@pytest.mark.parametrize(
    "field,code",
    [
        ("permission_current", "RuntimeGuardPermissionDenied"),
        ("ownership_current", "RuntimeGuardOwnershipChanged"),
    ],
)
@pytest.mark.parametrize("phase", ["capture", "consumer"])
def test_revocation_after_capture_or_consumer_prevents_result(
    setup, monkeypatch, field, code, phase
):
    write(setup)
    seen = []

    def revoke():
        setup[4][0] = replace(setup[4][0], **{field: False})

    if phase == "capture":
        original = native.bounded_output

        def capture(*args, **kwargs):
            result = original(*args, **kwargs)
            revoke()
            return result

        monkeypatch.setattr(native, "bounded_output", capture)

    def consume(state):
        seen.append(state)
        if phase == "consumer":
            revoke()

    with pytest.raises(guard.RuntimeGuardError, match="^" + code + "$"):
        read(setup, on_state=consume)
    assert len(seen) == (phase == "consumer")
    assert setup[2].journal.bundle()["records"] == []


def test_consumer_failure_normalized_no_output_or_journal_mutation(setup):
    write(setup)

    def fail(_state):
        raise OSError("private process credential")

    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        read(setup, on_state=fail)
    assert setup[2].journal.bundle()["records"] == []


@pytest.mark.parametrize("last", ["capture", "consumer"])
def test_clock_regression_before_or_after_consumer_denies_read(setup, last):
    write(setup)
    ticks = iter(
        [NOW, NOW, NOW - timedelta(seconds=1)]
        if last == "capture"
        else [NOW, NOW, NOW, NOW - timedelta(seconds=1)]
    )
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardClockRegressed$"):
        setup[1].observe_state(clock=lambda: next(ticks))


def test_reopen_reads_new_native_state_without_cached_pid(setup):
    write(setup)
    first = read(setup)
    before = setup[2].journal.bundle()
    with journal_fixture.reopen(setup) as reopened:
        write(setup, payload(setup, status="stopped", pid=0))
        second = read(setup)
        assert reopened.journal.bundle() == before
    assert first["state"]["pid"] == 1234 and second["state"]["pid"] == 0


def test_clock_must_not_regress_below_native_before_effect(setup):
    write(setup)
    ticks = iter([NOW, NOW + timedelta(seconds=1), NOW])
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardClockRegressed$"):
        setup[1].observe_state(clock=lambda: next(ticks))


def test_consumer_holds_same_lease_against_cooperating_revocation(setup):
    write(setup)
    entered, attempted, done = threading.Event(), threading.Event(), threading.Event()

    def revoke():
        assert entered.wait(2)
        attempted.set()
        with setup[2].mutex:
            setup[4][0] = replace(setup[4][0], permission_current=False)
        done.set()

    def consume(_state):
        entered.set()
        assert attempted.wait(2) and not done.wait(0.05)

    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(revoke)
        assert read(setup, on_state=consume)["state"]["pid"] == 1234
        future.result(timeout=2)
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardPermissionDenied$"):
        read(setup)


def test_parallel_fresh_reads_never_create_dispatch_receipts(setup):
    write(setup)
    with ThreadPoolExecutor(max_workers=8) as executor:
        values = list(executor.map(lambda _: read(setup), range(16)))
    assert len(values) == 16 and all(v["state"]["pid"] == 1234 for v in values)
    assert setup[2].journal.bundle()["records"] == []


def test_state_only_needs_current_permission_and_ownership_not_launch_grant(setup):
    write(setup)
    setup[4][0] = replace(
        setup[4][0],
        allocation_current=False,
        source_current=False,
        independent_deadline_current=False,
        launch_fenced=True,
    )
    assert read(setup)["state"]["pid"] == 1234
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardAllocationNotCurrent$"):
        setup[1].invoke("create", clock=lambda: NOW)


def test_legacy_state_does_not_capture_or_parse_private_stdout(setup, monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("legacy must not capture output")

    monkeypatch.setattr(native, "bounded_output", forbidden)
    value = setup[1].invoke("state", clock=lambda: NOW)
    assert value["native_exit_code"] == 0 and "state" not in value


def test_exact_byte_limit_and_consumer_return_not_public(setup):
    raw = json.dumps(payload(setup)).encode()
    write(setup, raw=raw + b" " * (65536 - len(raw)))
    value = read(setup, on_state=lambda _state: {"secret": "private-return"})
    assert value["state"]["pid"] == 1234 and "private" not in json.dumps(value)


def test_invalid_consumer_rejected_before_native_read(setup):
    write(setup)
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardOperationUnsupported$"):
        read(setup, on_state="not a trusted consumer")
    assert not (setup[6] / "calls").exists()


def test_fresh_typed_state_needs_no_writable_journal_capacity(setup, monkeypatch):
    write(setup)

    def full(*_args, **_kwargs):
        raise OSError("private full journal")

    monkeypatch.setattr(setup[2].journal, "append", full)
    assert read(setup)["state"]["pid"] == 1234
    assert setup[2].journal.bundle()["records"] == []


def test_fd_count_stable_success_and_error_reads(setup):
    gc.collect()
    baseline = len(os.listdir("/proc/self/fd"))
    for _ in range(10):
        write(setup)
        read(setup)
        write(setup, raw=b"private invalid")
        with pytest.raises(guard.RuntimeGuardError):
            read(setup)
    assert len(os.listdir("/proc/self/fd")) == baseline
