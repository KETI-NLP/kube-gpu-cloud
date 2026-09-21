import json
import os
import threading
import time

import jwt
import pytest
from cli_credential_helpers import credential_context
from gpu_platform_cli.credentials import CredentialError, CredentialManager
from gpu_platform_cli.main import app
from test_oidc_verifier import access_token, signing_keys
from typer.testing import CliRunner

signing_keys = signing_keys


def token(signing_keys, *, subject="external-alice", issued=None, expires=None, jti="token"):
    now = int(time.time()) if issued is None else issued
    return access_token(
        signing_keys[0],
        overrides={
            "sub": subject,
            "iat": now,
            "exp": expires if expires is not None else now + 300,
            "jti": jti,
        },
    )


def calls(paths):
    return json.loads(paths["state"].read_text())


def test_login_cache_status_refresh_concurrency_and_logout(signing_keys, tmp_path):
    now = int(time.time())
    paths = credential_context(
        tmp_path, token(signing_keys, issued=now, expires=now + 121, jti="first")
    )
    clock = [now]
    manager = CredentialManager(paths["config"], clock=lambda: clock[0])
    logged_in = manager.login()
    assert logged_in["generation"] == 1 and logged_in["expires_in_seconds"] == 121
    assert set(logged_in) == {
        "context_id",
        "issuer",
        "audience",
        "expires_at",
        "expires_in_seconds",
        "generation",
    }
    assert oct(paths["cache"].stat().st_mode & 0o777) == "0o600"
    assert calls(paths)["acquire"] == 1

    refreshed = token(signing_keys, issued=now, expires=now + 300, jti="second")
    paths["token"].write_text(refreshed)
    clock[0] += 70
    barrier = threading.Barrier(9)
    values = []

    def resolve():
        barrier.wait()
        values.append(CredentialManager(paths["config"], clock=lambda: clock[0]).access_token())

    threads = [threading.Thread(target=resolve) for _ in range(8)]
    for thread in threads:
        thread.start()
    barrier.wait()
    for thread in threads:
        thread.join()
    assert values == [refreshed] * 8
    assert calls(paths) == {"acquire": 1, "refresh": 1, "logout": 0}
    assert manager.status()["generation"] == 2
    assert manager.logout() == {"context_id": "alice", "logged_in": False}
    assert not paths["cache"].exists()
    assert calls(paths)["logout"] == 1


def test_refresh_failure_is_closed_and_local_logout_still_removes_cache(signing_keys, tmp_path):
    now = int(time.time())
    paths = credential_context(
        tmp_path, token(signing_keys, issued=now, expires=now + 121, jti="failure")
    )
    clock = [now]
    manager = CredentialManager(paths["config"], clock=lambda: clock[0])
    manager.login()
    original = paths["cache"].read_bytes()
    paths["failure"].touch()
    clock[0] += 70
    with pytest.raises(CredentialError):
        manager.access_token()
    assert paths["cache"].read_bytes() == original
    with pytest.raises(CredentialError, match="Local logout completed"):
        manager.logout()
    assert not paths["cache"].exists()


def test_contexts_do_not_share_tokens_or_sessions(signing_keys, tmp_path):
    alice = credential_context(tmp_path, token(signing_keys, jti="alice"), name="alice")
    bob = credential_context(
        tmp_path,
        token(signing_keys, subject="external-bob", jti="bob"),
        name="bob",
    )
    a = CredentialManager(alice["config"])
    b = CredentialManager(bob["config"])
    a.login()
    b.login()
    assert (
        jwt.decode(a.access_token(), options={"verify_signature": False})["sub"] == "external-alice"
    )
    assert (
        jwt.decode(b.access_token(), options={"verify_signature": False})["sub"] == "external-bob"
    )
    assert "alice-session" in alice["cache"].read_text()
    assert "bob-session" not in alice["cache"].read_text()
    assert "bob-session" in bob["cache"].read_text()


@pytest.mark.parametrize("fault", ["config-mode", "config-link", "helper-change", "cache-mode"])
def test_private_files_symlinks_and_helper_pin_fail_closed(signing_keys, tmp_path, fault):
    paths = credential_context(tmp_path, token(signing_keys), name=fault)
    if fault == "config-mode":
        paths["config"].chmod(0o644)
    elif fault == "config-link":
        target = paths["config"].with_suffix(".target")
        paths["config"].rename(target)
        paths["config"].symlink_to(target)
    elif fault == "helper-change":
        paths["helper"].write_text(paths["helper"].read_text() + "\n# drift\n")
    else:
        manager = CredentialManager(paths["config"])
        manager.login()
        paths["cache"].chmod(0o644)
    with pytest.raises(CredentialError):
        CredentialManager(paths["config"]).login()


def test_cache_context_binding_and_no_refresh_token_response(signing_keys, tmp_path):
    paths = credential_context(tmp_path, token(signing_keys))
    manager = CredentialManager(paths["config"])
    manager.login()
    cache = json.loads(paths["cache"].read_text())
    cache["context_id"] = "bob"
    paths["cache"].write_text(json.dumps(cache))
    paths["cache"].chmod(0o600)
    with pytest.raises(CredentialError):
        manager.access_token()

    # A helper cannot make the CLI persist a provider refresh token: extra output is rejected.
    source = paths["helper"].read_text()
    paths["helper"].write_text(
        source.replace('"session_id":', '"refresh_token": "secret", "session_id":')
    )
    paths["helper"].chmod(0o700)
    config = json.loads(paths["config"].read_text())
    import hashlib

    config["helper"]["sha256"] = hashlib.sha256(paths["helper"].read_bytes()).hexdigest()
    paths["config"].write_text(json.dumps(config))
    paths["config"].chmod(0o600)
    paths["cache"].unlink()
    with pytest.raises(CredentialError):
        CredentialManager(paths["config"]).login()


def test_lock_rejects_public_or_linked_inode(signing_keys, tmp_path):
    paths = credential_context(tmp_path, token(signing_keys))
    lock = paths["cache"].with_name(paths["cache"].name + ".lock")
    lock.write_text("")
    lock.chmod(0o644)
    with pytest.raises(CredentialError):
        CredentialManager(paths["config"]).login()
    lock.chmod(0o600)
    linked = lock.with_name("linked-lock")
    os.link(lock, linked)
    with pytest.raises(CredentialError):
        CredentialManager(paths["config"]).login()


def test_cli_redacts_helper_failure_and_access_token(signing_keys, tmp_path):
    raw = token(signing_keys, jti="never-print")
    paths = credential_context(tmp_path, raw)
    runner = CliRunner()
    status = runner.invoke(app, ["--credential-context", str(paths["config"]), "auth", "status"])
    assert status.exit_code == 0
    assert json.loads(status.stdout) == {"context_id": "alice", "logged_in": False}

    paths["failure"].touch()
    failed = runner.invoke(app, ["--credential-context", str(paths["config"]), "auth", "login"])
    combined = failed.stdout + (failed.stderr or "")
    assert failed.exit_code == 2
    assert "provider detail" not in combined and raw not in combined
    paths["failure"].unlink()
    success = runner.invoke(app, ["--credential-context", str(paths["config"]), "auth", "login"])
    assert success.exit_code == 0
    assert raw not in success.stdout + (success.stderr or "")
