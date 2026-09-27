"""The NRI socket lease is durable, exact-inode CAS and always non-authoritative."""

import json
import os
import socket
import sqlite3
import stat
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import nri_s1_socket_lease
from gpu_platform_agent.nri_s1_socket_lease import ZERO, S1SocketLease
from gpu_platform_evidence import canonical
from test_observation_ingest import registration


def alternate_gid():
    if os.geteuid() == 0:
        return 10001
    values = [value for value in os.getgroups() if value != os.getegid()]
    if not values:
        pytest.skip("socket group-transition test requires a supplementary group")
    return values[0]


def fixture(tmp_path):
    _, registered = registration()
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

    def boot():
        return registered["registration"]["scope"]["boot_id"]

    lease = S1SocketLease.prepare(
        directory,
        registered,
        socket_path=path,
        expected_source_uid=os.geteuid(),
        policy=policy,
        boot_reader=boot,
    )
    options = {
        "socket_path": path,
        "expected_source_uid": os.geteuid(),
        "policy": policy,
        "boot_reader": boot,
    }
    return registered, directory, path, bound, lease, options


def test_apply_restart_restore_and_replay_keep_all_authority_false(tmp_path):
    registered, directory, path, bound, lease, options = fixture(tmp_path)
    try:
        prepared = lease.snapshot()
        assert prepared["state"] == "Prepared"
        assert prepared["physical_state"] == "Original"
        assert prepared["event_head"] == ZERO
        assert prepared["runtime_authority"] is False
        assert prepared["allocation_or_fence_authority"] is False
        assert prepared["gpu_released"] is False
        assert prepared["accounting_touched"] is False
        applied = lease.apply(expected_event_head=ZERO)
        assert applied["state"] == "Leased"
        assert stat.S_IMODE(path.stat().st_mode) == 0o660
        applied_head = applied["event_head"]
        lease.close()

        reopened = S1SocketLease.open(directory, registered, **options)
        assert reopened.snapshot()["event_head"] == applied_head
        with pytest.raises(ValueError, match="S1SocketLeaseAlreadyAttempted"):
            reopened.apply(expected_event_head=applied_head)
        restored = reopened.restore(expected_event_head=applied_head)
        assert restored["state"] == "Restored"
        assert restored["physical_state"] == "Original"
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        restored_head = restored["event_head"]
        replay = reopened.restore(expected_event_head=restored_head)
        assert replay["result"] == "AlreadyRestored"
        assert replay["event_head"] == restored_head
        reopened.close()

        read_only = S1SocketLease.open(directory, registered, read_only=True, **options)
        assert read_only.snapshot()["state"] == "Restored"
        with pytest.raises(ValueError, match="S1SocketLeaseReadOnly"):
            read_only.begin_apply(expected_event_head=restored_head)
        read_only.close()
    finally:
        if lease.c:
            try:
                lease.close()
            except sqlite3.ProgrammingError:
                pass
        bound.close()


def test_apply_intent_crash_cannot_reapply_and_restore_recovers(tmp_path):
    registered, directory, path, bound, lease, options = fixture(tmp_path)
    try:
        intent_head = lease.begin_apply(expected_event_head=ZERO)
        os.chown(path, -1, options["policy"]["leased_gid"], follow_symlinks=False)
        path.chmod(0o660)
        lease.close()
        reopened = S1SocketLease.open(directory, registered, **options)
        report = reopened.snapshot()
        assert report["state"] == "ApplyOutcomeUnknown"
        assert report["physical_state"] == "Leased"
        with pytest.raises(ValueError, match="S1SocketLeaseAlreadyAttempted"):
            reopened.apply(expected_event_head=intent_head)
        restored = reopened.restore(expected_event_head=intent_head)
        assert restored["state"] == "Restored"
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        reopened.close()
    finally:
        bound.close()


def test_restore_intent_crash_resumes_without_reopening_group_write(tmp_path):
    registered, directory, path, bound, lease, options = fixture(tmp_path)
    try:
        applied = lease.apply(expected_event_head=ZERO)
        restore_head, already = lease._begin_restore(applied["event_head"])
        assert already is False
        path.chmod(0o600)
        lease.close()
        reopened = S1SocketLease.open(directory, registered, **options)
        unknown = reopened.snapshot()
        assert unknown["state"] == "RestoreOutcomeUnknown"
        assert unknown["physical_state"] == "Partial"
        restored = reopened.restore(expected_event_head=restore_head)
        assert restored["state"] == "Restored"
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        reopened.close()
    finally:
        bound.close()


def test_apply_system_call_failure_retains_unknown_then_restores(tmp_path, monkeypatch):
    registered, directory, path, bound, lease, options = fixture(tmp_path)
    real_chmod = nri_s1_socket_lease.os.chmod
    try:
        monkeypatch.setattr(
            nri_s1_socket_lease.os,
            "chmod",
            lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError("injected chmod failure")),
        )
        with pytest.raises(OSError, match="injected chmod failure"):
            lease.apply(expected_event_head=ZERO)
        monkeypatch.setattr(nri_s1_socket_lease.os, "chmod", real_chmod)
        report = lease.snapshot()
        assert report["state"] == "ApplyOutcomeUnknown"
        assert report["event_head"] != ZERO
        restored = lease.restore(expected_event_head=report["event_head"])
        assert restored["state"] == "Restored"
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    finally:
        lease.close()
        bound.close()


def test_socket_replacement_after_intent_blocks_restore_and_preserves_unknown(tmp_path):
    registered, directory, path, bound, lease, options = fixture(tmp_path)
    replacement = None
    try:
        intent_head = lease.begin_apply(expected_event_head=ZERO)
        bound.close()
        path.unlink()
        replacement = socket.socket(socket.AF_UNIX)
        replacement.bind(str(path))
        path.chmod(0o600)
        with pytest.raises(ValueError, match="S1SocketLeaseTargetChanged"):
            lease.restore(expected_event_head=intent_head)
        report = lease.snapshot()
        assert report["state"] == "ApplyOutcomeUnknown"
        assert report["physical_state"] == "DriftOrMissing"
        assert report["restored_durable"] is False
    finally:
        lease.close()
        if replacement is not None:
            replacement.close()


def test_boot_drift_and_wrong_head_stop_before_intent(tmp_path):
    registered, _directory, _path, bound, lease, _options = fixture(tmp_path)
    try:
        with pytest.raises(ValueError, match="S1SocketLeaseEventHeadChanged"):
            lease.begin_apply(expected_event_head="f" * 64)
        assert lease.snapshot()["event_head"] == ZERO
        lease.boot_reader = lambda: "other-boot"
        with pytest.raises(ValueError, match="S1SocketLeaseBootChanged"):
            lease.begin_apply(expected_event_head=ZERO)
        lease.boot_reader = lambda: registered["registration"]["scope"]["boot_id"]
        assert lease.snapshot()["event_head"] == ZERO
    finally:
        lease.close()
        bound.close()


def test_competing_apply_writers_commit_one_intent(tmp_path):
    registered, directory, _path, bound, lease, options = fixture(tmp_path)
    lease.close()

    def writer():
        own = S1SocketLease.open(directory, registered, **options)
        try:
            return own.begin_apply(expected_event_head=ZERO)
        except ValueError as error:
            return str(error)
        finally:
            own.close()

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _index: writer(), range(2)))
        heads = [value for value in results if len(value) == 64]
        assert len(heads) == 1
        assert any(value == "S1SocketLeaseEventHeadChanged" for value in results)
        reopened = S1SocketLease.open(directory, registered, **options)
        restored = reopened.restore(expected_event_head=heads[0])
        assert restored["state"] == "Restored"
        reopened.close()
    finally:
        bound.close()


def test_scope_and_event_rows_are_immutable(tmp_path):
    _registered, _directory, _path, bound, lease, _options = fixture(tmp_path)
    try:
        lease.begin_apply(expected_event_head=ZERO)
        with pytest.raises(sqlite3.DatabaseError):
            lease.c.execute("UPDATE scope SET body='{}'")
        with pytest.raises(sqlite3.DatabaseError):
            lease.c.execute("DELETE FROM events")
    finally:
        lease.close()
        bound.close()


def test_restored_replay_detects_late_permission_drift(tmp_path):
    _registered, _directory, path, bound, lease, _options = fixture(tmp_path)
    try:
        applied = lease.apply(expected_event_head=ZERO)
        restored = lease.restore(expected_event_head=applied["event_head"])
        path.chmod(0o660)
        with pytest.raises(ValueError, match="S1SocketLeaseRestoredStateChanged"):
            lease.restore(expected_event_head=restored["event_head"])
        report = lease.snapshot()
        assert report["state"] == "Restored"
        assert report["physical_state"] == "DriftOrMissing"
    finally:
        path.chmod(0o600)
        lease.close()
        bound.close()


def test_cli_prepare_apply_restore_uses_cas_and_never_prints_key(tmp_path, monkeypatch, capsys):
    _, registered = registration()
    boot_id = registered["registration"]["scope"]["boot_id"]
    directory = tmp_path / "source"
    directory.mkdir(mode=0o700)
    source = tmp_path / "registration.json"
    source.write_bytes(canonical(registered))
    source.chmod(0o600)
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
    monkeypatch.setattr(nri_s1_socket_lease, "S1_SOCKET", path)
    monkeypatch.setattr(nri_s1_socket_lease, "S1_OBSERVER_UID", os.geteuid())
    monkeypatch.setattr(nri_s1_socket_lease, "S1_POLICY", policy)
    monkeypatch.setattr(nri_s1_socket_lease, "current_boot_id", lambda: boot_id)
    base = ["--registration-file", str(source), "--journal-directory", str(directory)]
    try:
        nri_s1_socket_lease.main([*base, "--prepare"])
        prepared = json.loads(capsys.readouterr().out)
        assert prepared["event_head"] == ZERO
        nri_s1_socket_lease.main(
            [*base, "--apply", "--expected-event-head", prepared["event_head"]]
        )
        applied = json.loads(capsys.readouterr().out)
        assert applied["state"] == "Leased"
        nri_s1_socket_lease.main(
            [*base, "--restore", "--expected-event-head", applied["event_head"]]
        )
        restored = json.loads(capsys.readouterr().out)
        assert restored["state"] == "Restored"
        assert "private" not in json.dumps(restored).lower()
    finally:
        bound.close()


def test_cli_coordinate_prepare_delegates_exact_attempt_and_timeout(tmp_path, monkeypatch, capsys):
    from gpu_platform_agent import nri_s1_socket_lease_session

    _, registered = registration()
    source = tmp_path / "registration.json"
    source.write_bytes(canonical(registered))
    source.chmod(0o600)
    directory = tmp_path / "source"
    directory.mkdir(mode=0o700)
    captured = {}

    def prepare(path, value, **options):
        captured.update({"path": path, "registered": value, **options})
        return {"contract": "test", "lease_prepared": True}

    monkeypatch.setattr(nri_s1_socket_lease_session, "prepare_session", prepare)
    attempt = "a42ce4b1-8504-4ec9-a658-a6a402228882"
    nri_s1_socket_lease.main(
        [
            "--registration-file",
            str(source),
            "--journal-directory",
            str(directory),
            "--coordinate-prepare",
            "--attempt-id",
            attempt,
            "--ready-timeout-seconds",
            "17",
        ]
    )
    assert json.loads(capsys.readouterr().out) == {
        "contract": "test",
        "lease_prepared": True,
    }
    assert captured == {
        "path": str(directory),
        "registered": registered,
        "attempt_id": attempt,
        "timeout_seconds": 17,
    }
