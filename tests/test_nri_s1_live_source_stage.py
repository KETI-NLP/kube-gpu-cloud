"""Exact source and projected identity staging are private and restart-verifiable."""

import hashlib
import json
import os
import stat
from uuid import uuid4

import pytest
from gpu_platform_agent import nri_s1_live_source_stage as source_stage
from gpu_platform_agent.nri_live_registration import prepare_live_registration
from gpu_platform_agent.nri_s1_live_source_stage import (
    IDENTITY_MARKER,
    SOURCE_MARKER,
    live_session_started,
    stage_projected_identity,
    stage_source_material,
)
from test_nri_live_registration import inputs


def source_fixture(tmp_path):
    values = inputs(tmp_path / "local")
    values["directory"].parent.mkdir(mode=0o700)
    prepare_live_registration(**values)
    registered = json.loads((values["directory"] / "registration.json").read_bytes())
    parent = tmp_path / "host-journal"
    parent.mkdir(mode=0o700)
    child = parent / registered["registration"]["source_id"]
    child.mkdir(mode=0o755)
    return values, registered, parent, child


def stage(values, registered, parent, child):
    return stage_source_material(
        binding_file=values["directory"] / "binding.json",
        registration_file=values["directory"] / "registration.json",
        private_key_file=values["directory"] / "private.key",
        journal_directory=child,
        expected_source_id=registered["registration"]["source_id"],
        expected_uid=os.geteuid(),
        expected_parent=parent,
        expected_initial_uid=os.geteuid(),
        expected_initial_gid=os.getegid(),
    )


def test_source_stage_changes_only_exact_child_and_resumes_exactly(tmp_path):
    values, registered, parent, child = source_fixture(tmp_path)
    before_parent = parent.stat()
    result, staged = stage(values, registered, parent, child)
    assert staged == registered
    assert result["resumed"] is False
    assert result["socket_changed"] is False
    assert result["allocation_or_fence_authority"] is False
    assert sorted(row.name for row in child.iterdir()) == sorted(
        [SOURCE_MARKER, "binding.json", "private.key", "registration.json"]
    )
    assert stat.S_IMODE(child.stat().st_mode) == 0o700
    assert all(stat.S_IMODE(row.stat().st_mode) == 0o600 for row in child.iterdir())
    after_parent = parent.stat()
    assert (before_parent.st_uid, before_parent.st_gid, stat.S_IMODE(before_parent.st_mode)) == (
        after_parent.st_uid,
        after_parent.st_gid,
        stat.S_IMODE(after_parent.st_mode),
    )

    resumed, _ = stage(values, registered, parent, child)
    assert resumed["resumed"] is True


def test_source_stage_rejects_partial_tampered_or_wrong_child(tmp_path):
    values, registered, parent, child = source_fixture(tmp_path)
    (child / "partial").write_text("x")
    with pytest.raises(ValueError, match="PartialOrChanged"):
        stage(values, registered, parent, child)

    changed = tmp_path / "changed"
    changed.mkdir(mode=0o700)
    values, registered, parent, child = source_fixture(changed)
    stage(values, registered, parent, child)
    (child / "registration.json").write_text("{}")
    with pytest.raises(ValueError, match="PartialOrChanged"):
        stage(values, registered, parent, child)

    wrong = parent / str(uuid4())
    wrong.mkdir(mode=0o755)
    with pytest.raises(ValueError, match="DirectoryInvalid"):
        stage_source_material(
            binding_file=values["directory"] / "binding.json",
            registration_file=values["directory"] / "registration.json",
            private_key_file=values["directory"] / "private.key",
            journal_directory=wrong,
            expected_source_id=registered["registration"]["source_id"],
            expected_uid=os.geteuid(),
            expected_parent=parent,
            expected_initial_uid=os.geteuid(),
            expected_initial_gid=os.getegid(),
        )


def test_projected_identity_is_owner_only_has_no_token_hash_and_resumes(tmp_path):
    projected = tmp_path / "projected"
    projected.mkdir(mode=0o700)
    token = projected / "token"
    ca = projected / "ca.crt"
    token.write_text("header.payload.signature")
    ca.write_bytes(b"fixture-ca\n")
    empty = tmp_path / "memory"
    empty.mkdir(mode=0o700)
    output = empty / "identity"
    output.mkdir(mode=0o755)
    ca_sha256 = hashlib.sha256(ca.read_bytes()).hexdigest()
    options = {
        "token_file": token,
        "ca_file": ca,
        "output_directory": output,
        "expected_ca_sha256": ca_sha256,
        "expected_uid": os.geteuid(),
        "expected_initial_uid": os.geteuid(),
        "expected_initial_gid": os.getegid(),
    }
    first = stage_projected_identity(**options)
    assert first["resumed"] is False
    assert first["token_hash_recorded"] is False
    assert first["host_path_mounted"] is False
    assert sorted(row.name for row in output.iterdir()) == sorted(
        [IDENTITY_MARKER, "ca.crt", "token"]
    )
    assert stat.S_IMODE(output.stat().st_mode) == 0o700
    assert all(stat.S_IMODE(row.stat().st_mode) == 0o600 for row in output.iterdir())
    assert json.loads((output / IDENTITY_MARKER).read_text())["token_hash_recorded"] is False
    assert stage_projected_identity(**options)["resumed"] is True

    token.write_text("changed.token.value")
    with pytest.raises(ValueError, match="PartialOrChanged"):
        stage_projected_identity(**options)


def test_projected_identity_rejects_ca_or_non_private_initial_directory(tmp_path):
    token = tmp_path / "token"
    ca = tmp_path / "ca"
    token.write_text("token.value")
    ca.write_text("ca")
    output = tmp_path / "identity"
    output.mkdir(mode=0o777)
    with pytest.raises(ValueError, match="CAInvalid"):
        stage_projected_identity(
            token_file=token,
            ca_file=ca,
            output_directory=output,
            expected_ca_sha256="0" * 64,
            expected_uid=os.geteuid(),
            expected_initial_uid=os.geteuid(),
            expected_initial_gid=os.getegid(),
        )


def test_observer_gate_requires_exact_leased_current_state(monkeypatch):
    ready = {
        "source_id": str(uuid4()),
        "attempt_id": str(uuid4()),
        "lease": {
            "state": "Leased",
            "physical_state": "Leased",
            "currentness_verified": True,
            "event_head": "a" * 64,
        },
        "decision": None,
        "accepted": False,
    }
    monkeypatch.setattr(
        "gpu_platform_agent.nri_s1_live_source_stage._source_registration", lambda path: {}
    )
    monkeypatch.setattr(
        "gpu_platform_agent.nri_s1_live_source_stage.session_status", lambda *args: ready
    )
    result = live_session_started(registration_file="/x", journal_directory="/y")
    assert result["socket_leased"] is True
    assert result["allocation_or_fence_authority"] is False
    ready["lease"]["physical_state"] = "Original"
    with pytest.raises(ValueError, match="NotStarted"):
        live_session_started(registration_file="/x", journal_directory="/y")


def test_coordinator_sigterm_resumes_durable_restore_with_second_signal_ignored(
    tmp_path, monkeypatch
):
    journal = tmp_path / "journal"
    journal.mkdir()
    (journal / source_stage.PLAN_NAME).touch()
    calls = []
    handlers = []

    monkeypatch.setattr(source_stage, "_source_registration", lambda _path: {})
    monkeypatch.setattr(source_stage.signal, "getsignal", lambda _signal: "previous")
    monkeypatch.setattr(
        source_stage.signal,
        "signal",
        lambda signal_number, handler: handlers.append((signal_number, handler)),
    )

    def run_session(*_args, **_kwargs):
        calls.append("run")
        if len(calls) == 1:
            raise source_stage._TerminationRequested
        return {"socket_restored": True, "accepted": False}

    monkeypatch.setattr(source_stage, "run_session", run_session)

    result = source_stage.coordinate_live_session(
        registration_file=tmp_path / "registration.json",
        journal_directory=journal,
        attempt_id=str(uuid4()),
        ready_timeout_seconds=20,
    )

    assert result == {"socket_restored": True, "accepted": False}
    assert calls == ["run", "run"]
    assert handlers[0][0] == source_stage.signal.SIGTERM
    assert handlers[1] == (source_stage.signal.SIGTERM, source_stage.signal.SIG_IGN)
    assert handlers[-1] == (source_stage.signal.SIGTERM, "previous")
