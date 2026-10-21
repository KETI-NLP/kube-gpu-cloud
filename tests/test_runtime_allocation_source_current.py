"""Original local files and TLS; registration/device authority remains TEST."""

import json
import os
import subprocess
from pathlib import Path

import pytest
import test_runtime_allocation_source_install as fixtures
from gpu_platform_agent import runtime_allocation_source as module
from gpu_platform_evidence import canonical

declared = fixtures.declared
tls_origin = fixtures.tls_origin


@pytest.fixture
def existing(declared):
    value, registered, key, state = declared
    fixtures.install.initialize(value)
    policy = fixtures.declaration(value)
    source = module.RuntimeAllocationSource(policy)
    state["requests"].clear()
    try:
        yield source, policy, registered, key, state
    finally:
        source.close()


def examine(source):
    operation = getattr(source, "inspect_current", None)
    assert callable(operation), "Official existing-source current inspection is missing"
    return operation()


@pytest.mark.parametrize("field", ["key_file", "registration_file", "token_file"])
def test_current_rejects_replaced_private_credential_or_registration(existing, field):
    source, policy, registered, _, state = existing
    path = Path(policy["transport"][field] if field == "token_file" else policy[field])
    if field == "key_file":
        raw = b"x" * 32
    elif field == "registration_file":
        changed = json.loads(canonical(registered))
        changed["registration"]["principal"] += "-replaced"
        raw = canonical(changed)
    else:
        raw = b"different-current-source-token"
    path.write_bytes(raw)
    with pytest.raises(module.AllocationSourceError):
        source.current()
    assert state["requests"] == []


@pytest.mark.parametrize("field", ["key_file", "registration_file", "token_file"])
@pytest.mark.parametrize("damage", ["missing", "symlink", "hardlink", "public"])
def test_local_file_custody_loss_precedes_remote_requests(existing, field, damage):
    source, policy, _, _, state = existing
    path = Path(policy["transport"][field] if field == "token_file" else policy[field])
    if damage == "public":
        path.chmod(0o666)
    elif damage == "hardlink":
        os.link(path, path.with_name(path.name + "-alias"))
    else:
        old = path.with_name(path.name + "-original")
        path.rename(old)
        if damage == "symlink":
            path.symlink_to(old)
    with pytest.raises(module.AllocationSourceError):
        source.current()
    assert state["requests"] == []


@pytest.mark.parametrize("field", ["token", "connect_address"])
def test_in_memory_transport_replacement_is_not_current(existing, field):
    source, _, _, _, state = existing
    setattr(source.remote, field, "TEST-replacement")
    with pytest.raises(module.AllocationSourceError):
        source.current()
    assert state["requests"] == []


def test_local_current_stays_local_while_explicit_inspection_rechecks_TLS(existing):
    source, policy, registered, key, state = existing
    source.current()
    assert state["requests"] == []
    before = fixtures.retained(dict(source=policy))
    report = examine(source)
    assert report["current_registration_verified"] is True
    assert report["source_id"] == registered["registration"]["source_id"]
    assert report["scope"] == registered["registration"]["scope"]
    assert report["central_session_count"] == report["retained"] == report["acknowledged"] == 0
    assert [p for _, p, _ in state["requests"]] == [
        "/internal/v1/allocation-authority-registration",
        "/internal/v1/allocation-authority-sessions",
        "/internal/v1/allocation-authority-registration",
    ]
    assert all(method == "GET" for method, *_ in state["requests"])
    assert not any(
        report[k] for k in ("accounting_eligible", "release_verified", "execution_enabled")
    )
    assert key.encode() not in canonical(report) and b"scoped-token" not in canonical(report)
    assert fixtures.retained(dict(source=policy)) == before


@pytest.mark.parametrize("when", ["before", "after-catalog"])
@pytest.mark.parametrize("fault", ["revoked", "wrong-registration", "missing", "grant"])
def test_remote_change_is_not_a_cached_inspection_grant(existing, when, fault):
    source, _, registered, _, state = existing
    calls = []

    def handler(method, path, body):
        calls.append(path)
        if path.endswith("-sessions"):
            return 200, {"items": []}
        active = when == "before" or len(calls) >= 3
        value = fixtures.current(registered)
        if active:
            if fault == "revoked":
                return 401, {"detail": "TEST revoked"}
            if fault == "missing":
                return 404, {"detail": "TEST absent"}
            if fault == "wrong-registration":
                value["registration_digest"] = "f" * 64
            else:
                value["execution_enabled"] = True
        return 200, value

    state["TEST_protocol"] = handler
    with pytest.raises(module.AllocationSourceError):
        examine(source)
    assert len(calls) == (1 if when == "before" else 3)
    assert all(method == "GET" for method, *_ in state["requests"])


@pytest.mark.parametrize("catalog", [None, {}, {"items": None}, {"items": [], "authority": True}])
def test_catalog_shape_loss_is_not_zero_sessions(existing, catalog):
    source, _, registered, _, state = existing
    state["TEST_protocol"] = lambda _m, path, _b: (
        (200, fixtures.current(registered)) if path.endswith("-registration") else (200, catalog)
    )
    with pytest.raises(module.AllocationSourceError):
        examine(source)


def test_mutation_during_remote_read_is_rejected_without_source_repair(existing):
    source, policy, registered, _, state = existing

    def handler(_method, path, _body):
        if path.endswith("-sessions"):
            Path(policy["transport"]["token_file"]).write_bytes(b"changed-during-read")
            return 200, {"items": []}
        return 200, fixtures.current(registered)

    state["TEST_protocol"] = handler
    with pytest.raises(module.AllocationSourceError):
        examine(source)
    assert len(state["requests"]) == 2
    assert Path(policy["transport"]["token_file"]).read_bytes() == b"changed-during-read"


def test_original_history_is_reported_not_reset_or_used_as_a_grant(existing):
    from test_allocation_outbox import value as snapshot

    source, _, registered, _, state = existing
    item = snapshot(registered)
    item["session_id"] = source.head_inputs.session_id
    source.box.append(item)
    report = examine(source)
    assert report["retained"] == 1 and report["acknowledged"] == 0
    assert report["central_session_count"] == 0
    assert report["execution_enabled"] is False
    assert source.box.status()["retained"] == 1


def test_original_cli_restart_is_existing_only_and_never_outputs_secrets(existing, tmp_path):
    source, policy, _, key, state = existing
    config = tmp_path / "existing-source.json"
    config.write_bytes(canonical(policy))
    config.chmod(0o600)
    source.close()
    before = fixtures.retained(dict(source=policy))
    args, env = fixtures.child_args()
    command = [*args, "-m", module.__name__, "--source", str(config), "--check-registration"]
    for _ in range(2):
        result = subprocess.run(command, env=env, capture_output=True, timeout=20)
        assert result.returncode == 0 and result.stderr == b""
        report = json.loads(result.stdout)
        assert report["current_registration_verified"] is True
        assert report["execution_enabled"] is False
        assert key.encode() not in result.stdout and b"scoped-token" not in result.stdout
    assert len(state["requests"]) == 6 and fixtures.retained(dict(source=policy)) == before
    config.write_bytes(b'{"source":"TEST secret that must not be printed"}')
    result = subprocess.run(command, env=env, capture_output=True, timeout=20)
    assert result.returncode == 1 and result.stdout == b""
    assert result.stderr.strip() == b"RuntimeAllocationSourceRejected"
    assert fixtures.retained(dict(source=policy)) == before
