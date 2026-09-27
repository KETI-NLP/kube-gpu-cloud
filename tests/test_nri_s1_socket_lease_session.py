"""A synchronized NRI ready receipt must precede exact socket restoration."""

import json
import os
import socket
import stat
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent import nri_s1_socket_lease
from gpu_platform_agent.nri_s1_socket_lease import ZERO
from gpu_platform_agent.nri_s1_socket_lease_session import (
    DECISION_NAME,
    READY_NAME,
    RECEIPT_NAME,
    prepare_session,
    run_session,
    session_status,
    write_runtime_ready_receipt,
)
from test_observation_ingest import registration


def alternate_gid():
    if os.geteuid() == 0:
        return 10001
    values = [value for value in os.getgroups() if value != os.getegid()]
    if not values:
        pytest.skip("socket group-transition test requires a supplementary group")
    return values[0]


def fixture(tmp_path, *, timeout=5, now=None):
    _key, registered = registration()
    directory = tmp_path / "source"
    directory.mkdir(mode=0o700)
    path = tmp_path / "nri.sock"
    bound = socket.socket(socket.AF_UNIX)
    bound.bind(str(path))
    path.chmod(0o600)
    policy = {
        "original_uid": os.geteuid(),
        "original_gid": os.getegid(),
        "original_mode": 0o600,
        "leased_gid": alternate_gid(),
        "leased_mode": 0o660,
    }
    boot_id = registered["registration"]["scope"]["boot_id"]
    options = {
        "socket_path": path,
        "expected_source_uid": os.geteuid(),
        "policy": policy,
        "boot_reader": lambda: boot_id,
    }
    attempt = str(uuid4())
    plan = prepare_session(
        directory,
        registered,
        attempt_id=attempt,
        timeout_seconds=timeout,
        now=now,
        **options,
    )
    return registered, directory, path, bound, attempt, plan, options


def ready(directory, registered, *, now=None, sequence=2, head="a" * 64):
    session = SimpleNamespace(
        ready=True,
        state="Observing",
        sequence=sequence,
        head=head,
        session_id=str(uuid4()),
    )
    return write_runtime_ready_receipt(
        directory / READY_NAME,
        registered,
        session,
        outbox_directory=directory / "outbox",
        now=now,
    )


def wait_for_mode(path, mode):
    for _ in range(200):
        if stat.S_IMODE(path.stat().st_mode) == mode:
            return
        time.sleep(0.005)
    raise AssertionError("socket mode transition not observed")


def test_ready_is_durable_before_restore_and_restart_is_read_only(tmp_path):
    registered, directory, path, bound, attempt, plan, options = fixture(tmp_path)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(
                run_session,
                directory,
                registered,
                attempt_id=attempt,
                **options,
            )
            wait_for_mode(path, 0o660)
            marker = ready(directory, registered)
            result = future.result(timeout=5)
        assert result["accepted"] is True
        assert result["runtime_synchronized"] is True
        assert result["ready_receipt_sha256"] == marker["receipt_sha256"]
        assert result["socket_restored"] is True
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert json.loads((directory / DECISION_NAME).read_text())["decision"] == "ReadyObserved"
        assert (directory / RECEIPT_NAME).exists()
        assert session_status(directory, registered, **options)["accepted"] is True

        before = (directory / RECEIPT_NAME).read_bytes()
        replay = run_session(directory, registered, attempt_id=attempt, **options)
        assert replay == result
        assert (directory / RECEIPT_NAME).read_bytes() == before
        assert plan["lease_prepared"] is True and plan["plan_sha256"]
    finally:
        bound.close()


def test_timeout_is_durable_and_always_restores_without_acceptance(tmp_path):
    start = datetime(2026, 9, 28, tzinfo=UTC)
    registered, directory, path, bound, attempt, _plan, options = fixture(
        tmp_path, timeout=1, now=start
    )

    class Clock:
        value = start

        def now(self):
            return self.value

        def sleep(self, _seconds):
            self.value += timedelta(seconds=2)

    clock = Clock()
    try:
        result = run_session(
            directory,
            registered,
            attempt_id=attempt,
            now_reader=clock.now,
            sleeper=clock.sleep,
            **options,
        )
        assert result["decision"] == "TimedOut"
        assert result["accepted"] is False
        assert result["runtime_synchronized"] is False
        assert result["socket_restored"] is True
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert not (directory / READY_NAME).exists()
    finally:
        bound.close()


def test_crash_after_ready_decision_restarts_to_restore_without_reapply(tmp_path):
    registered, directory, path, bound, attempt, _plan, options = fixture(tmp_path)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(
                run_session,
                directory,
                registered,
                attempt_id=attempt,
                after_decision=lambda _decision: (_ for _ in ()).throw(
                    RuntimeError("injected after decision")
                ),
                **options,
            )
            wait_for_mode(path, 0o660)
            ready(directory, registered)
            with pytest.raises(RuntimeError, match="injected after decision"):
                future.result(timeout=5)
        assert stat.S_IMODE(path.stat().st_mode) == 0o660
        assert json.loads((directory / DECISION_NAME).read_text())["decision"] == "ReadyObserved"
        result = run_session(directory, registered, attempt_id=attempt, **options)
        assert result["accepted"] is True and result["socket_restored"] is True
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    finally:
        bound.close()


def test_invalid_ready_receipt_never_accepts_but_restores(tmp_path):
    registered, directory, path, bound, attempt, _plan, options = fixture(tmp_path)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(
                run_session,
                directory,
                registered,
                attempt_id=attempt,
                **options,
            )
            wait_for_mode(path, 0o660)
            marker = directory / READY_NAME
            marker.write_text("{}")
            marker.chmod(0o600)
            result = future.result(timeout=5)
        assert result["decision"] == "ReadyInvalid"
        assert result["accepted"] is False
        assert result["socket_restored"] is True
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    finally:
        bound.close()


def test_apply_failure_records_unknown_restores_and_restart_finishes(tmp_path, monkeypatch):
    registered, directory, path, bound, attempt, _plan, options = fixture(tmp_path)
    real_chmod = nri_s1_socket_lease.os.chmod
    calls = 0

    def fail_once(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise OSError("injected apply chmod failure")
        return real_chmod(*args, **kwargs)

    try:
        monkeypatch.setattr(nri_s1_socket_lease.os, "chmod", fail_once)
        with pytest.raises(OSError, match="injected apply chmod failure"):
            run_session(directory, registered, attempt_id=attempt, **options)
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert json.loads((directory / DECISION_NAME).read_text())["decision"] == (
            "ApplyOutcomeUnknown"
        )
        assert not (directory / RECEIPT_NAME).exists()

        result = run_session(directory, registered, attempt_id=attempt, **options)
        assert result["decision"] == "ApplyOutcomeUnknown"
        assert result["accepted"] is False
        assert result["socket_restored"] is True
    finally:
        bound.close()


def test_expired_plan_never_applies_or_creates_decision(tmp_path):
    start = datetime(2026, 9, 28, tzinfo=UTC)
    registered, directory, path, bound, attempt, _plan, options = fixture(
        tmp_path, timeout=1, now=start
    )
    try:
        with pytest.raises(ValueError, match="ExpiredBeforeApply"):
            run_session(
                directory,
                registered,
                attempt_id=attempt,
                now_reader=lambda: start + timedelta(seconds=2),
                **options,
            )
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert not (directory / DECISION_NAME).exists()
        status = session_status(directory, registered, **options)
        assert status["lease"]["state"] == "Prepared"
        assert status["lease"]["event_head"] == ZERO
    finally:
        bound.close()


def test_competing_coordinators_serialize_and_return_one_receipt(tmp_path):
    registered, directory, path, bound, attempt, _plan, options = fixture(tmp_path)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [
                pool.submit(run_session, directory, registered, attempt_id=attempt, **options)
                for _ in range(2)
            ]
            wait_for_mode(path, 0o660)
            ready(directory, registered)
            results = [future.result(timeout=5) for future in futures]
        assert results[0] == results[1]
        assert results[0]["accepted"] is True
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    finally:
        bound.close()
